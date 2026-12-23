import { AbsoluteFill, Img, staticFile } from "remotion";
import { SAFE } from "./safe-zone";

// Still pemeriksaan: kotak hijau = area untuk teks, subtitle, dan wajah.
export const SafeZoneCheck = ({ background }: { background: string | null }) => (
  <AbsoluteFill style={{ backgroundColor: "#dfe3f2" }}>
    {background ? (
      <Img src={staticFile(background)} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
    ) : null}
    <div
      style={{
        position: "absolute",
        left: SAFE.x,
        top: SAFE.y,
        width: SAFE.width,
        height: SAFE.height,
        border: "6px dashed #0a7d33",
        boxSizing: "border-box",
        boxShadow: "0 0 0 2000px rgba(200,0,0,0.18)",
      }}
    />
  </AbsoluteFill>
);
