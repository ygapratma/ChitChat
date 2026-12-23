import test from "node:test";
import assert from "node:assert/strict";
import { LAYOUT } from "./layout.ts";
import { isInsideSafeZone } from "./safe-zone.ts";

test("semua blok teks di dalam safe zone", () => {
  for (const [name, box] of Object.entries(LAYOUT)) assert.ok(isInsideSafeZone(box), name);
});
