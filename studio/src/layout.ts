import { SAFE, type Box } from "./safe-zone.ts";

export const LAYOUT = {
  label: { x: SAFE.x, y: SAFE.y, width: SAFE.width, height: 40 },
  subtitle: { x: SAFE.x, y: 1090, width: SAFE.width, height: 150 },
  source: { x: SAFE.x, y: 320, width: SAFE.width, height: 76 },
} satisfies Record<string, Box>;
