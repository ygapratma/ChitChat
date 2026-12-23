export type Line = { speaker: string; text: string; vo?: string; voSeconds?: number };
export type Phrase = { speaker: string; text: string; from: number; to: number };

/** Potong dialog jadi frasa pendek: di tanda baca, maksimal 5 kata / 30 karakter. */
export function phrases(text: string): string[] {
  const out: string[] = [];
  let current: string[] = [];
  const flush = () => { if (current.length) out.push(current.join(" ")); current = []; };
  for (const word of text.split(/\s+/).filter(Boolean)) {
    if (current.length && [...current, word].join(" ").length > 30) flush();
    current.push(word);
    if (/[.?!,:]$/.test(word) || current.length === 5) flush();
  }
  flush();
  return out;
}

/** Waktu relatif adegan (detik). Tiap baris dibagi menurut jumlah karakter, atau panjang VO bila ada. */
export function schedule(lines: Line[], duration: number): Phrase[] {
  const weight = (l: Line) => l.voSeconds ?? l.text.length + 8;
  const total = lines.reduce((n, l) => n + weight(l), 0);
  const scale = lines.every((l) => l.voSeconds) ? Math.min(1, duration / total) : duration / total;
  const result: Phrase[] = [];
  let clock = 0;
  for (const line of lines) {
    const span = weight(line) * scale;
    const parts = phrases(line.text);
    const chars = parts.reduce((n, p) => n + p.length, 0);
    for (const part of parts) {
      const length = (span * part.length) / chars;
      result.push({ speaker: line.speaker, text: part, from: clock, to: clock + length });
      clock += length;
    }
  }
  return result;
}
