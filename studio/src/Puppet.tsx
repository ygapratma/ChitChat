import { staticFile, useVideoConfig } from "remotion";
import { Gambar } from "./Gambar";
import { HANDS, type State } from "./life";
import { elbow, limb, type Face, type Point } from "./rig";

/** Semua gambar (SVG) berasal dari berkas rupa karakter milik seri. */
export type Look = {
  id: string; seed: number; defs: string;
  back: string; torso: string; neck: string;
  headBack: string; earLeft: string; earRight: string; head: string; cheek: string; hair: string;
  /** tambahan bukaan mata; Gion 0 karena selalu mengantuk */ awake?: number;
  skin: string; skinDark: string; lidColor: string; lash: string; iris: string; browColor: string; lip: string;
  eyes: { left: Point; right: Point; rx: number; ry: number }; brow: { dy: number; length: number; width: number };
  nose: string; /** tinggi poros hidung saat menoleh; isi dengan y hidung supaya bergeser searah mulut */ nosePivot?: number; mouth: { at: Point; width: number; /** satu gigi atas ompong */ gap?: boolean };
  arm: { left: Point; right: Point; upper: number; lower: number; width: number; sleeve: string; sleeveDark: string; cuff: string; sleeveTo: number };
  /** seberapa bebas rambut depan mengayun, 0..1 */ loose: number; /** badan terbungkus kain: kaki dan lengan tidak digambar */ wrapped?: boolean; /** letak keringat (x); bawaan di pelipis kiri */ sweatX?: number;
  /** tanda di wajah (pipi, kerut, plester) pada titik `at`: ikut menoleh, mengangguk, alis, atau mulut */ marks?: { at: Point; html: string; depth?: number; follow?: "brow" | "mouth" | "cheek" }[];
  /** id clipPath bentuk kepala, supaya tanda tidak keluar dari wajah */ faceClip?: string;
  /** garis senyum dari sisi hidung ke luar sudut mulut; bentuknya dihitung dari mulut */ smileLines?: { color: string; width: number; opacity: number };
  /** kumis ikut bentuk dan gerak bibir */ moustache?: { color: string; light: string; width: number };
  /** garis mata (keriput) yang ikut menoleh, digambar dengan mata di 0,0 */ eyeMarks?: { left: string; right: string };
  /** kacamata mengikuti arah kepala */ glasses?: { color: string; lens: string; rx: number; ry: number; chain?: string };
  /** tas: tali diam di bahu, kantong mengayun dari pivot */ bag?: { strap: string; body: string; pivot: Point };
  /** kaki bersendi; sepatu digambar dengan mata kaki di 0,0 */
  leg: { hip: [Point, Point]; foot: [Point, Point]; width: number; color: string; shade: string; light: string; cuff?: string; shoe: string; /** alas kaki kedua bila berbeda sebelah */ shoeOther?: string; skirt?: boolean; /** kain sampai betis (sarung, jarik, daster): digambar di atas kaki saat berdiri */ cloth?: string };
};
export type Prop = { file: string; hand: "left" | "right"; width: number; height: number; dx: number; dy: number; rotate: number; /** hanya dipegang mulai/sampai detik ini, misalnya saat diserahkan */ from?: number; until?: number; /** ganti gambar pada detik tertentu */ swap?: { at: number; file: string }[]; /** bergetar seperti HP */ buzz?: number[] };
/** bukaan, lebar, gigi (0..1) */
export type Lips = [number, number, number];

const Svg = ({ html }: { html: string }) => <g dangerouslySetInnerHTML={{ __html: html }} />;
const at = (a: Point, b: Point, t: number): Point => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
const polar = (from: Point, degrees: number, length: number): Point => [from[0] + Math.cos((degrees * Math.PI) / 180) * length, from[1] + Math.sin((degrees * Math.PI) / 180) * length];
const Line = ({ points, color, width, opacity }: { points: Point[]; color: string; width: number; opacity?: number }) => (
  <polyline points={points.map((p) => p.join(",")).join(" ")} fill="none" stroke={color} strokeWidth={width} strokeLinecap="round" strokeLinejoin="round" opacity={opacity} />
);

