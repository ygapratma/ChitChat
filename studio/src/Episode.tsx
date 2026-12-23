import { AbsoluteFill, Audio, Img, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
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

const Scene = ({ scene, props }: { scene: EpisodeScene; props: EpisodeProps }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const duration = scene.end - scene.start;
  const progress = frame / (duration * fps);
  const time = frame / fps;
  const list = schedule(scene.lines, duration);
  const phrase = list.find((p) => time >= p.from && time < p.to) ?? list.at(-1);
  const hero = scene.visible.find((v) => v.name === props.narrator);
  const others = scene.visible.filter((v) => v.name !== props.narrator);
  const atHome = scene.location.startsWith("kamar");
  const sprite = hero ? props.sprites[hero.expression] : undefined;
  const useRoomArt = atHome && hero?.expression === "datar";
  const enter = interpolate(frame, [0, 8], [60, 0], { extrapolateRight: "clamp" });

  return (
    <AbsoluteFill style={{ overflow: "hidden", backgroundColor: "#dfe3f2" }}>
      {useRoomArt ? <Room src={props.room} progress={progress} /> : <Office progress={progress} />}
      {/* Gambar kamar sudah memuat Gion; pemeran lain masuk di sisi kiri atas tempat tidur. */}
      <div style={{ position: "absolute", left: 120, right: 180, top: useRoomArt ? 730 : 760, display: "flex",
        justifyContent: useRoomArt ? "flex-start" : "center", whiteSpace: "nowrap", alignItems: "flex-end", gap: 30, transform: `translateY(${enter}px) scale(${scene.visible.length > 2 ? 0.8 : 1})`, transformOrigin: "top center" }}>
        {!useRoomArt && sprite ? <Character sprite={sprite} height={sprite.height > sprite.width * 1.8 ? 720 : 500} /> : null}
        {others.map((o) => (
          <div key={o.name} style={{ transform: useRoomArt ? "scale(0.62)" : "scale(0.9)", transformOrigin: useRoomArt ? "top left" : "bottom center" }}>
            <Placeholder name={o.name} />
          </div>
        ))}
      </div>
      <div style={{ ...box(LAYOUT.subtitle), display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", textAlign: "center" }}>
        {scene.on_screen_text.map((t) => (
          <div key={t} style={{ font: `900 46px ${FONT}`, color: "#2b2f45", background: "#ffd84d", padding: "6px 22px", borderRadius: 12, marginBottom: 18 }}>{t}</div>
        ))}
        {phrase ? (
          <>
            <div style={{ font: `700 30px ${FONT}`, color: "#2b2f45", marginBottom: 8 }}>{phrase.speaker}</div>
            <div style={{ font: `900 62px/1.15 ${FONT}`, color: "#fff", WebkitTextStroke: "12px #1d2033", paintOrder: "stroke fill" }}>{phrase.text}</div>
          </>
        ) : null}
      </div>
      {scene.source_on_screen ? (
        <div style={{ ...box(LAYOUT.source), font: `700 27px ${FONT}`, color: "#1d2033", background: "#ffffffee", borderRadius: 16,
          display: "flex", alignItems: "center", justifyContent: "center", textAlign: "center", padding: "0 16px", boxSizing: "border-box" }}>
          Sumber: {scene.source_on_screen}
        </div>
      ) : null}
      {scene.sfx.map((name, i) => props.sfx[name] ? (
        <Sequence key={name} from={Math.round((i * duration * fps) / scene.sfx.length)}><Audio src={staticFile(props.sfx[name])} volume={0.7} /></Sequence>
      ) : null)}
      {scene.lines.map((line, i) => {
        if (!line.vo) return null;
        const first = list.find((p) => p.speaker === line.speaker && line.text.startsWith(p.text));
        return <Sequence key={i} from={Math.round((first?.from ?? 0) * fps)}><Audio src={staticFile(line.vo)} /></Sequence>;
      })}
    </AbsoluteFill>
  );
};

export const Episode = (props: EpisodeProps) => {
  const { fps } = useVideoConfig();
  const hasVo = props.scenes.some((s) => s.lines.some((l) => l.vo));
  return (
    <AbsoluteFill>
      {props.scenes.map((scene) => (
        <Sequence key={scene.id} from={Math.round(scene.start * fps)} durationInFrames={Math.round((scene.end - scene.start) * fps)}>
          <Scene scene={scene} props={props} />
        </Sequence>
      ))}
      <Audio src={staticFile(props.music)} volume={hasVo ? 0.15 : 0.5} />
      <div style={{ ...box(LAYOUT.label), font: `700 24px ${FONT}`, color: "#1d2033", textAlign: "right" }}>
        <span style={{ background: "#ffffffdd", padding: "4px 12px", borderRadius: 8 }}>
          {props.draft ? "DRAF · tanpa VO final · " : ""}Animasi dibuat dengan AI
        </span>
      </div>
    </AbsoluteFill>
  );
};
