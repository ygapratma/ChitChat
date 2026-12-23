import { staticFile } from "remotion";
import { bendFor, elbow, type Body, type Face, type Point } from "./rig";

/** Semua gambar (SVG) berasal dari berkas rupa karakter milik seri. */
export type Look = {
  id: string; seed: number; defs: string;
  back: string; legs: string; torso: string; front: string; neck: string;
  headBack: string; ears: string; head: string; cheek: string; hair: string; glasses?: string;
  /** tambahan bukaan mata; Gion 0 karena selalu mengantuk */ awake?: number;
  skin: string; skinDark: string; lidColor: string; lash: string; iris: string; browColor: string; lip: string;
  eyes: { left: Point; right: Point; rx: number; ry: number }; brow: { dy: number; length: number; width: number };
  nose: string; mouth: { at: Point; width: number };
  arm: { left: Point; right: Point; upper: number; lower: number; width: number; sleeve: string; sleeveDark: string; cuff: string; sleeveTo: number };
};
export type Prop = { file: string; hand: "left" | "right"; width: number; height: number; dx: number; dy: number; rotate: number };

const Svg = ({ html }: { html: string }) => <g dangerouslySetInnerHTML={{ __html: html }} />;
const at = (a: Point, b: Point, t: number): Point => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];

const Arm = ({ look, side, target, prop }: { look: Look; side: "left" | "right"; target: Point; prop?: Prop }) => {
  const { arm } = look;
  const s = arm[side];
  const joint = elbow(s, target, arm.upper, arm.lower, bendFor(s, target, side === "left" ? -1 : 1));
  const w = arm.width;
  const { elbow: e, hand: h } = joint;
  // sleeveTo: 0..1 lengan atas, 1..2 sampai lengan bawah
  const long = arm.sleeveTo > 1;
  const end = long ? at(e, h, arm.sleeveTo - 1) : at(s, e, arm.sleeveTo);
  const angle = (Math.atan2(h[1] - e[1], h[0] - e[0]) * 180) / Math.PI;
  const cuffAngle = long ? angle : (Math.atan2(e[1] - s[1], e[0] - s[0]) * 180) / Math.PI;
  const line = (points: Point[], color: string, width: number) => (
    <polyline points={points.map((p) => p.join(",")).join(" ")} fill="none" stroke={color} strokeWidth={width} strokeLinecap="round" strokeLinejoin="round" />
  );
  const flip = side === "left" ? 1 : -1;
  return (
    <g>
      {line([s, e, h], look.skinDark, w * 0.66)}
      {line([at(s, e, 0.02), e, h], look.skin, w * 0.56)}
      {prop ? (
        <image href={staticFile(prop.file)} x={h[0] - prop.width / 2 + prop.dx} y={h[1] - prop.height / 2 + prop.dy} width={prop.width} height={prop.height}
          transform={`rotate(${prop.rotate} ${h[0]} ${h[1]})`} />
      ) : null}
      <g transform={`translate(${h[0]} ${h[1]}) rotate(${angle})`}>
        <ellipse cx="14" cy="0" rx="35" ry="29" fill={look.skin} />
        <path d="M22 -20 Q46 -20 48 -8 Q50 4 47 14 Q40 25 22 24" fill={look.skin} />
        <path d="M30 -8 L48 -9 M31 3 L50 3 M29 14 L45 14" stroke={look.skinDark} strokeWidth="3.5" strokeLinecap="round" opacity="0.65" />
        <ellipse cx="13" cy={-25 * flip} rx="20" ry="10" transform={`rotate(${-28 * flip} 13 ${-25 * flip})`} fill={look.skin} stroke={look.skinDark} strokeWidth="2" strokeOpacity="0.4" />
      </g>
      {line(long ? [s, e, end] : [s, end], look.arm.sleeveDark, w + 7)}
      {line(long ? [s, e, end] : [s, end], look.arm.sleeve, w)}
      <rect x={-15} y={-(w + 14) / 2} width={30} height={w + 14} rx={11} fill={arm.cuff} transform={`translate(${end[0]} ${end[1]}) rotate(${cuffAngle})`} />
    </g>
  );
};

