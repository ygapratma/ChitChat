import { Composition, registerRoot } from "remotion";
import { SafeZoneCheck } from "./SafeZoneCheck";
import { VIDEO } from "./safe-zone";

const Root = () => (
  <Composition
    id="SafeZoneCheck"
    component={SafeZoneCheck}
    durationInFrames={VIDEO.fps}
    fps={VIDEO.fps}
    width={VIDEO.width}
    height={VIDEO.height}
    defaultProps={{ background: null as string | null }}
  />
);

registerRoot(Root);