/** Tangan dengan empat jari dan jempol; +x searah lengan bawah. */
const Hand = ({ look, shape, flip }: { look: Look; shape: number[]; flip: 1 | -1 }) => {
  const [a, b, c, d, spread, thumb, palm = 0] = shape;
  const lengths = [33, 37, 35, 28];
  const fingers = [a, b, c, d].map((curl, i) => {
    const row = (i - 1.5) * 12.5 * flip;
    const root: Point = [32, row];
    const angle = (i - 1.5) * 11 * spread * flip;
    const bend = Math.max(0, Math.min(1, curl));
    const middle = polar(root, angle, lengths[i] * (0.55 - 0.22 * bend));
    const tip = bend > 0.5 ? polar(middle, angle + 180, lengths[i] * 0.5 * (bend - 0.5) * 1.4) : polar(middle, angle + bend * 30 * flip, lengths[i] * 0.45 * (1 - bend));
    return { points: [root, middle, tip] as Point[], bend };
  });
  const base: Point = [4, -20 * flip];
  const knuckle = polar(base, -thumb * flip, 17);
  const thumbPoints: Point[] = [base, knuckle, polar(knuckle, -thumb * 0.55 * flip, 15)];
  const draw = (points: Point[], width: number, key: string | number) => (
    <g key={key}><Line points={points} color={look.skinDark} width={width + 4.5} /><Line points={points} color={look.skin} width={width} /></g>
  );
  return (
    <g>
      {fingers.map((f, i) => draw(f.points.slice(0, f.bend > 0.5 ? 2 : 3), 13.5, i))}
      <rect x="-14" y="-27" width="54" height="54" rx="22" fill={look.skin} />
      {palm > 0.02 ? <g opacity={Math.min(1, palm)}>
        <ellipse cx="16" cy="0" rx="21" ry="20" fill="#fff" opacity="0.2" />
        <path d={`M30 ${-16 * flip} Q12 ${-10 * flip} 8 ${15 * flip} M33 ${3 * flip} Q20 ${1 * flip} 12 ${-9 * flip}`} fill="none" stroke={look.skinDark} strokeWidth="2.6" strokeLinecap="round" opacity="0.7" />
        {fingers.map((f, i) => <path key={i} d={`M${f.points[0][0] + 6} ${f.points[0][1]} L${f.points[2][0]} ${f.points[2][1]}`} stroke="#fff" strokeWidth="6" strokeLinecap="round" opacity="0.16" />)}</g> : null}
      {fingers.map((f, i) => (f.bend > 0.5 ? draw([f.points[1], f.points[2]], 12.5, i) : null))}
      {draw(thumbPoints, 15, "jempol")}
    </g>
  );
};

const ease = (t: number) => { const x = Math.min(1, Math.max(0, t)); return x * x * (3 - 2 * x); };

/** Lengan sebagai satu bentuk lunak yang mengecil ke pergelangan: tanpa engsel dan tanpa garis tepi di bahu. */
export const Arm = ({ look, side, target, shape, wrist, shoulder, prop, swing, flare = 0 }: { look: Look; side: "left" | "right"; target: Point; shape: number[]; wrist: number; shoulder: Point; prop?: Prop;
  /** siku dibuka ke luar, 0..1 */ flare?: number;
  /** ayunan dari bahu: bobot, sudut lengan atas, tekukan siku, arah hadap */ swing?: [number, number, number, 1 | -1] }) => {
  const { arm } = look;
  const close = limb(shoulder, target, arm.upper, arm.lower, side === "left" ? -1 : 1);
  const wide = flare > 0.001 ? elbow(shoulder, target, arm.upper, arm.lower, side === "left" ? 1 : -1) : close;
  const placed = { elbow: at(close.elbow, wide.elbow, flare), hand: at(close.hand, wide.hand, flare) };
  const free = swing?.[0] ?? 0;
  const [e, h] = free > 0.001 ? ((): [Point, Point] => {
    const [, up, bend, way] = swing!;
    const a = (up * Math.PI) / 180, b = ((up + bend) * Math.PI) / 180;
    const el: Point = [shoulder[0] + way * Math.sin(a) * arm.upper, shoulder[1] + Math.cos(a) * arm.upper];
    return [at(placed.elbow, el, free), at(placed.hand, [el[0] + way * Math.sin(b) * arm.lower, el[1] + Math.cos(b) * arm.lower], free)];
  })() : [placed.elbow, placed.hand];
  const s = shoulder;
  const w = arm.width;
  const curve = (t: number): Point => {
    // 0 bahu, 1 siku, 2 pergelangan; sudut siku dibulatkan
    const r = 0.52 - 0.2 * free;
    if (t < 1 - r) return at(s, e, t);
    if (t > 1 + r) return at(e, h, t - 1);
    const u = (t - 1 + r) / (2 * r);
    return at(at(at(s, e, 1 - r), e, u), at(e, at(e, h, r), u), u);
  };
  const STEPS = 30;
  const run = (from: number, to: number, width: (t: number) => number, color: string, shift: Point = [0, 0]) =>
    Array.from({ length: STEPS }, (_, i) => {
      const t0 = from + ((to - from) * i) / STEPS;
      const t1 = from + ((to - from) * (i + 1)) / STEPS;
      const a = curve(t0);
      const b = curve(t1);
      return <line key={i} x1={a[0] + shift[0]} y1={a[1] + shift[1]} x2={b[0] + shift[0] + 0.01} y2={b[1] + shift[1]} stroke={color} strokeWidth={width((t0 + t1) / 2)} strokeLinecap="round" />;
    });
  const skin = (t: number) => w * (0.66 - 0.2 * ease(t - 0.7));
  const cloth = (t: number) => w * (1 - 0.2 * ease(t / 1.6));
  const end = curve(arm.sleeveTo);
  const stop = arm.sleeveTo - (w * 0.36) / arm.upper;
  const near = curve(arm.sleeveTo - 0.06);
  const cuffAngle = (Math.atan2(end[1] - near[1], end[0] - near[0]) * 180) / Math.PI;
  const cuffWidth = cloth(arm.sleeveTo) + 5;
  const before = curve(1.8);
  const angle = (Math.atan2(h[1] - before[1], h[0] - before[0]) * 180) / Math.PI;
  return (
    <g>
      {run(Math.min(1, arm.sleeveTo), 2, (t) => skin(t) + 4, look.skinDark)}
      {run(Math.min(1, arm.sleeveTo) - 0.2, 2, skin, look.skin)}
      {prop ? (
        <Gambar href={staticFile(prop.file)} x={h[0] - prop.width / 2 + prop.dx} y={h[1] - prop.height / 2 + prop.dy} width={prop.width} height={prop.height}
          transform={`rotate(${prop.rotate + wrist} ${h[0]} ${h[1]})`} />
      ) : null}
      <g transform={`translate(${h[0]} ${h[1]}) rotate(${angle + Math.max(-32, Math.min(32, wrist))}) scale(0.94)`}><Hand look={look} shape={shape} flip={side === "left" ? 1 : -1} /></g>
      {run(0.3, stop, (t) => cloth(t) + 5 * ease((t - 0.3) / 0.35), arm.sleeveDark)}
      {run(0, stop, cloth, arm.sleeve)}
      <rect x={-22} y={-cuffWidth / 2} width={27} height={cuffWidth} rx={10} fill={arm.cuff} transform={`translate(${end[0]} ${end[1]}) rotate(${cuffAngle})`} />
    </g>
  );
};

