import { AbsoluteFill, Audio, Img, interpolate, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Gambar } from "./Gambar";
import { LAYOUT } from "./layout";
import { camera, easeInOut, type CameraMove } from "./motion";
import { HANDS, simulate, type Key, type State } from "./life";
import { Arm, Puppet, type Lips, type Look, type Prop } from "./Puppet";

export type Actor = { name: string; x: number; top: number; height: number; keys: Key[]; props?: Prop[]; blur?: number; /** berdiri di balik pintu */ inside?: boolean; /** duduk menghadap penonton */ sit?: boolean;
  /** muncul mendadak dari luar layar (geser x, y dalam px) dengan pantulan kecil, lalu bisa pergi lagi */ pop?: { at: number; from: [number, number]; leave?: number }; /** tergantung terbalik */ upside?: boolean; /** air mata mengalir */ cry?: boolean;
  /** gelap terang tokoh ini saja (1 = asli) */ shade?: number; /** cahaya tepi: geser x, y, warna */ rim?: [number, number, string];
  /** mendekat dengan lompatan: tiap lompatan mengubah besar (dari kaki) dan posisi sambil terangkat */ hops?: { at: number; seconds: number; scale: number; dx: number; dy: number; lift: number }[];
  /** tokoh menua: rupa berganti mulai `from`, dan kepala makin menunduk (`droop`) */ ages?: { from: number; look: string; droop?: number }[] };
/** gambar tambahan yang bisa melintas; `clipTop` hanya menampilkan bagian bawahnya (meja di depan tokoh) */
export type Layer = { file: string; box: [number, number, number, number]; shift?: { at: number; seconds: number; from: number; to: number; /** 1 = laju tetap */ power?: number }; streak?: number; front?: boolean; clipTop?: number; blur?: number; /** muncul dan hilang pada detik ini */ show?: [number, number] };
type Track = [t: number, x: number, y: number][];
/** Layar HP penuh. Pesan muncul pada `at`; `ticks` 1 = terkirim saja, 2 = diterima; `typing` = sedang diketik sampai `at`. */
export type Chat = { name: string; day: string; items: { text: string; me: boolean; at: number; time: string; ticks?: 1 | 2; typing?: number; /** kapan centangnya jadi biru */ read?: number; day?: string }[]; focus?: { at: number; seconds: number; zoom: number; origin: [number, number] };
  /** gambar profil */ avatar?: string; /** lawan bicara "sedang mengetik..." */ status?: { from: number; to: number }[]; /** HP bergetar pada detik ini */ buzz?: number[]; /** atas dan tinggi HP, serta ukuran huruf pesan */ size?: [number, number, number]; /** menggelapkan latar di belakang HP, 0..1 */ dim?: number };
