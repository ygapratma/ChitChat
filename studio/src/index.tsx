import { Composition, registerRoot } from "remotion";
import { SafeZoneCheck } from "./SafeZoneCheck";
import { VIDEO } from "./safe-zone";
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
  </>
);

registerRoot(Root);