/** Kaki berkain: betis dan sandal bergerak di bawah kain, kain ikut condong ke kaki yang melangkah. */
const ClothLegs = ({ look, hipShift, feet, bob, turn }: { look: Look; hipShift: number; feet: [Point, Point]; bob: number; turn: number }) => {
  const { leg } = look;
  const spread = (feet[0][0] + feet[1][0]) / 2;
  return (
    <g>
      {([0, 1] as const).map((i) => {
        const side = i === 0 ? -1 : 1;
        const facing = Math.abs(turn) > 0.45 ? Math.sign(turn) : side;
        const ankle: Point = [leg.foot[i][0] + feet[i][0], leg.foot[i][1] + feet[i][1]];
        const up: Point = [leg.foot[i][0] + feet[i][0] * 0.4, leg.foot[i][1] - 170];
        return (
          <g key={i}>
            <g transform={`translate(${ankle[0]} ${ankle[1]}) scale(${facing} 1)`}><Svg html={i ? leg.shoeOther ?? leg.shoe : leg.shoe} /></g>
            <Line points={[up, at(ankle, up, 0.12)]} color={look.skinDark} width={46} /><Line points={[up, at(ankle, up, 0.14)]} color={look.skin} width={36} />
          </g>
        );
      })}
      <g transform={`translate(${hipShift} ${-bob}) translate(300 ${leg.hip[0][1]}) skewX(${-spread * 0.12}) translate(-300 ${-leg.hip[0][1]})`}><Svg html={leg.cloth!} /></g>
    </g>
  );
};

const Legs = ({ look, hipShift, feet, bob, turn, stepping }: { look: Look; hipShift: number; feet: [Point, Point]; bob: number; turn: number; stepping: number }) => {
  const { leg } = look;
  // melangkah ke samping: kedua lutut menekuk ke arah jalan, bukan keluar
  const aside = stepping * ease((Math.abs(turn) - 0.3) / 0.3);
  if (leg.cloth) return <ClothLegs look={look} hipShift={hipShift} feet={feet} bob={bob} turn={turn} />;
  return (
    <g>
      {([0, 1] as const).map((i) => {
        const hip: Point = [leg.hip[i][0] + hipShift, leg.hip[i][1] - bob];
        const ankle: Point = [leg.foot[i][0] + feet[i][0], leg.foot[i][1] + feet[i][1]];
        const half = (leg.foot[i][1] - leg.hip[i][1]) / 2 + 3;
        const knee = elbow(hip, ankle, half, half, (i === 0 ? 0.55 : -0.55) * (1 - aside) - Math.sign(turn) * 0.95 * aside).elbow;
        const side = i === 0 ? -1 : 1;
        const facing = Math.abs(turn) > 0.45 ? Math.sign(turn) : side;
        return (
          <g key={i}>
            <g transform={`translate(${ankle[0]} ${ankle[1]}) rotate(${Math.min(0, feet[i][1]) * -0.35 * facing}) scale(${facing} 1)`}><Svg html={i ? leg.shoeOther ?? leg.shoe : leg.shoe} /></g>
            <Line points={[hip, knee, leg.skirt ? ankle : at(ankle, knee, 0.26)]} color={leg.shade} width={leg.width} />
            {leg.skirt ? null : <Line points={[[hip[0] - 14 * side, hip[1]], [knee[0] - 12 * side, knee[1]], at(ankle, knee, 0.36)]} color={leg.color} width={leg.width * 0.68} />}
            {leg.skirt ? null : <Line points={[[hip[0] + 20 * side, hip[1] + 20], [knee[0] + 22 * side, knee[1]]]} color={leg.light} width={leg.width * 0.2} opacity={0.7} />}
            {leg.cuff ? <rect x={-leg.width / 2 - 7} y={-34} width={leg.width + 14} height={46} rx={7} fill={leg.cuff} transform={`translate(${ankle[0]} ${ankle[1]}) rotate(${(Math.atan2(ankle[1] - knee[1], ankle[0] - knee[0]) * 180) / Math.PI - 90})`} /> : null}
          </g>
        );
      })}
    </g>
  );
};

