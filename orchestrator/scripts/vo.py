"""VO episode: tiru sampel tiap karakter dengan VoxCPM2 (Apache 2.0, mendukung bahasa Indonesia), offline.
Pakai: python -I vo.py <episode_dir> <voices.json>
Baris yang teksnya tidak berubah tidak dibuat ulang; hapus mp3-nya untuk mengulang."""
import difflib, json, pathlib, re, subprocess, sys, tempfile
import librosa
import numpy as np
import soundfile as sf
import torch
from transformers import WhisperForConditionalGeneration, WhisperProcessor
from voxcpm import VoxCPM

ep, voices_path = map(pathlib.Path, sys.argv[1:3])
cfg = json.loads(voices_path.read_text())
script = json.loads((ep / "script.json").read_text())
out = ep / "assets" / "vo"
out.mkdir(parents=True, exist_ok=True)
tmp = pathlib.Path(tempfile.mkdtemp())

engine = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False, optimize=False, device="cpu")
RATE = engine.tts_model.sample_rate
processor = WhisperProcessor.from_pretrained("openai/whisper-small")
whisper = WhisperForConditionalGeneration.from_pretrained("openai/whisper-small").eval()
ID_MS = processor.tokenizer.convert_tokens_to_ids(["<|id|>", "<|ms|>"])

def ffmpeg(source, target, *options):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(source), *options, str(target)], check=True)

def listen(x):
    """Teks yang terdengar, dan peluang logat Indonesia dibanding Melayu."""
    features = processor(librosa.resample(x, orig_sr=RATE, target_sr=16000), sampling_rate=16000, return_tensors="pt").input_features
    with torch.no_grad():
        start = torch.tensor([[whisper.config.decoder_start_token_id]])
        accent = whisper(features, decoder_input_ids=start).logits[0, -1][ID_MS].softmax(-1)[0]
        ids = whisper.generate(features, language="indonesian", task="transcribe")
    return processor.tokenizer.decode(ids[0], skip_special_tokens=True).strip(), float(accent)

def plain(t):
    return re.sub(r"[^a-z0-9]", "", t.lower())

def active_rms(x):
    level = np.abs(x)
    return float(np.sqrt((x[level > 0.02 * level.max()] ** 2).mean()))

def pitch(x):
    f, _, _ = librosa.pyin(librosa.resample(x, orig_sr=RATE, target_sr=16000), fmin=60, fmax=450, sr=16000)
    f = f[~np.isnan(f)]
    return float(np.median(f)) if len(f) else 0.0

def ending(x):
    """Gerak nada kata terakhir dalam semiton; positif = naik seperti bertanya."""
    f, _, _ = librosa.pyin(librosa.resample(x[-int(RATE * 0.6):], orig_sr=RATE, target_sr=16000), fmin=60, fmax=450, sr=16000, frame_length=1024, hop_length=160)
    f = f[~np.isnan(f)][-32:]
    k = len(f) // 3
    return float(12 * np.log2(np.median(f[-k:]) / np.median(f[:k]))) if k >= 3 else 0.0

def soften(x):
    x = librosa.effects.trim(x, top_db=38)[0].copy()
    n = int(RATE * 0.012)
    ramp = np.linspace(0, 1, n)
    x[:n] *= ramp
    x[-n:] *= ramp[::-1]
    return x

references = {}
def reference(name):
    if name not in references:
        v = cfg["voices"][name]
        wav = tmp / f"{len(references)}.wav"
        ffmpeg(voices_path.parent / v["ref"], wav, "-ar", "16000", "-ac", "1")
        references[name] = (str(wav), v["ref_text"], pitch(librosa.load(wav, sr=RATE)[0]))
    return references[name]

