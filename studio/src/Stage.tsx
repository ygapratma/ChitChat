import { AbsoluteFill, Audio, Img, interpolate, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { LAYOUT } from "./layout";
import { camera, easeInOut, type CameraMove } from "./motion";
import { simulate, type Key, type State } from "./life";
import { Puppet, type Lips, type Look, type Prop } from "./Puppet";

export type Actor = { name: string; x: number; top: number; height: number; keys: Key[]; props?: Prop[]; blur?: number; /** berdiri di balik pintu */ inside?: boolean; /** duduk menghadap penonton */ sit?: boolean;
  /** tokoh menua: rupa berganti mulai `from`, dan kepala makin menunduk (`droop`) */ ages?: { from: number; look: string; droop?: number }[] };
/** gambar tambahan yang bisa melintas; `clipTop` hanya menampilkan bagian bawahnya (meja di depan tokoh) */
export type Layer = { file: string; box: [number, number, number, number]; shift?: { at: number; seconds: number; from: number; to: number; /** 1 = laju tetap */ power?: number }; streak?: number; front?: boolean; clipTop?: number };
export type StageShot = {
  /** pintu yang membuka: gambar berurutan, dan tepi daun pintu (px layar) untuk tiap gambar */
  door?: { at: number; seconds: number; files: string[]; edges: number[]; box: [number, number, number, number] };
  start: number; end: number; plate: string; zoom: number; at: [number, number]; blur?: number; tint?: string;
  move: CameraMove; /** kamera bebas: skala dan geser dari awal ke akhir shot */ path?: { from: [number, number, number]; to: [number, number, number] }; actors: Actor[];
  layers?: Layer[]; /** latar ikut kamera penuh, supaya tokoh tetap menempel pada kursi */ lock?: boolean; /** uap: x, y */ steam?: [number, number][];
};
export type StageLine = { speaker: string; vo: string; start: number; env: number[]; lips?: Lips[]; phrases: { text: string; from: number; to: number; mark?: boolean }[] };
export type StageProps = {
  duration: number; note: string; /** label di kiri, bila tokoh berdiri di tengah */ noteLeft?: boolean; titleTop?: number; narrator: string; looks: Record<string, Look>; shots: StageShot[]; lines: StageLine[];
  sfx: { file: string; at: number; volume: number }[]; music: string;
  /** musik maju ke depan: dari, sampai, keras */ swell?: [number, number, number];
  titles?: { text: string; from: number; to: number; /** kiri, atas, lebar, ukuran huruf */ box?: [number, number, number, number]; color?: string }[];
  /** kartu penutup bersambung */ next?: { from: number; title: string; text: string };
};

const FONT = "'DejaVu Sans', 'Liberation Sans', sans-serif";

const tracks = new Map<string, State[]>();
/** Gerak dihitung sekali untuk seluruh video, jadi tetap menyambung saat kamera berpindah. */
const trackOf = (actor: Actor, props: StageProps, fps: number): State[] => {
  const id = JSON.stringify([actor.name, actor.keys]);
  let track = tracks.get(id);
  if (!track) {
    const own = props.lines.filter((l) => l.speaker === actor.name);
    const voice = (t: number) => { const l = own.find((o) => t >= o.start && t < o.start + o.env.length / fps); return l ? l.env[Math.floor((t - l.start) * fps)] ?? 0 : 0; };
    track = simulate(actor.keys, props.duration + 0.1, fps, props.looks[actor.name].seed, voice);
    tracks.set(id, track);
  }
  return track;
};

const Performer = ({ actor, props }: { actor: Actor; props: StageProps }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const age = actor.ages?.filter((a) => t >= a.from).at(-1);
  const look = props.looks[age?.look ?? actor.name];
  const track = trackOf(actor, props, fps);
  const raw = track[Math.min(frame, track.length - 1)];
  const droop = age?.droop ?? 0;
  const state = droop ? { ...raw, pose: { ...raw.pose, nod: raw.pose.nod + droop, shrug: raw.pose.shrug - droop * 0.6 } } : raw;
  const line = props.lines.find((l) => l.speaker === actor.name && t >= l.start - 0.07 && t < l.start + l.env.length / fps);
  const lips = line?.lips?.[Math.max(0, Math.min(line.lips.length - 1, Math.round((t - line.start) * fps) + 2))];
  const width = (actor.height * 600) / 1400;
  const x = actor.x + (state.pose.x * width) / 600;
  return (
    <div style={{ position: "absolute", left: x - width / 2, top: actor.top, width, height: actor.height, filter: actor.blur ? `blur(${actor.blur}px)` : undefined }}>
      <div style={{ position: "absolute", left: "4%", top: "95.5%", display: actor.sit ? "none" : undefined, width: "92%", height: "6%", borderRadius: "50%", background: "rgba(25,14,8,.5)", filter: "blur(12px)" }} />
      <Puppet look={look} state={state} lips={lips} breath={(Math.sin(t * 1.7 + look.seed) + 1) / 3} props={actor.props} frame={frame} sit={actor.sit} />
    </div>
  );
};

const Plate = ({ file, zoom, at, blur }: { file: string; zoom: number; at: [number, number]; blur?: number }) => (
  <Img src={staticFile(file)} style={{ position: "absolute", left: -54, top: -96, width: 1188, height: 2112, transform: `scale(${zoom})`, transformOrigin: `${at[0]}px ${at[1]}px`, filter: blur ? `blur(${blur}px)` : undefined }} />
);

/** Kendaraan berangkat: pelan dulu, lalu melaju. */
const LayerView = ({ layer }: { layer: Layer }) => {
  const { fps } = useVideoConfig();
  const t = useCurrentFrame() / fps;
  const [x, y, width, height] = layer.box;
  const s = layer.shift;
  const go = (at: number) => { const p = s ? Math.max(0, Math.min(1, (at - s.at) / s.seconds)) : 0; return s ? s.from + (s.to - s.from) * p ** (s.power ?? 1.6) : 0; };
  const speed = Math.abs(go(t) - go(t - 1 / fps));
  const blur = Math.min(40, speed * (layer.streak ?? 0));
  const id = `lapis-${layer.file.replace(/[^a-z0-9]/gi, "")}`;
  return (
    <svg style={{ position: "absolute", inset: 0, overflow: "visible" }} width={1080} height={1920}>
      <filter id={id} x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation={`${blur} 0`} /></filter>
      <image href={staticFile(layer.file)} x={x + go(t)} y={y} width={width} height={height} preserveAspectRatio="none" filter={blur > 0.5 ? `url(#${id})` : undefined}
        style={layer.clipTop === undefined ? undefined : { clipPath: `inset(${layer.clipTop}px 0 0 0)` }} />
    </svg>
  );
};

const Steam = ({ x, y }: { x: number; y: number }) => {
  const { fps } = useVideoConfig();
  const t = useCurrentFrame() / fps;
  return <>{[0, 1, 2].map((i) => {
    const p = (t * 0.32 + i / 3) % 1;
    return <div key={i} style={{ position: "absolute", left: x - 16 + Math.sin(p * 5 + i * 2) * 12, top: y - p * 150, width: 32, height: 70, borderRadius: "50%", background: "#fff", opacity: Math.sin(p * Math.PI) * 0.2, filter: "blur(13px)" }} />;
  })}</>;
};

const ShotLayer = ({ shot, props }: { shot: StageShot; props: StageProps }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const p = (t - shot.start) / (shot.end - shot.start);
  const e = easeInOut(p);
  const base = shot.path ? { scale: 0, x: 0, y: 0 } : camera(shot.move, p);
  if (shot.path) {
    const [a, b] = [shot.path.from, shot.path.to];
    [base.scale, base.x, base.y] = [0, 1, 2].map((i) => a[i] + (b[i] - a[i]) * e);
  }
  const cam = base;
  const door = shot.door;
  const step = door ? Math.max(0, Math.min(door.files.length - 1, Math.floor(easeInOut(Math.max(0, Math.min(1, (t - door.at) / door.seconds))) * (door.files.length - 1) + 0.5))) : 0;
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#1b1714" }}>
      <AbsoluteFill style={shot.lock ? { transform: `translate(${cam.x}px, ${cam.y}px) scale(${cam.scale})`, transformOrigin: "510px 850px" }
        : { transform: `translate(${cam.x * 0.5}px, ${cam.y * 0.5}px) scale(${1 + (cam.scale - 1) * (shot.actors.length ? 0.5 : 1)})` }}>
        <Plate file={door ? door.files[step] : shot.plate} zoom={shot.zoom} at={shot.at} blur={shot.blur} />
        {/* warna suasana hanya untuk latar: warna karakter terkunci */}
        {shot.tint ? <AbsoluteFill style={{ background: shot.tint, mixBlendMode: "soft-light" }} /> : null}
      </AbsoluteFill>
      <AbsoluteFill style={{ transform: `translate(${cam.x}px, ${cam.y}px) scale(${cam.scale})`, transformOrigin: "510px 850px" }}>
        {shot.layers?.filter((l) => !l.front).map((l, i) => <LayerView key={i} layer={l} />)}
        {shot.actors.map((a) => {
          if (!a.inside || !door) return <Performer key={a.name} actor={a} props={props} />;
          const [top, right, bottom] = [door.box[1], door.box[2], door.box[3]];
          return (
            <AbsoluteFill key={a.name} style={{ clipPath: `polygon(${door.edges[step]}px ${top}px, ${right}px ${top}px, ${right}px ${bottom}px, ${door.edges[step]}px ${bottom}px)` }}>
              <Performer actor={a} props={props} />
            </AbsoluteFill>
          );
        })}
        {shot.layers?.filter((l) => l.front).map((l, i) => <LayerView key={i} layer={l} />)}
        {shot.steam?.map(([x, y], i) => <Steam key={i} x={x} y={y} />)}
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
      <div style={{ position: "absolute", left: label.x, top: label.y, width: label.width, font: `700 22px ${FONT}`, textAlign: props.noteLeft ? "left" : "right", color: "#fff" }}>
        <span style={{ background: "rgba(10,10,25,.72)", borderRadius: 8, padding: "4px 12px" }}>{props.note}</span>
      </div>
      {props.titles?.filter((x) => t >= x.from && t < x.to).map((x) => (
        <div key={x.text} style={{ position: "absolute", left: x.box?.[0] ?? 120, top: x.box?.[1] ?? props.titleTop ?? 318, width: x.box?.[2] ?? 780, textAlign: "center", transform: `scale(${interpolate(t - x.from, [0, 0.14], [0.94, 1], { extrapolateRight: "clamp" })})` }}>
          <span style={{ display: "inline-block", background: x.color ?? "#fff", color: "#14151f", borderRadius: 18, padding: "12px 24px", whiteSpace: "nowrap", font: `900 ${x.box?.[3] ?? 39}px/1.2 ${FONT}` }}>{x.text}</span>
        </div>
      ))}
      {props.next && t >= props.next.from ? (
        <AbsoluteFill style={{ background: `rgba(10,9,16,${interpolate(t - props.next.from, [0, 0.35], [0, 0.72], { extrapolateRight: "clamp" })})`, alignItems: "center" }}>
          <div style={{ position: "absolute", top: 700, left: 120, width: 780, textAlign: "center", color: "#fff", opacity: interpolate(t - props.next.from, [0.1, 0.4], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) }}>
            <div style={{ font: `900 76px/1.2 ${FONT}`, letterSpacing: 3, color: "#ffd84d" }}>{props.next.title}</div>
            <div style={{ font: `700 42px/1.4 ${FONT}`, marginTop: 14 }}>{props.next.text}</div>
          </div>
        </AbsoluteFill>
      ) : null}
      {props.lines.map((l) => <Sequence key={l.vo} from={Math.round(l.start * fps)}><Audio src={staticFile(l.vo)} /></Sequence>)}
      {props.sfx.map((s, i) => <Sequence key={i} from={Math.round(s.at * fps)}><Audio src={staticFile(s.file)} volume={s.volume} /></Sequence>)}
      {props.music ? <Audio src={staticFile(props.music)} volume={(f) => {
        const near = Math.min(...props.lines.map((l) => Math.max(l.start - f / fps, f / fps - l.start - l.env.length / fps, 0)), 9);
        const [from, to, loud] = props.swell ?? [9e9, 9e9 + 1, 0];
        const lift = interpolate(f / fps, [from - 0.08, from, to, to + 0.8], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
        const base = interpolate(near, [0.1, 0.7], [0.09, 0.26], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
        return base + (loud - base) * lift;
      }} /> : null}
    </AbsoluteFill>
  );
};
