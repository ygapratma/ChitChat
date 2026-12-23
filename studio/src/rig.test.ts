import test from "node:test";
import assert from "node:assert/strict";
import { bendFor, blink, elbow, face, mix, MOODS } from "./rig.ts";

test("panjang ruas lengan tidak berubah, target jauh tidak merobek lengan", () => {
  for (const hand of [[40, 200], [300, -50], [900, 900]] as [number, number][]) {
    const arm = elbow([0, 0], hand, 150, 130, 1);
    assert.ok(Math.abs(Math.hypot(...arm.elbow) - 150) < 0.01);
    assert.ok(Math.abs(Math.hypot(arm.hand[0] - arm.elbow[0], arm.hand[1] - arm.elbow[1]) - 130) < 0.01);
  }
});

test("siku keluar saat tangan turun, ke bawah saat tangan di depan dada", () => {
  const down = elbow([460, 630], [480, 900], 165, 165, bendFor([460, 630], [480, 900], 1));
  assert.ok(down.elbow[0] > 480);
  const chest = elbow([460, 630], [320, 700], 165, 165, bendFor([460, 630], [320, 700], 1));
  assert.ok(chest.elbow[1] > 700);
  const left = elbow([140, 630], [120, 900], 165, 165, bendFor([140, 630], [120, 900], -1));
  assert.ok(left.elbow[0] < 120);
});

test("kedip selalu 0..1 dan memang terjadi", () => {
  const values = Array.from({ length: 300 }, (_, i) => blink(i / 30, 3));
  assert.ok(values.every((v) => v >= 0 && v <= 1));
  assert.ok(values.some((v) => v < 0.5) && values.filter((v) => v === 1).length > 240);
});

test("campuran ekspresi berada di antara keduanya", () => {
  assert.equal(mix(face("datar"), face("kaget"), 0.5).browY, -15);
  assert.ok(Object.keys(MOODS).length >= 10);
});