/** Duduk menghadap penonton: badan turun, paha memendek ke arah kamera, betis tegak. */
const SIT = 170;
const Lap = ({ look, feet }: { look: Look; feet: [Point, Point] }) => {
  const { leg } = look;
  const y = leg.hip[0][1] + SIT;
  return (
    <g>
      <Line points={[[leg.hip[0][0], y - 40], [leg.hip[1][0], y - 40]]} color={leg.shade} width={leg.width - 4} />
      {([0, 1] as const).map((i) => {
        const side = i === 0 ? -1 : 1;
        const hip: Point = [leg.hip[i][0], leg.hip[i][1] + SIT - 48];
        const knee: Point = [leg.hip[i][0] + side * 16, leg.hip[i][1] + SIT + 14];
        const ankle: Point = [leg.foot[i][0] + side * 6 + feet[i][0], leg.foot[i][1] + feet[i][1]];
        return (
          <g key={i}>
            <g transform={`translate(${ankle[0]} ${ankle[1]}) scale(${side} 1)`}><Svg html={i ? leg.shoeOther ?? leg.shoe : leg.shoe} /></g>
            <Line points={[knee, leg.skirt ? ankle : at(ankle, knee, 0.3)]} color={leg.shade} width={leg.width} />
            <Line points={[hip, knee]} color={leg.shade} width={leg.width + 12} />
            <Line points={[hip, at(knee, hip, 0.12)]} color={leg.color} width={leg.width - 6} />
            <Line points={[[knee[0] + side * 16, knee[1] - 26], [knee[0] + side * 22, knee[1] - 6]]} color={leg.light} width={leg.width * 0.2} opacity={0.6} />
          </g>
        );
      })}
    </g>
  );
};

const Eye = ({ look, c, face, side, squeeze }: { look: Look; c: Point; face: Face; side: 1 | -1; squeeze: number }) => {
  const { rx, ry } = look.eyes;
  const open = Math.max(0, face.open + (look.awake ?? 0) * Math.min(1, face.open * 2) * (face.open < 0.9 ? 1 : 0));
  const wide = open > 1 ? 1 + (open - 1) * 0.9 : 1;
  const RY = ry * wide;
  const lid = -RY + 2 * RY * (1 - Math.min(1, open)) * 0.94;
  const low = RY - Math.max(0, face.smile - 0.5) * RY * 0.5;
  const id = `${look.id}-eye${side}`;
  // garis kelopak mengikuti lengkung bola mata
  const span = rx * Math.sqrt(Math.max(0.02, 1 - (lid / RY) ** 2 * 0.72));
  const sag = open < 0.2 ? (face.smile > 0.7 ? -16 : 9) : lid < 0 ? -RY * 0.24 : -2;
  const iris = ry * 0.6;
  return (
    <g transform={`translate(${c[0]} ${c[1]}) scale(${squeeze} 1)`}>
      <clipPath id={id}><ellipse rx={rx} ry={RY} /></clipPath>
      <ellipse rx={rx + 5} ry={RY + 6} fill={look.lidColor} />
      <g clipPath={`url(#${id})`}>
        <rect x={-rx} y={Math.max(-RY, lid - 12)} width={rx * 2} height={RY * 2} fill="#f7ecdf" />
        <g transform={`translate(${face.lookX * rx * 0.44} ${face.lookY * RY * 0.35 + (open < 0.8 ? RY * 0.14 : 0)})`}>
          <circle r={iris} fill={look.iris} /><circle r={iris * 0.55} fill="#150c08" />
          <circle cx={iris * 0.35} cy={-iris * 0.35} r={iris * 0.23} fill="#fff" opacity="0.9" />
          {face.tears > 0 ? <circle cx={-iris * 0.4} cy={iris * 0.4} r={iris * 0.3} fill="#fff" opacity={0.7 * face.tears} /> : null}
        </g>
        {face.tears > 0 ? <ellipse cy={RY * 0.94} rx={rx} ry={RY * 0.3} fill="#bfe2f3" opacity={0.8 * face.tears} /> : null}
        <path d={`M${-rx - 8} ${-RY - 20} H${rx + 8} V${lid} Q0 ${lid + sag * 1.6} ${-rx - 8} ${lid} Z`} fill={look.lidColor} />
        <path d={`M${-rx} ${RY + 9} V${low} Q0 ${low - Math.max(0, face.smile - 0.5) * 14} ${rx} ${low} V${RY + 9} Z`} fill={look.skin} />
      </g>
      <path d={`M${-span} ${lid} Q0 ${lid + sag * 1.6} ${span} ${lid} l${side * 7} -4`} stroke={look.lash} strokeWidth="7" strokeLinecap="round" fill="none" />
    </g>
  );
};