const Eye = ({ look, c, face, side }: { look: Look; c: Point; face: Face; side: 1 | -1 }) => {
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
    <g transform={`translate(${c[0]} ${c[1]})`}>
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

const Mouth = ({ look, face }: { look: Look; face: Face }) => {
  const { at: [x, y], width } = look.mouth;
  const w = (width / 2) * (1 + Math.abs(face.smile) * 0.25 - face.mouth * 0.18);
  const curve = face.smile * 34;
  if (face.mouth < 0.06) {
    return <path d={`M${x - w} ${y - curve * 0.35} Q${x} ${y + curve} ${x + w} ${y - curve * 0.35}`} stroke={look.lip} strokeWidth="6.5" strokeLinecap="round" fill="none" />;
  }
  const h = 8 + face.mouth * 50;
  const d = `M${x - w} ${y - curve * 0.4} Q${x} ${y - 9 - h * 0.18 + curve * 0.35} ${x + w} ${y - curve * 0.4} Q${x + w * 0.86} ${y + h} ${x} ${y + h + curve * 0.2} Q${x - w * 0.86} ${y + h} ${x - w} ${y - curve * 0.4} Z`;
  const id = `${look.id}-mouth`;
  return (
    <g>
      <clipPath id={id}><path d={d} /></clipPath>
      <path d={d} fill="#54180f" stroke={look.lip} strokeWidth="5" strokeLinejoin="round" />
      <g clipPath={`url(#${id})`}>
        <ellipse cx={x} cy={y + h + 5} rx={w * 0.72} ry={h * 0.45} fill="#cf5f52" />
        <rect x={x - w * 0.8} y={y - 28} width={w * 1.6} height={28 + Math.min(8, h * 0.18)} rx="6" fill="#fff6ea" />
      </g>
    </g>
  );
};

export const Puppet = ({ look, face, body, breath, props = [], frame }: { look: Look; face: Face; body: Body; breath: number; props?: Prop[]; frame: number }) => {
  const { left, right } = look.eyes;
  const shift = body.turn * 20;
  const brow = (c: Point, side: 1 | -1) => {
    const y = c[1] + look.brow.dy + face.browY;
    const l = look.brow.length / 2;
    const inner = -face.browTilt * 15;
    const outer = face.browTilt * 9;
    return (
      <path d={`M${c[0] - side * l} ${y + inner + 3} Q${c[0]} ${y - 14 + (inner + outer) / 2} ${c[0] + side * l} ${y + outer + 7}`} stroke={look.browColor} strokeWidth={look.brow.width} strokeLinecap="round" fill="none" />
    );
  };
  const held = (hand: "left" | "right") => props.find((p) => p.hand === hand);
  const drop = (frame % 50) / 50;
  return (
    <svg viewBox="0 0 600 1400" width="100%" height="100%" style={{ overflow: "visible", position: "absolute", inset: 0 }}>
      <defs dangerouslySetInnerHTML={{ __html: look.defs }} />
      <Svg html={look.legs} />
      <g transform={`rotate(${body.lean} 300 980) translate(0 ${-breath * 5})`}>
        <Svg html={look.back} />
        <Svg html={look.neck} />
        <Svg html={look.torso} />
        <g transform={`rotate(${body.tilt} 300 535) translate(${body.turn * 9} ${body.nod * 13})`}>
          <g transform={`translate(${-shift * 0.5} 0)`}><Svg html={look.headBack} /></g>
          <g transform={`translate(${-shift * 0.65} 0)`}><Svg html={look.ears} /></g>
          <Svg html={look.head} />
          <g transform={`translate(${shift} ${body.nod * 7})`}>
            {face.blush > 0 ? <g fill="#d9483a" opacity={0.28 * face.blush}><ellipse cx={left[0] - 22} cy={left[1] + 58} rx="36" ry="19" /><ellipse cx={right[0] + 22} cy={right[1] + 58} rx="36" ry="19" /></g> : null}
            <Svg html={look.cheek} />
            <Eye look={look} c={left} face={face} side={-1} />
            <Eye look={look} c={right} face={face} side={1} />
            <g transform={`translate(${shift * 0.35} 0)`}><Svg html={look.nose} /></g>
            <Mouth look={look} face={face} />
            {look.glasses ? <Svg html={look.glasses} /> : null}
          </g>
          <g transform={`translate(${shift * 0.25} 0)`}><Svg html={look.hair} /></g>
          <g transform={`translate(${shift} 0)`}>{brow(left, -1)}{brow(right, 1)}</g>
          {face.sweat > 0 ? <path transform={`translate(462 ${285 + drop * 95})`} opacity={face.sweat * (1 - drop) * 0.95} d="M0 -24 Q17 4 0 13 Q-17 4 0 -24Z" fill="#8fd0ef" stroke="#fff" strokeWidth="3" /> : null}
          {face.tears > 0.6 ? <path transform={`translate(${right[0] + 25 + shift} ${right[1] + 38 + drop * 68})`} opacity={1 - drop} d="M0 -15 Q11 4 0 10 Q-11 4 0 -15Z" fill="#a8dcf2" /> : null}
        </g>
        <Svg html={look.front} />
        <Arm look={look} side="left" target={body.left} prop={held("left")} />
        <Arm look={look} side="right" target={body.right} prop={held("right")} />
      </g>
    </svg>
  );
};
