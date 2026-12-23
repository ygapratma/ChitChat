"""VO offline.
  Tiruan sampel karakter: python -I vo.py <episode_dir> <voices.json> clone
  Piper (darurat):        python -I vo.py <episode_dir> <voices.json> <model.onnx>
Mode clone memakai Chatterbox Multilingual (MIT) dengan sampel v["ref"] relatif ke folder voices.json."""
import json, subprocess, sys, tempfile, wave, re, pathlib
import numpy as np

ep, voices_path, model = map(pathlib.Path, sys.argv[1:4])
cfg = json.loads(voices_path.read_text())
script = json.loads((ep / "script.json").read_text())
out = ep / "assets" / "vo"
out.mkdir(parents=True, exist_ok=True)
tmp = pathlib.Path(tempfile.mkdtemp())
RATE = 22050

def read(path):
    with wave.open(str(path)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768

def write(path, data):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes((np.clip(data, -1, 1) * 32767).astype(np.int16).tobytes())

def ffmpeg(data, filters):
    write(tmp / "in.wav", data)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp / "in.wav"), "-af", filters, "-ar", str(RATE), "-ac", "1", str(tmp / "out.wav")], check=True)
    return read(tmp / "out.wav")

def trim(x):
    loud = np.flatnonzero(np.abs(x) > 0.02)
    return x[loud[0]:loud[-1] + 1] if len(loud) else x

CLONE = str(model) == "clone"
if CLONE:
    import torch
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    engine = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    RATE = engine.sr

checks = []
if CLONE:
    import difflib
    import librosa
    from transformers import pipeline
    asr = pipeline("automatic-speech-recognition", model="openai/whisper-small", device="cpu")

def plain(t):
    return re.sub(r"[^a-z0-9]", "", t.lower())

def active_rms(x):
    level = np.abs(x)
    return float(np.sqrt((x[level > 0.02 * level.max()] ** 2).mean()))

def roughness(x):
    """Lonjakan antarsampel per detik setelah keras suara disamakan; tinggi = terdengar pecah."""
    return float((np.abs(np.diff(x * 0.1 / active_rms(x))) > 0.3).sum() / (len(x) / RATE))

def pitch(x):
    f, _, _ = librosa.pyin(x, fmin=60, fmax=400, sr=RATE)
    f = f[~np.isnan(f)]
    return float(np.median(f)) if len(f) else 0.0

def timbre(x):
    e = engine.ve.embeds_from_wavs([librosa.resample(x, orig_sr=RATE, target_sr=16000)], sample_rate=16000).mean(axis=0)
    return e / np.linalg.norm(e)

samples = {}
def sample_of(v):
    if v["ref"] not in samples:
        x, _ = librosa.load(str(voices_path.parent / v["ref"]), sr=RATE)
        samples[v["ref"]] = (timbre(x), pitch(x))
    return samples[v["ref"]]

def soften(x):
    x, _ = librosa.effects.trim(x, top_db=38)
    x, n = x.copy(), int(RATE * 0.012)
    ramp = np.linspace(0, 1, n)
    x[:n] *= ramp
    x[-n:] *= ramp[::-1]
    return x

def clone(text, v):
    """Satu baris utuh, beberapa percobaan. Pilih yang teksnya cocok, mirip sampel, nadanya dekat, dan tidak pecah."""
    voice, tone = sample_of(v)
    limit = len(plain(text)) * 0.085 + 0.7
    best = None
    for take in range(cfg.get("takes", 8)):
        torch.manual_seed(cfg.get("seed", 100) + take)
        wav = engine.generate(text, language_id=cfg["language"], audio_prompt_path=str(voices_path.parent / v["ref"]),
                              exaggeration=v["exaggeration"], cfg_weight=v["cfg"])
        x = soften(wav.squeeze(0).numpy().astype(np.float32))
        said = asr({"raw": x.copy(), "sampling_rate": RATE},
                   generate_kwargs={"language": cfg.get("asr_language", "indonesian"), "task": "transcribe"})["text"]
        match = difflib.SequenceMatcher(None, plain(text), plain(said)).ratio()
        same, f0, rough, seconds = float(timbre(x) @ voice), pitch(x), roughness(x), len(x) / RATE
        off = abs(12 * np.log2(max(f0, 1) / tone))
        score = match + same - 0.08 * max(0, off - 1) - 0.05 * rough - 0.3 * max(0, seconds - limit)
        if best is None or score > best[0]:
            best = (score, x, {"teks": text, "terdengar": said.strip(), "cocok": round(match, 2), "mirip": round(same, 2),
                               "selisih_nada": round(off, 1), "pecah": round(rough, 1), "detik": round(seconds, 2)})
    checks.append(best[2])
    print(json.dumps(best[2], ensure_ascii=False), flush=True)
    return best[1]

