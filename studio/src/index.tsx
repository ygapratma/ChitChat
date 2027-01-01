import { Composition, registerRoot } from "remotion";
import { SafeZoneCheck } from "./SafeZoneCheck";
import { VIDEO } from "./safe-zone";
import { RigSheet } from "./RigSheet";
import type { Look } from "./Puppet";
import { Lineup, type LineupProps } from "./Lineup";
import { Stage, type StageProps } from "./Stage";
import { Cover, type CoverProps } from "./Cover";
import { Episode, type EpisodeProps } from "./Episode";

const empty: EpisodeProps = { draft: true, narrator: "", scenes: [], sprites: {}, highlight: [], sfx: {}, music: "" };

const Root = () => (
  <>
  <Composition
    id="Episode"
    component={Episode}
    durationInFrames={VIDEO.fps}
    fps={VIDEO.fps}
    width={VIDEO.width}
    height={VIDEO.height}
    defaultProps={empty}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.max(1, Math.round((props.scenes.at(-1)?.end ?? 1) * VIDEO.fps)) })}
  />
  <Composition
    id="SafeZoneCheck"
    component={SafeZoneCheck}
    durationInFrames={VIDEO.fps}
    fps={VIDEO.fps}
    width={VIDEO.width}
    height={VIDEO.height}
    defaultProps={{ background: null as string | null }}
  />
  <Composition
    id="Stage"
    component={Stage}
    durationInFrames={VIDEO.fps}
    fps={VIDEO.fps}
    width={VIDEO.width}
    height={VIDEO.height}
    defaultProps={{ duration: 1, note: "", narrator: "", looks: {}, shots: [], lines: [], sfx: [], music: "" } as StageProps}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.max(1, Math.round(props.duration * VIDEO.fps)) })}
  />
  <Composition id="Cover" component={Cover} durationInFrames={1} fps={VIDEO.fps} width={VIDEO.width} height={VIDEO.height}
    defaultProps={{ plate: "", zoom: 1, at: [540, 960], blur: 0, tint: "#fff", looks: {}, actors: [], series: "", badge: "", title: [], hook: "", note: "" } as CoverProps} />
  <Composition id="Lineup" component={Lineup} durationInFrames={1} fps={VIDEO.fps} width={2160} height={1300} defaultProps={{ looks: [], cast: [], title: "" } as LineupProps} />
  <Composition id="RigSheet" component={RigSheet} durationInFrames={16} fps={VIDEO.fps} width={1920} height={1360} defaultProps={{ looks: [] as Look[] }} />
  </>
);

registerRoot(Root);
