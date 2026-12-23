import { AbsoluteFill, Audio, Easing, Img, interpolate, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { LAYOUT } from "./layout";
import { camera, type CameraMove } from "./motion";
import { Puppet, type Look, type Prop } from "./Puppet";
import { blink, face, mix, type Body } from "./rig";

/** Pose pada satu waktu (detik dari awal video). Nilai yang tidak ditulis ikut pose sebelumnya. */
export type Key = Partial<Body> & { t: number; mood?: string; look?: [number, number] };
export type Actor = { name: string; x: number; top: number; height: number; keys: Key[]; props?: Prop[]; blur?: number };
export type StageShot = {
  start: number; end: number; plate: string; zoom: number; at: [number, number]; blur?: number; tint?: string;
  move: CameraMove; actors: Actor[];
};
export type StageLine = { speaker: string; vo: string; start: number; env: number[]; phrases: { text: string; from: number; to: number; mark?: boolean }[] };
export type StageProps = {
  duration: number; note: string; narrator: string; looks: Record<string, Look>; shots: StageShot[]; lines: StageLine[];
  sfx: { file: string; at: number; volume: number }[]; music: string;
};

const FONT = "'DejaVu Sans', 'Liberation Sans', sans-serif";
const REST: Body = { left: [112, 930], right: [488, 930], turn: 0, tilt: 0, nod: 0, lean: 0 };
const MOVE = 0.34;
const swing = Easing.bezier(0.3, 0, 0.15, 1.18);

const Performer = ({ actor, props }: { actor: Actor; props: StageProps }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const look = props.looks[actor.name];
  let body = { ...REST };
  let feel = face("datar");
  let bodyGoal = body;
  let feelGoal = feel;
  for (const key of actor.keys) {
    if (key.t > t) break;
    const { t: at, mood, look: gaze, ...part } = key;
    body = mix(body, bodyGoal, 1);
    feel = mix(feel, feelGoal, 1);
    bodyGoal = { ...bodyGoal, ...part };
    feelGoal = mood ? face(mood) : feelGoal;
    if (gaze) feelGoal = { ...feelGoal, lookX: gaze[0], lookY: gaze[1] };
    const p = Math.min(1, (t - at) / MOVE);
    // mata dan alis lebih dulu, badan menyusul
    feel = mix(feel, feelGoal, Math.min(1, Easing.out(Easing.cubic)(Math.min(1, p * 1.6))));
    body = mix(body, bodyGoal, swing(p));
  }
  const line = props.lines.find((l) => l.speaker === actor.name && t >= l.start && t < l.start + l.env.length / fps);
  const voice = line ? line.env[Math.floor((t - line.start) * fps)] ?? 0 : 0;
  const talking = line ? 1 : 0;
  const seed = look.seed;
  const drift = (speed: number, k: number) => Math.sin(t * speed + seed * k);
  feel = {
    ...feel,
    open: feel.open * blink(t, seed),
    mouth: talking ? voice : feel.mouth,
    browY: feel.browY - voice * 7,
    lookX: feel.lookX + (drift(0.9, 5) > 0.75 ? 0.14 : 0),
  };
  body = {
    left: [body.left[0] + drift(1.5, 2) * 4, body.left[1] + drift(1.9, 3) * 4 - talking * voice * 12],
    right: [body.right[0] + drift(1.4, 4) * 4, body.right[1] + drift(1.7, 6) * 4 - talking * voice * 16],
    turn: body.turn + drift(0.8, 1) * 0.07,
    tilt: body.tilt + drift(1.1, 7) * 0.7 + talking * Math.sin(t * 5.2) * 1.1,
    nod: body.nod + voice * 0.45,
    lean: body.lean + drift(0.9, 9) * 0.35,
  };
  const width = (actor.height * 600) / 1400;
  return (
    <div style={{ position: "absolute", left: actor.x - width / 2, top: actor.top, width, height: actor.height, filter: actor.blur ? `blur(${actor.blur}px)` : undefined }}>
      <div style={{ position: "absolute", left: "4%", top: "95.5%", width: "92%", height: "6%", borderRadius: "50%", background: "rgba(25,14,8,.5)", filter: "blur(12px)" }} />
      <Puppet look={look} face={feel} body={body} breath={(Math.sin(t * 2.1 + seed) + 1) / 2} props={actor.props} frame={frame} />
    </div>
  );
};

const Plate = ({ file, zoom, at, blur }: { file: string; zoom: number; at: [number, number]; blur?: number }) => (
  <Img src={staticFile(file)} style={{ position: "absolute", left: -54, top: -96, width: 1188, height: 2112, transform: `scale(${zoom})`, transformOrigin: `${at[0]}px ${at[1]}px`, filter: blur ? `blur(${blur}px)` : undefined }} />
);

const ShotLayer = ({ shot, props }: { shot: StageShot; props: StageProps }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const cam = camera(shot.move, (frame / fps - shot.start) / (shot.end - shot.start));
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#1b1714" }}>
      <AbsoluteFill style={{ transform: `translate(${cam.x * 0.5}px, ${cam.y * 0.5}px) scale(${1 + (cam.scale - 1) * (shot.actors.length ? 0.5 : 1)})` }}>
        <Plate file={shot.plate} zoom={shot.zoom} at={shot.at} blur={shot.blur} />
        {/* warna suasana hanya untuk latar: warna karakter terkunci */}
        {shot.tint ? <AbsoluteFill style={{ background: shot.tint, mixBlendMode: "soft-light" }} /> : null}
      </AbsoluteFill>
      <AbsoluteFill style={{ transform: `translate(${cam.x}px, ${cam.y}px) scale(${cam.scale})`, transformOrigin: "510px 850px" }}>
        {shot.actors.map((a) => <Performer key={a.name} actor={a} props={props} />)}
      </AbsoluteFill>
      <AbsoluteFill style={{ background: "radial-gradient(ellipse 90% 75% at 50% 42%, transparent 55%, rgba(12,8,10,.5))" }} />
    </AbsoluteFill>
  );
};

