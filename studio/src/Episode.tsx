import { AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { InsertShot, type Insert } from "./inserts";
import { LAYOUT } from "./layout";
import { breathe, camera, shotCuts, type CameraMove } from "./motion";
import type { Box } from "./safe-zone";
import { Back, Front, type Place } from "./sets";
import { schedule, type Line } from "./timeline";

export type Sprite = { file: string; width: number; height: number };
export type Shot = { size: "lebar" | "medium" | "dekat" | "insert"; pose?: string; move: CameraMove; insert?: Insert; whip?: boolean; on?: [number, number]; who?: string; label?: string; sfx?: string };
export type EpisodeScene = {
  id: string; start: number; end: number; location: string;
  visible: { name: string; expression: string }[];
  lines: Line[]; source_on_screen: string; sfx: string[];
  grade: "malam" | "lembur" | "terang" | "drama";
  shots: Shot[];
  clip?: { file: string; at: number; seconds: number; width: number; height: number; label: string };
};
export type EpisodeProps = {
  draft: boolean;
  narrator: string;
  scenes: EpisodeScene[];
  sprites: Record<string, Sprite>;
  highlight: string[];
  sfx: Record<string, string>;
  music: string;
  hook?: string;
};

const FONT = "'DejaVu Sans', 'Liberation Sans', sans-serif";
const box = (b: Box): React.CSSProperties => ({ position: "absolute", left: b.x, top: b.y, width: b.width, height: b.height });
const GRADE = { malam: "#8d97d6", lembur: "#f0a878", terang: "#ffffff", drama: "#e8906a" };
const leadOf = (index: number) => (index === 0 ? 0.4 : 0.1);

const Figure = ({ sprite, height, centerX, top, scaleY }: { sprite: Sprite; height: number; centerX: number; top: number; scaleY: number }) => {
  const width = (sprite.width / sprite.height) * height;
  return (
    <>
      <div style={{ position: "absolute", left: centerX - width * 0.4, top: top + height - 30, width: width * 0.8, height: 46, borderRadius: "50%", background: "rgba(40,20,10,.28)", filter: "blur(9px)" }} />
      <Img src={staticFile(sprite.file)} style={{ position: "absolute", left: centerX - width / 2, top, width, height, transform: `scaleY(${scaleY})`, transformOrigin: "bottom center" }} />
    </>
  );
};

// Pemeran tanpa sheet resmi tetap siluet netral.
const Silhouette = ({ name, centerX, scale, lift, top }: { name: string; centerX: number; scale: number; lift: number; top?: number }) => (
  <div style={{ position: "absolute", left: centerX - 150, top: (top ?? 1420 - 620 * scale) - lift, width: 300, transform: `scale(${scale})`, transformOrigin: "top center", textAlign: "center" }}>
    <svg width={300} height={620} viewBox="0 0 300 620">
      <ellipse cx="150" cy="600" rx="120" ry="18" fill="rgba(40,20,10,.25)" />
      <circle cx="150" cy="150" r="125" fill="#6f7487" />
      <polygon points="75,290 225,290 262,590 38,590" fill="#6f7487" />
    </svg>
    {top !== undefined ? null : <div style={{ position: "absolute", left: 30, right: 30, top: 440, font: `700 30px ${FONT}`, color: "#fff", background: "#3d4154", borderRadius: 12, padding: "8px 0" }}>{name}</div>}
  </div>
);

const ShotView = ({ scene, shot, props, from, length, speaker }: { scene: EpisodeScene; shot: Shot; props: EpisodeProps; from: number; length: number; speaker?: string }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const local = frame - from;
  const t = local / length;
  const cam = camera(shot.move, t);
  const place: Place = scene.location.startsWith("kamar") ? "kamar" : scene.location.startsWith("teras") ? "teras" : "kantor";
  const hero = scene.visible.find((v) => v.name === props.narrator);
  const others = scene.visible.filter((v) => v.name !== props.narrator);
  const sprite = props.sprites[shot.pose ?? hero?.expression ?? "datar"];
  const seconds = frame / fps;
  const alive = breathe(seconds) * (1 + (speaker === props.narrator ? 0.006 * Math.sin(seconds * 9) : 0));
  const whip = shot.whip ? (1 - spring({ frame: local, fps, config: { damping: 18, stiffness: 160 } })) : 0;
  const close = shot.size === "dekat";
  const bust = sprite && sprite.height < sprite.width * 1.8;

  return (
    <AbsoluteFill style={{ transform: `translateX(${whip * 700}px)`, filter: whip > 0.05 ? `blur(${whip * 18}px)` : undefined }}>
      {/* latar bergerak lebih sedikit daripada karakter (parallax) */}
      <AbsoluteFill style={{ transform: `translate(${cam.x * 0.4}px, ${cam.y * 0.4}px) scale(${(1 + (cam.scale - 1) * 0.5) * (close ? 1.5 : shot.size === "medium" ? 1.22 : 1)})`,
        transformOrigin: "510px 900px", filter: close || shot.size === "insert" ? "blur(9px)" : undefined }}>
        <Back place={place} frame={frame} />
        <AbsoluteFill style={{ background: GRADE[scene.grade], mixBlendMode: "multiply", opacity: 0.55 }} />
      </AbsoluteFill>
      <AbsoluteFill style={{ transform: `translate(${cam.x}px, ${cam.y}px) scale(${cam.scale})`, transformOrigin: "510px 850px" }}>
        {shot.size === "insert" && shot.insert ? <InsertShot insert={shot.insert} /> : null}
        {shot.size === "lebar" && sprite ? (
          <>
            <Figure sprite={sprite} height={bust ? 520 : 740} centerX={others.length ? 290 : 510} top={bust ? 800 : 690} scaleY={alive} />
            {others.map((o, i) => (
              <Silhouette key={o.name} name={o.name} scale={others.length > 1 ? 0.8 : 1} centerX={others.length > 1 ? 580 + i * 250 : 700}
                lift={speaker === o.name ? 10 + 8 * Math.sin(seconds * 9) : 0} />
            ))}
          </>
        ) : null}
        {shot.size === "medium" && sprite ? <Figure sprite={sprite} height={bust ? 960 : 1380} centerX={510} top={bust ? 420 : 430} scaleY={alive} /> : null}
        {close && shot.who ? <Silhouette name={shot.who} centerX={510} scale={1.75} top={400} lift={speaker === shot.who ? 8 + 8 * Math.sin(seconds * 9) : 0} /> : null}
        {close && !shot.who && sprite ? <Figure sprite={sprite} height={bust ? 1220 : 2300} centerX={510} top={bust ? 150 : 190} scaleY={alive} /> : null}
        {close && !shot.who && sprite && bust ? (
          <div style={{ position: "absolute", left: -80, right: -80, top: 1320, bottom: -80, borderTop: "22px solid #7a4e32",
            background: place === "kamar" ? "#6f86a8" : place === "teras" ? "#8a5f3c" : "#a9774d" }} />
        ) : null}
      </AbsoluteFill>
      {shot.size === "lebar" ? <AbsoluteFill style={{ transform: `translateX(${cam.x * 1.8}px)` }}><Front place={place} /></AbsoluteFill> : null}
    </AbsoluteFill>
  );
};

// Cuplikan tren ditampilkan apa adanya (tidak diubah), berlabel.
const ClipCard = ({ clip }: { clip: NonNullable<EpisodeScene["clip"]> }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = spring({ frame, fps, config: { damping: 14 } });
  const width = 750;
  const height = (clip.height / clip.width) * width;
  return (
    <AbsoluteFill style={{ background: "rgba(10,10,25,.82)" }}>
      <div style={{ position: "absolute", left: 510 - width / 2, top: 380, width, transform: `scale(${0.85 + 0.15 * pop})` }}>
        <OffthreadVideo src={staticFile(clip.file)} style={{ width, height, borderRadius: 28, border: "8px solid #fff", boxSizing: "border-box", objectFit: "cover" }} />
        <div style={{ marginTop: 14, textAlign: "center", font: `700 26px ${FONT}`, color: "#fff" }}>{clip.label}</div>
      </div>
    </AbsoluteFill>
  );
};

const Scene = ({ scene, index, props }: { scene: EpisodeScene; index: number; props: EpisodeProps }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const duration = scene.end - scene.start;
  const time = frame / fps;
  const list = schedule(scene.lines, duration, leadOf(index));
  const phrase = list.find((p) => time >= p.from && time < p.to);
  const lineStart = (i: number) => list.find((p) => p.line === i)?.from ?? 0;

  // Hard cut di batas frasa; daftar shot episode dipakai berurutan.
  // Shot dengan `on` terkunci ke baris dan frasanya, supaya lelucon jatuh tepat.
  const pinned = scene.shots.every((s) => s.on);
  const startOf = ([line, part]: [number, number]) => {
    const own = list.filter((p) => p.line === line);
    return part < 0 ? (own.at(-1)?.to ?? 0) + 0.15 : Math.max(0, (own[part] ?? own[0])?.from - 0.08);
  };
  const cuts = pinned
    ? [0, ...scene.shots.slice(1).map((s) => startOf(s.on!)), duration]
    : [0, ...shotCuts(list.map((p) => p.from), duration), duration];
  const current = Math.max(0, cuts.findIndex((c, i) => time >= c && time < (cuts[i + 1] ?? Infinity)));
  const shot = scene.shots[Math.min(current, scene.shots.length - 1)];
  const from = Math.round(cuts[current] * fps);
  const length = Math.max(1, Math.round((cuts[current + 1] - cuts[current]) * fps));
  const marked = phrase && props.highlight.some((h) => phrase.text.toLowerCase().includes(h.toLowerCase()));

  return (
    <AbsoluteFill style={{ overflow: "hidden", backgroundColor: "#1d2033" }}>
      <ShotView scene={scene} shot={shot} props={props} from={from} length={length} speaker={phrase?.speaker} />
      {/* warna karakter terkunci: di atas seluruh frame hanya vinyet tipis */}
      <AbsoluteFill style={{ background: "radial-gradient(ellipse 85% 70% at 50% 45%, transparent 55%, rgba(10,8,25,.45))" }} />
      {shot.label ? (
        <div style={{ position: "absolute", left: 120, width: 780, top: 322, textAlign: "center", transform: `scale(${spring({ frame: frame - from, fps, config: { damping: 13 } })}) rotate(-2deg)` }}>
          <span style={{ font: `900 68px ${FONT}`, color: "#fff8e6", background: "#c8321f", padding: "10px 30px", borderRadius: 10 }}>{shot.label}</span>
        </div>
      ) : null}
      {phrase ? (
        <div style={{ ...box(LAYOUT.subtitle), display: "flex", flexDirection: "column", justifyContent: "flex-end", alignItems: "center", textAlign: "center" }}>
          {phrase.speaker !== props.narrator ? (
            <div style={{ font: `900 26px ${FONT}`, color: "#1d2033", background: "#ffffffe6", borderRadius: 20, padding: "2px 16px", marginBottom: 10 }}>{phrase.speaker}</div>
          ) : null}
          <div style={{ font: `900 54px/1.18 ${FONT}`, color: marked ? "#ffd84d" : "#fff", WebkitTextStroke: "10px #14151f", paintOrder: "stroke fill", maxWidth: 700 }}>{phrase.text}</div>
        </div>
      ) : null}
      {scene.clip ? (
        <Sequence from={Math.round(scene.clip.at * fps)} durationInFrames={Math.round(scene.clip.seconds * fps)}>
          <ClipCard clip={scene.clip} />
        </Sequence>
      ) : null}
      {scene.source_on_screen ? (
        <div style={{ ...box(LAYOUT.source), font: `700 24px ${FONT}`, color: "#1d2033", background: "#ffffffdd", borderRadius: 14,
          display: "flex", alignItems: "center", justifyContent: "center", textAlign: "center", padding: "0 16px", boxSizing: "border-box" }}>
          Sumber: {scene.source_on_screen}
        </div>
      ) : null}
      {index === 0 && props.hook ? <Audio src={staticFile(props.hook)} /> : null}
      {scene.shots.map((s, i) => s.sfx && props.sfx[s.sfx] && cuts[i] !== undefined ? (
        <Sequence key={`shot-${i}`} from={Math.round(cuts[i] * fps)}><Audio src={staticFile(props.sfx[s.sfx])} volume={0.9} /></Sequence>
      ) : null)}
      {scene.sfx.map((name, i) => props.sfx[name] ? (
        <Sequence key={name} from={Math.round((i * duration * fps) / scene.sfx.length)}><Audio src={staticFile(props.sfx[name])} volume={0.45} /></Sequence>
      ) : null)}
      {scene.lines.map((line, i) => line.vo ? (
        <Sequence key={i} from={Math.round(lineStart(i) * fps)}><Audio src={staticFile(line.vo)} /></Sequence>
      ) : null)}
    </AbsoluteFill>
  );
};

export const Episode = (props: EpisodeProps) => {
  const { fps } = useVideoConfig();
  const speech = props.scenes.flatMap((scene, i) => [
    ...schedule(scene.lines, scene.end - scene.start, leadOf(i)).map((p) => [(scene.start + p.from) * fps, (scene.start + p.to) * fps]),
    ...(scene.clip ? [[(scene.start + scene.clip.at) * fps, (scene.start + scene.clip.at + scene.clip.seconds) * fps]] : []),
  ]);
  const hasVo = props.scenes.some((s) => s.lines.some((l) => l.vo));
  return (
    <AbsoluteFill>
      {props.scenes.map((scene, index) => (
        <Sequence key={scene.id} from={Math.round(scene.start * fps)} durationInFrames={Math.round((scene.end - scene.start) * fps)}>
          <Scene scene={scene} index={index} props={props} />
        </Sequence>
      ))}
      <Audio src={staticFile(props.music)} volume={(f) => (hasVo && speech.some(([a, b]) => f >= a - 4 && f <= b + 4) ? 0.1 : 0.3)} />
      <div style={{ ...box(LAYOUT.label), font: `700 22px ${FONT}`, textAlign: "right", color: "#fff" }}>
        <span style={{ background: "rgba(10,10,25,.72)", borderRadius: 8, padding: "4px 12px" }}>
          {props.draft ? "DRAF · suara sementara · " : ""}Animasi dibuat dengan AI
        </span>
      </div>
    </AbsoluteFill>
  );
};