const Mouth = ({ look, face, lips, center, squeeze }: { look: Look; face: Face; lips?: Lips; center: Point; squeeze: number }) => {
  const [x, y] = center;
  const open = lips ? lips[0] : face.mouth;
  const wide = lips ? lips[1] : 1 - face.mouth * 0.18;
  const w = (look.mouth.width / 2) * wide * (1 + Math.abs(face.smile) * 0.25) * squeeze;
  const curve = face.smile * 34 * (lips ? 0.35 + 0.65 * Math.min(1, wide) : 1);
  if (open < 0.05) {
    return <path d={`M${x - w} ${y - curve * 0.35} Q${x} ${y + curve} ${x + w} ${y - curve * 0.35}`} stroke={look.lip} strokeWidth="6.5" strokeLinecap="round" fill="none" />;
  }
  const h = 5 + open * 52;
  const corner = y - curve * 0.4;
  const d = `M${x - w} ${corner} C${x - w * 0.6} ${y - 8 - h * 0.2 + curve * 0.3} ${x + w * 0.6} ${y - 8 - h * 0.2 + curve * 0.3} ${x + w} ${corner} C${x + w * 0.98} ${y + h * 0.75} ${x + w * 0.55} ${y + h + curve * 0.15} ${x} ${y + h + curve * 0.15} C${x - w * 0.55} ${y + h + curve * 0.15} ${x - w * 0.98} ${y + h * 0.75} ${x - w} ${corner} Z`;
  const id = `${look.id}-mouth`;
  const teeth = lips ? lips[2] : 0.8;
  return (
    <g>
      <clipPath id={id}><path d={d} /></clipPath>
      <path d={d} fill="#54180f" stroke={look.lip} strokeWidth={5 + Math.max(0, 0.75 - wide) * 14} strokeLinejoin="round" />
      <g clipPath={`url(#${id})`}>
        <ellipse cx={x} cy={y + h + 7} rx={w * 0.74} ry={h * 0.46} fill="#cf5f52" />
        <rect x={x - w * 0.85} y={y - 34} width={w * 1.7} height={(30 + Math.min(9, h * 0.22)) * teeth + 6} rx="6" fill="#fff6ea" opacity={teeth > 0.15 ? 1 : 0} />
        {look.mouth.gap && teeth > 0.15 ? <rect x={x + w * 0.08} y={y - 34} width={w * 0.3} height={(30 + Math.min(9, h * 0.22)) * teeth + 7} rx="4" fill="#54180f" /> : null}
      </g>
    </g>
  );
};

/** Kumis menempel di bibir atas: melebar dan terangkat saat senyum, turun saat sedih, naik sedikit saat mulut terbuka. */
const Moustache = ({ look, face, lips, center, squeeze }: { look: Look; face: Face; lips?: Lips; center: Point; squeeze: number }) => {
  if (!look.moustache) return null;
  const { color, light, width } = look.moustache;
  const open = lips ? lips[0] : face.mouth;
  const w = (width / 2) * (1 + face.smile * 0.07);
  const tip = -face.smile * 13;
  return (
    <g transform={`translate(${center[0]} ${center[1] - 20 - open * 9}) scale(${squeeze} 1)`}>
      <path d={`M0 -13 Q${-w * 0.5} -21 ${-w} ${13 + tip} Q${-w * 0.55} ${21 + tip * 0.35} 0 9 Q${w * 0.55} ${21 + tip * 0.35} ${w} ${13 + tip} Q${w * 0.5} -21 0 -13Z`} fill={color} />
      <path d={`M${-w * 0.16} -7 Q${-w * 0.5} -8 ${-w * 0.78} ${8 + tip * 0.8} M${w * 0.16} -7 Q${w * 0.5} -8 ${w * 0.78} ${8 + tip * 0.8}`} stroke={light} strokeWidth="4" strokeLinecap="round" fill="none" />
    </g>
  );
};

