import { blink, face, type Face, type Point } from "./rig.ts";

/**
 * Gerak karakter. Tiap bagian badan adalah pegas dengan jeda sendiri: mata lebih dulu, lalu kepala, badan,
 * tangan, jari; rambut dan tas menyusul. `lead` negatif = ancang-ancang ke arah berlawanan sebelum bergerak.
 */
export type Pose = {
  /** posisi berdiri (satuan boneka); dengan `walk` detik, tokoh berjalan ke sana */ x: number;
  hip: number; lean: number; chest: number; turn: number; tilt: number; nod: number; shrug: number;
  left: Point; right: Point; wristL: number; wristR: number;
};
export type Key = Partial<Pose> & { t: number; mood?: string; /** ubahan halus di atas mood */ face?: Partial<Face>; look?: Point; walk?: number; /** 0..1: berjalan ke arah kamera, melangkah di tempat */ march?: number; /** berjalan menyamping di tempat sementara latar bergeser: satuan boneka per detik */ stroll?: number; /** jumlah gedoran tangan kanan mulai t, tiap 0,2 detik */ knock?: number; knockL?: number; handL?: string; handR?: string };

/** jari 1-4 (0 lurus..1 mengepal), renggang, sudut jempol */
export const HANDS: Record<string, number[]> = {
  rileks: [0.35, 0.42, 0.5, 0.58, 0.35, 48],
  buka: [0, 0, 0, 0.05, 1.5, 78],
  tunjuk: [0, 0.95, 1, 1, 0.2, 30],
  kepal: [1, 1, 1, 1, 0, 12],
  cakar: [0.45, 0.5, 0.55, 0.6, 0.6, 40],
  pegang: [0.72, 0.78, 0.82, 0.86, 0.1, 22],
  tiga: [0, 0, 0, 1, 1.5, 12],
};
export const REST: Pose = { x: 0, hip: 0, lean: 0, chest: 0, turn: 0, tilt: 0, nod: 0, shrug: 0, left: [130, 950], right: [476, 950], wristL: 0, wristR: 0 };

type Tune = { f: number; z: number; lead: number; wait: number };
const TUNE = {
  gaze: { f: 5.5, z: 1, lead: 0.5, wait: 0 },
  face: { f: 3.2, z: 0.9, lead: 0.6, wait: 0.03 },
  head: { f: 1.7, z: 0.92, lead: -0.25, wait: 0.08 },
  chest: { f: 1.2, z: 1, lead: -0.2, wait: 0.12 },
  handX: { f: 1.6, z: 0.9, lead: -0.2, wait: 0.17 },
  handY: { f: 1.8, z: 0.88, lead: -0.12, wait: 0.13 },
  wrist: { f: 1.7, z: 0.85, lead: 0, wait: 0.2 },
  finger: { f: 2.6, z: 1, lead: 0, wait: 0.2 },
} satisfies Record<string, Tune>;

/** Pegas orde dua, dilangkahkan dengan dt tetap. */
export class Spring {
  y: number; v = 0; private last: number; private tune: Omit<Tune, "wait">;
  constructor(start: number, tune: Omit<Tune, "wait">) { this.y = start; this.last = start; this.tune = tune; }
  step(target: number, dt: number): number {
    const w = 2 * Math.PI * this.tune.f;
    const speed = (target - this.last) / dt;
    this.last = target;
    this.v += dt * (w * w * (target - this.y) + 2 * this.tune.z * w * (0 - this.v) + this.tune.lead * this.tune.z * w * speed);
    this.y += dt * this.v;
    return this.y;
  }
}

export type State = {
  pose: Pose; face: Face; handL: number[]; handR: number[];
  /** susulan (derajat) */ hair: number; bag: number; hem: number;
  /** kaki relatif terhadap badan */ feet: [Point, Point]; bob: number; stretch: number;
};
const FACE_KEYS = ["open", "browY", "browTilt", "smile", "lookX", "lookY", "mouth", "sweat", "tears", "blush", "smirk"] as const;
const smooth = (t: number) => { const x = Math.min(1, Math.max(0, t)); return x * x * (3 - 2 * x); };
const SUB = 8;
const STRIDE = 92;
/** langkah santai menyamping lebih panjang, supaya kaki tidak terburu-buru */
const WIDE = 1.75;
/** langkah ganda per detik saat berjalan ke arah kamera */
const MARCH = 0.85;

