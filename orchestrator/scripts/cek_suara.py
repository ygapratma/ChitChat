"""Ukur mutu tiap kalimat VO sebelum render. Keluaran JSON per baris untuk pemeriksa.
Pakai: python -I cek_suara.py <episode_dir> [kata.json]
nada: nada tengah (Hz). rentang: naik-turun nada (semitone), di bawah 4 = datar.
lompat: % lompatan seketika lebih dari 7 semitone, tinggi = suara pecah atau terdengar dobel.
luruh: ms untuk turun 20 dB setelah bunyi berhenti, tinggi = bergema. bersih: harmonik terhadap derau (dB).
jeda: hening terpanjang di dalam kalimat (detik) dan letaknya, dibandingkan jumlah tanda baca di tengah kalimat."""
import json, pathlib, re, sys
import librosa
import numpy as np

ep = pathlib.Path(sys.argv[1])
words = json.loads(pathlib.Path(sys.argv[2]).read_text()) if len(sys.argv) > 2 else {}
script = json.loads((ep / "script.json").read_text())
record = json.loads((ep / "assets/vo/source.json").read_text())["lines"]


def measure(path):
    x, r = librosa.load(path, sr=16000)
    p, _, _ = librosa.pyin(x, fmin=80, fmax=650, sr=r, frame_length=1024, hop_length=160)
    q = p[~np.isnan(p)]
    both = ~np.isnan(p[1:]) & ~np.isnan(p[:-1])
    jump = np.abs(12 * np.log2(p[1:][both] / p[:-1][both]))
    level = 20 * np.log10(np.sqrt(np.convolve(x**2, np.ones(160) / 160, "same"))[::80] + 1e-6)
    top = np.percentile(level, 95)
    decay = []
    for i in range(2, len(level) - 60):
        if level[i] > top - 12 and level[i] >= level[i - 2] and level[i + 1] < level[i]:
            k = next((j for j in range(1, 60) if level[i + j] < level[i] - 20), None)
            if k and level[i + 1 : i + k + 1].max() <= level[i] + 0.5:
                decay.append(k * 5)
    quiet, run, best = level < top - 28, 0, (0, 0)
    for i, z in enumerate(quiet):
        run = run + 1 if z else 0
        if run > best[0] and run < i:
            best = (run, i - run / 2)
    h = librosa.effects.harmonic(x)
    return dict(detik=round(len(x) / r, 2), nada=round(float(np.median(q))), rentang=round(float(12 * np.log2(np.percentile(q, 90) / np.percentile(q, 10))), 1),
                lompat=round(float(100 * (jump > 7).mean()), 1) if len(jump) else 0.0, luruh=round(float(np.median(decay))) if decay else None,
                bersih=round(float(10 * np.log10((h**2).sum() / ((x - h) ** 2).sum())), 1),
                jeda=round(best[0] * 0.005, 2), letak_jeda=round(best[1] * 0.005, 2))


for scene in script["scenes"]:
    for i, line in enumerate(scene["lines"], 1):
        key = f"{scene['id']}-{i}"
        f = ep / "assets/vo" / f"{key}.mp3"
        if not f.exists():
            print(json.dumps({"id": key, "masalah": "belum ada"}))
            continue
        row = record.get(key, {})
        print(json.dumps({"id": key, "tokoh": line["speaker"], "teks": line["text"], "terdengar": row.get("terdengar"), "cocok": row.get("cocok"), "arah": row.get("arah"),
                          "tanda_baca_tengah": len(re.findall(r"[,.?!](?=\s)", line["text"].lstrip(". "))), **measure(f), "waktu_kata": words.get(key)}, ensure_ascii=False), flush=True)
