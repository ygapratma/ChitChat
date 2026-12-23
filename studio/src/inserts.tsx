import { spring, useCurrentFrame, useVideoConfig } from "remotion";
import { easeOut } from "./motion";

export type Insert = { type: "chat" | "jadwal" | "kartu" | "kata" | "buku" | "panggilan" | "mi" | "obat" | "pulpen"; title: string; lines: string[] };
const FONT = "'DejaVu Sans', 'Liberation Sans', sans-serif";

/** Shot insert: benda atau angka yang disebut dialog, diisi dari daftar shot episode. */
export const InsertShot = ({ insert }: { insert: Insert }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const appear = (i: number) => spring({ frame: frame - 3 - i * 7, fps, config: { damping: 15 } });
  const phone = insert.type === "chat" || insert.type === "jadwal";

  if (insert.type === "buku") {
    return (
      <div style={{ position: "absolute", left: 130, width: 740, top: 400, height: 640, background: "#fdf6e0", borderRadius: 18, borderLeft: "46px solid #7d5a9b",
        transform: "rotate(-2deg)", boxShadow: "0 40px 60px rgba(0,0,0,.4)", boxSizing: "border-box", padding: "34px 34px 0 40px", color: "#1d2033" }}>
        <div style={{ font: `900 46px ${FONT}`, color: "#b3261e", borderBottom: "5px solid #b3261e", paddingBottom: 14 }}>{insert.title}</div>
        {insert.lines.map((line, i) => (
          <div key={i} style={{ font: `700 40px ${FONT}`, borderBottom: "3px solid #c9d6e8", padding: "24px 0 14px", opacity: easeOut(appear(i * 1.6)),
            transform: `translateX(${(1 - appear(i * 1.6)) * -40}px)` }}>{line}</div>
        ))}
      </div>
    );
  }
  if (insert.type === "panggilan") {
    const pulse = 1 + 0.05 * Math.sin(frame / 5);
    return (
      <div style={{ position: "absolute", left: 230, width: 560, top: 340, height: 720, borderRadius: 70, border: "18px solid #05070d", boxSizing: "border-box",
        background: "linear-gradient(#22456a,#152238)", textAlign: "center", color: "#fff", boxShadow: "0 40px 60px rgba(0,0,0,.45)", transform: `rotate(-2deg) scale(${0.94 + 0.06 * appear(0)})` }}>
        <div style={{ margin: "80px auto 26px", width: 210, height: 210, borderRadius: "50%", background: "#e6b25c", transform: `scale(${pulse})`, font: `900 100px/210px ${FONT}`, color: "#5b3a29" }}>{insert.title[0]}</div>
        <div style={{ font: `900 64px ${FONT}` }}>{insert.title}</div>
        <div style={{ font: `700 34px ${FONT}`, color: "#bcd3ea", marginTop: 12 }}>{insert.lines[0]}</div>
        <div style={{ margin: "44px auto 0", width: 96, height: 96, borderRadius: "50%", background: "#d6453d" }} />
      </div>
    );
  }
  if (insert.type === "mi" || insert.type === "obat" || insert.type === "pulpen") {
    const pop = 0.8 + 0.2 * appear(0);
    return (
      <svg width={760} height={740} viewBox="0 0 760 740" style={{ position: "absolute", left: 130, top: 340, transform: `scale(${pop}) rotate(${1.5 * Math.sin(frame / 20)}deg)`, filter: "drop-shadow(0 30px 30px rgba(0,0,0,.4))" }}>
        {insert.type === "mi" ? (
          <g fontFamily="DejaVu Sans" fontWeight="900" textAnchor="middle">
            <polygon points="110,60 650,40 670,680 95,700" fill="#e2552f" />
            <polygon points="110,60 650,40 652,100 108,120" fill="#f6c64b" /><polygon points="97,640 668,620 670,680 95,700" fill="#f6c64b" />
            <text x="380" y="215" fontSize="82" fill="#fff8e6">{insert.title}</text>
            <ellipse cx="380" cy="480" rx="215" ry="70" fill="#fdf6e0" /><ellipse cx="380" cy="465" rx="170" ry="46" fill="#f0c05a" />
            <polygon points="270,430 330,325 440,310 510,390 480,460 330,475" fill="#b8692f" /><polygon points="330,325 440,310 420,390 350,400" fill="#d58a45" />
            <polygon points="495,385 590,320 605,345 515,415" fill="#f3ead2" /><circle cx="604" cy="322" r="17" fill="#f3ead2" /><circle cx="614" cy="346" r="15" fill="#f3ead2" />
            <text x="380" y="600" fontSize="30" fill="#fff8e6">{insert.lines[0]}</text>
          </g>
        ) : insert.type === "obat" ? (
          <g>
            <polygon points="60,600 700,580 730,700 40,710" fill="#a9774d" />
            <polygon points="100,250 390,235 400,600 90,610" fill="#f5f7fa" /><polygon points="100,250 390,235 392,320 98,335" fill="#4f9a8a" />
            <text x="245" y="430" textAnchor="middle" fontFamily="DejaVu Sans" fontWeight="900" fontSize="46" fill="#1d2033">{insert.title}</text>
            <text x="245" y="500" textAnchor="middle" fontFamily="DejaVu Sans" fontWeight="700" fontSize="30" fill="#5b6274">{insert.lines[0]}</text>
            <polygon points="470,300 650,300 630,595 490,595" fill="#bfe3f2" opacity="0.85" /><polygon points="478,400 642,400 630,595 490,595" fill="#7fc3e0" />
            {[420, 455].map((x) => <ellipse key={x} cx={x} cy="620" rx="26" ry="14" fill="#fff" stroke="#c9ced8" strokeWidth="4" />)}
          </g>
        ) : (
          <g transform="rotate(-28 380 370)">
            <rect x="325" y="150" width="110" height="430" rx="26" fill="#7d5a9b" /><rect x="325" y="420" width="110" height="40" fill="#e8c469" />
            <polygon points="330,580 430,580 390,690 370,690" fill="#3a3f4b" />
            <rect x="355" y={95 + (frame % 24 < 6 ? 34 : 0)} width="50" height="62" rx="12" fill="#e8c469" />
          </g>
        )}
      </svg>
    );
  }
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