export const Stage = (props: StageProps) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const shot = props.shots.find((s) => t >= s.start && t < s.end) ?? props.shots.at(-1);
  if (!shot) return null;
  const line = props.lines.find((l) => l.phrases.some((p) => t >= p.from && t < p.to));
  const phrase = line?.phrases.find((p) => t >= p.from && t < p.to);
  const { subtitle, label } = LAYOUT;
  return (
    <AbsoluteFill>
      <ShotLayer shot={shot} props={props} />
      {phrase && line ? (
        <div style={{ position: "absolute", left: subtitle.x, top: subtitle.y, width: subtitle.width, height: subtitle.height, display: "flex", flexDirection: "column", justifyContent: "flex-end", alignItems: "center", textAlign: "center" }}>
          <div style={{ font: `900 56px/1.18 ${FONT}`, color: phrase.mark ? "#ffd84d" : "#fff", WebkitTextStroke: "11px #14151f", paintOrder: "stroke fill", maxWidth: 740, transform: `scale(${interpolate(t - phrase.from, [0, 0.12], [0.9, 1], { extrapolateRight: "clamp" })})` }}>{phrase.text}</div>
        </div>
      ) : null}
      <div style={{ position: "absolute", left: label.x, top: label.y, width: label.width, font: `700 22px ${FONT}`, textAlign: "right", color: "#fff" }}>
        <span style={{ background: "rgba(10,10,25,.72)", borderRadius: 8, padding: "4px 12px" }}>{props.note}</span>
      </div>
      {props.lines.map((l) => <Sequence key={l.vo} from={Math.round(l.start * fps)}><Audio src={staticFile(l.vo)} /></Sequence>)}
      {props.sfx.map((s, i) => <Sequence key={i} from={Math.round(s.at * fps)}><Audio src={staticFile(s.file)} volume={s.volume} /></Sequence>)}
      {props.music ? <Audio src={staticFile(props.music)} volume={(f) => {
        const near = Math.min(...props.lines.map((l) => Math.max(l.start - f / fps, f / fps - l.start - l.env.length / fps, 0)), 9);
        return interpolate(near, [0.1, 0.7], [0.09, 0.26], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
      }} /> : null}
    </AbsoluteFill>
  );
};