export type StageShot = {
  /** pintu yang membuka: gambar berurutan, dan tepi daun pintu (px layar) untuk tiap gambar */
  /** redup: gelap merambat dari tepi ke titik terang; kuat dari awal ke akhir shot (0..1) */ dim?: { at: [number, number]; from: number; to: number };
  door?: { at: number; seconds: number; files: string[]; edges: number[]; box: [number, number, number, number] };
  start: number; end: number; plate: string; zoom: number; at: [number, number]; blur?: number; tint?: string;
  /** tampilan panggilan video di HP: jempol menutup kamera, atau kamera mati. since = detik mulai panggilan */ call?: { kind: "gambar" | "jempol" | "hitam"; since: number; skin?: string; /** jempol mendekati tombol tutup: mulai, berhenti */ thumb?: [number, number] };
  move: CameraMove; /** kamera bebas: skala dan geser dari awal ke akhir shot */ path?: { from: [number, number, number]; to: [number, number, number] }; actors: Actor[];
  layers?: Layer[]; /** latar ikut kamera penuh, supaya tokoh tetap menempel pada kursi */ lock?: boolean; /** uap: x, y */ steam?: [number, number][];
  /** hujan di depan tokoh, 0..1 */ rain?: number; chat?: Chat; /** daun jatuh */ leaves?: number; /** kabut bergerak di atas tanah, 0..1 */ mist?: number;
  /** sorot senter: titik lampu, ujung sorot (boleh bergerak), lebar ujung */ beam?: { from: Track; to: Track; width: number; power: number; at: number; until: number }[];
  /** lengan tokoh dari luar layar: bahu dan sasaran dalam px, besar */ reach?: { look: string; side: "left" | "right"; shoulder: [number, number]; keys: Track; scale: number; hand: string; wrist?: number }[];
  /** balon pikiran berisi gambar */ bubble?: { at: number; until: number; box: [number, number, number, number]; tail: [number, number]; file: string; fill?: string }[];
  /** jarum detik: pusat dan panjang */ second?: { center: [number, number]; length: number }; /** guncangan: mulai, lama, kuat */ shake?: [number, number, number];
  /** embusan angin dari satu titik ke titik lain (px layar), misalnya pengering rambut */ air?: { at: [number, number]; to: [number, number]; from: number; until: number }[];
  /** latar melaju ke arah penonton tanpa putus: putaran per detik */ rush?: number;
  /** layar terbagi: shot kedua masuk dari kanan mulai `from` */ split?: { shot: StageShot; from: number };
};
export type StageLine = { speaker: string; vo: string; start: number; env: number[]; lips?: Lips[]; phrases: { text: string; from: number; to: number; mark?: boolean }[] };
type Rgba = [number, number, number, number];
/** Warna adegan mengikuti emosi. Berlaku mulai `at`, berubah selama `seconds` dari nada sebelumnya. */
export type Grade = { at: number; seconds: number; sat: number; bright: number; top: Rgba; bottom: Rgba; /** cahaya: x, y, jari-jari */ glow: [number, number, number]; light: Rgba; /** tepi gelap 0..1 */ edge: number };
export type StageProps = {
  grades?: Grade[];
  duration: number; note: string; /** label di kiri, bila tokoh berdiri di tengah */ noteLeft?: boolean; titleTop?: number; /** meredup ke hitam mulai detik ini */ fadeFrom?: number; narrator: string; looks: Record<string, Look>; shots: StageShot[]; lines: StageLine[];
  sfx: { file: string; at: number; volume: number }[]; music: string;
  /** musik maju ke depan: dari, sampai, keras */ swell?: [number, number, number];
  titles?: { text: string; from: number; to: number; top?: number; gold?: boolean; /** kiri, atas, lebar, ukuran huruf */ box?: [number, number, number, number]; color?: string }[];
  /** dua pilihan: tombol muncul, hitung mundur sampai `pick`, lalu yang dipilih menyala */ choices?: { from: number; pick: number; until: number; options: [string, string]; chosen: 0 | 1; top?: number }[];
  /** potong ke hitam mulai detik ini */ blackFrom?: number;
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
  const since = actor.pop ? t - actor.pop.at : 1;
  const away = !actor.pop ? 0 : since < 0 ? 1 : actor.pop.leave !== undefined && t >= actor.pop.leave ? Math.min(1, ((t - actor.pop.leave) / 0.22) ** 2) : Math.exp(-since * 13) * Math.cos(since * 17);
  const move = actor.pop ? `translate(${actor.pop.from[0] * away}px, ${actor.pop.from[1] * away}px)` : "";
  const jump = (actor.hops ?? []).reduce((now, h) => {
    const p = Math.max(0, Math.min(1, (t - h.at) / h.seconds)), e = easeInOut(p);
    return { scale: now.scale + (h.scale - now.scale) * e, dx: now.dx + h.dx * e, dy: now.dy + h.dy * e, lift: now.lift + Math.sin(p * Math.PI) * h.lift };
  }, { scale: 1, dx: 0, dy: 0, lift: 0 });
  const filters = [actor.blur ? `blur(${actor.blur}px)` : "", actor.shade !== undefined ? `brightness(${actor.shade})` : "", actor.rim ? `drop-shadow(${actor.rim[0]}px ${actor.rim[1]}px 0 ${actor.rim[2]})` : ""].filter(Boolean).join(" ");
  const x = actor.x + (state.pose.x * width) / 600;
  return (
    <div style={{ position: "absolute", left: x - width / 2, top: actor.top, width, height: actor.height, filter: filters || undefined, transformOrigin: actor.hops ? "50% 88%" : undefined, transform: actor.hops ? `translate(${jump.dx}px, ${jump.dy - jump.lift}px) scale(${jump.scale})` : actor.pop || actor.upside ? `${move}${actor.upside ? " rotate(180deg)" : ""}` : undefined }}>
      <div style={{ position: "absolute", left: "4%", top: `${((look.wrapped ? 1186 : look.leg.foot[0][1] - 12) / 1400) * 100}%`, display: actor.sit || actor.upside ? "none" : undefined, width: "92%", height: "6%", borderRadius: "50%", background: "rgba(25,14,8,.5)", filter: "blur(12px)" }} />
      <Puppet look={look} state={state} lips={lips} breath={(Math.sin(t * 1.7 + look.seed) + 1) / 3} props={actor.props} frame={frame} sit={actor.sit} cry={actor.cry} />
    </div>
  );
};

const Plate = ({ file, zoom, at, blur }: { file: string; zoom: number; at: [number, number]; blur?: number }) => (
  <Img src={staticFile(file)} style={{ position: "absolute", left: -54, top: -96, width: 1188, height: 2112, transform: `scale(${zoom})`, transformOrigin: `${at[0]}px ${at[1]}px`, filter: blur ? `blur(${blur}px)` : undefined }} />
);

/** Jempol yang hendak menutup telepon, lalu berhenti dan mundur sedikit. */
const Thumb = ({ from, stop, t, skin }: { from: number; stop: number; t: number; skin?: string }) => {
  const p = easeInOut(Math.max(0, Math.min(1, (t - from) / (stop - from))));
  const back = 70 * easeInOut(Math.max(0, Math.min(1, (t - stop - 0.12) / 0.4)));
  return (
    <svg viewBox="0 0 1080 1920" style={{ position: "absolute", inset: 0, transform: `translate(${(1 - p) * 90}px, ${(1 - p) * 420 + back}px)`, filter: "drop-shadow(-10px 14px 12px #000a)" }}>
      <path d="M790 2400 C740 2100 640 1900 575 1770 C520 1660 540 1585 600 1572 C665 1560 720 1610 765 1690 C850 1830 960 2000 1010 2400 Z" fill={skin ?? "#d9773d"} />
      <path d="M566 1655 C560 1610 580 1590 612 1588 C650 1590 676 1622 690 1660 C660 1690 600 1700 566 1655Z" fill="#f3c9a4" opacity=".9" />
    </svg>
  );
};

