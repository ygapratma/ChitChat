import { AbsoluteFill, useCurrentFrame } from "remotion";
import { Puppet, type Look } from "./Puppet";
import { simulate, type Key } from "./life";
import { MOODS } from "./rig";


const still = (mood: string, key: Partial<Key> = {}) => simulate([{ t: 0, mood, ...key }], 0.1, 30, 0.6, () => 0)[0];

/** Lembar pemeriksaan: tokoh penuh, semua ekspresi, dan kepala menoleh; satu tokoh per frame. */
export const RigSheet = ({ looks }: { looks: Look[] }) => {
  const look = looks[useCurrentFrame() % Math.max(1, looks.length)];
  if (!look) return null;
  const cells: [string, Partial<Key>][] = [...Object.keys(MOODS).map((m): [string, Partial<Key>] => [m, {}]),
    ["datar", { turn: -1, look: [-0.7, 0] }], ["datar", { turn: 1, look: [0.7, 0] }], ["senang", { nod: 1 }], ["kaget", { nod: -1, tilt: 8, shrug: 1 }]];
  return (
    <AbsoluteFill style={{ background: "#e9ddd2" }}>
      <div style={{ position: "absolute", left: 40, top: 60, width: 520, height: 1213 }}>
        <Puppet look={look} state={still("datar", { right: [560, 560], handR: "buka", left: [240, 760], handL: "tunjuk", turn: 0.5 })} breath={0} frame={10} />
      </div>
      {cells.map(([mood, key], i) => (
        <div key={i} style={{ position: "absolute", left: 640 + (i % 4) * 320, top: 20 + Math.floor(i / 4) * 330, width: 310, height: 320, overflow: "hidden", background: "#d7c9bd" }}>
          <div style={{ position: "absolute", left: 25, top: 10, width: 260, height: 607 }}>
            <Puppet look={{ ...look, id: `${look.id}-${i}` }} state={still(mood, key)} breath={0} frame={10} />
          </div>
          <div style={{ position: "absolute", bottom: 4, left: 8, font: "700 22px sans-serif" }}>{mood}{Object.keys(key).length ? " · " + Object.keys(key)[0] : ""}</div>
        </div>
      ))}
    </AbsoluteFill>
  );
};
