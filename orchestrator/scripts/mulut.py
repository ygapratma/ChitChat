"""Bentuk mulut per frame dari teks Indonesia, waktu kata, dan keras suara. Keluaran: [bukaan, lebar, gigi]."""
import re

SHAPE = {"a": (0.95, 1.0, 0.7), "e": (0.55, 1.12, 0.8), "i": (0.32, 1.28, 1), "o": (0.68, 0.66, 0.25), "u": (0.36, 0.46, 0),
         "m": (0, 0.94, 0), "b": (0, 0.94, 0), "p": (0, 0.94, 0), "f": (0.12, 0.98, 1), "v": (0.12, 0.98, 1), "w": (0.22, 0.5, 0)}
SOFT, BACK = (0.26, 1.04, 0.95), (0.4, 1.0, 0.6)
VOWEL = set("aeiou")


def sounds(word):
    parts = re.findall(r"ng|ny|kh|sy|[a-z]", word.lower())
    return [(p[0] if p in ("ny", "sy") else p, 1.7 if p in VOWEL else 0.75) for p in parts]


def lips(words, env, fps=30):
    """words: [[teks, mulai, selesai], ...] dalam detik; env: keras suara per frame 0..1."""
    raw = [(0.0, 1.0, 0.0)] * len(env)
    for text, start, end in words:
        seq = sounds(text)
        total, t = sum(w for _, w in seq) or 1, start
        for name, weight in seq:
            stop = t + (end - start) * weight / total
            shape = SHAPE.get(name, BACK if name in ("k", "g", "h", "ng", "kh", "r") else SOFT)
            a = round(t * fps)
            for f in range(a, max(a + 1, round(stop * fps))):
                if f < len(raw):
                    raw[f] = shape
            t = stop
    out = []
    for i, (o, w, g) in enumerate(raw):
        near = [raw[j] for j in (max(0, i - 1), i, i, min(len(raw) - 1, i + 1))]
        o, w, g = (sum(n[k] for n in near) / 4 for k in range(3))
        loud = max(env[max(0, i - 1):i + 2] or [0])
        out.append([round(o * (0.45 + 0.65 * loud) if loud > 0.03 else 0, 3), round(w, 3), round(g, 3)])
    return out
