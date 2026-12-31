import "@fontsource/lilita-one/latin-400.css";
import { AbsoluteFill, Img, staticFile } from "remotion";
import { simulate, type Key } from "./life";
import { Puppet, type Lips, type Look, type Prop } from "./Puppet";

export type CoverProps = {
  plate: string; zoom: number; at: [number, number]; blur: number; tint: string;
  looks: Record<string, Look>;
  /** dari belakang ke depan */
  actors: { name: string; x: number; top: number; height: number; key: Omit<Key, "t">; lips?: Lips; props?: Prop[]; /** bayangan di kepala tokoh lain: kepekatan 0-1 */ ghost?: number }[];
  series: string; badge: string; title: string[]; hook: string; note: string;
  /** SVG 1080x1920 di depan tokoh, misalnya rambut di tepi pandangan */ front?: string; /** ukuran huruf judul */ titleSize?: number;
};

const HEAD = "'Lilita One', 'DejaVu Sans', sans-serif";

/** Sampul 1080x1920. Wajah dan judul berada di y 420-1500 supaya utuh saat profil memotongnya jadi 3:4 atau 1:1. */
export const Cover = ({ plate, zoom, at, blur, tint, looks, actors, series, badge, title, hook, note, front, titleSize = 206 }: CoverProps) => (
  <AbsoluteFill style={{ overflow: "hidden", background: "#1b1714" }}>
    <Img src={staticFile(plate)} style={{ position: "absolute", left: -54, top: -96, width: 1188, height: 2112, transform: `scale(${zoom})`, transformOrigin: `${at[0]}px ${at[1]}px`, filter: `blur(${blur}px)` }} />
    <AbsoluteFill style={{ background: tint, mixBlendMode: "multiply" }} />
    {actors.map((a) => {
      const width = (a.height * 600) / 1400;
      const state = simulate([{ t: 0, ...a.key }], 3, 30, looks[a.name].seed, () => 0).at(-1)!;
      return (
        <div key={a.name} style={{ position: "absolute", left: a.x - width / 2, top: a.top, width, height: a.height, opacity: a.ghost, filter: (a.ghost ? "grayscale(.6) brightness(.95) " : "") + "drop-shadow(0 0 5px #fff) drop-shadow(0 0 5px #fff) drop-shadow(0 18px 22px rgba(20,10,5,.45))" }}>
          <Puppet look={looks[a.name]} state={state} lips={a.lips} breath={0.3} props={a.props} frame={0} />
        </div>
      );
    })}
    {front ? <svg viewBox="0 0 1080 1920" style={{ position: "absolute", inset: 0 }} dangerouslySetInnerHTML={{ __html: front }} /> : null}
    <AbsoluteFill style={{ background: "linear-gradient(to bottom, transparent 50%, rgba(22,10,16,.9) 74%, rgba(22,10,16,.97))" }} />
    <div style={{ position: "absolute", left: 60, right: 60, top: 300, display: "flex", justifyContent: "space-between", alignItems: "center", font: `400 46px/1 ${HEAD}` }}>
      <span style={{ background: "#fff", color: "#1b1220", borderRadius: 18, padding: "16px 26px" }}>{series}</span>
      {badge ? <span style={{ background: "#e5322d", color: "#fff", borderRadius: 18, padding: "16px 26px" }}>{badge}</span> : null}
    </div>
    <div style={{ position: "absolute", left: 40, right: 40, top: 1072, textAlign: "center", font: `400 ${titleSize}px/.93 ${HEAD}`, color: "#ffd84d", WebkitTextStroke: "26px #1b1220", paintOrder: "stroke fill" }}>
      {title.map((x) => <div key={x}>{x}</div>)}
    </div>
    <div style={{ position: "absolute", left: 40, right: 40, top: 1478, textAlign: "center", font: `400 58px/1.15 ${HEAD}`, color: "#fff" }}>{hook}</div>
    <div style={{ position: "absolute", left: 0, right: 0, top: 1600, textAlign: "center", font: "700 22px 'DejaVu Sans', sans-serif", color: "rgba(255,255,255,.8)" }}>{note}</div>
  </AbsoluteFill>
);
