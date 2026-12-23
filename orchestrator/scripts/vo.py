"""VO sementara dengan Piper (offline). Pakai: python -I vo.py <episode_dir> <voices.json> <model.onnx>"""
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
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp / "line.wav"), "-b:a", "128k", str(path)], check=True)

report, shouts = {}, {}
for scene in script["scenes"]:
    voices = cfg["voices"]
    spoken = [say(line["text"], voices[line["speaker"]]) for line in scene["lines"]]
    audio = [a for a, _ in spoken]
    lead = 0.7 if scene["beat"] == "hook" else 0.1
    room = scene["end"] - scene["start"] - lead - 0.2 * len(audio)
    total = sum(len(a) for a in audio) / RATE
    tempo = max(1.0, total / room)
    if tempo > 1.3:
        sys.exit(f"{scene['id']}: VO {total:.1f} dtk tidak muat di adegan")
    for i, data in enumerate(audio, 1):
        if tempo > 1:
            data = ffmpeg(data, f"atempo={tempo:.3f}")
        shouts[f"{scene['id']}-{i}"] = [round(t / tempo, 3) for t in spoken[i - 1][1]]
        mp3(out / f"{scene['id']}-{i}.mp3", data)
    report[scene["id"]] = {"detik": round(total, 2), "tempo": round(tempo, 2)}

mp3(out / "hook.mp3", shout(cfg["voices"][cfg["hook_voice"]]) * 0.9)
(out / "source.json").write_text(json.dumps({"source": "Piper id_ID-news_tts-medium (sementara)", "license": "CC BY-NC-SA 4.0, non-komersial", "temporary": True, "shouts": shouts}))
print(json.dumps(report))