def master(x):
    """Jernih dan sama keras: buang dengung, angkat desis yang hilang di model, ratakan, batasi puncak."""
    x = ffmpeg(x, "highpass=f=70,equalizer=f=300:t=q:w=1:g=-1.5,treble=g=4:f=5000,acompressor=threshold=-24dB:ratio=2.5:attack=8:release=120")
    x = x * 0.16 / active_rms(x)
    return ffmpeg(x / max(1.0, np.abs(x).max()), "alimiter=limit=0.84:level=false")

def tts(text, v):
    subprocess.run([sys.executable, "-I", "-m", "piper", "-m", str(model), "-f", str(tmp / "tts.wav"),
                    "--length-scale", str(v["length"]), "--noise-scale", str(v.get("noise", 0.6))],
                   input=text.encode(), check=True, capture_output=True)
    return trim(read(tmp / "tts.wav"))

def voiced(text, v):
    formant = "preserved" if v.get("preserve") else "shifted"
    return ffmpeg(tts(text, v), f"rubberband=pitch={v['pitch']}:formant={formant}")

def shout(v):
    """Tiga suku kata dengan irama teriakan: pendek, pendek, panjang lalu turun."""
    parts = []
    for text, seconds, up in (("fri.", 0.16, 1.30), ("ki.", 0.13, 1.18), ("tiuw.", 0.40, 1.42)):
        x = tts(text, v)
        tempo = max(0.5, min(2.0, len(x) / RATE / seconds))
        x = ffmpeg(x, f"atempo={tempo:.3f},rubberband=pitch={v['pitch'] * up * v['lift']:.3f}:formant=preserved")
        parts.append(x)
    tail = parts[2]
    head = int(len(tail) * 0.45)
    positions, p = [], float(head)
    while p < len(tail) - 1:
        positions.append(p)
        p += 1 - (1 - v["fall"]) * (p - head) / (len(tail) - head)
    parts[2] = np.concatenate([tail[:head], np.interp(positions, np.arange(len(tail)), tail)])
    gap = np.zeros(int(RATE * 0.045))
    return np.concatenate([parts[0], gap, parts[1], gap, parts[2]])

def say(text, v):
    if CLONE:
        for word, sound in cfg["pronounce"].items():
            text = re.sub(rf"(?<!\w){re.escape(word)}(?!\w)", sound, text, flags=re.I)
        return master(clone(text, v)), []
    pieces, marks = [], []
    for chunk in re.split(r"(?i)(freekitiew)", text):
        if chunk.lower() == "freekitiew":
            marks.append(len(pieces))
            pieces.append(shout(v))
        elif re.search(r"\w", chunk):
            for word, sound in cfg["pronounce"].items():
                chunk = re.sub(rf"(?<!\w){re.escape(word)}(?!\w)", sound, chunk, flags=re.I)
            pieces.append(voiced(chunk.strip(), v))
    gap = np.zeros(int(RATE * 0.09))
    joined = np.concatenate([y for piece in pieces for y in (piece, gap)][:-1])
    starts = [(sum(len(x) for x in pieces[:i]) + i * len(gap)) / RATE for i in marks]
    return joined / max(1e-6, np.abs(joined).max()) * 0.89, starts

def mp3(path, data):
    write(tmp / "line.wav", data)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp / "line.wav"), "-b:a", "192k", str(path)], check=True)

report, shouts = {}, {}
for scene in script["scenes"]:
    voices = cfg["voices"]
    spoken = [say(line["text"], voices[line["speaker"]]) for line in scene["lines"]]
    audio = [a for a, _ in spoken]
    lead = 0.4 if scene["beat"] == "hook" else 0.1
    room = scene["end"] - scene["start"] - lead - 0.2 * len(audio)
    total = sum(len(a) for a in audio) / RATE
    tempo = max(1.0, total / room)
    if tempo > (1.1 if CLONE else 1.35):
        sys.exit(f"{scene['id']}: VO {total:.1f} dtk tidak muat di adegan")
    for i, data in enumerate(audio, 1):
        if tempo > 1:
            data = ffmpeg(data, f"atempo={tempo:.3f}")
        shouts[f"{scene['id']}-{i}"] = [round(t / tempo, 3) for t in spoken[i - 1][1]]
        mp3(out / f"{scene['id']}-{i}.mp3", data)
    report[scene["id"]] = {"detik": round(total, 2), "tempo": round(tempo, 2)}

if not CLONE:
    mp3(out / "hook.mp3", shout(cfg["voices"][cfg["hook_voice"]]) * 0.9)
(out / "source.json").write_text(json.dumps({
    **({"source": "Chatterbox meniru sampel suara karakter (bahasa ms), menunggu persetujuan pemilik", "license": "model MIT; sampel milik pemilik"}
       if CLONE else {"source": "Piper id_ID-news_tts-medium (sementara)", "license": "CC BY-NC-SA 4.0, non-komersial"}),
    "temporary": True, "shouts": shouts, "asr": checks}, ensure_ascii=False))
print(json.dumps(report))
