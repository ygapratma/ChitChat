import { AbsoluteFill, Composition } from "remotion";

export const FPS = 30;
export const WIDTH = 1080;
export const HEIGHT = 1920;

export const MyComposition = () => {
  return (
    <Composition
      id="Episode1"
      component={Episode1}
      durationInFrames={36 * FPS}
      fps={FPS}
      width={WIDTH}
      height={HEIGHT}
    />
  );
};

// Kosong: adegan ditulis setelah storyboard disetujui.
export const Episode1: React.FC = () => {
  return <AbsoluteFill style={{ backgroundColor: "#f4e6d4" }} />;
};
