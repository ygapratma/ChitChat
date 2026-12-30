import assert from "node:assert/strict";
import { test } from "node:test";
import { placeAt, shut, stride, wave } from "./pov.ts";

test("mata tertutup penuh tepat di detik kedipan dan terbuka di luarnya", () => {
  assert.equal(shut(2, [2, 5]), 1);
  assert.equal(shut(1.8, [2, 5]), 0);
  assert.equal(shut(2.3, [2, 5]), 0);
  assert.ok(shut(2.08, [2]) > 0 && shut(2.08, [2]) < 1);
});

test("lambaian mulai dan berakhir diam, tidak pernah lebih dari 15 derajat", () => {
  assert.equal(wave(1, [1, 3]), 0);
  assert.equal(wave(3, [1, 3]), 0);
  for (let t = 1; t < 3; t += 0.02) assert.ok(Math.abs(wave(t, [1, 3])) <= 15);
});

test("benda berpindah dari titik kunci pertama sampai terakhir tanpa meloncat", () => {
  const keys = [{ t: 1, x: 10, o: 0 }, { t: 2, x: 110, o: 1 }, { t: 3, r: 90 }];
  assert.deepEqual(placeAt(keys, 0), { x: 10, y: 0, r: 0, s: 1, o: 0 });
  assert.deepEqual(placeAt(keys, 9), { x: 110, y: 0, r: 90, s: 1, o: 1 });
  let last = placeAt(keys, 0).x;
  for (let t = 0; t < 4; t += 1 / 30) { const x = placeAt(keys, t).x; assert.ok(x >= last && x - last < 10); last = x; }
});

test("langkah mulai dan berhenti di titik diam", () => {
  for (const p of [0, 1]) { const s = stride(p, 4); assert.ok(Math.abs(s.x) < 1e-6 && Math.abs(s.y) < 1e-6); }
});
