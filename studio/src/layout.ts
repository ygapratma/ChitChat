import { SAFE, type Box } from "./safe-zone.ts";

export const LAYOUT = {
  label: { x: SAFE.x, y: SAFE.y, width: SAFE.width, height: 40 },
  subtitle: { x: SAFE.x, y: 330, width: SAFE.width, height: 280 },
  source: { x: SAFE.x, y: 630, width: SAFE.width, height: 90 },
} satisfies Record<string, Box>;