def speak(name, text, direction=""):
    wav, ref_text, tone = reference(name)
    limit = len(plain(text)) * cfg.get("pace", 0.085) + cfg.get("slack", 0.9)
    limit += cfg.get("pause", 0) * len(re.findall(r"[.,?!]+\s", text))  # napas antarkalimat
    floor = len(plain(text)) * cfg.get("min_pace", 0)  # lebih cepat dari ini = terburu-buru
    best = None
    for take in range(cfg["takes"]):
        torch.manual_seed(cfg["seed"] + take)
        # arahan nada memakai timbre sampel saja; percobaan genap kembali ke tiruan penuh bila arahan meleset
        guided = direction and take % 2 == 0
        voice = dict(text=f"({direction}){text}") if guided else dict(text=text, prompt_wav_path=wav, prompt_text=ref_text)
        x = soften(np.asarray(engine.generate(**voice, reference_wav_path=wav, cfg_value=2.0, inference_timesteps=cfg.get("steps", 10)), dtype=np.float32))
        said, accent = listen(x)
        match = difflib.SequenceMatcher(None, plain(text), plain(said)).ratio()
        seconds = len(x) / RATE
        off = abs(12 * np.log2(max(pitch(x), 1) / tone))
        score = match + 0.5 * min(accent, 0.95) - 0.04 * max(0, off - 2) - 0.3 * max(0, seconds - limit) - 0.3 * max(0, floor - seconds)
        rise = ending(x) if cfg.get("fall") and not text.rstrip().endswith("?") else 0.0
        score -= 0.06 * max(0, rise)
        print("  coba", take, bool(guided), json.dumps({"cocok": round(match, 2), "id": round(accent, 2), "nada": round(off, 1), "detik": round(seconds, 2), "batas": round(limit, 2), "akhir": round(rise, 1)}), flush=True)
        if best is None or score > best[0]:
            best = (score, x, {"terdengar": said, "cocok": round(match, 2), "indonesia": round(accent, 2), "selisih_nada": round(off, 1), "detik": round(seconds, 2)}, rise)
        if best[3] <= 0.5 and best[2]["cocok"] >= cfg.get("match", 0.93) and best[2]["indonesia"] >= 0.75 and best[2]["selisih_nada"] <= 3 and best[2]["detik"] <= limit * 1.1 and best[2]["detik"] >= floor * 0.97:
            break
    return best[1], best[2]

def save(path, x):
    x = x * 0.13 / active_rms(x)
    sf.write(tmp / "line.wav", x / max(1.0, np.abs(x).max()), RATE)
    ffmpeg(tmp / "line.wav", path, "-af", "highpass=f=70,deesser=i=0.35,alimiter=limit=0.84:level=false", "-ar", "48000", "-b:a", "192k")

# arahan nada per baris, mis. {"S0-1": "cemas, suara keras"}
directions = json.loads((ep / "arah.json").read_text()) if (ep / "arah.json").exists() else {}
record = out / "source.json"
done = json.loads(record.read_text()).get("lines", {}) if record.exists() else {}
for scene in script["scenes"]:
    for i, line in enumerate(scene["lines"], 1):
        key = f"{scene['id']}-{i}"
        text = line["text"]
        for word, sound in cfg["pronounce"].items():
            text = re.sub(rf"(?<!\w){re.escape(word)}(?!\w)", sound, text, flags=re.I)
        text = text.lstrip('. ')
        text = text[0].upper() + text[1:]
        if done.get(key, {}).get("teks") == text and done[key]["pembicara"] == line["speaker"] and done[key].get("arah", "") == directions.get(key, "") and (out / f"{key}.mp3").exists():
            continue
        direction = directions.get(key, "")
        x, check = speak(line["speaker"], text, direction)
        save(out / f"{key}.mp3", x)
        done[key] = {"pembicara": line["speaker"], "teks": text, "arah": direction, **check}
        record.write_text(json.dumps({"source": "VoxCPM2 meniru sampel suara karakter milik pemilik", "license": "Apache-2.0; sampel milik pemilik",
                                      "temporary": True, "lines": done}, ensure_ascii=False, indent=1))
        print("BARIS", key, json.dumps(done[key], ensure_ascii=False), flush=True)
print("SELESAI")
