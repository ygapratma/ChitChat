import { spring, useCurrentFrame, useVideoConfig } from "remotion";
import { easeOut } from "./motion";

export type Insert = { type: "chat" | "jadwal" | "kartu" | "kata"; title: string; lines: string[] };
const FONT = "'DejaVu Sans', 'Liberation Sans', sans-serif";

/** Shot insert: benda atau angka yang disebut dialog, diisi dari daftar shot episode. */
export const InsertShot = ({ insert }: { insert: Insert }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const appear = (i: number) => spring({ frame: frame - 3 - i * 7, fps, config: { damping: 15 } });
  const phone = insert.type === "chat" || insert.type === "jadwal";

  if (insert.type === "kata") {
    return (
      <div style={{ position: "absolute", left: 120, width: 780, top: 520, textAlign: "center", font: `900 92px ${FONT}` }}>
        {insert.lines.map((line, i) => (
          <div key={line} style={{ transform: `scale(${appear(i * 2)})`, marginBottom: 30, color: i === insert.lines.length - 1 ? "#c8431c" : "#1d2033",
            background: "#fff8e6", borderRadius: 24, padding: "20px 0" }}>{line}</div>
        ))}
      </div>
    );
  }
  return (
    <div style={{ position: "absolute", left: 190, width: 640, top: phone ? 380 : 440, height: phone ? 700 : 620, boxSizing: "border-box",
      background: phone ? "#151a2b" : "#fffaf0", border: phone ? "18px solid #05070d" : "14px solid #3a3f4b", borderRadius: phone ? 70 : 34,
      transform: `rotate(${phone ? -3 : 2}deg)`, padding: 36, boxShadow: "0 40px 60px rgba(0,0,0,.35)", font: `700 36px ${FONT}`,
      color: phone ? "#fff" : "#1d2033", overflow: "hidden" }}>
      <div style={{ font: `900 40px ${FONT}`, marginBottom: 30, color: phone ? "#9fe8d6" : "#c8431c" }}>{insert.title}</div>
      {insert.lines.map((line, i) => (
        <div key={line} style={{ opacity: easeOut(appear(i)), transform: `translateY(${(1 - appear(i)) * 40}px)`, marginBottom: 22,
          background: phone ? (i % 2 ? "#2f6b55" : "#2b3350") : "#ffe9a8", borderRadius: 22, padding: "18px 24px" }}>{line}</div>
      ))}
      {/* jari menunjuk ke layar */}
      {phone ? <div style={{ position: "absolute", right: -30, bottom: -60 + 24 * Math.sin(frame / 6), width: 130, height: 300, borderRadius: 70, background: "#c8733f", transform: "rotate(-35deg)" }} /> : null}
    </div>
  );
};
