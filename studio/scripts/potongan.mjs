// Potongan gambar tiap shot untuk diperiksa sebelum render penuh.
// Pakai: node scripts/potongan.mjs <bundle> <props.json> <folder keluaran> [bagian 0..1]
// bagian: ambil di titik itu dari panjang shot (mis. 0.12 dan 0.9 untuk melihat peralihan gerak); kosong = saat kata diucapkan
import { openBrowser, renderStill, selectComposition } from "@remotion/renderer";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
const [bundle, propsPath, out, part] = process.argv.slice(2);
const inputProps = JSON.parse(readFileSync(propsPath, "utf8"));
mkdirSync(out, { recursive: true });
const browser = await openBrowser("chrome");
const composition = await selectComposition({ serveUrl: bundle, id: "Stage", inputProps, puppeteerInstance: browser });
const list = inputProps.shots.map((s, i) => {
  // saat ada kata yang diucapkan di dalam shot itu, supaya mulut dan ekspresi ikut dinilai
  const line = inputProps.lines.find((l) => l.start < s.end - 0.1 && l.start + l.env.length / 30 > s.start + 0.1);
  const from = line ? Math.max(s.start, line.start) : s.start;
  const to = line ? Math.min(s.end, line.start + line.env.length / 30) : s.end;
  const at = part ? s.start + (s.end - s.start) * Number(part) : from + (to - from) * 0.6;
  const said = line?.phrases.find((p) => at >= p.from && at < p.to)?.text ?? "";
  return { no: i + 1, detik: +at.toFixed(2), tokoh_bicara: line?.speaker ?? "", kalimat: said, tokoh: s.actors.map((a) => a.name), latar: s.plate };
});
let next = 0;
await Promise.all([0, 1, 2].map(async () => {
  while (next < list.length) {
    const x = list[next++];
    await renderStill({ serveUrl: bundle, composition, inputProps, puppeteerInstance: browser, frame: Math.min(composition.durationInFrames - 1, Math.round(x.detik * 30)), output: `${out}/${String(x.no).padStart(2, "0")}.jpeg`, logLevel: "error", imageFormat: "jpeg", scale: 0.4 });
  }
}));
writeFileSync(`${out}/daftar.json`, JSON.stringify(list, null, 1));
await browser.close({ silent: true });
console.log("potongan", list.length);
