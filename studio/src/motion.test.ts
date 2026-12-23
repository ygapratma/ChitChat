import test from "node:test";
import assert from "node:assert/strict";
import { camera, easeInOut, shotCuts } from "./motion.ts";

test("easing mulai dan berhenti pelan", () => {
  assert.equal(easeInOut(0), 0);
  assert.equal(easeInOut(1), 1);
  assert.ok(easeInOut(0.05) < 0.01 && easeInOut(0.95) > 0.99);
});

test("kamera: tanpa loncatan antar-frame dan tepi tidak terbuka", () => {
  for (const move of ["push-in", "pull-out", "pan-kiri", "pan-kanan", "tilt-naik", "tilt-turun"] as const) {
    let prev = camera(move, 0);
    for (let f = 1; f <= 45; f++) {
      const now = camera(move, f / 45);
      assert.ok(Math.abs(now.x - prev.x) < 3 && Math.abs(now.y - prev.y) < 3 && Math.abs(now.scale - prev.scale) < 0.005, move);
      assert.ok(Math.abs(now.x) <= ((now.scale - 1) * 1080) / 2 + 1e-9, move);
      prev = now;
    }
  }
});

test("potongan hanya di batas frasa dan tidak terlalu pendek", () => {
  const boundaries = [0.4, 1.2, 1.9, 2.5, 4.8, 5.2, 6.9, 7.6];
  const cuts = shotCuts(boundaries, 8);
  assert.ok(cuts.every((c) => boundaries.includes(c)));
  [0, ...cuts, 8].reduce((a, b) => { assert.ok(b - a >= 0.9, `${a}-${b}`); return b; });
});
