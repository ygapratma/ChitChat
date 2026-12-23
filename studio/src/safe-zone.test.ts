import test from "node:test";
import assert from "node:assert/strict";
import { SAFE, VIDEO, isInsideSafeZone } from "./safe-zone.ts";

test("master 1080x1920 30fps", () => {
  assert.deepEqual(VIDEO, { width: 1080, height: 1920, fps: 30 });
});

test("kotak aman", () => {
  assert.deepEqual(SAFE, { x: 120, y: 270, width: 780, height: 978 });
  assert.equal(isInsideSafeZone(SAFE), true);
});

test("keluar satu piksel ditolak di tiap sisi", () => {
  assert.equal(isInsideSafeZone({ ...SAFE, x: SAFE.x - 1 }), false);
  assert.equal(isInsideSafeZone({ ...SAFE, y: SAFE.y - 1 }), false);
  assert.equal(isInsideSafeZone({ ...SAFE, width: SAFE.width + 1 }), false);
  assert.equal(isInsideSafeZone({ ...SAFE, height: SAFE.height + 1 }), false);
});