/** `voice(t)` 0..1: keras suara tokoh ini, untuk anggukan dan tekanan kata. */
export function simulate(keys: Key[], seconds: number, fps: number, seed: number, voice: (t: number) => number): State[] {
  const sorted = [...keys].sort((a, b) => a.t - b.t);
  const goalAt = <T,>(t: number, pick: (k: Key) => T | undefined, start: T): T => {
    let value = start;
    for (const k of sorted) { if (k.t > t) break; value = pick(k) ?? value; }
    return value;
  };
  const feeling = (t: number): Face => {
    let out = face("datar");
    for (const k of sorted) {
      if (k.t > t) break;
      if (k.mood) out = face(k.mood);
      if (k.face) out = { ...out, ...k.face };
      if (k.look) out = { ...out, lookX: k.look[0], lookY: k.look[1] };
    }
    return out;
  };
  const walkAt = (t: number) => {
    let x = REST.x;
    for (const k of sorted) {
      if (k.t > t) break;
      if (k.x !== undefined) x = k.walk ? x + (k.x - x) * smooth((t - k.t) / k.walk) : k.x;
    }
    return x;
  };
  const channels: { spring: Spring; wait: number; goal: (t: number) => number }[] = [];
  const add = (tune: Tune, goal: (t: number) => number) => {
    const spring = new Spring(goal(0), tune);
    channels.push({ spring, wait: tune.wait, goal });
    return spring;
  };
  const num = (key: "hip" | "lean" | "chest" | "turn" | "tilt" | "nod" | "shrug" | "wristL" | "wristR", tune: Tune) => add(tune, (t) => goalAt(t, (k) => k[key], REST[key]));
  const s = {
    hip: num("hip", TUNE.chest), lean: num("lean", TUNE.chest), shrug: num("shrug", { ...TUNE.chest, f: 2.4 }),
    chest: add(TUNE.chest, (t) => goalAt(t, (k) => k.chest ?? (k.turn === undefined ? undefined : k.turn * 0.55), 0)),
    turn: num("turn", TUNE.head), tilt: num("tilt", { ...TUNE.head, f: 1.8, wait: 0.11 }), nod: num("nod", { ...TUNE.head, f: 2.5 }),
    lx: add(TUNE.handX, (t) => goalAt(t, (k) => k.left?.[0], REST.left[0])), ly: add(TUNE.handY, (t) => goalAt(t, (k) => k.left?.[1], REST.left[1])),
    rx: add({ ...TUNE.handX, wait: 0.13 }, (t) => goalAt(t, (k) => k.right?.[0], REST.right[0])), ry: add({ ...TUNE.handY, wait: 0.1 }, (t) => goalAt(t, (k) => k.right?.[1], REST.right[1])),
    wl: num("wristL", TUNE.wrist), wr: num("wristR", TUNE.wrist),
  };
  const faces = FACE_KEYS.map((key) => add(key === "lookX" || key === "lookY" ? TUNE.gaze : TUNE.face, (t) => feeling(t)[key]));
  const fingers = (side: "handL" | "handR") => HANDS.rileks.map((_, i) => add({ ...TUNE.finger, wait: TUNE.finger.wait + (i < 4 ? i * 0.025 : 0) }, (t) => HANDS[goalAt(t, (k) => k[side], "rileks")][i]));
  const left = fingers("handL");
  const right = fingers("handR");

  // penekanan suara: ikut halus, bukan bergetar
  const stress = new Spring(0, { f: 1.6, z: 1, lead: 0 });
  const hair = new Spring(0, { f: 2, z: 0.62, lead: 0 });
  const bag = new Spring(0, { f: 1.1, z: 0.45, lead: 0 });
  const hem = new Spring(0, { f: 1.4, z: 0.7, lead: 0 });
  const pace = new Spring(0, { f: 3, z: 1, lead: 0 });
  const march = new Spring(goalAt(0, (k) => k.march, 0), { f: 1.4, z: 1, lead: 0 });
  let steps = 0;
  const stroll = new Spring(goalAt(0, (k) => k.stroll, 0), { f: 0.8, z: 1, lead: 0 });
  let along = 0;
  const wave = (t: number, speed: number, k: number) => Math.sin(t * speed + seed * k) * 0.6 + Math.sin(t * speed * 1.73 + seed * k * 2.3) * 0.4;
  let facing = 0;
  const turns = sorted.filter((k) => {
    const big = k.t > 0 && k.turn !== undefined && Math.abs(k.turn - facing) > 0.4;
    facing = k.turn ?? facing;
    return big;
  }).map((k) => k.t);

  /** 0 tepat saat kena, 1 saat tangan ditarik */
  const pull = (t: number, side: "knock" | "knockL") => {
    for (const k of sorted) {
      const hits = k[side] ?? 0;
      const beat = (t - k.t) / 0.2;
      if (hits && beat >= 0 && beat < hits - 1) return Math.sin((beat % 1) * Math.PI);
    }
    return 0;
  };

  const out: State[] = [];
  const dt = 1 / fps / SUB;
  let headBefore = s.turn.y * 20 + s.tilt.y * 5;
  let xBefore = walkAt(0);
  let headSpeed = 0;
  let speed = 0;
  for (let frame = 0; frame < Math.ceil(seconds * fps); frame++) {
    let t = 0;
    for (let i = 0; i < SUB; i++) {
      t = (frame * SUB + i) * dt;
      for (const c of channels) c.spring.step(c.goal(Math.max(0, t - c.wait)), dt);
      stress.step(voice(t), dt);
      const x = walkAt(t);
      speed = (x - xBefore) / dt;
      xBefore = x;
      pace.step(Math.min(1, Math.abs(speed) / 160), dt);
      steps += Math.max(0, march.step(goalAt(t, (k) => k.march, 0), dt)) * MARCH * dt;
      along += Math.max(0, stroll.step(goalAt(t, (k) => k.stroll, 0), dt)) * dt / WIDE;
      const head = s.turn.y * 20 + s.tilt.y * 5 + s.lean.y * 7 + x;
      headSpeed = (head - headBefore) / dt;
      headBefore = head;
      hair.step(-Math.max(-260, Math.min(260, headSpeed)) * 0.03, dt);
      bag.step(-(speed * 0.045 + s.chest.v * 2.6 + s.lean.v * 1.1 + s.hip.v * 0.08), dt);
      hem.step(-(speed * 0.02 + s.chest.v * 1.2 + s.hip.v * 0.05), dt);
    }
    const x = walkAt(t);
    const ride = Math.max(0, Math.min(1, stroll.y / 160));
    const amount = Math.max(0, pace.y, ride);
    const path = x + along;
    // lengan berayun berlawanan dengan kaki
    const swing = Math.sin((path / (STRIDE * 2)) * 2 * Math.PI) * 34 * ride;
    const onward = Math.max(0, Math.min(1, march.y));
    const sway = Math.sin(steps * 2 * Math.PI) * onward;
    const foot = (offset: number): Point => {
      const p = (((path / (STRIDE * 2) + offset) % 1) + 1) % 1;
      const dir = p < 0.5 ? 0.5 - p * 2 : p * 2 - 1.5;
      return [dir * STRIDE * amount * (1 + (WIDE - 1) * ride), (p < 0.5 ? 0 : -Math.sin((p - 0.5) * 2 * Math.PI) * 46 * amount) - Math.max(0, offset ? -sway : sway) * 44];
    };
    const values = faces.map((f) => f.y);
    const feel = Object.fromEntries(FACE_KEYS.map((key, i) => [key, values[i]])) as Face;
    // mata berkedip saat arah pandang berpindah jauh, dan tidak pernah benar-benar diam
    const shift = turns.reduce((m, at) => Math.min(m, Math.abs(t - at - 0.06)), 9);
    const dart = Math.floor(t * 1.35 + seed);
    const jitter = (k: number) => (Math.abs(Math.sin(dart * 127.1 + k * 311.7) * 43758.5453) % 1) - 0.5;
    out.push({
      pose: {
        x, hip: s.hip.y + wave(t, 0.4, 3) * 1.6 - sway * 7, lean: s.lean.y + wave(t, 0.45, 9) * 0.12 + Math.max(-600, Math.min(600, speed)) * 0.012,
        chest: s.chest.y + wave(t, 0.4, 4) * 0.012, turn: s.turn.y + wave(t, 0.4, 1) * 0.018,
        tilt: s.tilt.y + wave(t, 0.4, 7) * 0.25 + sway * 1.1, nod: s.nod.y + stress.y * 0.16,
        shrug: s.shrug.y,
        left: [s.lx.y + swing + pull(t, "knockL") * 95, s.ly.y - stress.y * 3],
        right: [s.rx.y - swing - pull(t, "knock") * 95, s.ry.y - stress.y * 4],
        wristL: s.wl.y - s.ly.v * 0.008, wristR: s.wr.y + s.ry.v * 0.008,
      },
      face: {
        ...feel, open: Math.max(0, feel.open) * blink(t, seed) * Math.min(1, 0.12 + shift / 0.09),
        lookX: feel.lookX + jitter(1) * 0.07, lookY: feel.lookY + jitter(2) * 0.04, browY: feel.browY - stress.y * 5,
        sweat: Math.min(1, Math.max(0, feel.sweat)), tears: Math.min(1, Math.max(0, feel.tears)), blush: Math.min(1, Math.max(0, feel.blush)),
        mouth: Math.max(0, feel.mouth),
      },
      handL: left.map((f) => f.y), handR: right.map((f) => f.y),
      hair: Math.max(-5, Math.min(5, hair.y)), bag: Math.max(-14, Math.min(14, bag.y)), hem: Math.max(-7, Math.min(7, hem.y)),
      feet: [foot(0), foot(0.5)], bob: Math.abs(Math.sin((path / (STRIDE * 2)) * 2 * Math.PI)) * 9 * amount + Math.abs(sway) * 10,
      stretch: 1 - s.nod.v * 0.002,
    });
  }
  return out;
}