/** Titik di permukaan kepala bulat: menoleh menggeser dan memipihkan sesuai kedalaman. */
const YAW = 0.31;
const onHead = (x: number, turn: number, depth = 1): { x: number; squeeze: number } => {
  const theta = Math.asin(Math.max(-0.95, Math.min(0.95, (x - 300) / 172)));
  const seen = Math.max(-1.35, Math.min(1.35, theta + turn * YAW));
  return { x: 300 + 172 * depth * Math.sin(seen), squeeze: Math.max(0.3, Math.cos(seen) / Math.cos(theta)) };
};

export const Puppet = ({ look, state, lips, breath, props = [], frame, sit = false, cry = false }: { /** air mata mengalir di kedua pipi */ cry?: boolean; look: Look; state: State; lips?: Lips; breath: number; props?: Prop[]; frame: number; sit?: boolean }) => {
  const { pose, face } = state;
  const turn = Math.max(-1.15, Math.min(1.15, pose.turn));
  const chest = Math.max(-1, Math.min(1, pose.chest));
  const place = (p: Point, depth?: number) => { const q = onHead(p[0], turn, depth); return { at: [q.x, p[1] + pose.nod * 13] as Point, squeeze: q.squeeze }; };
  const left = place(look.eyes.left);
  const right = place(look.eyes.right);
  const cheek = onHead(338, turn);
  const nose = place([300, 400], 1.16);
  const mouth = place(look.mouth.at, 1.04);
  const brow = (eye: { at: Point; squeeze: number }, side: 1 | -1) => {
    const y = eye.at[1] + look.brow.dy + face.browY;
    const l = (look.brow.length / 2) * eye.squeeze;
    const inner = -face.browTilt * 15;
    const outer = face.browTilt * 9;
    return <path d={`M${eye.at[0] - side * l} ${y + inner + 3} Q${eye.at[0]} ${y - 14 + (inner + outer) / 2} ${eye.at[0] + side * l} ${y + outer + 7}`} stroke={look.browColor} strokeWidth={look.brow.width} strokeLinecap="round" fill="none" />;
  };
  const { fps } = useVideoConfig();
  const held = (hand: "left" | "right"): Prop | undefined => {
    const t = frame / fps;
    const p = props.find((x) => x.hand === hand && t >= (x.from ?? -1) && t < (x.until ?? 1e9));
    if (!p?.swap && !p?.buzz) return p;
    const file = (p.swap ?? []).reduce((now, s) => (t >= s.at ? s.file : now), p.file);
    const shake = (p.buzz ?? []).reduce((sum, at) => { const d = t - at; return sum + ((d > 0 && d < 0.22) || (d > 0.34 && d < 0.56) ? Math.sin(d * 150) * 9 : 0); }, 0);
    return { ...p, file, dx: p.dx + shake, rotate: p.rotate + shake * 0.5 };
  };
  const drop = (frame % 50) / 50;
  const narrow = Math.cos(chest * 0.55);
  const shoulder = (p: Point): Point => [300 + (p[0] - 300) * narrow + chest * 12, p[1] - pose.shrug * 24 - breath * 3];
  const open = lips ? lips[0] : face.mouth;
  const jaw = open * 5;
  const lift = -breath * 5 - state.bob + (sit ? SIT : 0);
  const way = turn < 0 ? -1 : 1;
  const { weight } = state.arms;
  /** 0 tampak depan .. 1 menyamping: kedua bahu merapat ke tengah */
  const side3 = ease((Math.abs(turn) - 0.25) / 0.4);
  const armOf = (side: "left" | "right") => {
    const prop = held(side), r = side === "right";
    const [up, bend] = state.arms[side];
    const s = shoulder(look.arm[side]);
    return <Arm key={side} look={look} side={side} target={r ? pose.right : pose.left} flare={state.flare} shape={prop ? HANDS.pegang : r ? state.handR : state.handL} wrist={r ? pose.wristR : pose.wristL} prop={prop}
      shoulder={prop ? s : [s[0] + ((300 - s[0]) * 0.42 * side3 + way * up * 0.3) * weight, s[1] + 6 * side3 * weight]} swing={prop ? undefined : [weight, up, bend, way]} />;
  };
  /** lengan sisi jauh lewat di belakang badan saat berayun menyamping */
  const hidden = weight > 0.5 && Math.abs(turn) > 0.45 ? (way < 0 ? "left" : "right") : null;
  return (
    <svg viewBox="0 0 600 1400" width="100%" height="100%" style={{ overflow: "visible", position: "absolute", inset: 0 }}>
      <defs dangerouslySetInnerHTML={{ __html: look.defs }} />
      {sit || look.wrapped ? null : <Legs look={look} hipShift={pose.hip} feet={state.feet} bob={state.bob} turn={turn} stepping={state.stepping} />}
      <g transform={`translate(${pose.hip} ${lift}) rotate(${pose.lean} 300 980)`}>
        {look.wrapped || !hidden ? null : armOf(hidden)}
        <g transform={`translate(${300 + chest * 6} 600) skewX(${state.hem * 0.8}) scale(${narrow * 0.5 + 0.5} 1) translate(-300 -600)`}><Svg html={look.back} /></g>
        <g transform={`translate(${chest * 9} ${-pose.shrug * 8})`}><Svg html={look.neck} /></g>
        <g transform={`translate(${300 + chest * 10} 600) skewX(${state.hem * 0.45}) scale(${narrow} ${1 + breath * 0.006}) translate(-300 -600)`}><Svg html={look.torso} /></g>
        <g transform={`translate(${turn * 7} ${pose.nod * 12 - pose.shrug * 5}) rotate(${pose.tilt} 300 535) translate(300 535) scale(${2 - state.stretch} ${state.stretch}) translate(-300 -535)`}>
          <g transform={`translate(${-turn * 13} ${-pose.nod * 5}) rotate(${state.hair * 0.55} 300 250)`}><Svg html={look.headBack} /></g>
          <g transform={`translate(${turn > 0 ? turn * 5 : -turn * 26} ${-pose.nod * 9})`}><Svg html={look.earLeft} /></g>
          <g transform={`translate(${turn > 0 ? -turn * 26 : turn * 5} ${-pose.nod * 9})`}><Svg html={look.earRight} /></g>
          <g transform={`translate(300 520) scale(${1 - Math.abs(turn) * 0.015} ${1 + jaw * 0.004}) skewX(${-turn * 1.6}) translate(-300 -520)`}><Svg html={look.head} /></g>
          {face.blush > 0 ? <g fill="#d9483a" opacity={0.28 * face.blush}>
            <ellipse cx={left.at[0] - 20 * left.squeeze} cy={left.at[1] + 58} rx={36 * left.squeeze} ry="19" /><ellipse cx={right.at[0] + 20 * right.squeeze} cy={right.at[1] + 58} rx={36 * right.squeeze} ry="19" /></g> : null}
          <g transform={`translate(${cheek.x - 338 * cheek.squeeze} ${pose.nod * 13 + jaw * 0.5}) scale(${cheek.squeeze} 1)`}><Svg html={look.cheek} /></g>
          <g clipPath={look.faceClip ? `url(#${look.faceClip})` : undefined}>{look.marks?.map((m, i) => {
            const q = place(m.at, m.depth);
            const y = m.follow === "brow" ? face.browY * 0.4 : m.follow === "mouth" ? jaw * 0.6 + open * 16 : m.follow === "cheek" ? -Math.max(0, face.smile) * 6 : jaw * 0.3;
            return <g key={i} transform={`translate(${q.at[0]} ${q.at[1] + y}) scale(${q.squeeze} 1) translate(${-m.at[0]} ${-m.at[1]})`}><Svg html={m.html} /></g>;
          })}</g>
          {look.smileLines ? <g clipPath={look.faceClip ? `url(#${look.faceClip})` : undefined}>{([-1, 1] as const).map((side) => {
            const from = place([300 + side * 47, 433]);
            const near = place([300 + side * 66, look.mouth.at[1]]).squeeze;
            const half = (look.mouth.width / 2) * (1 + Math.abs(face.smile) * 0.25) * mouth.squeeze;
            const x = mouth.at[0] + side * (half + (20 + 5 * Math.max(0, face.smile)) * near);
            const y = mouth.at[1] + jaw * 0.6 - 7 - face.smile * 8 + open * 12;
            return <path key={side} d={`M${from.at[0]} ${from.at[1]} Q${(from.at[0] + x) / 2 + side * (11 + 8 * Math.max(0, face.smile)) * near} ${(from.at[1] + y) / 2 - 3} ${x} ${y}`}
              fill="none" stroke={look.smileLines!.color} strokeWidth={look.smileLines!.width} strokeLinecap="round" opacity={look.smileLines!.opacity} />;
          })}</g> : null}
          {look.eyeMarks ? [left, right].map((eye, i) => <g key={i} transform={`translate(${eye.at[0]} ${eye.at[1]}) scale(${eye.squeeze} 1)`}><Svg html={i ? look.eyeMarks!.right : look.eyeMarks!.left} /></g>) : null}
          <Eye look={look} c={left.at} face={face.wink ? { ...face, open: face.open * (1 - Math.min(1, face.wink)) } : face} side={-1} squeeze={left.squeeze} />
          <Eye look={look} c={right.at} face={face} side={1} squeeze={right.squeeze} />
          <g transform={`translate(${nose.at[0]} ${pose.nod * 17 + (look.nosePivot ?? 0)}) skewX(${-turn * 7}) scale(${1 - Math.abs(turn) * 0.1} 1) translate(-300 ${-(look.nosePivot ?? 0)})`}><Svg html={look.nose} /></g>
          <Mouth look={look} face={face} lips={lips} center={[mouth.at[0], mouth.at[1] + jaw * 0.6]} squeeze={mouth.squeeze} />
          <Moustache look={look} face={face} lips={lips} center={[mouth.at[0], mouth.at[1] + jaw * 0.6]} squeeze={mouth.squeeze} />
          <g transform={`translate(${300 + turn * 9} ${330 + pose.nod * 7}) skewX(${-state.hair * 0.9 * look.loose}) scale(${1.05 - look.loose * 0.05} ${1 - Math.abs(state.hair) * 0.002}) translate(-300 -330)`}><Svg html={look.hair} /></g>
          {brow(left, -1)}{brow(right, 1)}
          {look.glasses ? <g fill={look.glasses.lens} stroke={look.glasses.color} strokeWidth="8" strokeLinejoin="round">
            {look.glasses.chain ? <path d={`M${128 + turn * 14} 372 Q${116 + turn * 8} 500 ${196} 596 M${474 + turn * 14} 372 Q${486 + turn * 8} 500 ${406} 596`} fill="none" stroke={look.glasses.chain} strokeWidth="5" strokeDasharray="1 9" strokeLinecap="round" /> : null}
            {[left, right].map((eye, i) => {
              const { rx, ry } = look.glasses!;
              const o = i ? 1 : -1;
              const [x, y] = [eye.at[0], eye.at[1] + 6];
              const r = rx * eye.squeeze;
              return <g key={i}>
                <path d={`M${x + o * (r + 1)} ${y - 14} L${i ? 474 + turn * 12 : 128 + turn * 12} ${368 + pose.nod * 4}`} fill="none" />
                <path d={`M${x - o * r} ${y - ry * 0.55} Q${x} ${y - ry * 1.12} ${x + o * r * 1.14} ${y - ry * 0.98} Q${x + o * r * 1.12} ${y + ry * 0.7} ${x} ${y + ry} Q${x - o * r * 1.06} ${y + ry * 0.8} ${x - o * r} ${y - ry * 0.55}Z`} />
              </g>;
            })}
            <path d={`M${left.at[0] + look.glasses.rx * left.squeeze} ${left.at[1] - 8} Q${nose.at[0]} ${left.at[1] - 22} ${right.at[0] - look.glasses.rx * right.squeeze} ${right.at[1] - 8}`} fill="none" />
          </g> : null}
          {face.sweat > 0.02 ? <path transform={`translate(${(look.sweatX ?? (look.glasses ? 150 : 166)) + turn * 6} ${look.glasses ? 222 + drop * 42 : 285 + drop * 95})`} opacity={face.sweat * (1 - drop) * 0.95} d="M0 -24 Q17 4 0 13 Q-17 4 0 -24Z" fill="#8fd0ef" stroke="#fff" strokeWidth="3" /> : null}
          {cry ? [left, right].map((eye, i) => {
            const x = eye.at[0] + (i ? 12 : -12) * eye.squeeze, y = eye.at[1] + 34, long = 92;
            return <g key={i}>
              <path d={`M${x - 7} ${y} Q${x + (i ? 5 : -5)} ${y + long / 2} ${x + (i ? 3 : -3)} ${y + long} M${x + 7} ${y}`} fill="none" stroke="#bfe6f7" strokeWidth={11} strokeLinecap="round" opacity={0.75} />
              {[0, 0.5].map((shift) => { const q = (frame / 27 + shift + i * 0.23) % 1; return <path key={shift} transform={`translate(${x + (i ? 3 : -3) * q} ${y + 10 + q * (long + 26)}) scale(1.25)`} opacity={Math.min(1, (1 - q) * 4)} d="M0 -15 Q11 4 0 10 Q-11 4 0 -15Z" fill="#dff4fc" stroke="#6fb6d6" strokeWidth={2.5} />; })}
            </g>;
          }) : null}
          {face.tears > 0.6 && !cry ? <path transform={`translate(${right.at[0] + 25 * right.squeeze} ${right.at[1] + 38 + drop * 68})`} opacity={1 - drop} d="M0 -15 Q11 4 0 10 Q-11 4 0 -15Z" fill="#a8dcf2" /> : null}
        </g>
        {look.bag ? <g transform={`translate(${chest * 10} 0)`}>
          <Svg html={look.bag.strap} /><g transform={`rotate(${state.bag} ${look.bag.pivot[0]} ${look.bag.pivot[1]})`}><Svg html={look.bag.body} /></g></g> : null}
        {/* paha di atas ujung baju, di bawah lengan */}
        {sit ? <g transform={`translate(0 ${-lift})`}><Lap look={look} feet={state.feet} /></g> : null}
        {look.wrapped ? null : <>{hidden === "left" ? null : armOf("left")}{hidden === "right" ? null : armOf("right")}</>}
      </g>
    </svg>
  );
};
