import { AbsoluteFill, Audio, Img, Sequence, random, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { LAYOUT } from "./layout";
import { schedule, type Line } from "./timeline";
import type { Box } from "./safe-zone";

export type Sprite = { file: string; width: number; height: number };
export type EpisodeScene = {
  id: string; start: number; end: number; location: string;
  visible: { name: string; expression: string }[];
  lines: Line[]; on_screen_text: string[]; source_on_screen: string; sfx: string[];
};
export type EpisodeProps = {
  draft: boolean;
  narrator: string;
  scenes: EpisodeScene[];
  room: string;
  sprites: Record<string, Sprite>;
  sfx: Record<string, string>;
  music: string;
  hook?: string;
  whoosh?: string;
};

const box = (b: Box): React.CSSProperties => ({ position: "absolute", left: b.x, top: b.y, width: b.width, height: b.height });
const FONT = "'DejaVu Sans', 'Liberation Sans', sans-serif";

// Titik wajah tokoh utama pada gambar kamar (piksel sumber 1152x2048).
const ROOM = { width: 1152, height: 2048, faceX: 570, faceY: 1365 };

const Room = ({ src, progress }: { src: string; progress: number }) => {
  const k = 1.31 + 0.05 * progress;
  return (
    <Img src={staticFile(src)} style={{
      position: "absolute", width: ROOM.width * k, height: ROOM.height * k,
      left: 510 - ROOM.faceX * k, top: 1050 - ROOM.faceY * k,
    }} />
  );
};

const Office = ({ progress }: { progress: number }) => (
  <svg width={1080} height={1920} viewBox="0 0 1080 1920" style={{ transform: `scale(${1 + 0.04 * progress})` }}>
    <rect width="1080" height="1920" fill="#dfe3f2" />
    <polygon points="0,720 640,760 640,1500 0,1640" fill="#bfc6dd" />
    <polygon points="640,760 1080,720 1080,1640 640,1500" fill="#aab3cf" />
    <polygon points="0,1640 640,1500 1080,1640 1080,1920 0,1920" fill="#d8b48c" />
    <rect x="90" y="830" width="230" height="260" fill="#8fc0d8" stroke="#8a6a4a" strokeWidth="16" />
    <polygon points="660,1330 1080,1360 1080,1430 660,1395" fill="#a9774d" />
    <rect x="700" y="1395" width="30" height="230" fill="#8a5f3c" />
    <rect x="820" y="1220" width="170" height="120" fill="#3a3f4b" />
  </svg>
);

// Siluet netral untuk pemeran tanpa sheet resmi: sengaja tidak meniru desain siapa pun.
const Placeholder = ({ name }: { name: string }) => (
  <div style={{ width: 330, textAlign: "center" }}>
    <svg width={330} height={520} viewBox="0 0 330 520">
      <circle cx="165" cy="130" r="115" fill="#6f7487" />
      <polygon points="80,260 250,260 290,520 40,520" fill="#6f7487" />
    </svg>
    <div style={{ font: `700 34px ${FONT}`, color: "#fff", background: "#3d4154", padding: "10px 0", borderRadius: 14, marginTop: -90, position: "relative" }}>
      {name}
      <div style={{ fontSize: 22, fontWeight: 400 }}>sheet belum ada</div>
    </div>
  </div>
);

const Character = ({ sprite, height }: { sprite: Sprite; height: number }) => (
  <Img src={staticFile(sprite.file)} style={{ height, width: (sprite.width / sprite.height) * height }} />
);

const COLORS = ["#ffd84d", "#ff7a90", "#6fe0b7", "#8fb8ff"];
const leadOf = (index: number) => (index === 0 ? 0.7 : 0.1);

// Stiker chat melayang: hanya hiasan, boleh keluar safe zone.
const Stickers = ({ frame, seed }: { frame: number; seed: string }) => (
  <>
    {Array.from({ length: 7 }, (_, i) => {
      const x = i % 2 ? 900 + random(`${seed}x${i}`) * 100 : random(`${seed}x${i}`) * 90;
      const y = 1900 - ((frame * (4 + random(`${seed}s${i}`) * 4) + random(`${seed}y${i}`) * 1900) % 1900);
      return (
        <div key={i} style={{ position: "absolute", left: x, top: y, width: 90, height: 66, borderRadius: 22,
          background: COLORS[i % COLORS.length], transform: `rotate(${Math.sin(frame / 7 + i) * 14}deg)`,
          font: `900 34px ${FONT}`, color: "#1d2033", display: "flex", alignItems: "center", justifyContent: "center" }}>
          {["?!", "free", "...", "wkwk"][i % 4]}
        </div>
      );
    })}
  </>
);

const Burst = ({ age }: { age: number }) => {
  const { fps } = useVideoConfig();
  const pop = spring({ frame: age, fps, config: { damping: 8, stiffness: 220 } });
  return (
    <>
      <svg width={1080} height={800} style={{ position: "absolute", opacity: Math.max(0, 0.7 - age / 40), maskImage: "linear-gradient(#000 70%, transparent)" }}>
        {Array.from({ length: 18 }, (_, i) => (
          <polygon key={i} points="0,-14 900,-60 900,60 0,14" fill={COLORS[i % COLORS.length]} transform={`translate(510 470) rotate(${i * 20 + age * 2})`} />
        ))}
      </svg>
      <div style={{ ...box(LAYOUT.subtitle), display: "flex", alignItems: "center", justifyContent: "center" }}>
        <div style={{ font: `900 104px ${FONT}`, color: "#ffd84d", WebkitTextStroke: "18px #1d2033", paintOrder: "stroke fill",
          transform: `scale(${0.3 + 0.7 * Math.min(pop, 1.08)}) rotate(${-6 + Math.sin(age * 1.4) * 3}deg)`, whiteSpace: "nowrap" }}>
          FREEKITIEW!
        </div>
      </div>
    </>
  );
};

const Scene = ({ scene, index, props }: { scene: EpisodeScene; index: number; props: EpisodeProps }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const duration = scene.end - scene.start;
  const progress = frame / (duration * fps);
  const time = frame / fps;
  const list = schedule(scene.lines, duration, leadOf(index));
  const phrase = list.find((p) => time >= p.from && time < p.to);
  const lineStart = (i: number) => list.find((p) => p.line === i)?.from ?? 0;
  const shoutTimes = scene.lines.flatMap((l, i) => (l.shouts ?? []).map((t) => lineStart(i) + t));
  if (index === 0 && props.hook) shoutTimes.unshift(0);
  const shout = shoutTimes.find((t) => time >= t && time < t + 0.95);
  const shoutAge = shout === undefined ? undefined : frame - Math.round(shout * fps);

  const hero = scene.visible.find((v) => v.name === props.narrator);
  const others = scene.visible.filter((v) => v.name !== props.narrator);
  const atHome = scene.location.startsWith("kamar");
  const sprite = hero ? props.sprites[hero.expression] : undefined;
  const useRoomArt = atHome && hero?.expression === "datar";

  const enter = spring({ frame, fps, config: { damping: 11 } });
  const punch = phrase ? spring({ frame: frame - Math.round(lineStart(phrase.line) * fps), fps, config: { damping: 14, stiffness: 180 } }) : 0;
  const tight = phrase ? phrase.line % 2 === 1 : false;
  const zoom = 1 + (tight ? 0.09 : 0.02) * punch + 0.03 * progress;
  const shake = shoutAge !== undefined && shoutAge < 14 ? Math.sin(shoutAge * 2.7) * (14 - shoutAge) * 1.6 : 0;
  const talking = (name: string) => phrase?.speaker === name;
  const bob = (name: string) => (talking(name) ? -Math.abs(Math.sin(frame / 2.6)) * 26 : Math.sin(frame / 14) * 5);
  const textPop = phrase ? spring({ frame: frame - Math.round(phrase.from * fps), fps, config: { damping: 10, stiffness: 240 } }) : 0;

  return (
    <AbsoluteFill style={{ overflow: "hidden", backgroundColor: "#dfe3f2" }}>
      <AbsoluteFill style={{ transform: `translateX(${shake + (1 - enter) * (index % 2 ? 260 : -260)}px) scale(${zoom})`, transformOrigin: "510px 1050px" }}>
        {useRoomArt ? <Room src={props.room} progress={progress} /> : <Office progress={progress} />}
        <div style={{ position: "absolute", left: 120, right: 180, top: useRoomArt ? 730 : 760, display: "flex",
          justifyContent: useRoomArt ? "flex-start" : "center", whiteSpace: "nowrap", alignItems: "flex-end", gap: 30,
          transform: `scale(${scene.visible.length > 2 ? 0.8 : 1})`, transformOrigin: "top center" }}>
          {!useRoomArt && sprite ? (
            <div style={{ transform: `translateY(${bob(props.narrator)}px)` }}>
              <Character sprite={sprite} height={sprite.height > sprite.width * 1.8 ? 720 : 500} />
            </div>
          ) : null}
          {others.map((o) => (
            <div key={o.name} style={{ transformOrigin: useRoomArt ? "top left" : "bottom center",
              transform: `translateY(${bob(o.name)}px) scale(${(useRoomArt ? 0.62 : 0.9) * (talking(o.name) ? 1.12 : 1)})`,
              filter: talking(o.name) ? "drop-shadow(0 0 18px #ffd84d) brightness(1.15)" : "none" }}>
              <Placeholder name={o.name} />
            </div>
          ))}
        </div>
      </AbsoluteFill>
      <Stickers frame={frame} seed={scene.id} />
      {shoutAge !== undefined ? <Burst age={shoutAge} /> : (
        <div style={{ ...box(LAYOUT.subtitle), display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", textAlign: "center" }}>
          {scene.on_screen_text.map((t) => (
            <div key={t} style={{ font: `900 46px ${FONT}`, color: "#2b2f45", background: "#ffd84d", padding: "6px 22px", borderRadius: 12,
              marginBottom: 18, transform: `rotate(-2deg) scale(${0.96 + 0.04 * Math.sin(frame / 5)})` }}>{t}</div>
          ))}
          {phrase ? (
            <div style={{ transform: `scale(${0.7 + 0.3 * Math.min(textPop, 1.05)})` }}>
              <div style={{ display: "inline-block", font: `900 30px ${FONT}`, color: "#1d2033", background: "#fff", borderRadius: 30, padding: "4px 20px", marginBottom: 10 }}>{phrase.speaker}</div>
              <div style={{ font: `900 62px/1.15 ${FONT}`, color: phrase.speaker === props.narrator ? "#fff" : "#ffe680", WebkitTextStroke: "12px #1d2033", paintOrder: "stroke fill" }}>{phrase.text}</div>
            </div>
          ) : null}
        </div>
      )}
      {scene.source_on_screen ? (
        <div style={{ ...box(LAYOUT.source), font: `700 27px ${FONT}`, color: "#1d2033", background: "#ffffffee", borderRadius: 16,
          display: "flex", alignItems: "center", justifyContent: "center", textAlign: "center", padding: "0 16px", boxSizing: "border-box",
          transform: `translateY(${(1 - enter) * 40}px)` }}>
          Sumber: {scene.source_on_screen}
        </div>
      ) : null}
      {index === 0 && props.hook ? <Audio src={staticFile(props.hook)} /> : null}
      {index > 0 && props.whoosh ? <Audio src={staticFile(props.whoosh)} volume={0.5} /> : null}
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
  const speech = props.scenes.flatMap((scene, i) =>
    schedule(scene.lines, scene.end - scene.start, leadOf(i)).map((p) => [(scene.start + p.from) * fps, (scene.start + p.to) * fps]));
  const hasVo = props.scenes.some((s) => s.lines.some((l) => l.vo));
  return (
    <AbsoluteFill>
      {props.scenes.map((scene, index) => (
        <Sequence key={scene.id} from={Math.round(scene.start * fps)} durationInFrames={Math.round((scene.end - scene.start) * fps)}>
          <Scene scene={scene} index={index} props={props} />
        </Sequence>
      ))}
      <Audio src={staticFile(props.music)} volume={(f) => (hasVo && speech.some(([a, b]) => f >= a - 4 && f <= b + 4) ? 0.12 : 0.4)} />
      <div style={{ ...box(LAYOUT.label), font: `700 24px ${FONT}`, color: "#1d2033", textAlign: "right" }}>
        <span style={{ background: "#ffffffdd", padding: "4px 12px", borderRadius: 8 }}>
          {props.draft ? "DRAF · suara sementara · " : ""}Animasi dibuat dengan AI
        </span>
      </div>
    </AbsoluteFill>
  );
};
