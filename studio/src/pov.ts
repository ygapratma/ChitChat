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
