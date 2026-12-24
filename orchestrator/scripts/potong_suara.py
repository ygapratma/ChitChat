"""Memotong satu rekaman panjang menjadi berkas per kalimat, tanpa efek apa pun.

Satu tokoh direkam sekaligus supaya warna suara, nada, dan temponya seragam.
Pakai: python -I potong_suara.py <rekaman.wav> <kata.json> <kalimat.json> <folder keluaran>
kata.json = [[kata, mulai, selesai], ...]; kalimat.json = [[id, teks], ...] menurut urutan ucapan.
"""
import difflib, json, re, sys
import librosa
import numpy as np
import soundfile as sf

source, words, lines, out = sys.argv[1:5]
x, r = librosa.load(source, sr=None)
words, lines = json.load(open(words)), json.load(open(lines))
plain = lambda t: re.sub("[^a-z]", "", t.lower())
heard, owner = "", []
for i, (text, *_) in enumerate(words):
    heard += plain(text)
    owner += [i] * len(plain(text))
full = "".join(plain(t) for _, t in lines)
match = {}
for a, b, n in difflib.SequenceMatcher(None, full, heard, autojunk=False).get_matching_blocks():
    match.update({a + j: b + j for j in range(n)})
hop = int(r * 0.01)
level = np.array([np.sqrt((x[i:i + 2 * hop] ** 2).mean()) for i in range(0, len(x) - 2 * hop, hop)])
cuts, pos = [0.0], 0
for (key, text), (following, _) in zip(lines, lines[1:]):
    pos += len(plain(text))
    first = owner[next(match[p] for p in range(pos, len(full)) if p in match)]
    t = words[first][1]
    lo, hi = max(int(cuts[-1] * 100) + 10, int((t - 0.55) * 100)), int((t + 0.3) * 100)
    best, start = (0, 0), None
    for i, quiet in enumerate([*(level[lo:hi] < 0.03 * level.max()), False]):
        if quiet and start is None:
            start = i
        elif not quiet and start is not None:
            best, start = max(best, (i - start, (start + i) / 2)), None
    if best[0] < 8:
        print("PERIKSA", key, "->", following, "hening hanya", best[0] * 10, "ms")
    cuts.append((lo + best[1]) / 100)
cuts.append(len(x) / r)
for (key, _), a, b in zip(lines, cuts, cuts[1:]):
    y = librosa.effects.trim(x[int(a * r):int(b * r)], top_db=42, frame_length=1024, hop_length=256)[0].copy()
    n = int(0.012 * r)
    y[:n] *= np.linspace(0, 1, n)
    y[-n:] *= np.linspace(1, 0, n)
    sf.write(f"{out}/{key}.wav", np.concatenate([y, np.zeros(int(0.03 * r))]), r)
    print(key, round(a, 2), round(b, 2), round(len(y) / r, 2))
