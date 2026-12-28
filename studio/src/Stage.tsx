import { AbsoluteFill, Audio, Img, interpolate, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { LAYOUT } from "./layout";
import { camera, easeInOut, type CameraMove } from "./motion";
import { simulate, type Key, type State } from "./life";
import { Puppet, type Lips, type Look, type Prop } from "./Puppet";

export type Actor = { name: string; x: number; top: number; height: number; keys: Key[]; props?: Prop[]; blur?: number; /** tetap kering walau adegannya basah */ dry?: boolean; /** ikut bergeser bersama `pan`: 1 = menempel pada latar, 2 = dua kali lebih dekat ke kamera */ depth?: number; /** berdiri di balik pintu */ inside?: boolean; /** duduk menghadap penonton */ sit?: boolean;
  /** tokoh menua: rupa berganti mulai `from`, dan kepala makin menunduk (`droop`) */ ages?: { from: number; look: string; droop?: number }[] };
/** gambar tambahan yang bisa melintas; `clipTop` hanya menampilkan bagian bawahnya (meja di depan tokoh) */
export type Layer = { file: string; box: [number, number, number, number]; shift?: { at: number; seconds: number; from: number; to: number; /** 1 = laju tetap */ power?: number }; streak?: number; front?: boolean; clipTop?: number; /** ikut `pan`, lihat Actor */ depth?: number; blur?: number };
/** Layar HP penuh. Pesan muncul pada `at`; `ticks` 1 = terkirim saja, 2 = diterima; `typing` = sedang diketik sampai `at`. */
export type Chat = { name: string; day: string; items: { text: string; me: boolean; at: number; time: string; ticks?: 1 | 2; typing?: number; day?: string }[]; focus?: { at: number; seconds: number; zoom: number; origin: [number, number] } };
export type StageShot = {
  /** pintu yang membuka: gambar berurutan, dan tepi daun pintu (px layar) untuk tiap gambar */
  door?: { at: number; seconds: number; files: string[]; edges: number[]; box: [number, number, number, number] };
  start: number; end: number; plate: string; zoom: number; /** skala latar di akhir shot; mengecil = tokoh berjalan ke arah kamera */ zoomTo?: number; at: [number, number]; blur?: number; tint?: string;
  move: CameraMove; /** kamera bebas: skala dan geser dari awal ke akhir shot */ path?: { from: [number, number, number]; to: [number, number, number] }; actors: Actor[];
  layers?: Layer[]; /** latar ikut kamera penuh, supaya tokoh tetap menempel pada kursi */ lock?: boolean; /** uap: x, y */ steam?: [number, number][];
  /** hujan di depan tokoh, 0..1 */ rain?: number; /** percikan hujan di tanah: atas, bawah (px) */ splash?: [number, number];
  /** cahaya malam pada tokoh: warna bayangan (pengali 0..1), cahaya tepi dan arahnya; `wet` 0..1 = kuyup */ night?: Night; /** tokoh tampak sebagai pantulan di air: riak mengeras di sekitar detik ini */ ripple?: number[]; chat?: Chat;
};
export type Night = { shade: [number, number, number]; rim: string; /** arah datang cahaya tepi */ from: [number, number]; wet?: number; /** pantulan di lantai basah, 0..1 */ mirror?: number };
export type StageLine = { speaker: string; vo: string; start: number; env: number[]; lips?: Lips[]; phrases: { text: string; from: number; to: number; mark?: boolean; /** turunkan teks sekian px, supaya tangan tetap terlihat */ down?: number }[] };
type Rgba = [number, number, number, number];
/** Warna adegan mengikuti emosi. Berlaku mulai `at`, berubah selama `seconds` dari nada sebelumnya. */
export type Grade = { at: number; seconds: number; sat: number; bright: number; top: Rgba; bottom: Rgba; /** cahaya: x, y, jari-jari */ glow: [number, number, number]; light: Rgba; /** tepi gelap 0..1 */ edge: number };
export type StageProps = {
  grades?: Grade[]; /** geser latar menyamping (px) untuk tiap frame; kamera mengikuti tokoh yang berjalan */ pan?: number[];
  duration: number; note: string; /** label di kiri, bila tokoh berdiri di tengah */ noteLeft?: boolean; titleTop?: number; /** meredup ke hitam mulai detik ini */ fadeFrom?: number; narrator: string; looks: Record<string, Look>; shots: StageShot[]; lines: StageLine[];
  sfx: { file: string; at: number; volume: number }[]; music: string;
  /** musik maju ke depan: dari, sampai, keras */ swell?: [number, number, number];
  titles?: { text: string; from: number; to: number; /** kiri, atas, lebar, ukuran huruf */ box?: [number, number, number, number]; color?: string }[];
  /** kartu penutup bersambung */ next?: { from: number; title: string; text: string };
};

const FONT = "'DejaVu Sans', 'Liberation Sans', sans-serif";

const panAt = (pan: number[] | undefined, frame: number, depth = 0) => (pan?.length ? pan[Math.min(frame, pan.length - 1)] * depth : 0);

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

/** Tokoh ikut cahaya malam: badan digelapkan ke warna malam, tepi menangkap lampu, dan bila basah muncul kilap air. */
const NightFilter = ({ id, night }: { id: string; night: Night }) => {
  const { fps } = useVideoConfig();
  const t = useCurrentFrame() / fps;
  const [r, g, b] = night.shade;
  const [dx, dy] = night.from;
  const wet = night.wet ?? 0;
  return (
    <svg width="0" height="0" style={{ position: "absolute" }}>
      <filter id={id} x="-15%" y="-5%" width="130%" height="110%" colorInterpolationFilters="sRGB">
        <feColorMatrix in="SourceGraphic" type="matrix" values={`${r} 0 0 0 0 0 ${g} 0 0 0 0 0 ${b} 0 0 0 0 0 1 0`} result="gelap" />
        <feOffset in="SourceAlpha" dx={-dx * 11} dy={-dy * 11} result="geser" />
        <feComposite in="SourceAlpha" in2="geser" operator="out" result="tepi" />
        <feGaussianBlur in="tepi" stdDeviation="5" result="lembut" />
        <feFlood floodColor={night.rim} />
        <feComposite in2="lembut" operator="in" />
        <feComposite in2="SourceAlpha" operator="in" result="cahaya" />
        {wet > 0 ? <>
          <feTurbulence type="fractalNoise" baseFrequency="0.13 0.02" numOctaves={2} seed={4} result="air" />
          <feOffset in="air" dy={(t * 26) % 400} result="alir" />
          <feColorMatrix in="alir" type="matrix" values={`0 0 0 0 0.80 0 0 0 0 0.90 0 0 0 0 1 11 0 0 0 -7.1`} result="kilap" />
          <feComposite in="kilap" in2="SourceAlpha" operator="in" />
          <feComponentTransfer result="basah"><feFuncA type="linear" slope={0.3 * wet} /></feComponentTransfer>
        </> : null}
        <feMerge>
          <feMergeNode in="gelap" />
          {wet > 0 ? <feMergeNode in="basah" /> : null}
          <feMergeNode in="cahaya" />
        </feMerge>
      </filter>
    </svg>
  );
};

/** pantulan di genangan: gambar bergelombang, paling kacau di sekitar `at` */
const Ripple = ({ id, at }: { id: string; at: number[] }) => {
  const { fps } = useVideoConfig();
  const t = useCurrentFrame() / fps;
  const shake = 16 + 150 * Math.max(0, ...at.map((a) => Math.exp(-Math.abs(t - a) * 5)));
  return (
    <svg width="0" height="0" style={{ position: "absolute" }}>
      <filter id={id} x="0" y="0" width="100%" height="100%" colorInterpolationFilters="sRGB">
        <feTurbulence type="fractalNoise" baseFrequency="0.004 0.022" numOctaves={2} seed={7} result="ombak" />
        <feOffset in="ombak" dy={(t * 38) % 500} result="alir" />
        <feDisplacementMap in="SourceGraphic" in2="alir" scale={shake} xChannelSelector="R" yChannelSelector="G" />
      </filter>
    </svg>
  );
};

const Performer = ({ actor, props, night, filter }: { actor: Actor; props: StageProps; night?: Night; filter?: string }) => {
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
  const x = actor.x + (state.pose.x * width) / 600 - panAt(props.pan, frame, actor.depth);
  if (actor.depth && (x < -width || x > 1080 + width)) return null;
  // bayangan menempel pada telapak; tokoh kecil punya bayangan lebih sempit
  const sole = Math.max(look.leg.foot[0][1], look.leg.foot[1][1]);
  const shade = Math.min(1, (sole / 1300) ** 3);
  const puppet = <Puppet look={look} state={state} lips={lips} breath={(Math.sin(t * 1.7 + look.seed) + 1) / 3} props={actor.props} frame={frame} sit={actor.sit} />;
  const dark = [filter ? `url(#${filter})` : "", actor.blur ? `blur(${actor.blur}px)` : ""].join(" ").trim();
  return (
    <div style={{ position: "absolute", left: x - width / 2, top: actor.top, width, height: actor.height, filter: dark || undefined }}>
      {night?.mirror ? (
        <div style={{ position: "absolute", inset: 0, transform: `translateY(${((sole + 50) / 1400) * 200 - 100}%) scaleY(-1)`, opacity: night.mirror, filter: "blur(7px)", maskImage: "linear-gradient(0deg, #000 8%, transparent 62%)" }}>{puppet}</div>
      ) : null}
      <div style={{ position: "absolute", left: `${50 - 46 * shade}%`, top: `${(sole + 39) / 14 - 3}%`, display: actor.sit ? "none" : undefined, width: `${92 * shade}%`, height: "6%", borderRadius: "50%", background: "rgba(25,14,8,.5)", filter: "blur(12px)" }} />
      {puppet}
    </div>
  );
};

const Plate = ({ file, zoom, at, blur }: { file: string; zoom: number; at: [number, number]; blur?: number }) => (
  <Img src={staticFile(file)} style={{ position: "absolute", left: -54, top: -96, width: 1188, height: 2112, transform: `scale(${zoom})`, transformOrigin: `${at[0]}px ${at[1]}px`, filter: blur ? `blur(${blur}px)` : undefined }} />
);

/** Kendaraan berangkat: pelan dulu, lalu melaju. */
const LayerView = ({ layer, pan }: { layer: Layer; pan?: number[] }) => {
  const { fps } = useVideoConfig();
  const frame = useCurrentFrame();
  const t = frame / fps;
  const [left, y, width, height] = layer.box;
  const x = left - panAt(pan, frame, layer.depth);
  const s = layer.shift;
  const go = (at: number) => { const p = s ? Math.max(0, Math.min(1, (at - s.at) / s.seconds)) : 0; return s ? s.from + (s.to - s.from) * p ** (s.power ?? 1.6) : 0; };
  const speed = Math.abs(go(t) - go(t - 1 / fps));
  const blur = Math.min(40, speed * (layer.streak ?? 0));
  // jauh di luar layar: jangan digambar
  if (layer.depth && (x + go(t) + width < -200 || x + go(t) > 1280)) return null;
  const id = `lapis-${layer.file.replace(/[^a-z0-9]/gi, "")}`;
  return (
    <svg style={{ position: "absolute", inset: 0, overflow: "visible" }} width={1080} height={1920}>
      <filter id={id} x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation={`${Math.max(blur, layer.blur ?? 0)} ${layer.blur ?? 0}`} /></filter>
      <image href={staticFile(layer.file)} x={x + go(t)} y={y} width={width} height={height} preserveAspectRatio="none" filter={blur > 0.5 || layer.blur ? `url(#${id})` : undefined}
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

/** cincin dan percikan kecil saat hujan jatuh di tanah basah */
const Splash = ({ area, amount }: { area: [number, number]; amount: number }) => {
  const { fps } = useVideoConfig();
  const t = useCurrentFrame() / fps;
  return (
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      {Array.from({ length: Math.round(70 * amount) }, (_, i) => {
        const clock = t / 0.55 + i * 0.618;
        const n = Math.floor(clock);
        const p = clock - n;
        const r = (k: number) => Math.abs(Math.sin((i + 1) * k + n * 7.13) * 43758.5453) % 1;
        const near = r(12.9);
        const y = area[0] + (area[1] - area[0]) * near;
        const x = r(37.7) * 1160 - 40;
        const w = (6 + 30 * p) * (0.35 + near);
        return (
          <g key={i} stroke="#d5e6f7" fill="none" opacity={(1 - p) * 0.5}>
            <ellipse cx={x} cy={y} rx={w} ry={w * 0.24} strokeWidth={1.6} />
            {p < 0.4 ? <path d={`M${x} ${y} v${-22 * (0.4 + near) * Math.sin(p * 7.8)}`} strokeWidth={2.4} strokeLinecap="round" /> : null}
          </g>
        );
      })}
    </svg>
  );
};

const Rain = ({ amount }: { amount: number }) => {
  const { fps } = useVideoConfig();
  const t = useCurrentFrame() / fps;
  return (
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      {Array.from({ length: Math.round(130 * amount) }, (_, i) => {
        const r = (k: number) => Math.abs(Math.sin((i + 1) * k) * 43758.5453) % 1;
        const depth = 0.45 + r(12.9) * 0.55;
        const y = ((r(78.2) * 2200 + t * 2300 * depth) % 2200) - 180;
        const x = r(37.7) * 1240 - 40 - y * 0.06;
        return <line key={i} x1={x} y1={y} x2={x - 6 * depth} y2={y + 105 * depth} stroke="#cfe2f5" strokeWidth={2.6 * depth} strokeLinecap="round" opacity={0.36 * depth} />;
      })}
    </svg>
  );
};

const Ticks = ({ count, grow }: { count: 1 | 2; grow: number }) => (
  <svg width={46 * grow} height={26 * grow} viewBox="0 0 46 26" style={{ marginLeft: 8, verticalAlign: "-3px" }} fill="none" stroke="#7d8b91" strokeWidth={4} strokeLinecap="round" strokeLinejoin="round">
    <path d="M6 14 L13 21 L28 5" />{count === 2 ? <path d="M20 19 L22 21 L38 5" /> : null}
  </svg>
);

const ChatScreen = ({ chat }: { chat: Chat }) => {
  const { fps } = useVideoConfig();
  const t = useCurrentFrame() / fps;
  const shown = chat.items.filter((m) => t >= m.at);
  const typing = chat.items.find((m) => m.typing !== undefined && t >= m.typing && t < m.at);
  const typed = typing ? typing.text.slice(0, Math.floor(typing.text.length * Math.min(1, (t - typing.typing!) / Math.max(0.1, typing.at - typing.typing! - 0.35)))) : "";
  const f = chat.focus;
  const near = f ? 1 + (f.zoom - 1) * easeInOut((t - f.at) / f.seconds) : 1;
  return (
    <AbsoluteFill style={{ transform: `scale(${near})`, transformOrigin: f ? `${f.origin[0]}px ${f.origin[1]}px` : undefined }}>
      <div style={{ position: "absolute", left: 120, top: 330, width: 780, height: 745, borderRadius: 62, background: "#0b0e13", boxShadow: "0 40px 90px rgba(0,0,0,.6)" }}>
        <div style={{ position: "absolute", inset: 16, borderRadius: 48, overflow: "hidden", background: "#ece4da", display: "flex", flexDirection: "column", font: `500 38px/1.3 ${FONT}`, color: "#1c2126" }}>
          <div style={{ background: "#285f55", color: "#fff", padding: "24px 30px", display: "flex", alignItems: "center", gap: 22 }}>
            <div style={{ width: 74, height: 74, borderRadius: "50%", background: "#d9b27c", color: "#4a2f1c", font: `800 38px/74px ${FONT}`, textAlign: "center" }}>{chat.name[0]}</div>
            <div style={{ font: `800 40px/1.2 ${FONT}` }}>{chat.name}</div>
          </div>
          <div style={{ flex: 1, padding: "20px 24px", display: "flex", flexDirection: "column", justifyContent: "flex-end", gap: 16, overflow: "hidden" }}>
            {shown.map((m, i) => {
              const p = Math.min(1, (t - m.at) / 0.22);
              return (
                <div key={i} style={{ display: "contents" }}>
                  {m.day ? <div style={{ alignSelf: "center", background: "#d8e4ea", borderRadius: 14, padding: "4px 20px", font: `600 26px/1.4 ${FONT}`, color: "#4e5d66" }}>{m.day}</div> : null}
                  <div style={{ alignSelf: m.me ? "flex-end" : "flex-start", background: m.me ? "#d3f0c4" : "#fff", borderRadius: 24, padding: "14px 22px 8px", maxWidth: 560, boxShadow: "0 3px 5px rgba(0,0,0,.13)", opacity: p, transform: `translateY(${(1 - p) * 26}px)` }}>
                    {m.text}
                    <div style={{ textAlign: "right", font: `500 24px/1.4 ${FONT}`, color: "#7d8b91" }}>{m.time}{m.ticks ? <Ticks count={m.ticks} grow={m.ticks === 1 && f ? 1 + 1.1 * easeInOut((t - f.at - 0.5) / 0.9) : 1} /> : null}</div>
                  </div>
                </div>
              );
            })}
          </div>
          <div style={{ margin: "0 20px 22px", background: "#fff", borderRadius: 40, padding: "16px 30px", minHeight: 50, color: typing ? "#1c2126" : "#9aa4a9" }}>
            {typing ? <>{typed}<span style={{ opacity: t % 0.8 < 0.45 ? 1 : 0 }}>|</span></> : "Tulis pesan"}
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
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
  const night = shot.night ? { night: shot.night, filter: `malam-${Math.round(shot.start * 1000)}` } : {};
  const door = shot.door;
  const step = door ? Math.max(0, Math.min(door.files.length - 1, Math.floor(easeInOut(Math.max(0, Math.min(1, (t - door.at) / door.seconds))) * (door.files.length - 1) + 0.5))) : 0;
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#1b1714" }}>
      <AbsoluteFill style={shot.lock ? { transform: `translate(${cam.x}px, ${cam.y}px) scale(${cam.scale})`, transformOrigin: "510px 850px" }
        : { transform: `translate(${cam.x * 0.5}px, ${cam.y * 0.5}px) scale(${1 + (cam.scale - 1) * (shot.actors.length ? 0.5 : 1)})` }}>
        <Plate file={door ? door.files[step] : shot.plate} zoom={shot.zoom * ((shot.zoomTo ?? shot.zoom) / shot.zoom) ** p} at={shot.at} blur={shot.blur} />
        {/* warna suasana hanya untuk latar: warna karakter terkunci */}
        {shot.tint ? <AbsoluteFill style={{ background: shot.tint, mixBlendMode: "soft-light" }} /> : null}
      </AbsoluteFill>
      <AbsoluteFill style={{ transform: `translate(${cam.x}px, ${cam.y}px) scale(${cam.scale})`, transformOrigin: "510px 850px" }}>
        {shot.night ? <NightFilter id={`malam-${Math.round(shot.start * 1000)}`} night={shot.night} /> : null}
        {shot.night && shot.actors.some((a) => a.dry) ? <NightFilter id={`malam-${Math.round(shot.start * 1000)}-kering`} night={{ ...shot.night, wet: 0 }} /> : null}
        {shot.layers?.filter((l) => !l.front).map((l, i) => <LayerView key={i} layer={l} pan={props.pan} />)}
        {shot.ripple ? <Ripple id={`riak-${Math.round(shot.start * 1000)}`} at={shot.ripple} /> : null}
        <AbsoluteFill style={shot.ripple ? { filter: `url(#riak-${Math.round(shot.start * 1000)})`, opacity: 0.82 } : undefined}>
        {shot.actors.map((a) => {
          if (!a.inside || !door) return <Performer key={a.name} actor={a} props={props} {...night} {...(a.dry && night.filter ? { filter: `${night.filter}-kering` } : {})} />;
          const [top, right, bottom] = [door.box[1], door.box[2], door.box[3]];
          return (
            <AbsoluteFill key={a.name} style={{ clipPath: `polygon(${door.edges[step]}px ${top}px, ${right}px ${top}px, ${right}px ${bottom}px, ${door.edges[step]}px ${bottom}px)` }}>
              <Performer actor={a} props={props} {...night} {...(a.dry && night.filter ? { filter: `${night.filter}-kering` } : {})} />
            </AbsoluteFill>
          );
        })}
        </AbsoluteFill>
        {shot.layers?.filter((l) => l.front).map((l, i) => <LayerView key={i} layer={l} pan={props.pan} />)}
        {shot.splash ? <Splash area={shot.splash} amount={shot.rain ?? 1} /> : null}
        {shot.rain ? <Rain amount={shot.rain} /> : null}
        {shot.steam?.map(([x, y], i) => <Steam key={i} x={x} y={y} />)}
      </AbsoluteFill>
      <AbsoluteFill style={{ background: "radial-gradient(ellipse 90% 75% at 50% 42%, transparent 55%, rgba(12,8,10,.5))" }} />
      {shot.chat ? <ChatScreen chat={shot.chat} /> : null}
    </AbsoluteFill>
  );
};

const gradeAt = (grades: Grade[], t: number): Omit<Grade, "at" | "seconds"> => {
  const mix = (a: number[], b: number[], p: number) => a.map((v, i) => v + (b[i] - v) * p);
  let now: Omit<Grade, "at" | "seconds"> = grades[0];
  for (const g of grades.slice(1)) {
    if (t < g.at - 1e-6) break;
    // potongan (seconds sangat kecil) harus penuh sejak frame pertama, kalau tidak berkedip satu frame
    const p = g.seconds < 0.034 ? 1 : easeInOut((t - g.at) / g.seconds);
    const [sat, bright, edge] = mix([now.sat, now.bright, now.edge], [g.sat, g.bright, g.edge], p);
    now = { sat, bright, edge, top: mix(now.top, g.top, p) as Rgba, bottom: mix(now.bottom, g.bottom, p) as Rgba, light: mix(now.light, g.light, p) as Rgba, glow: mix(now.glow, g.glow, p) as [number, number, number] };
  }
  return now;
};
const css = ([r, g, b, a]: Rgba, k = 1) => `rgba(${r.toFixed(1)},${g.toFixed(1)},${b.toFixed(1)},${(a * k).toFixed(3)})`;

const Graded = ({ grades, t, children }: { grades?: Grade[]; t: number; children: React.ReactNode }) => {
  if (!grades?.length) return <>{children}</>;
  const g = gradeAt(grades, t);
  const [x, y, r] = g.glow;
  return (
    <AbsoluteFill style={{ isolation: "isolate" }}>
      <AbsoluteFill style={{ filter: `saturate(${g.sat.toFixed(3)}) brightness(${g.bright.toFixed(3)})` }}>{children}</AbsoluteFill>
      <AbsoluteFill style={{ mixBlendMode: "soft-light", background: `linear-gradient(180deg, ${css(g.top)}, ${css(g.bottom)})` }} />
      <AbsoluteFill style={{ mixBlendMode: "multiply", background: `radial-gradient(ellipse ${r * 1.15}px ${r * 1.5}px at ${x}px ${y}px, rgba(8,10,26,0) 45%, rgba(8,10,26,${(g.edge * 0.6).toFixed(3)}) 85%, rgba(8,10,26,${(g.edge * 0.92).toFixed(3)}) 130%)` }} />
      {/* sebagian besar cahaya lewat soft-light supaya rambut dan garis hitam tetap hitam */}
      {(["soft-light", "screen"] as const).map((mode) => { const k = mode === "screen" ? 0.26 : 1.15; return (
        <AbsoluteFill key={mode} style={{ mixBlendMode: mode, background: `radial-gradient(circle ${r}px at ${x}px ${y}px, ${css(g.light, k)}, ${css(g.light, 0.45 * k)} 45%, ${css(g.light, 0)} 100%)` }} />
      ); })}
    </AbsoluteFill>
  );
};

/** Frasa kunci: huruf bergradasi emas, lebih besar, dengan garis tepi di lapisan bawah. */
const KeyPhrase = ({ text }: { text: string }) => (
  <span style={{ position: "relative", display: "inline-block" }}>
    <span style={{ color: "#14151f", WebkitTextStroke: "12px #14151f", filter: "drop-shadow(0 0 16px rgba(255,170,50,.6))" }}>{text}</span>
    <span style={{ position: "absolute", inset: 0, WebkitTextStroke: "0", background: "linear-gradient(180deg,#fff3b0 12%,#ffc93c 50%,#ff8a3d 92%)", WebkitBackgroundClip: "text", backgroundClip: "text", color: "transparent" }}>{text}</span>
  </span>
);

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
      <Graded grades={props.grades} t={t}><ShotLayer shot={shot} props={props} /></Graded>
      {phrase && line ? (
        <div style={{ position: "absolute", left: subtitle.x, top: subtitle.y + (phrase.down ?? 0), width: subtitle.width, height: subtitle.height, display: "flex", flexDirection: "column", justifyContent: "flex-end", alignItems: "center", textAlign: "center" }}>
          <div style={{ font: `900 ${props.grades && phrase.mark ? 60 : 56}px/1.18 ${FONT}`, color: phrase.mark ? "#ffd84d" : "#fff", WebkitTextStroke: "11px #14151f", paintOrder: "stroke fill", maxWidth: 740, whiteSpace: "pre-line", transform: `scale(${interpolate(t - phrase.from, [0, 0.12], [0.9, 1], { extrapolateRight: "clamp" })})` }}>{props.grades && phrase.mark ? <KeyPhrase text={phrase.text} /> : phrase.text}</div>
        </div>
      ) : null}
      {props.note ? <div style={{ position: "absolute", left: label.x, top: label.y, width: label.width, font: `700 22px ${FONT}`, textAlign: props.noteLeft ? "left" : "right", color: "#fff" }}>
        <span style={{ background: "rgba(10,10,25,.72)", borderRadius: 8, padding: "4px 12px" }}>{props.note}</span>
      </div> : null}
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
      {props.fadeFrom !== undefined ? <AbsoluteFill style={{ background: "#000", opacity: interpolate(t, [props.fadeFrom, props.duration - 0.25], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) }} /> : null}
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
