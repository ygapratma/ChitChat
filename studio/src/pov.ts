// Sudut pandang orang pertama: kedipan dan lambaian. Fungsi murni.
import { easeInOut } from "./motion.ts";

/** 0 mata terbuka..1 tertutup penuh, tepat 1 di setiap detik `blinks`. Menutup lebih cepat daripada membuka. */
export const shut = (t: number, blinks: number[]): number =>
  blinks.reduce((most, at) => Math.max(most, 1 - easeInOut(t < at ? (at - t) / 0.13 : (t - at) / 0.2)), 0);

/** Lambaian canggung (derajat): dua ayunan, tenang di awal dan akhir. */
export const wave = (t: number, [from, to]: [number, number]): number => {
  const p = (t - from - 0.35) / (to - from - 0.35);
  return p <= 0 || p >= 1 ? 0 : 15 * Math.sin(p * 4 * Math.PI) * Math.sin(p * Math.PI) ** 0.6;
};

/** Titik kunci benda di layar: posisi, putar, skala, tembus. `fall` = makin cepat seperti jatuh. */
export type ItemKey = { t: number; x?: number; y?: number; r?: number; s?: number; o?: number; fall?: boolean };
export const placeAt = (keys: ItemKey[], t: number) => {
  const now = { x: 0, y: 0, r: 0, s: 1, o: 1 };
  let before = keys[0]?.t ?? 0;
  for (const k of keys) {
    const p = t >= k.t ? 1 : t <= before ? 0 : (t - before) / (k.t - before);
    const e = k.fall ? p * p : easeInOut(p);
    for (const name of ["x", "y", "r", "s", "o"] as const) { const to = k[name]; if (to !== undefined) now[name] = k === keys[0] ? to : now[name] + (to - now[name]) * e; }
    if (t < k.t) break;
    before = k.t;
  }
  return now;
};

/** Goyangan pandangan saat berjalan: turun-naik per langkah, kiri-kanan per dua langkah, berhenti dengan halus. */
export const stride = (p: number, steps: number): { x: number; y: number } => {
  const k = Math.sin(Math.min(1, Math.max(0, p)) * Math.PI) ** 0.5;
  return { x: 14 * k * Math.sin(p * steps * Math.PI), y: 20 * k * Math.sin(p * steps * Math.PI) ** 2 };
};
