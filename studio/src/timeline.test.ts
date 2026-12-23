import test from "node:test";
import assert from "node:assert/strict";
import { phrases, schedule } from "./timeline.ts";

test("frasa pendek dan tidak ada kata hilang", () => {
  const text = "satu dua tiga, empat lima enam tujuh delapan sembilan sepuluh.";
  const parts = phrases(text);
  assert.equal(parts.join(" "), text);
  assert.ok(parts.every((p) => p.length <= 26 && p.split(" ").length <= 4));
});

test("jadwal berurutan dan pas dengan durasi adegan", () => {
  const list = schedule([{ speaker: "A", text: "halo semua." }, { speaker: "B", text: "iya, halo juga." }], 10);
  assert.equal(list[0].from, 0);
  assert.ok(Math.abs(list.at(-1)!.to - 10) < 1e-9);
  for (let i = 1; i < list.length; i++) assert.equal(list[i].from, list[i - 1].to);
});

test("dengan VO, baris berurutan mengikuti panjang rekaman", () => {
  const list = schedule([{ speaker: "A", text: "halo.", voSeconds: 1 }, { speaker: "B", text: "iya.", voSeconds: 2 }], 10, 0.5);
  assert.deepEqual(list.map((p) => [p.line, p.from, p.to]), [[0, 0.5, 1.5], [1, 1.7, 3.7]]);
});
