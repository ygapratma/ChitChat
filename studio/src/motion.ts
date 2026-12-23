/** Gerak kamera dan karakter yang halus. Semua fungsi murni; progress 0..1. */
const clamp = (t: number) => Math.min(1, Math.max(0, t));
export const easeInOut = (t: number) => { const x = clamp(t); return x * x * x * (x * (x * 6 - 15) + 10); };
export const easeOut = (t: number) => 1 - (1 - clamp(t)) ** 3;

export type CameraMove = "push-in" | "pull-out" | "pan-kiri" | "pan-kanan" | "tilt-naik" | "tilt-turun";

/** Transform kamera untuk satu shot. Ruang geser selalu ditutup oleh skala. */
export function camera(move: CameraMove, progress: number): { scale: number; x: number; y: number } {
  const p = easeInOut(progress);
  if (move === "push-in") return { scale: 1 + 0.07 * p, x: 0, y: 0 };
  if (move === "pull-out") return { scale: 1.07 - 0.07 * p, x: 0, y: 0 };
  const travel = 30 * (1 - 2 * p);
  return {
    scale: 1.07,
    x: move === "pan-kiri" ? -travel : move === "pan-kanan" ? travel : 0,
    y: move === "tilt-naik" ? -travel : move === "tilt-turun" ? travel : 0,
  };
}

/** Napas: skala vertikal sangat kecil, dipakai dengan transformOrigin di kaki. */
export const breathe = (seconds: number, offset = 0) => 1 + 0.008 * Math.sin((seconds + offset) * 2 * Math.PI * 0.35);

/**
 * Waktu potong (detik) yang jatuh di batas frasa, dengan shot minimal `min`
 * dan diusahakan tidak melewati `max`.
 */
export function shotCuts(boundaries: number[], end: number, min = 0.9, max = 3): number[] {
  const cuts: number[] = [];
  let last = 0;
  const points = [...boundaries.filter((b) => b > 0 && b < end).sort((a, b) => a - b), end];
  points.forEach((point, i) => {
    const next = points[i + 1];
    if (point === end || point - last < min || end - point < min) return;
    // potong bila sudah cukup panjang, atau batas berikutnya akan membuat shot kepanjangan
    if (point - last >= 1.5 || (next !== undefined && next - last > max)) {
      cuts.push(point);
      last = point;
    }
  });
  return cuts;
}
