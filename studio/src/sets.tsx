// Set diorama low-poly berlapis: belakang (dinding), properti, depan (buram).
export type Place = "kamar" | "kantor";

const Fan = ({ frame }: { frame: number }) => (
  <g transform="translate(880 930)">
    <circle r="92" fill="#e9ebf2" stroke="#b9bfd0" strokeWidth="10" />
    <g transform={`rotate(${frame * 23})`}>
      {[0, 120, 240].map((a) => <polygon key={a} points="0,0 26,-70 -20,-72" fill="#aeb6cc" transform={`rotate(${a})`} />)}
    </g>
    <rect x="-10" y="92" width="20" height="120" fill="#b9bfd0" />
  </g>
);

export const Back = ({ place, frame }: { place: Place; frame: number }) =>
  place === "kamar" ? (
    <svg width={1080} height={1920} viewBox="0 0 1080 1920">
      <polygon points="0,0 760,0 760,1400 0,1480" fill="#b9bfd9" />
      <polygon points="760,0 1080,0 1080,1480 760,1400" fill="#9ea6c6" />
      <polygon points="0,1480 760,1400 1080,1480 1080,1920 0,1920" fill="#c99a6e" />
      <polygon points="0,1700 760,1400 420,1920 0,1920" fill="#bd8d62" />
      <rect x="80" y="430" width="330" height="380" fill="#27345f" stroke="#c9a06f" strokeWidth="22" />
      <path d="M300 500 a55 55 0 1 0 45 92 a70 70 0 0 1 -45 -92z" fill="#f6f0d2" />
      <polygon points="100,800 190,660 250,760 330,690 390,800" fill="#19244a" />
      <polygon points="30,400 100,400 80,840 20,860" fill="#56709f" />
      <rect x="800" y="560" width="230" height="22" fill="#b98a5c" />
      {[["#e6b25c", 815, 90], ["#7fb8a4", 852, 76], ["#d98282", 892, 100], ["#8fa6d8", 935, 68]].map(([c, x, h]) => (
        <rect key={String(x)} x={Number(x)} y={560 - Number(h)} width="34" height={Number(h)} fill={String(c)} />
      ))}
      <rect x="520" y="520" width="150" height="200" fill="#f1e7cf" transform="rotate(-2 595 620)" />
      <polygon points="535,690 590,590 620,640 640,610 660,690" fill="#7fb8a4" />
      <Fan frame={frame} />
      <polygon points="40,1180 560,1150 620,1330 40,1390" fill="#dfe3ee" />
      <polygon points="40,1280 600,1240 620,1330 40,1390" fill="#8fb59a" />
      <rect x="60" y="1370" width="36" height="90" fill="#9a6f4a" />
      <polygon points="700,1110 790,1110 770,1190 720,1190" fill="#ffe3a1" />
      <rect x="738" y="1190" width="14" height="110" fill="#b98a5c" />
      <circle cx="745" cy="1150" r="210" fill="#ffd88a" opacity="0.18" />
    </svg>
  ) : (
    <svg width={1080} height={1920} viewBox="0 0 1080 1920">
      <polygon points="0,0 660,0 660,1400 0,1480" fill="#cfe0dc" />
      <polygon points="660,0 1080,0 1080,1480 660,1400" fill="#b4cbc6" />
      <polygon points="0,1480 660,1400 1080,1480 1080,1920 0,1920" fill="#d8b48c" />
      <polygon points="0,1720 660,1400 380,1920 0,1920" fill="#cca67f" />
      <rect x="60" y="420" width="420" height="390" fill="#a8d5ea" stroke="#f1f1f1" strokeWidth="18" />
      {[[90, 620, 80], [190, 560, 90], [300, 650, 70], [385, 590, 75]].map(([x, y, w]) => (
        <rect key={x} x={x} y={y} width={w} height={800 - y} fill="#8fa9c4" />
      ))}
      <g transform="translate(870 540)">
        <circle r="70" fill="#fff" stroke="#5b6274" strokeWidth="9" />
        <line y2="-44" stroke="#333" strokeWidth="8" transform={`rotate(${frame * 1.5})`} />
        <line y2="-30" stroke="#333" strokeWidth="11" transform="rotate(60)" />
      </g>
      <polygon points="620,1180 1080,1205 1080,1285 620,1245" fill="#a9774d" />
      <rect x="660" y="1245" width="30" height="240" fill="#8a5f3c" />
      <rect x="760" y="1010" width="230" height="150" rx="10" fill="#3a3f4b" />
      <rect x="778" y="1027" width="194" height="112" fill="#6fd0c4" opacity="0.8" />
      <rect x="860" y="1160" width="30" height="30" fill="#3a3f4b" />
    </svg>
  );

export const Front = ({ place }: { place: Place }) => (
  <svg width={1080} height={1920} viewBox="0 0 1080 1920" style={{ position: "absolute", left: 0, top: 0, filter: "blur(6px)" }}>
    {place === "kamar" ? (
      <g>
        <polygon points="930,1920 960,1700 1080,1690 1080,1920" fill="#b5654a" />
        {[[950, 1600], [1010, 1540], [1060, 1620]].map(([x, y]) => <polygon key={x} points={`${x},1710 ${x - 50},${y} ${x + 20},${y - 40} ${x + 45},${y + 50}`} fill="#5f8f68" />)}
      </g>
    ) : (
      <polygon points="0,1760 330,1720 360,1800 0,1860" fill="#8a5f3c" />
    )}
  </svg>
);
