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

test("berlari: langkah lebih lebar dan kaki lebih tinggi daripada berjalan", () => {
  const high = (s: ReturnType<typeof run>) => Math.min(...s.map((f) => f.feet[0][1]));
  const walk = run([{ t: 0.2, x: 1800, walk: 2 }]);
  const jog = run([{ t: 0.2, x: 1800, walk: 2, run: true }]);
  assert.ok(high(jog) < high(walk) * 2 && Math.abs(jog.at(-1)!.feet[0][1]) < 2);
});

test("tidak ada nilai rusak dan bentuk tangan lengkap", () => {
  assert.ok(Object.values(HANDS).every((h) => h.length === 6));
  assert.ok(!JSON.stringify(run([{ t: 0, mood: "panik" }, { t: 0.1, mood: "haru", turn: -1, nod: 1 }])).includes("null"));
});
