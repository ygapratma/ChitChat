"""Musik latar asli (tanpa sampel), mengikuti isyarat cerita: jenaka, hening, membangun, klimaks, lega.
Pakai: python -I musik.py isyarat.json keluaran.wav
isyarat: {"durasi", "ungkap", "sunyi", "telepon", "bangun", "tahan", "klimaks", "reda", "jenaka", "kena"} dalam detik."""
import json
import sys
import wave

import numpy as np
from scipy.signal import butter, fftconvolve, lfilter

R = 48000
cue = json.load(open(sys.argv[1]))
N = int((cue["durasi"] + 0.2) * R)
dry, wet = np.zeros((2, N)), np.zeros((2, N))
rng = np.random.default_rng(7)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)


def low(x, f, order=2):
    b, a = butter(order, f / (R / 2))
    return lfilter(b, a, x)


def put(x, t, gain, pan=0.0, room=0.3):
    i = int(t * R)
    if i >= N or i < 0:
        return
    x = x[: N - i] * gain
    for ch, g in enumerate((np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4))):
        dry[ch, i : i + len(x)] += x * g
        wet[ch, i : i + len(x)] += x * g * room


def piano(m, d, soft=0.5):
    t = np.arange(int((d + 0.5) * R)) / R
    f, out = hz(m), np.zeros(len(t))
    for k in range(1, 12):
        fk = f * k * np.sqrt(1 + 0.0004 * k * k)
        if fk > 9000:
            break
        level = k ** (-1.2 - 1.3 * soft) * (1 if k % 7 else 0.3)
        for cents in (-0.7, 0.8):
            out += level * np.sin(2 * np.pi * fk * 2 ** (cents / 1200) * t + k) * np.exp(-t * (0.55 + 0.3 * k + f / 900))
    out *= np.minimum(1, t / 0.004) * np.clip((d + 0.5 - t) / 0.45, 0, 1)
    return out * 0.3


def pizz(m, bright=0.5):
    n = int(R / hz(m))
    x = low(rng.uniform(-1, 1, n), 2200 + 3500 * bright)
    b = np.zeros(n + 2)
    b[0], b[n], b[n + 1] = 1, -0.4925, -0.4925
    y = lfilter([1.0], b, np.concatenate([x, np.zeros(int(0.7 * R))]))
    t = np.arange(len(y)) / R
    return y * np.exp(-t * 6.5) * np.clip((0.7 - t) / 0.2, 0, 1)


def strings(m, d, attack=0.5, release=0.7, bright=1800):
    t = np.arange(int((d + release) * R)) / R
    out = np.zeros(len(t))
    for v in range(5):
        vib = 0.0028 * np.sin(2 * np.pi * (4.9 + 0.2 * v) * t + v) * np.minimum(1, t / 0.6)
        phase = 2 * np.pi * np.cumsum(hz(m) * 2 ** ((v - 2) * 4 / 1200) * (1 + vib)) / R + rng.uniform(0, 6)
        for k in range(1, 14):
            if hz(m) * k < 7000:
                out += np.sin(k * phase) / k
    return low(out, bright) * np.minimum(1, t / attack) ** 1.4 * np.clip((d + release - t) / release, 0, 1) ** 1.3 * 0.09


def drum(f, d):
    t = np.arange(int(d * R)) / R
    return np.sin(2 * np.pi * (f * t + 0.6 * (1 - np.exp(-t * 30)))) * np.exp(-t * 5 / d)


def swell(d, gain):
    """desis simbal yang membesar"""
    t = np.linspace(0, 1, int(d * R))
    x = rng.normal(0, 1, len(t))
    return (x - low(x, 3500)) * t**3 * gain * np.clip((1 - t) * 60, 0, 1)


# 1. Hook: detak tegang, putus saat Gion ternyata ada di belakang
t = 0.0
while t < cue["ungkap"] - 0.15:
    put(strings(45, 0.14, 0.01, 0.08, 1200), t, 1.1, -0.2)
    put(strings(46 if int(t / 0.2) % 4 == 3 else 52, 0.12, 0.01, 0.08, 1500), t, 0.6, 0.2)
    if int(round(t / 0.2)) % 2 == 0:
        put(drum(58, 0.35), t, 0.5, 0, 0.1)
    t += 0.2
put(pizz(45), cue["ungkap"] + 0.35, 3.4, 0)
put(pizz(51), cue["ungkap"] + 0.6, 2.8, 0.2)

# 2. Teras: petikan jenaka, berhenti sebelum pertanyaan yang menohok
BEAT = 60 / 104
bars = [[45, 60, 64, 69], [50, 60, 65, 69], [43, 59, 62, 67], [48, 60, 64, 67]]
tune = [76, None, 75, 76, None, 72, None, 69, 74, None, 73, 74, None, 71, 67, None]


