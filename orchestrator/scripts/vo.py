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
    f, _, _ = librosa.pyin(librosa.resample(x, orig_sr=RATE, target_sr=16000), fmin=60, fmax=700, sr=16000)
    f = f[~np.isnan(f)]
    if not len(f):
        return 0.0, 0.0, 0.0
    step = np.abs(12 * np.log2(f[1:] / f[:-1]))
    # lompatan seketika di atas 7 semitone: suara pecah atau terdengar dobel
    broken = float(100 * (step > 7).mean()) if len(step) else 0.0
    return float(np.median(f)), float(12 * np.log2(np.percentile(f, 90) / np.percentile(f, 10))), broken

def gaps(x):
    """Lama tiap hening di dalam kalimat (detik)."""
    hop = int(RATE * 0.01)
    level = np.sqrt(np.convolve(x ** 2, np.ones(hop * 2) / (hop * 2), "same")[::hop])
    quiet, found, run = level < 0.03 * level.max(), [], 0
    for q in quiet:
        if q:
            run += 1
        else:
            found.append(run * 0.01)
            run = 0
    return [g for g in found if g >= 0.1]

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
        references[name] = (str(wav), v["ref_text"], pitch(librosa.load(wav, sr=RATE)[0])[0])
    return references[name]

def speak(name, text, direction="", gentle=False):
    wav, ref_text, tone = reference(name)
    limit = len(plain(text)) * cfg.get("pace", 0.085) + cfg.get("slack", 0.6)
    limit += cfg.get("pause", 0) * len(re.findall(r"[.,?!]+\s", text))  # napas antarkalimat
    floor = len(plain(text)) * cfg.get("min_pace", 0)  # lebih cepat dari ini = terburu-buru
    best = None
    for take in range(cfg["takes"] + (3 if gentle else 0)):
        torch.manual_seed(cfg["seed"] + take)
        # arahan nada memakai timbre sampel saja; percobaan genap kembali ke tiruan penuh bila arahan meleset
        guided = direction and (take % 2 == 0 if gentle else take != 1)
        voice = dict(text=f"({direction}){text}") if guided else dict(text=text, prompt_wav_path=wav, prompt_text=ref_text)
        x = soften(np.asarray(engine.generate(**voice, reference_wav_path=wav, cfg_value=2.0, inference_timesteps=cfg.get("steps", 10)), dtype=np.float32))
        said, accent = listen(x)
        match = difflib.SequenceMatcher(None, plain(text), plain(said)).ratio()
        seconds = len(x) / RATE
        middle, span, broken = pitch(x)
        off = abs(12 * np.log2(max(middle, 1) / tone))
        # rentang nada kecil = datar dan kaku; di atas 9 semitone tidak menambah nilai
        score = match + 0.4 * min(accent, 0.8) + 0.045 * min(span, 9) - 0.05 * max(0, off - 4) - 0.1 * max(0, broken - 1) - 0.3 * max(0, seconds - limit - (0.6 if gentle else 0)) - 0.8 * max(0, len(plain(text)) * 0.065 - seconds)
        if gentle:
            # lembut = mengalir: hening hanya di batas kalimat dan pendek, nada tidak naik-turun tajam, tidak terburu-buru
            pauses = gaps(x)
            score -= 0.25 * max(0, len(pauses) - len(re.findall(r"[.?!]+\s", text))) + 0.8 * sum(max(0, g - 0.35) for g in pauses) + 0.06 * max(0, span - 9) + 0.045 * max(0, min(span, 9) - 6) + 0.8 * max(0, len(plain(text)) * 0.095 - seconds)
        # pilihan narator: tidak terburu-buru, dan nada turun di akhir kalimat
        rise = ending(x) if cfg.get("fall") and not text.rstrip().endswith("?") else 0.0
        score -= 0.3 * max(0, floor - seconds) + 0.06 * max(0, rise)
        if best is None or score > best[0]:
            best = (score, x, {"terdengar": said, "cocok": round(match, 2), "indonesia": round(accent, 2), "selisih_nada": round(off, 1), "rentang": round(span, 1), "lompat": round(broken, 1), "percobaan": take, "detik": round(seconds, 2)}, rise)
        if not gentle and best[3] <= 0.5 and best[2]["detik"] >= floor * 0.97 and best[2]["cocok"] >= cfg.get("match", 0.95) and best[2]["indonesia"] >= 0.75 and best[2]["selisih_nada"] <= 4 and best[2]["lompat"] <= 1.5 and 6.5 <= best[2]["rentang"] <= 14:
            break
    return best[1], best[2]

def save(path, x):
    x = x * 0.13 / active_rms(x)
    sf.write(tmp / "line.wav", x / max(1.0, np.abs(x).max()), RATE)
    ffmpeg(tmp / "line.wav", path, "-af", "highpass=f=70,deesser=i=0.35,alimiter=limit=0.84:level=false", "-ar", "48000", "-b:a", "192k")

# arahan nada per baris, mis. {"S0-1": "cemas, suara keras"} atau {"S5-7": {"arah": "...", "ucap": "teks dengan jeda ditulis ...", "lembut": true}}
directions = json.loads((ep / "arah.json").read_text()) if (ep / "arah.json").exists() else {}
record = out / "source.json"
done = json.loads(record.read_text()).get("lines", {}) if record.exists() else {}
for scene in script["scenes"]:
    for i, line in enumerate(scene["lines"], 1):
        key = f"{scene['id']}-{i}"
        text = line["text"]
        for word, sound in cfg["pronounce"].items():
            text = re.sub(rf"(?<!\w){re.escape(word)}(?!\w)", sound, text, flags=re.I)
        note = directions.get(key, "")
        note = note if isinstance(note, dict) else {"arah": note}
        direction, spoken, gentle = note.get("arah", ""), note.get("ucap"), bool(note.get("lembut"))
        text = text.lstrip('. ')
        text = text[0].upper() + text[1:]
        if done.get(key, {}).get("teks") == text and done[key]["pembicara"] == line["speaker"] and done[key].get("arah", "") == direction and done[key].get("ucap") == spoken and (out / f"{key}.mp3").exists():
            continue
        x, check = speak(line["speaker"], spoken or text, direction, gentle)
        save(out / f"{key}.mp3", x)
        done[key] = {"pembicara": line["speaker"], "teks": text, "arah": direction, "ucap": spoken, **check}
        record.write_text(json.dumps({"source": "VoxCPM2 meniru sampel suara karakter milik pemilik", "license": "Apache-2.0; sampel milik pemilik",
                                      "temporary": True, "lines": done}, ensure_ascii=False, indent=1))
        print("BARIS", key, json.dumps(done[key], ensure_ascii=False), flush=True)
print("SELESAI")
