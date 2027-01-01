import { AbsoluteFill } from "remotion";
import { Puppet, type Look } from "./Puppet";
import { simulate, type Key } from "./life";

export type LineupProps = { looks: Look[]; cast: { id: string; x: number; scale: number; name: string; note: string; key: Partial<Key> }[]; title: string };
/** Barisan tokoh dengan tinggi relatif, untuk disetujui pemilik. */
export const Lineup = ({ looks, cast, title }: LineupProps) => (
  <AbsoluteFill style={{ background: "linear-gradient(#efe4d6 0 74%, #d9c4a8 74%)", fontFamily: "DejaVu Sans, sans-serif", color: "#3a2a1e" }}>
    <div style={{ position: "absolute", left: 60, top: 40, font: "800 54px DejaVu Sans, sans-serif" }}>{title}</div>
    {cast.map((c) => {
      const look = looks.find((l) => l.id === c.id)!;
      const w = 600 * c.scale;
      const foot = look.leg.foot[0][1] + 34;
      return (
        <div key={c.id}>
          <div style={{ position: "absolute", left: c.x - w * 0.36, top: 1068, width: w * 0.72, height: 34, borderRadius: "50%", background: "rgba(70,45,20,.28)", filter: "blur(8px)" }} />
          <div style={{ position: "absolute", left: c.x - w / 2, top: 1084 - foot * c.scale, width: w, height: 1400 * c.scale }}>
            <Puppet look={look} state={simulate([{ t: 0, ...c.key }], 0.1, 30, 0.6, () => 0)[0]} breath={0} frame={10} />
          </div>
          <div style={{ position: "absolute", left: c.x - 200, width: 400, top: 1130, textAlign: "center", font: "800 38px DejaVu Sans, sans-serif" }}>{c.name}</div>
          <div style={{ position: "absolute", left: c.x - 160, width: 320, top: 1180, textAlign: "center", font: "400 23px DejaVu Sans, sans-serif", lineHeight: 1.3 }}>{c.note}</div>
        </div>
      );
    })}
  </AbsoluteFill>
);
