// Boneka 2D: perhitungan pose dan ekspresi. Rupa karakter datang dari data, bukan dari kode ini.
export type Point = [number, number];
export type Face = {
  open: number; browY: number; browTilt: number; smile: number; lookX: number; lookY: number;
  mouth: number; sweat: number; tears: number; blush: number;
};
export type Body = { left: Point; right: Point; turn: number; tilt: number; nod: number; lean: number };

const base: Face = { open: 0.5, browY: 0, browTilt: 0, smile: -0.1, lookX: 0, lookY: 0, mouth: 0, sweat: 0, tears: 0, blush: 0 };
/** open 0 tertutup..1 terbuka penuh; browTilt + sedih, - marah; smile -1..1 */
export const MOODS: Record<string, Partial<Face>> = {
  datar: {},
  senang: { open: 0.62, browY: -8, smile: 0.9 },
  tertawa: { open: 0.08, browY: -14, smile: 1, mouth: 0.55, blush: 0.4 },
  kaget: { open: 1.15, browY: -30, smile: -0.2, mouth: 0.75 },
  panik: { open: 1.05, browY: -20, browTilt: 0.8, smile: -0.7, mouth: 0.3, sweat: 1 },
  bohong: { open: 0.75, browY: -14, browTilt: 0.55, smile: 0.55, lookX: 0.9, lookY: -0.3, sweat: 1 },
  bingung: { open: 0.7, browY: -10, browTilt: 0.35, smile: -0.45, lookX: -0.4, lookY: -0.4 },
  kesal: { open: 0.5, browY: 10, browTilt: -0.8, smile: -0.7 },
  curiga: { open: 0.36, browY: 6, browTilt: -0.45, smile: -0.4, lookX: 0.5 },
  sedih: { open: 0.5, browY: -4, browTilt: 1, smile: -0.8, lookY: 0.5 },
  haru: { open: 0.66, browY: -8, browTilt: 0.9, smile: 0.35, tears: 1, blush: 0.5 },
  malu: { open: 0.45, browY: -8, browTilt: 0.5, smile: 0.3, lookX: -0.7, lookY: 0.6, blush: 1 },
};
export const face = (mood: string): Face => ({ ...base, ...MOODS[mood] });

/** Dua ruas (lengan atas dan bawah) menuju tangan; bend menentukan arah siku. */
export function elbow(shoulder: Point, hand: Point, upper: number, lower: number, bend: number): { elbow: Point; hand: Point } {
  const dx = hand[0] - shoulder[0];
  const dy = hand[1] - shoulder[1];
  const raw = Math.hypot(dx, dy) || 1;
  const d = Math.min(upper + lower - 1, Math.max(Math.abs(upper - lower) + 1, raw));
  const end: Point = [shoulder[0] + (dx / raw) * d, shoulder[1] + (dy / raw) * d];
  const along = (upper ** 2 - lower ** 2 + d ** 2) / (2 * d);
  const off = Math.sqrt(Math.max(0, upper ** 2 - along ** 2)) * bend;
  const ux = (end[0] - shoulder[0]) / d;
  const uy = (end[1] - shoulder[1]) / d;
  return { elbow: [shoulder[0] + ux * along - uy * off, shoulder[1] + uy * along + ux * off], hand: end };
}

/** Arah siku: selalu keluar atau ke bawah; berganti halus saat tangan bergerak. side 1 = lengan kanan layar. */
export function bendFor(shoulder: Point, hand: Point, side: 1 | -1): number {
  const dx = (hand[0] - shoulder[0]) * side;
  const dy = hand[1] - shoulder[1];
  const d = Math.hypot(dx, dy) || 1;
  return -side * Math.max(-1, Math.min(1, ((dy * 0.4 - dx) / d) * 6));
}

/** Kedip tidak beraturan tetapi tetap sama di tiap render. 1 = mata terbuka. */
export function blink(seconds: number, seed: number): number {
  const slot = Math.floor(seconds / 2.6);
  const at = slot * 2.6 + 0.4 + (Math.abs(Math.sin((slot + 1) * 12.9898 + seed * 78.233) * 43758.5453) % 1) * 1.8;
  const d = Math.abs(seconds - at);
  return d > 0.1 ? 1 : d / 0.1;
}

export function mix<T extends Record<string, number | Point>>(a: T, b: T, t: number): T {
  const out = {} as Record<string, number | Point>;
  for (const key of Object.keys(a)) {
    const x = a[key];
    const y = b[key];
    out[key] = Array.isArray(x) && Array.isArray(y) ? [x[0] + (y[0] - x[0]) * t, x[1] + (y[1] - x[1]) * t] : (x as number) + ((y as number) - (x as number)) * t;
  }
  return out as T;
}
