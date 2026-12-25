import test from "node:test";
import assert from "node:assert/strict";
import { HANDS, simulate, type Key } from "./life.ts";

const run = (keys: Key[], seconds = 4) => simulate(keys, seconds, 30, 1, () => 0);
const reach = (values: number[], goal: number) => values.findIndex((v) => Math.abs(v) >= Math.abs(goal) * 0.5);

test("mata bergerak lebih dulu, lalu kepala, lalu tangan", () => {
  const s = run([{ t: 1, look: [1, 0], turn: 1, left: [330, 950] }]);
  const eye = reach(s.map((f) => f.face.lookX), 1);
  const head = reach(s.map((f) => f.pose.turn), 1);
  const hand = reach(s.map((f) => f.pose.left[0] - 130), 200);
  assert.ok(eye < head && head < hand, `${eye} ${head} ${hand}`);
});

test("tangan sampai dengan mulus: tidak memantul", () => {
  const x = run([{ t: 1, right: [276, 950] }]).map((f) => f.pose.right[0]);
  assert.ok(Math.max(...x) < 500, String(Math.max(...x)));
  assert.ok(Math.min(...x) > 266, String(Math.min(...x)));
  assert.ok(Math.abs(x.at(-1)! - 276) < 2);
});

test("tokoh yang diam benar-benar stabil, juga saat bicara", () => {
  const s = simulate([{ t: 0 }], 5, 30, 1, (t) => Math.abs(Math.sin(t * 11)));
  const hop = (pick: (f: (typeof s)[0]) => number) => Math.max(...s.slice(31).map((f, i) => Math.abs(pick(f) - pick(s[30 + i]))));
  assert.ok(hop((f) => f.pose.right[1]) < 0.7 && hop((f) => f.pose.right[0]) < 0.3);
  assert.ok(hop((f) => f.pose.tilt) < 0.05 && hop((f) => f.pose.lean) < 0.05 && hop((f) => f.pose.x) === 0);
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

test("berjalan ke arah kamera: kaki bergantian terangkat, badan tetap di tempat", () => {
  const states = simulate([{ t: 0, march: 1 }, { t: 3, march: 0 }], 5, 30, 1, () => 0);
  const lifted = (side: 0 | 1) => states.slice(0, 80).filter((s) => s.feet[side][1] < -15).length;
  assert.ok(lifted(0) > 10 && lifted(1) > 10);
  assert.ok(states.every((s) => !(s.feet[0][1] < -1 && s.feet[1][1] < -1)));
  assert.ok(states.every((s) => s.pose.x === 0));
  assert.ok(Math.abs(states.at(-1)!.feet[0][1]) < 1 && Math.abs(states.at(-1)!.feet[1][1]) < 1);
});