/** Kendaraan berangkat: pelan dulu, lalu melaju. */
const LayerView = ({ layer }: { layer: Layer }) => {
  const { fps } = useVideoConfig();
  const t = useCurrentFrame() / fps;
  const [x, y, width, height] = layer.box;
  const s = layer.shift;
  const go = (at: number) => { const p = s ? Math.max(0, Math.min(1, (at - s.at) / s.seconds)) : 0; return s ? s.from + (s.to - s.from) * p ** (s.power ?? 1.6) : 0; };
  const speed = Math.abs(go(t) - go(t - 1 / fps));
  const blur = Math.min(40, speed * (layer.streak ?? 0));
  if (layer.show && (t < layer.show[0] || t >= layer.show[1])) return null;
  const id = `lapis-${layer.file.replace(/[^a-z0-9]/gi, "")}`;
  return (
    <svg style={{ position: "absolute", inset: 0, overflow: "visible" }} width={1080} height={1920}>
      <filter id={id} x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation={`${blur} 0`} /></filter>
      <Gambar href={staticFile(layer.file)} x={x + go(t)} y={y} width={width} height={height} preserveAspectRatio="none" filter={blur > 0.5 ? `url(#${id})` : undefined}
        style={{ clipPath: layer.clipTop === undefined ? undefined : `inset(${layer.clipTop}px 0 0 0)`, filter: layer.blur ? `blur(${layer.blur}px)` : undefined }} />
    </svg>
  );
};

