import test from "node:test";
import assert from "node:assert/strict";
import { HANDS, simulate, type Key } from "./life.ts";

const run = (keys: Key[], seconds = 4) => simulate(keys, seconds, 30, 1, () => 0);
const reach = (values: number[], goal: number) => values.findIndex((v) => Math.abs(v) >= Math.abs(goal) * 0.5);

test("mata bergerak lebih dulu, lalu kepala, lalu tangan", () => {
  const s = run([{ t: 1, look: [1, 0], turn: 1, left: [312, 930] }]);
  const eye = reach(s.map((f) => f.face.lookX), 1);
  const head = reach(s.map((f) => f.pose.turn), 1);
  const hand = reach(s.map((f) => f.pose.left[0] - 112), 200);
  assert.ok(eye < head && head < hand, `${eye} ${head} ${hand}`);
});

test("ada ancang-ancang dan lewat sasaran, lalu tenang", () => {
  const x = run([{ t: 1, right: [288, 930] }]).map((f) => f.pose.right[0]);
  assert.ok(Math.max(...x.slice(30, 40)) > 500);
  assert.ok(Math.min(...x) < 280);
  assert.ok(Math.abs(x.at(-1)! - 288) < 12);
});

test("berjalan: kaki bergantian terangkat, lalu berhenti di lantai", () => {
  const s = run([{ t: 0.5, x: 400, walk: 1.6 }]);
  assert.ok(s.some((f) => f.feet[0][1] < -20) && s.some((f) => f.feet[1][1] < -20));
  assert.ok(s.every((f) => f.feet[0][1] > -8 || f.feet[1][1] > -8));
  assert.ok(Math.abs(s.at(-1)!.feet[0][1]) < 2 && s.at(-1)!.pose.x === 400);
});

test("tidak ada nilai rusak dan bentuk tangan lengkap", () => {
  assert.ok(Object.values(HANDS).every((h) => h.length === 6));
  assert.ok(!JSON.stringify(run([{ t: 0, mood: "panik" }, { t: 0.1, mood: "haru", turn: -1, nod: 1 }])).includes("null"));
});
