import { execFileSync, spawnSync } from "node:child_process";
import { writeFileSync } from "node:fs";

const RATE = 44100;

export function writeWav(path: string, seconds: number, sample: (t: number) => number) {
  const n = Math.round(seconds * RATE);
  const data = Buffer.alloc(44 + n * 2);
  data.write("RIFF", 0); data.writeUInt32LE(36 + n * 2, 4); data.write("WAVEfmt ", 8);
  data.writeUInt32LE(16, 16); data.writeUInt16LE(1, 20); data.writeUInt16LE(1, 22);
  data.writeUInt32LE(RATE, 24); data.writeUInt32LE(RATE * 2, 28); data.writeUInt16LE(2, 32); data.writeUInt16LE(16, 34);
  data.write("data", 36); data.writeUInt32LE(n * 2, 40);
  for (let i = 0; i < n; i++) data.writeInt16LE(Math.round(Math.max(-1, Math.min(1, sample(i / RATE))) * 32767), 44 + i * 2);
  writeFileSync(path, data);
}

const tone = (t: number, hz: number) => Math.sin(2 * Math.PI * hz * t);
const hit = (t: number, at: number, hz: number, decay: number) => (t < at ? 0 : tone(t - at, hz) * Math.exp(-(t - at) * decay));

/** Musik dan SFX buatan sendiri, jadi tidak ada urusan lisensi. */
export function music(path: string, seconds: number) {
  const chords = [[220, 261.63, 329.63], [174.61, 220, 261.63], [196, 246.94, 293.66], [164.81, 196, 246.94]];
  let noise = 1;
  writeWav(path, seconds, (t) => {
    const chord = chords[Math.floor(t / 2) % chords.length];
    const beat = t % 0.5;
    const off = (t + 0.25) % 0.5;
    noise = (noise * 16807) % 2147483647;
    const hiss = noise / 1073741823 - 1;
    const kick = 0.5 * Math.sin(2 * Math.PI * (55 * beat + 4 * (1 - Math.exp(-beat * 30)))) * Math.exp(-beat * 14);
    const hat = 0.09 * hiss * Math.exp(-off * 60);
    const snare = 0.16 * hiss * (t % 1 >= 0.5 ? Math.exp(-beat * 25) : 0);
    const pluck = 0.2 * hit(t % 0.25, 0, chord[Math.floor(t / 0.25) % 3] * 2, 12);
    const bass = 0.18 * tone(t, chord[0] / 2) * Math.exp(-beat * 5);
    return Math.min(1, t * 4, seconds - t) * (kick + hat + snare + pluck + bass);
  });
}

export function effect(path: string, name: string) {
  const kinds: Record<string, (t: number) => number> = {
    "notifikasi beruntun": (t) => 0.5 * (hit(t, 0, 880, 18) + hit(t, 0.18, 988, 18) + hit(t, 0.34, 1175, 18)),
    "pop": (t) => 0.7 * hit(t, 0, 520 + 900 * t, 30),
    "getar HP": (t) => (t % 0.3 < 0.2 ? 0.5 * tone(t, 150) * (0.6 + 0.4 * tone(t, 28)) : 0),
    "jam berdetak": (t) => 0.5 * (hit(t % 0.5, 0, 2000, 90)),
    "ketuk tablet": (t) => 0.6 * hit(t, 0, 1400, 60),
    "hening": () => 0,
    "gedor pintu": (t) => 0.8 * (hit(t, 0, 95, 22) + hit(t, 0.2, 88, 22) + hit(t, 0.4, 95, 22)),
    "klik pulpen": (t) => 0.6 * (hit(t, 0, 2600, 160) + hit(t, 0.07, 1900, 160)),
    "balik kertas": (t) => 0.3 * ((Math.sin(t * 91823.7) * 43758.5) % 1) * Math.exp(-((t - 0.15) ** 2) * 160),
    "nada tunggu": (t) => (t < 0.9 ? 0.25 * tone(t, 425) : 0),
    "whoosh": (t) => 0.35 * (((Math.sin(t * 91823.7) * 43758.5) % 1)) * Math.exp(-((t - 0.12) ** 2) * 260),
  };
  if (!kinds[name]) throw new Error(`SFX tidak dikenal: ${name}`);
  writeWav(path, 1.2, kinds[name]);
}

export const probe = (path: string) =>
  JSON.parse(execFileSync("ffprobe", ["-v", "error", "-print_format", "json", "-show_format", "-show_streams", path], { encoding: "utf8" }));

export function loudness(path: string): { integrated: number; truePeak: number } {
  const run = spawnSync("ffmpeg", ["-hide_banner", "-nostats", "-i", path, "-vn", "-af", "loudnorm=print_format=json", "-f", "null", "-"], { encoding: "utf8" });
  const json = JSON.parse(run.stderr.slice(run.stderr.lastIndexOf("{"), run.stderr.lastIndexOf("}") + 1));
  return { integrated: Number(json.input_i), truePeak: Number(json.input_tp) };
}

/** Potong satu pose dari sheet dan buang latar terang dengan flood fill dari sisi atas/kiri/kanan. */
export function cutout(sheet: string, out: string, box: { x: number; y: number; width: number; height: number }, tolerance = 9) {
  const { x, y, width: w, height: h } = box;
  const px = execFileSync("ffmpeg", ["-v", "error", "-i", sheet, "-vf", `format=rgba,crop=${w}:${h}:${x}:${y}:exact=1`, "-f", "rawvideo", "-pix_fmt", "rgba", "-"], { maxBuffer: 1 << 27 });
  const bg = [px[0], px[1], px[2]];
  const seen = new Uint8Array(w * h);
  const stack: number[] = [];
  const visit = (i: number) => {
    if (seen[i]) return;
    seen[i] = 1;
    if (bg.every((c, k) => Math.abs(px[i * 4 + k] - c) <= tolerance)) { px[i * 4 + 3] = 0; stack.push(i); }
  };
  for (let cx = 0; cx < w; cx++) visit(cx);
  for (let cy = 0; cy < h; cy++) { visit(cy * w); visit(cy * w + w - 1); }
  while (stack.length) {
    const i = stack.pop()!;
    if (i % w) visit(i - 1);
    if (i % w < w - 1) visit(i + 1);
    if (i >= w) visit(i - w);
    if (i < w * (h - 1)) visit(i + w);
  }
  execFileSync("ffmpeg", ["-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", `${w}x${h}`, "-i", "-", "-frames:v", "1", out], { input: px });
}
