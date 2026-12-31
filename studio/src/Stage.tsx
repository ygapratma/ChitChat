import { AbsoluteFill, Audio, Img, interpolate, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { LAYOUT } from "./layout";
import { camera, easeInOut, type CameraMove } from "./motion";
import { simulate, type Key, type State } from "./life";
import { HANDS } from "./life";
import { Hand, Puppet, type Lips, type Look, type Prop } from "./Puppet";
import { placeAt, shut, stride, wave, type ItemKey } from "./pov";

export type Actor = { name: string; x: number; top: number; height: number; keys: Key[]; props?: Prop[]; blur?: number; /** berdiri di balik pintu */ inside?: boolean; /** tanpa bayangan di tanah */ noShadow?: boolean; /** hanya bayangan di kepala tokoh lain: redup dan tembus pandang; fade = [mulai, habis] memudar */ ghost?: Ghost; /** seluruh tokoh berpindah atau mendekat: geser (px layar) dan skala dari kaki */ move?: ItemKey[]; /** kendaraan di depan badan; ukuran dan titik tengah dalam satuan boneka 600x1400 */ front?: { file: string; w: number; h: number; x: number; y: number } };
export type Ghost = { opacity: number; fade?: [number, number] };
const ghostStyle = (g: Ghost | undefined, t: number, blur?: number): React.CSSProperties => {
  const filter = [blur ? `blur(${blur}px)` : "", g ? "grayscale(.6) brightness(.9) drop-shadow(0 0 26px rgba(190,215,255,.55))" : ""].filter(Boolean).join(" ") || undefined;
  if (!g) return { filter };
  const left = g.fade ? 1 - Math.min(1, Math.max(0, (t - g.fade[0]) / (g.fade[1] - g.fade[0]))) : 1;
  return { filter, opacity: g.opacity * left };
};
/** Benda lepas di layar 1080x1920: gambar SVG (html, titik asal 0,0) atau berkas gambar (di tengah titik asal). */
export type Item = { html?: string; file?: string; w?: number; h?: number; keys: ItemKey[]; /** di belakang tokoh */ back?: boolean; /** milik tokoh bayangan */ ghost?: Ghost };
export type StageShot = {
  items?: Item[];
  /** hujan: kuat 0..1, dan rentang y tanah tempat percikan */ rain?: { k: number; ground: [number, number] };
  /** jumlah langkah pemilik mata selama shot; latar dan tokoh bergerak bersama */ steps?: number;
  /** pintu yang membuka: gambar berurutan, dan tepi daun pintu (px layar) untuk tiap gambar */
  /** redup: gelap merambat dari tepi ke titik terang; kuat dari awal ke akhir shot (0..1) */ dim?: { at: [number, number]; from: number; to: number };
  door?: { at: number; seconds: number; files: string[]; edges: number[]; box: [number, number, number, number] };
  start: number; end: number; plate: string; zoom: number; at: [number, number]; blur?: number; tint?: string;
  /** tampilan panggilan video di HP: jempol menutup kamera, atau kamera mati. since = detik mulai panggilan */ call?: { kind: "gambar" | "jempol" | "hitam"; since: number; skin?: string; /** jempol mendekati tombol tutup: mulai, berhenti */ thumb?: [number, number] };
  /** lewat mata tokoh: rambut di tepi pandangan, pangkuan, tangan yang melambai (naik, turun lagi) */ pov?: { hair?: boolean; lap?: boolean; hand?: [number, number]; /** tangan menerima, bukan melambai */ take?: boolean; /** mata siapa: kunci di `eyesBy`; kosong = `eyes` */ as?: string };
  move: CameraMove; /** kamera bebas: skala dan geser dari awal ke akhir shot */ path?: { from: [number, number, number]; to: [number, number, number] }; actors: Actor[];
};
export type StageLine = { speaker: string; /** kosong = mulut bergerak tanpa suara */ vo: string; start: number; env: number[]; lips?: Lips[]; phrases: { text: string; from: number; to: number; mark?: boolean }[]; /** suara hati: teks miring */ inner?: boolean; /** geser teks (px) bila menutupi kejadian */ dy?: number };
export type Body = { look: string; hairLeft: string; hairRight: string; lap: string; sleeve: string };
export type StageProps = {
  /** tubuh pemilik mata, digambar di layar 1080x1920; blinks = detik mata tertutup penuh */ eyes?: Body & { blinks: number[] }; /** tubuh pemilik mata lain, dipilih lewat `pov.as` */ eyesBy?: Record<string, Body>;
  duration: number; note: string; narrator: string; looks: Record<string, Look>; shots: StageShot[]; lines: StageLine[];
  sfx: { file: string; at: number; volume: number }[]; music: string;
  /** musik maju ke depan: dari, sampai, keras */ swell?: [number, number, number];
  titles?: { text: string; from: number; to: number; top?: number; gold?: boolean; size?: number }[];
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
  const look = props.looks[actor.name];
  const track = trackOf(actor, props, fps);
  const state = track[Math.min(frame, track.length - 1)];
  const line = props.lines.find((l) => l.speaker === actor.name && t >= l.start - 0.07 && t < l.start + l.env.length / fps);
  const lips = line?.lips?.[Math.max(0, Math.min(line.lips.length - 1, Math.round((t - line.start) * fps) + 2))];
  const width = (actor.height * 600) / 1400;
  const x = actor.x + (state.pose.x * width) / 600;
  const move = actor.move ? placeAt(actor.move, t) : null;
  const unit = width / 600;
  return (
    <div style={{ position: "absolute", left: x - width / 2, top: actor.top, width, height: actor.height, transform: move ? `translate(${move.x}px, ${move.y}px) rotate(${move.r}deg) scale(${move.s})` : undefined, transformOrigin: "50% 97%", ...ghostStyle(actor.ghost, t, actor.blur) }}>
      {actor.noShadow ? null : <div style={{ position: "absolute", left: "4%", top: actor.front ? `${((actor.front.y + actor.front.h * 0.4) / 14).toFixed(1)}%` : look.leg.foot[0][1] < 1300 ? "91.5%" : "95.5%", width: "92%", height: "6%", borderRadius: "50%", background: "rgba(25,14,8,.5)", filter: "blur(12px)" }} />}
      <Puppet look={look} state={state} lips={lips} breath={(Math.sin(t * 1.7 + look.seed) + 1) / 3} props={actor.props} frame={frame} />
      {actor.front ? <Img src={staticFile(actor.front.file)} style={{ position: "absolute", left: (actor.front.x - actor.front.w / 2) * unit, top: (actor.front.y - actor.front.h / 2) * unit, width: actor.front.w * unit, height: actor.front.h * unit }} /> : null}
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

/** Yang terlihat dari mata tokoh; bergeser lebih jauh daripada dunia karena paling dekat. */
const Eyes = ({ shot, props, t, x, y }: { shot: StageShot; props: StageProps; t: number; x: number; y: number }) => {
  const pov = shot.pov!;
  const eyes = (pov.as && props.eyesBy?.[pov.as]) || props.eyes!;
  const look = props.looks[eyes.look];
  const settle = Math.exp(-(t - shot.start) * 3.2);
  const raise = pov.hand ? easeInOut((t - pov.hand[0]) / 0.55) * (1 - easeInOut((t - pov.hand[1]) / 0.5)) : 0;
  const html = (h: string) => ({ dangerouslySetInnerHTML: { __html: h } });
  return (
    <svg viewBox="0 0 1080 1920" style={{ position: "absolute", inset: 0, overflow: "visible" }}>
      {pov.lap ? <g transform={`translate(${x * 0.6} ${y * 0.6})`} {...html(eyes.lap)} /> : null}
      {pov.hand && raise > 0 ? (
        <g transform={`translate(${840 + (1 - raise) * 120} ${1420 + (1 - raise) * 900}) rotate(${pov.take ? -122 : -98 + wave(t, pov.hand)}) scale(3.1)`} style={{ filter: "drop-shadow(-5px 7px 5px #0005)" }}>
          <rect x="-100" y="-19" width="104" height="38" fill={look.skinDark} /><rect x="-100" y="-17" width="110" height="34" fill={look.skin} />
          <Hand look={look} shape={HANDS.buka} flip={1} />
          <g {...html(eyes.sleeve)} />
        </g>
      ) : null}
      {pov.hair ? <g style={{ filter: "blur(2.5px)" }}>
        <g transform={`translate(${x * 1.5 - settle * 26} ${y}) rotate(${settle * 3} 0 0)`} {...html(eyes.hairLeft)} />
        <g transform={`translate(${x * 1.5 - settle * 20} ${y}) rotate(${settle * 2.4} 1080 0)`} {...html(eyes.hairRight)} />
      </g> : null}
    </svg>
  );
};

/** Kelopak atas dan bawah; potongan gambar jatuh saat keduanya bertemu. */
const Lids = ({ k }: { k: number }) => {
  const top = -140 + k * 1240;
  const low = 2060 - k * 1010;
  return (
    <svg viewBox="0 0 1080 1920" style={{ position: "absolute", inset: 0, overflow: "visible", filter: "blur(16px)" }}>
      <path d={`M-80 -200 H1160 V${top - 130 * (1 - k)} Q540 ${top + 110 * (1 - k)} -80 ${top - 130 * (1 - k)} Z`} fill="#1d100b" />
      <path d={`M-80 2120 H1160 V${low + 110 * (1 - k)} Q540 ${low - 70 * (1 - k)} -80 ${low + 110 * (1 - k)} Z`} fill="#1d100b" />
    </svg>
  );
};

const Items = ({ items, t }: { items: Item[]; t: number }) => (
  <svg viewBox="0 0 1080 1920" style={{ position: "absolute", inset: 0, overflow: "visible" }}>
    {items.map((it, i) => {
      const a = placeAt(it.keys, t);
      if (a.o <= 0) return null;
      const [w, h] = [it.w ?? 0, it.h ?? 0];
      return <g key={i} opacity={a.o * (it.ghost?.opacity ?? 1)} style={it.ghost ? { filter: ghostStyle(it.ghost, t).filter } : undefined} transform={`translate(${a.x} ${a.y}) rotate(${a.r}) scale(${a.s})`}>
        {it.file ? <image href={staticFile(it.file)} x={-w / 2} y={-h / 2} width={w} height={h} /> : <g dangerouslySetInnerHTML={{ __html: it.html ?? "" }} />}
      </g>;
    })}
  </svg>
);

const acak = (n: number) => Math.abs(Math.sin(n * 127.1) * 43758.5453) % 1;
/** Hujan: garis jatuh dua lapis dan percikan di tanah; sama di tiap render. */
const Rain = ({ k, ground, t }: { k: number; ground: [number, number]; t: number }) => (
  <svg viewBox="0 0 1080 1920" style={{ position: "absolute", inset: 0 }}>
    {Array.from({ length: Math.round(150 * k) }, (_, i) => {
      const near = i % 3 === 0;
      const long = near ? 150 : 80;
      const y = ((acak(i) * 2200 + t * (near ? 3100 : 2200)) % 2200) - 180;
      const x = acak(i + 500) * 1240 - 40 - y * 0.06;
      return <line key={i} x1={x} y1={y} x2={x - long * 0.06} y2={y + long} stroke="#cfe0f5" strokeWidth={near ? 3.2 : 1.8} strokeLinecap="round" opacity={near ? 0.3 : 0.24} />;
    })}
    {Array.from({ length: Math.round(46 * k) }, (_, i) => {
      const life = t * 2.6 + acak(i + 900);
      const n = Math.floor(life);
      const p = life - n;
      const deep = acak(i * 7 + n * 13);
      const y = ground[0] + (ground[1] - ground[0]) * deep;
      const r = (6 + 22 * p) * (0.5 + deep);
      return <ellipse key={`p${i}`} cx={acak(i * 3 + n * 31) * 1080} cy={y} rx={r} ry={r * 0.3} fill="none" stroke="#dce9f8" strokeWidth={2.4} opacity={0.5 * (1 - p)} />;
    })}
  </svg>
);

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
  const walk = shot.steps ? stride(p, shot.steps) : { x: 0, y: 0 };
  const cam = { scale: base.scale, x: base.x + walk.x, y: base.y + walk.y };
  // saat berjalan, latar ikut membesar sama persis dengan tokoh
  const plate = shot.steps ? { transform: `translate(${cam.x}px, ${cam.y}px) scale(${cam.scale})`, transformOrigin: "510px 850px" } : { transform: `translate(${cam.x * 0.5}px, ${cam.y * 0.5}px) scale(${1 + (cam.scale - 1) * (shot.actors.length ? 0.5 : 1)})` };
  const door = shot.door;
  const step = door ? Math.max(0, Math.min(door.files.length - 1, Math.floor(easeInOut(Math.max(0, Math.min(1, (t - door.at) / door.seconds))) * (door.files.length - 1) + 0.5))) : 0;
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#1b1714" }}>
      <AbsoluteFill style={plate}>
        <Plate file={door ? door.files[step] : shot.plate} zoom={shot.zoom} at={shot.at} blur={shot.blur} />
        {/* warna suasana hanya untuk latar: warna karakter terkunci */}
        {shot.tint ? <AbsoluteFill style={{ background: shot.tint, mixBlendMode: "soft-light" }} /> : null}
      </AbsoluteFill>
      <AbsoluteFill style={{ transform: `translate(${cam.x}px, ${cam.y}px) scale(${cam.scale})`, transformOrigin: "510px 850px" }}>
        {shot.items ? <Items items={shot.items.filter((i) => i.back)} t={t} /> : null}
        {shot.actors.map((a) => {
          if (!a.inside || !door) return <Performer key={a.name} actor={a} props={props} />;
          const [top, right, bottom] = [door.box[1], door.box[2], door.box[3]];
          return (
            <AbsoluteFill key={a.name} style={{ clipPath: `polygon(${door.edges[step]}px ${top}px, ${right}px ${top}px, ${right}px ${bottom}px, ${door.edges[step]}px ${bottom}px)` }}>
              <Performer actor={a} props={props} />
            </AbsoluteFill>
          );
        })}
        {shot.items ? <Items items={shot.items.filter((i) => !i.back)} t={t} /> : null}
      </AbsoluteFill>
      {shot.rain ? <Rain {...shot.rain} t={t} /> : null}
      {shot.pov && props.eyes ? <Eyes shot={shot} props={props} t={t} x={cam.x} y={cam.y} /> : null}
      {shot.dim ? (() => {
        const k = shot.dim.from + (shot.dim.to - shot.dim.from) * easeInOut(Math.max(0, Math.min(1, (p - 0.12) / 0.78)));
        const [x, y] = shot.dim.at;
        return <AbsoluteFill style={{ opacity: k, background: `radial-gradient(ellipse ${95 - 30 * k}% ${58 - 20 * k}% at ${x}px ${y}px, rgba(8,7,20,0) 30%, rgba(8,7,20,.55) 65%, rgba(6,5,16,.94) 100%)` }} />;
      })() : null}
      {shot.call ? <CallView call={shot.call} t={t} /> : null}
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
      {props.eyes && shut(t, props.eyes.blinks) > 0 ? <Lids k={shut(t, props.eyes.blinks)} /> : null}
      {phrase && line ? (
        <div style={{ position: "absolute", left: subtitle.x, top: subtitle.y + (line.dy ?? 0), width: subtitle.width, height: subtitle.height, display: "flex", flexDirection: "column", justifyContent: "flex-end", alignItems: "center", textAlign: "center" }}>
          <div style={{ font: `900 56px/1.18 ${FONT}`, color: phrase.mark ? "#ffd84d" : "#fff", WebkitTextStroke: "11px #14151f", paintOrder: "stroke fill", maxWidth: 740, fontStyle: line.inner ? "italic" : undefined, textWrap: "balance", transform: `scale(${interpolate(t - phrase.from, [0, 0.12], [0.9, 1], { extrapolateRight: "clamp" })})` }}>{phrase.text}</div>
        </div>
      ) : null}
      {props.note ? <div style={{ position: "absolute", left: label.x, top: label.y, width: label.width, font: `700 22px ${FONT}`, textAlign: "right", color: "#fff" }}>
        <span style={{ background: "rgba(10,10,25,.72)", borderRadius: 8, padding: "4px 12px" }}>{props.note}</span>
      </div> : null}
      {props.titles?.filter((x) => t >= x.from && t < x.to).map((x) => (
        <div key={x.text} style={{ position: "absolute", left: 120, top: x.top ?? 318, width: 780, textAlign: "center", transform: `scale(${interpolate(t - x.from, [0, 0.14], [0.94, 1], { extrapolateRight: "clamp" })})` }}>
          <span style={{ display: "inline-block", background: x.gold ? "#ffd84d" : "#fff", color: "#14151f", borderRadius: 18, padding: "12px 24px", whiteSpace: "nowrap", font: `900 ${x.size ?? 39}px/1.2 ${FONT}` }}>{x.text}</span>
        </div>
      ))}
      {props.next && t >= props.next.from ? (
        <AbsoluteFill style={{ background: `rgba(10,9,16,${interpolate(t - props.next.from, [0, 0.35], [0, 0.72], { extrapolateRight: "clamp" })})`, alignItems: "center" }}>
          <div style={{ position: "absolute", top: 1130, left: 120, width: 780, textAlign: "center", color: "#fff", opacity: interpolate(t - props.next.from, [0.1, 0.4], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) }}>
            <div style={{ font: `900 76px/1.2 ${FONT}`, letterSpacing: 3, color: "#ffd84d" }}>{props.next.title}</div>
            <div style={{ font: `700 42px/1.4 ${FONT}`, marginTop: 14 }}>{props.next.text}</div>
          </div>
        </AbsoluteFill>
      ) : null}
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
