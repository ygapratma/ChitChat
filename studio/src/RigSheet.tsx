import { AbsoluteFill, useCurrentFrame } from "remotion";
import { Puppet, type Look } from "./Puppet";
import { face, MOODS, type Body } from "./rig";

const rest: Body = { left: [110, 930], right: [490, 930], turn: 0, tilt: 0, nod: 0, lean: 0 };

/** Lembar pemeriksaan: satu tokoh penuh dan semua ekspresinya, satu tokoh per frame. */
export const RigSheet = ({ looks }: { looks: Look[] }) => {
  const look = looks[useCurrentFrame() % Math.max(1, looks.length)];
  if (!look) return null;
  return (
    <AbsoluteFill style={{ background: "#e9ddd2" }}>
      <div style={{ position: "absolute", left: 40, top: 40, width: 520, height: 1213 }}>
        <Puppet look={look} face={face("datar")} body={{ ...rest, right: [520, 560], turn: 0.4 }} breath={0} frame={10} />
      </div>
      {Object.keys(MOODS).map((mood, i) => (
        <div key={mood} style={{ position: "absolute", left: 620 + (i % 4) * 320, top: 30 + Math.floor(i / 4) * 430, width: 310, height: 420, overflow: "hidden", background: "#d7c9bd" }}>
          <div style={{ position: "absolute", left: 5, top: 10, width: 300, height: 700 }}>
            <Puppet look={{ ...look, id: `${look.id}-${mood}` }} face={face(mood)} body={rest} breath={0} frame={10} />
          </div>
          <div style={{ position: "absolute", bottom: 4, left: 8, font: "700 24px sans-serif" }}>{mood}</div>
        </div>
      ))}
    </AbsoluteFill>
  );
};