/** Bingkai layar HP saat panggilan video: nama, hitungan waktu, sinyal penuh, tombol. */
const CallView = ({ call, t }: { call: NonNullable<StageShot["call"]>; t: number }) => {
  const s = Math.max(0, Math.floor(t - call.since));
  const clock = `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
  const off = call.kind === "hitam";
  return (
    <AbsoluteFill style={{ color: "#fff", fontFamily: FONT }}>
      {off ? <AbsoluteFill style={{ background: "#0b0d12" }} /> : null}
      {call.kind === "jempol" ? (
        <svg viewBox="0 0 1080 1920" style={{ position: "absolute", inset: 0, transform: `translate(${Math.sin(t * 3.1) * 14}px, ${Math.sin(t * 2.3) * 18}px) rotate(${Math.sin(t * 1.9) * 1.6}deg)` }}>
          <defs><radialGradient id="jempol" cx=".42" cy=".36" r=".75"><stop offset="0" stopColor="#fff" stopOpacity=".35" /><stop offset=".5" stopColor="#fff" stopOpacity="0" /><stop offset="1" stopColor="#5a1f0a" stopOpacity=".55" /></radialGradient><filter id="kabur"><feGaussianBlur stdDeviation="7" /></filter></defs>
          <g filter="url(#kabur)">
            <path d="M150 2050 C110 1500 90 1050 190 720 C280 420 470 300 640 330 C850 370 960 600 985 900 C1015 1300 1010 1700 1060 2050 Z" fill={call.skin ?? "#d98a55"} />
            <path d="M150 2050 C110 1500 90 1050 190 720 C280 420 470 300 640 330 C850 370 960 600 985 900 C1015 1300 1010 1700 1060 2050 Z" fill="url(#jempol)" />
          </g>
          <g fill="none" stroke="#8a4320" strokeOpacity=".28" strokeWidth="9" strokeLinecap="round">
            {[90, 150, 210, 270, 330].map((r) => <path key={r} d={`M${600 - r} ${860 + r * 0.35} C${600 - r} ${860 - r * 1.15} ${600 + r} ${860 - r * 1.15} ${600 + r} ${860 + r * 0.35}`} />)}
            {[0, 1, 2].map((i) => <path key={i} d={`M250 ${1330 + i * 26} Q600 ${1380 + i * 26} 950 ${1320 + i * 26}`} />)}
          </g>
        </svg>
      ) : null}
      {off ? (
        <div style={{ position: "absolute", top: 420, width: "100%", textAlign: "center" }}>
          <div style={{ width: 270, height: 270, borderRadius: "50%", background: "#e8b04b", margin: "0 auto", font: `900 150px/270px ${FONT}` }}>M</div>
          <div style={{ font: `900 70px/1.3 ${FONT}`, marginTop: 34 }}>Mama</div>
          <div style={{ font: `700 38px/1.3 ${FONT}`, color: "#aab2c0" }}>Kamera mati, suara menyala</div>
          <div style={{ display: "flex", justifyContent: "center", gap: 13, height: 90, alignItems: "center", marginTop: 26 }}>
            {[0, 1, 2, 3, 4, 5, 6].map((i) => <div key={i} style={{ width: 13, borderRadius: 7, background: "#52d37f", height: 18 + 60 * Math.abs(Math.sin(t * (5 + i * 0.7) + i * 1.3)) }} />)}
          </div>
        </div>
      ) : null}
      <AbsoluteFill style={{ boxShadow: "inset 0 0 0 22px #08090c", borderRadius: 84, outline: "80px solid #08090c" }} />
      <div style={{ position: "absolute", left: 96, right: 96, top: 170, display: "flex", justifyContent: "space-between", alignItems: "center", textShadow: "0 2px 8px #000a" }}>
        <div><div style={{ font: `900 46px/1.2 ${FONT}` }}>{off ? "Panggilan video" : "Mama"}</div><div style={{ font: `700 40px/1.3 ${FONT}`, color: "#8df0ad" }}>{clock}</div></div>
        <div style={{ display: "flex", gap: 8, alignItems: "flex-end" }}>{[18, 30, 42, 54].map((h) => <div key={h} style={{ width: 13, height: h, borderRadius: 4, background: "#fff", boxShadow: "0 2px 6px #0008" }} />)}</div>
      </div>
      <div style={{ position: "absolute", left: 0, right: 0, top: 1500, display: "flex", justifyContent: "center", gap: 54 }}>
        {["#ffffff38", "#e0393e", "#ffffff38"].map((c, i) => <div key={i} style={{ width: 128, height: 128, borderRadius: "50%", background: c, display: "flex", alignItems: "center", justifyContent: "center" }}>
          {i === 1 ? <div style={{ width: 70, height: 24, borderRadius: 12, background: "#fff" }} /> : i === 0 ? <div style={{ width: 30, height: 56, borderRadius: 15, background: "#fff" }} /> : <div style={{ width: 58, height: 42, borderRadius: 9, background: "#fff", opacity: off ? 0.35 : 1 }} />}
        </div>)}
      </div>
      {call.thumb ? <Thumb from={call.thumb[0]} stop={call.thumb[1]} t={t} skin={call.skin} /> : null}
    </AbsoluteFill>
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

const along = (track: Track, t: number): [number, number] => {
  let [, x, y] = track[0];
  track.slice(1).forEach(([at, nx, ny], i) => {
    const from = track[i][0];
    const p = easeInOut((t - from) / Math.max(0.01, at - from));
    [x, y] = [x + (nx - x) * p, y + (ny - y) * p];
  });
  return [x, y];
};

/** Daun jatuh sambil berayun. */
const Leaves = ({ count }: { count: number }) => {
  const { fps } = useVideoConfig();
  const t = useCurrentFrame() / fps;
  return (
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}>
      {Array.from({ length: count }, (_, i) => {
        const r = (k: number) => Math.abs(Math.sin((i + 1) * k) * 43758.5453) % 1;
        const p = (t * (0.13 + r(3.1) * 0.08) + r(7.7)) % 1;
        const x = 80 + r(12.3) * 920 + Math.sin(t * 1.6 + i * 2) * 46;
        const size = 13 + r(5.9) * 13;
        return <g key={i} transform={`translate(${x} ${p * 1900 - 60}) rotate(${Math.sin(t * 1.9 + i) * 55 + i * 40}) scale(1 ${0.45 + 0.4 * Math.abs(Math.cos(t * 2.3 + i))})`}>
          <path d={`M${-size} 0 Q0 ${-size * 0.72} ${size} 0 Q0 ${size * 0.72} ${-size} 0Z`} fill={i % 2 ? "#3c5a2b" : "#5b5f2a"} /><path d={`M${-size} 0 H${size}`} stroke="#1e3018" strokeWidth={1.6} /></g>;
      })}
    </svg>
  );
};

const Mist = ({ amount }: { amount: number }) => {
  const { fps } = useVideoConfig();
  const t = useCurrentFrame() / fps;
  return <>{[0, 1, 2].map((i) => (
    <div key={i} style={{ position: "absolute", left: -500 + ((t * (18 + i * 9) + i * 520) % 900) - 200, top: 1180 + i * 150, width: 1500, height: 300, borderRadius: "50%", background: "radial-gradient(closest-side, rgba(150,175,225,.55), rgba(150,175,225,0))", opacity: amount }} />
  ))}</>;
};

/** Kerucut cahaya senter dan lingkaran terang di ujungnya. */
const Beam = ({ beam, id }: { beam: NonNullable<StageShot["beam"]>[number]; id: string }) => {
  const { fps } = useVideoConfig();
  const t = useCurrentFrame() / fps;
  if (t < beam.at || t >= beam.until) return null;
  const [x, y] = along(beam.from, t), [tx, ty] = along(beam.to, t);
  const a = Math.atan2(ty - y, tx - x), w = beam.width / 2;
  const [nx, ny] = [-Math.sin(a), Math.cos(a)];
  const [k, on] = [18, beam.power * Math.min(1, (t - beam.at) / 0.07)];
  return (
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, overflow: "visible", mixBlendMode: "screen" }}>
      <defs>
        <linearGradient id={`${id}-k`} gradientUnits="userSpaceOnUse" x1={x} y1={y} x2={tx} y2={ty}><stop offset="0" stopColor="#fff1c4" stopOpacity={0.62 * on} /><stop offset="1" stopColor="#ffe7ab" stopOpacity={0.1 * on} /></linearGradient>
        <radialGradient id={`${id}-l`}><stop offset="0" stopColor="#fff4d2" stopOpacity={0.6 * on} /><stop offset=".62" stopColor="#ffe9b4" stopOpacity={0.34 * on} /><stop offset="1" stopColor="#ffe9b4" stopOpacity="0" /></radialGradient>
        <filter id={`${id}-b`}><feGaussianBlur stdDeviation="16" /></filter>
      </defs>
      <path filter={`url(#${id}-b)`} fill={`url(#${id}-k)`} d={`M${x + nx * k} ${y + ny * k} L${tx + nx * w} ${ty + ny * w} L${tx - nx * w} ${ty - ny * w} L${x - nx * k} ${y - ny * k}Z`} />
      <circle cx={tx} cy={ty} r={w * 1.25} fill={`url(#${id}-l)`} />
    </svg>
  );
};

