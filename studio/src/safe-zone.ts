import config from "./safe-zone.json" with { type: "json" };

export type Box = { x: number; y: number; width: number; height: number };

export const VIDEO = { width: config.width, height: config.height, fps: config.fps };

const m = config.margins;
export const SAFE: Box = {
  x: m.left,
  y: m.top,
  width: config.width - m.left - m.right,
  height: config.height - m.top - m.bottom,
};

export const isInsideSafeZone = (b: Box): boolean =>
  b.x >= SAFE.x &&
  b.y >= SAFE.y &&
  b.x + b.width <= SAFE.x + SAFE.width &&
  b.y + b.height <= SAFE.y + SAFE.height;
