import assert from "node:assert/strict";
import { test } from "node:test";
import { shut, wave } from "./pov.ts";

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