const Reach = ({ reach, look }: { reach: NonNullable<StageShot["reach"]>[number]; look: Look }) => {
  const { fps } = useVideoConfig();
  const t = useCurrentFrame() / fps;
  const [x, y] = along(reach.keys, t);
  const k = reach.scale;
  return (
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, overflow: "visible", filter: "drop-shadow(16px 26px 18px rgba(0,0,0,.45))" }}>
      <defs dangerouslySetInnerHTML={{ __html: look.defs }} />
      <g transform={`scale(${k})`}><Arm look={look} side={reach.side} shoulder={[reach.shoulder[0] / k, reach.shoulder[1] / k]} target={[x / k, y / k]} shape={HANDS[reach.hand]} wrist={reach.wrist ?? 0} /></g>
    </svg>
  );
};

const Bubble = ({ bubble }: { bubble: NonNullable<StageShot["bubble"]>[number] }) => {
  const { fps } = useVideoConfig();
  const t = useCurrentFrame() / fps;
  if (t < bubble.at || t >= bubble.until) return null;
  const d = t - bubble.at;
  const pop = Math.min(1, d / 0.1) * (1 + 0.16 * Math.exp(-d * 9) * Math.cos(d * 24));
  const [x, y, w, h] = bubble.box;
  const [cx, cy] = [x + w / 2, y + h / 2];
  const [tx, ty] = bubble.tail;
  return (
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, overflow: "visible", filter: "drop-shadow(0 10px 14px rgba(0,0,0,.35))" }}>
      <g fill={bubble.fill ?? "#fffdf6"} stroke="#14151f" strokeWidth={8}>
        {[0.35, 0.72].map((p, i) => <circle key={p} cx={tx + (cx - tx) * p * 0.62} cy={ty + (y + h - ty) * p} r={13 + i * 11} opacity={Math.min(1, d / 0.08 - i * 0.4)} />)}
        <g transform={`translate(${cx} ${cy}) scale(${pop}) translate(${-cx} ${-cy})`}>
          <ellipse cx={cx} cy={cy} rx={w / 2} ry={h / 2} />
          <Gambar href={staticFile(bubble.file)} x={cx - h * 0.62} y={cy - h * 0.62} width={h * 1.24} height={h * 1.24} />
        </g>
      </g>
    </svg>
  );
};

/** Jarum detik yang berdetak. */
const Second = ({ center: [x, y], length }: NonNullable<StageShot["second"]>) => {
  const { fps } = useVideoConfig();
  const t = useCurrentFrame() / fps + 0.4;
  const a = (Math.floor(t) + easeInOut(Math.min(1, (t % 1) / 0.12))) * 6 + 48;
  return <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, overflow: "visible", filter: "drop-shadow(5px 8px 4px rgba(0,0,0,.35))" }}>
    <g transform={`translate(${x} ${y}) rotate(${a})`}><path d={`M-4 ${length * 0.2} L-2.5 ${-length} H2.5 L4 ${length * 0.2}Z`} fill="#c22f22" /><circle r={13} fill="#c22f22" /></g></svg>;
};