def playful(start, stop, gain=1.0):
    gain *= 4.5
    t, i = start, 0
    while t < stop:
        root, *chord = bars[(i // 8) % 4]
        if i % 8 in (0, 5):
            put(pizz(root, 0.2), t, 0.85 * gain, -0.15)
        if i % 2:
            for j, m in enumerate(chord):
                put(pizz(m), t + j * 0.006, 0.26 * gain, 0.3)
        m = tune[i % 16]
        if m and (i // 16) % 2 == 0:
            put(pizz(m, 0.8), t, 0.42 * gain, 0.1)
        t += BEAT / 2 * (1.12 if i % 2 == 0 else 0.88)
        i += 1


playful(cue["ungkap"] + 1.9, cue["sunyi"])

# 3. Setelah hening: piano jarang
span = cue["telepon"] - cue["sunyi"]
for j, chord in enumerate([(57, 64), (53, 60), (48, 64), (55, 62)]):
    at = cue["sunyi"] + 2.0 + j * (span - 2.0) / 4
    for k, m in enumerate(chord):
        put(piano(m, 3, 0.9), at + 0.25 * k, 0.75, -0.1 + 0.2 * k, 0.6)

# 4. Telepon: arpeggio pelan, gesek masuk sedikit demi sedikit, naik ke titik hening
chords = [(45, 60, 64, 69), (41, 60, 65, 69), (48, 60, 64, 67), (43, 59, 62, 67)]
bar, i, t = 2.4, 0, cue["telepon"] + 2.2
while t < cue["tahan"] - 0.3:
    c = chords[i % 4]
    p = min(1.0, max(0.0, (t - cue["bangun"]) / (cue["tahan"] - cue["bangun"])))
    late = t >= cue["bangun"] - bar / 2
    for k, m in enumerate((c[0], c[1], c[2], c[3], c[2], c[1])):
        at = t + k * bar / 6
        if at < cue["tahan"] - 0.15:
            put(piano(m, 1.6, 0.8 - 0.4 * p), at, 0.55 + 0.35 * p, -0.2 + 0.08 * k, 0.5)
    if late:
        d = min(bar, cue["tahan"] - 0.15 - t)
        for m in c[1:]:
            put(strings(m, max(0.3, d), 0.9, 0.12, 1300 + 1200 * p), t, 0.45 + 0.75 * p, 0.25, 0.6)
    t += bar
    i += 1
rise = min(2.6, cue["tahan"] - cue["bangun"])
put(swell(rise, 0.035), cue["tahan"] - rise, 1, 0, 0.2)
# satu nada tipis menggantung selama kalimat kunci
put(strings(76, cue["klimaks"] - cue["tahan"], 0.5, 0.3, 2400), cue["tahan"], 0.22, 0, 0.8)
put(swell(0.7, 0.05), cue["klimaks"] - 0.7, 1, 0, 0.2)

# 5. Klimaks: 8 ketukan penuh, melodi memuncak
b = (cue["reda"] - cue["klimaks"]) / 8
melody = [(0, 76, 1.5), (1.5, 79, 0.5), (2, 84, 1.5), (3.5, 83, 0.5), (4, 81, 1), (5, 79, 1), (6, 76, 1), (7, 74, 1), (8, 72, 3)]
for j, c in enumerate([(41, 53, 60, 65, 69), (36, 52, 60, 64, 67), (45, 57, 60, 64, 69), (43, 55, 59, 62, 67)]):
    at = cue["klimaks"] + j * 2 * b
    put(drum(52, 1.1), at, 1.0 if j in (0, 2) else 0.6, 0, 0.4)
    for m in c:
        put(strings(m, 2 * b, 0.05 if j == 0 else 0.18, 0.5, 3000), at, 0.95, (m - 57) / 40, 0.6)
    for k in range(8):
        put(piano((c + (c[2] + 12, c[3] + 12, c[2] + 12))[k], 1.4, 0.25), at + k * b / 4, 0.6, -0.3 + 0.08 * k, 0.5)
for start, m, d in melody:
    at = cue["klimaks"] + start * b
    put(strings(m, d * b, 0.06, 0.35, 4200), at, 1.25, 0.1, 0.7)
    put(strings(m - 12, d * b, 0.06, 0.35, 3000), at, 0.8, -0.2, 0.6)
    put(piano(m, d * b + 0.8, 0.2), at, 0.85, 0.1, 0.6)
for m in (48, 55, 64):
    put(strings(m, 1.4, 0.2, 1.6, 1600), cue["reda"], 0.6, 0, 0.7)
    put(piano(m, 3, 0.8), cue["reda"], 0.7, 0, 0.6)

def lembut(start, stop, gain=1.0):
    """piano hangat di bawah obrolan yang jujur"""
    t, i = start, 0
    while t < stop - 0.6:
        c = ((48, 60, 64, 67), (41, 60, 65, 69), (45, 60, 64, 69), (43, 59, 62, 67))[i % 4]
        for k, m in enumerate((c[0], c[1], c[3], c[2])):
            if t + k * 0.6 < stop - 0.3:
                put(piano(m, 2.2, 0.8), t + k * 0.6, 0.55 * gain, -0.2 + 0.12 * k, 0.6)
        for m in c[1:]:
            put(strings(m, min(2.4, stop - t), 0.9, 0.4, 1200), t, 0.3 * gain, 0.25, 0.6)
        t += 2.4
        i += 1


# 6. Penutup: jenaka lagi, sekali kena di "belum", lalu akor hangat
if "kena" in cue:
    playful(cue["jenaka"], cue["kena"] - 0.5, 0.8)
    put(pizz(45, 0.2), cue["kena"], 4)
    put(pizz(44, 0.2), cue["kena"] + 0.22, 3.6)
if "rahasia" in cue:
    # episode bersambung: senyum hilang, nada menggantung, lalu sentakan jenaka dan akor yang tidak selesai
    if "kena" in cue:
        playful(cue["kena"] + 0.7, cue.get("senyap", cue["rahasia"] - 0.15), 0.9)
    long = cue["sambung"] - cue["rahasia"]
    for m in (45, 52):
        put(strings(m, long, 1.6, 0.4, 1100), cue["rahasia"] + 0.2, 0.6, 0, 0.6)
    t, i = cue["rahasia"] + 0.9, 0
    while t < cue["sambung"] - 0.8:
        put(piano((76, 72, 71, 72)[i % 4], 2.2, 0.8), t, 0.75, 0.15, 0.8)
        t += 1.5
        i += 1
    put(pizz(45, 0.2), cue["sambung"], 4)
    put(pizz(46, 0.2), cue["sambung"] + 0.25, 3.6)
    for k, m in enumerate((41, 53, 60, 64, 71)):
        put(strings(m, 1.5, 0.12, 0.6, 2400), cue["kartu"], 0.75, -0.2 + 0.1 * k, 0.7)
        put(piano(m + 12, 1.6, 0.5), cue["kartu"] + 0.06 * k, 0.7, -0.2 + 0.1 * k, 0.7)
elif "hangat" in cue:
    # episode tamat: piano hangat, jenaka terakhir, lalu akor yang selesai
    lembut(cue["reda"] + 1.6, cue["jenaka"] - 0.2)
    lembut(cue["hangat"], cue["kartu"], 1.5)
    for k, m in enumerate((48, 55, 60, 64, 72, 76)):
        put(strings(m, cue["durasi"] - cue["kartu"] - 0.5, 0.1, 0.7, 2400), cue["kartu"], 0.6, -0.2 + 0.08 * k, 0.7)
        put(piano(m, 2.6, 0.4), cue["kartu"] + 0.07 * k, 0.8, -0.2 + 0.08 * k, 0.6)
else:
    playful(cue["kena"] + 0.9, cue["durasi"] - 1.6, 0.9)
    for k, m in enumerate((48, 55, 64, 72, 76)):
        put(piano(m, 2, 0.5), cue["durasi"] - 1.45 + k * 0.05, 0.75, -0.2 + 0.1 * k, 0.6)

t = np.arange(int(1.9 * R)) / R
for ch in range(2):
    ir = low(rng.normal(0, 1, len(t)) * np.exp(-t * 3.4), 4200)
    dry[ch] += fftconvolve(wet[ch], ir / np.sqrt((ir**2).sum()))[:N] * 0.7
mix = np.tanh(dry / (np.abs(dry).max() * 0.6)) * 0.8
mix[:, -int(0.35 * R):] *= np.linspace(1, 0, int(0.35 * R))
with wave.open(sys.argv[2], "wb") as w:
    w.setparams((2, 2, R, 0, "NONE", ""))
    w.writeframes((mix.T * 32767).astype("<i2").tobytes())
rms = lambda a, z: round(float(20 * np.log10(np.sqrt((mix[:, int(a * R):int(z * R)] ** 2).mean()) + 1e-9)), 1)
print("dB jenaka", rms(cue["ungkap"] + 2, cue["sunyi"]), "bangun", rms(cue["bangun"], cue["tahan"]), "tahan", rms(cue["tahan"] + 0.3, cue["klimaks"] - 0.4), "klimaks", rms(cue["klimaks"], cue["reda"]))