const Air = ({ air }: { air: NonNullable<StageShot["air"]>[number] }) => {
  const { fps } = useVideoConfig();
  const t = useCurrentFrame() / fps;
  const on = interpolate(t, [air.from, air.from + 0.2, air.until - 0.15, air.until], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  if (on <= 0) return null;
  const [dx, dy] = [air.to[0] - air.at[0], air.to[1] - air.at[1]];
  const long = Math.hypot(dx, dy);
  return (
    <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
      <g transform={`translate(${air.at[0]} ${air.at[1]}) rotate(${(Math.atan2(dy, dx) * 180) / Math.PI})`}>
        {Array.from({ length: 7 }, (_, i) => {
          const p = (t * 2.1 + i * 0.381) % 1;
          const row = ((i % 7) - 3) / 3;
          const [a, b] = [long * p * 0.7, long * (p * 0.7 + 0.3)];
          const y = (x: number) => row * (12 + (x / long) * 46) + Math.sin(x / 34 + i * 2 + t * 7) * 5;
const d = `M${a} ${y(a)} Q${(a + b) / 2} ${y((a + b) / 2) - 8} ${b} ${y(b)}`;
          const show = on * Math.min(1, p * 6, (1 - p) * 6);
          return <g key={i} fill="none" strokeLinecap="round" opacity={show}><path d={d} stroke="#2c4a58" strokeWidth={13} opacity={0.35} /><path d={d} stroke="#fff" strokeWidth={8} /></g>;
        })}
      </g>
    </svg>
  );
};

const Ticks = ({ count, grow, read }: { count: 1 | 2; grow: number; read?: boolean }) => (
  <svg width={46 * grow} height={26 * grow} viewBox="0 0 46 26" style={{ marginLeft: 8, verticalAlign: "-3px" }} fill="none" stroke={read ? "#2f9fe0" : "#7d8b91"} strokeWidth={4} strokeLinecap="round" strokeLinejoin="round">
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
  const [top, height, letter] = chat.size ?? [330, 745, 38];
  const writing = chat.status?.some((x) => t >= x.from && t < x.to);
  const shake = (chat.buzz ?? []).reduce((sum, at) => { const d = t - at; return sum + ((d > 0 && d < 0.22) || (d > 0.34 && d < 0.56) ? Math.sin(d * 150) * 7 : 0); }, 0);
  const near = f ? 1 + (f.zoom - 1) * easeInOut((t - f.at) / f.seconds) : 1;
  return (
    <AbsoluteFill style={{ transform: `translateX(${shake}px) rotate(${shake * 0.05}deg) scale(${near})`, transformOrigin: f ? `${f.origin[0]}px ${f.origin[1]}px` : undefined }}>
      <div style={{ position: "absolute", left: 120, top, width: 780, height, borderRadius: 62, background: "#0b0e13", boxShadow: "0 40px 90px rgba(0,0,0,.6)" }}>
        <div style={{ position: "absolute", inset: 16, borderRadius: 48, overflow: "hidden", background: "#ece4da", display: "flex", flexDirection: "column", font: `500 ${letter}px/1.3 ${FONT}`, color: "#1c2126" }}>
          <div style={{ background: "#285f55", color: "#fff", padding: "24px 30px", display: "flex", alignItems: "center", gap: 22 }}>
            {chat.avatar ? <Img src={staticFile(chat.avatar)} style={{ width: 96, height: 96, borderRadius: "50%" }} />
              : <div style={{ width: 74, height: 74, borderRadius: "50%", background: "#d9b27c", color: "#4a2f1c", font: `800 38px/74px ${FONT}`, textAlign: "center" }}>{chat.name[0]}</div>}
            <div style={{ font: `800 ${chat.avatar ? 48 : 40}px/1.2 ${FONT}` }}>{chat.name}
              {chat.status ? <div style={{ font: `500 30px/1.3 ${FONT}`, color: "#c4e6dc", height: 40 }}>{writing ? `sedang mengetik${".".repeat(1 + (Math.floor(t * 3) % 3))}` : "online"}</div> : null}</div>
          </div>
          <div style={{ flex: 1, padding: "20px 24px", display: "flex", flexDirection: "column", justifyContent: "flex-end", gap: 16, overflow: "hidden" }}>
            {shown.map((m, i) => {
              const p = Math.min(1, (t - m.at) / 0.22);
              return (
                <div key={i} style={{ display: "contents" }}>
                  {m.day ? <div style={{ alignSelf: "center", background: "#d8e4ea", borderRadius: 14, padding: "4px 20px", font: `600 26px/1.4 ${FONT}`, color: "#4e5d66" }}>{m.day}</div> : null}
                  <div style={{ alignSelf: m.me ? "flex-end" : "flex-start", background: m.me ? "#d3f0c4" : "#fff", borderRadius: 24, padding: "14px 22px 8px", maxWidth: 600, boxShadow: "0 3px 5px rgba(0,0,0,.13)", opacity: p, transform: `translateY(${(1 - p) * 26}px)` }}>
                    {m.text}
                    <div style={{ textAlign: "right", font: `500 24px/1.4 ${FONT}`, color: "#7d8b91" }}>{m.time}{m.ticks ? <Ticks count={m.ticks} read={m.read !== undefined && t >= m.read} grow={m.ticks === 1 && f ? 1 + 1.1 * easeInOut((t - f.at - 0.5) / 0.9) : 1} /> : null}</div>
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
  const cam = { ...base };
  if (shot.shake) {
    const [at, long, amp] = shot.shake, d = (t - at) / long;
    if (d >= 0 && d < 1) { const k = amp * (1 - d) ** 2; cam.x += Math.sin(d * 34) * k; cam.y += Math.cos(d * 27) * k * 0.7; }
  }
  const door = shot.door;
  const step = door ? Math.max(0, Math.min(door.files.length - 1, Math.floor(easeInOut(Math.max(0, Math.min(1, (t - door.at) / door.seconds))) * (door.files.length - 1) + 0.5))) : 0;
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#1b1714" }}>
      <AbsoluteFill style={shot.lock ? { transform: `translate(${cam.x}px, ${cam.y}px) scale(${cam.scale})`, transformOrigin: "510px 850px" }
        : { transform: `translate(${cam.x * 0.5}px, ${cam.y * 0.5}px) scale(${1 + (cam.scale - 1) * (shot.actors.length ? 0.5 : 1)})` }}>
        {shot.rush ? [0, 0.5].map((shift) => {
          const q = (((t - shot.start) * shot.rush! + shift) % 1 + 1) % 1;
          return <AbsoluteFill key={shift} style={{ opacity: shift ? 1 - Math.abs(q * 2 - 1) : 1, zIndex: shift ? 1 : 0 }}>
            <Plate file={shot.plate} zoom={shot.zoom * (1 + q * 0.7)} at={shot.at} blur={shot.blur} />
          </AbsoluteFill>;
        }) : <Plate file={door ? door.files[step] : shot.plate} zoom={shot.zoom} at={shot.at} blur={shot.blur} />}
        {/* warna suasana hanya untuk latar: warna karakter terkunci */}
        {shot.tint ? <AbsoluteFill style={{ background: shot.tint, mixBlendMode: "soft-light" }} /> : null}
      </AbsoluteFill>
      <AbsoluteFill style={{ transform: `translate(${cam.x}px, ${cam.y}px) scale(${cam.scale})`, transformOrigin: "510px 850px" }}>
        {shot.second ? <Second {...shot.second} /> : null}
        {shot.layers?.filter((l) => !l.front).map((l, i) => <LayerView key={i} layer={l} />)}
        {/* daun jatuh di belakang tokoh, supaya tidak pernah menempel di wajah */}
        {shot.leaves ? <Leaves count={shot.leaves} /> : null}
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
        {shot.reach?.map((r, i) => <Reach key={i} reach={r} look={props.looks[r.look]} />)}
        {shot.mist ? <Mist amount={shot.mist} /> : null}
        {shot.beam?.map((b, i) => <Beam key={i} beam={b} id={`senter-${Math.round(shot.start * 30)}-${i}`} />)}
        {shot.bubble?.map((b, i) => <Bubble key={i} bubble={b} />)}
        {shot.air?.map((a, i) => <Air key={i} air={a} />)}
        {shot.rain ? <Rain amount={shot.rain} /> : null}
        {shot.steam?.map(([x, y], i) => <Steam key={i} x={x} y={y} />)}
      </AbsoluteFill>
      {shot.dim ? (() => {
        const k = shot.dim.from + (shot.dim.to - shot.dim.from) * easeInOut(Math.max(0, Math.min(1, (p - 0.12) / 0.78)));
        const [x, y] = shot.dim.at;
        return <AbsoluteFill style={{ opacity: k, background: `radial-gradient(ellipse ${95 - 30 * k}% ${58 - 20 * k}% at ${x}px ${y}px, rgba(8,7,20,0) 30%, rgba(8,7,20,.55) 65%, rgba(6,5,16,.94) 100%)` }} />;
      })() : null}
      {shot.call ? <CallView call={shot.call} t={t} /> : null}
      <AbsoluteFill style={{ background: "radial-gradient(ellipse 90% 75% at 50% 42%, transparent 55%, rgba(12,8,10,.5))" }} />
      {shot.chat?.dim ? <AbsoluteFill style={{ background: `radial-gradient(ellipse 760px 1000px at 510px 720px, rgba(14,22,48,${shot.chat.dim * 0.72}), rgba(5,8,22,${shot.chat.dim}))` }} /> : null}
      {shot.chat ? <ChatScreen chat={shot.chat} /> : null}
    </AbsoluteFill>
  );
};

/** Shot utama di kiri, shot kedua masuk dari kanan sampai garis miring di tengah. */
const SplitView = ({ shot, props }: { shot: StageShot; props: StageProps }) => {
  const { fps } = useVideoConfig();
  const t = useCurrentFrame() / fps;
  if (!shot.split) return <ShotLayer shot={shot} props={props} />;
  const p = easeInOut((t - shot.split.from) / 0.45);
  const slide = (1 - p) * 640;
  return (
    <AbsoluteFill>
      <AbsoluteFill><ShotLayer shot={shot} props={props} /></AbsoluteFill>
      {p > 0 ? <>
        <AbsoluteFill style={{ clipPath: `polygon(${570 + slide}px 0px, 1720px 0px, 1720px 1920px, ${470 + slide}px 1920px)` }}><ShotLayer shot={shot.split.shot} props={props} /></AbsoluteFill>
        <svg width={1080} height={1920} style={{ position: "absolute", inset: 0 }}><line x1={570 + slide} y1={-10} x2={470 + slide} y2={1930} stroke="#fff" strokeWidth={14} /></svg>
      </> : null}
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

const ChoiceView = ({ choice }: { choice: NonNullable<StageProps["choices"]>[number] }) => {
  const { fps } = useVideoConfig();
  const t = useCurrentFrame() / fps;
  const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
  const left = 1 - interpolate(t, [choice.from + 0.5, choice.pick], [0, 1], clamp);
  const picked = t >= choice.pick;
  return (
    <div style={{ position: "absolute", left: 120, top: choice.top ?? 800, width: 780 }}>
      {choice.options.map((text, i) => {
        const p = easeInOut((t - choice.from - i * 0.15) / 0.25);
        const mine = i === choice.chosen;
        const pop = picked ? (mine ? 1 + 0.08 * Math.exp(-(t - choice.pick) * 6) * Math.cos((t - choice.pick) * 22) + 0.03 : 0.95) : 1;
        return (
          <div key={text} style={{ display: "flex", alignItems: "center", gap: 26, height: 116, marginBottom: 20, padding: "0 30px", boxSizing: "border-box", borderRadius: 30, border: "7px solid #14151f", background: picked && mine ? "#ffd84d" : "#fff", color: "#14151f",
            opacity: Math.max(0, p) * (picked && !mine ? 0.45 : 1), transform: `translateX(${(1 - p) * (i ? 300 : -300)}px) scale(${pop})` }}>
            <div style={{ width: 74, height: 74, borderRadius: "50%", background: i ? "#d8453a" : "#2f8f5b", color: "#fff", font: `900 44px/74px ${FONT}`, textAlign: "center" }}>{"AB"[i]}</div>
            <div style={{ font: `900 44px/1.15 ${FONT}` }}>{text}</div>
          </div>
        );
      })}
      <div style={{ height: 22, borderRadius: 11, background: "rgba(20,21,31,.75)", overflow: "hidden", opacity: picked ? 0 : 1 }}><div style={{ width: `${left * 100}%`, height: "100%", background: "#ffd84d" }} /></div>
    </div>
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
      <Graded grades={props.grades} t={t}><SplitView shot={shot} props={props} /></Graded>
      {phrase && line ? (
        <div style={{ position: "absolute", left: subtitle.x, top: subtitle.y, width: subtitle.width, height: subtitle.height, display: "flex", flexDirection: "column", justifyContent: "flex-end", alignItems: "center", textAlign: "center" }}>
          <div style={{ font: `900 ${props.grades && phrase.mark ? 60 : 56}px/1.18 ${FONT}`, color: phrase.mark ? "#ffd84d" : "#fff", WebkitTextStroke: "11px #14151f", paintOrder: "stroke fill", maxWidth: 740, whiteSpace: "pre-line", textWrap: props.grades ? undefined : "balance", transform: `scale(${interpolate(t - phrase.from, [0, 0.12], [0.9, 1], { extrapolateRight: "clamp" })})` }}>{props.grades && phrase.mark ? <KeyPhrase text={phrase.text} /> : phrase.text}</div>
        </div>
      ) : null}
      {props.note ? <div style={{ position: "absolute", left: label.x, top: label.y, width: label.width, font: `700 22px ${FONT}`, textAlign: props.noteLeft ? "left" : "right", color: "#fff" }}>
        <span style={{ background: "rgba(10,10,25,.72)", borderRadius: 8, padding: "4px 12px" }}>{props.note}</span>
      </div> : null}
      {props.titles?.filter((x) => t >= x.from && t < x.to).map((x) => (
        <div key={x.text} style={{ position: "absolute", left: x.box?.[0] ?? 120, top: x.box?.[1] ?? x.top ?? props.titleTop ?? 318, width: x.box?.[2] ?? 780, textAlign: "center", transform: `scale(${interpolate(t - x.from, [0, 0.14], [0.94, 1], { extrapolateRight: "clamp" })})` }}>
          <span style={{ display: "inline-block", background: x.color ?? (x.gold ? "#ffd84d" : "#fff"), color: "#14151f", borderRadius: 18, padding: "12px 24px", whiteSpace: "nowrap", font: `900 ${x.box?.[3] ?? 39}px/1.2 ${FONT}` }}>{x.text}</span>
        </div>
      ))}
      {props.choices?.filter((c) => t >= c.from && t < c.until).map((c) => <ChoiceView key={c.from} choice={c} />)}
      {props.next && t >= props.next.from ? (
        <AbsoluteFill style={{ background: `rgba(10,9,16,${interpolate(t - props.next.from, [0, 0.35], [0, 0.72], { extrapolateRight: "clamp" })})`, alignItems: "center" }}>
          <div style={{ position: "absolute", top: 1130, left: 120, width: 780, textAlign: "center", color: "#fff", opacity: interpolate(t - props.next.from, [0.1, 0.4], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) }}>
            <div style={{ font: `900 76px/1.2 ${FONT}`, letterSpacing: 3, color: "#ffd84d" }}>{props.next.title}</div>
            <div style={{ font: `700 42px/1.4 ${FONT}`, marginTop: 14 }}>{props.next.text}</div>
          </div>
        </AbsoluteFill>
      ) : null}
      {props.blackFrom !== undefined && t >= props.blackFrom ? <AbsoluteFill style={{ background: "#000" }} /> : null}
      {props.fadeFrom !== undefined ? <AbsoluteFill style={{ background: "#000", opacity: interpolate(t, [props.fadeFrom, props.duration - 0.25], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) }} /> : null}
      {props.lines.filter((l) => l.vo).map((l) => <Sequence key={l.vo} from={Math.round(l.start * fps)}><Audio src={staticFile(l.vo)} /></Sequence>)}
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
