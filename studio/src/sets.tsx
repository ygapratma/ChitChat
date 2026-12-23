// Set diorama low-poly berlapis: belakang (dinding), properti, depan (buram).
export type Place = "kamar" | "kantor" | "teras";

const Fan = ({ frame }: { frame: number }) => (
  <g transform="translate(880 930)">
    <circle r="92" fill="#e9ebf2" stroke="#b9bfd0" strokeWidth="10" />
    <g transform={`rotate(${frame * 23})`}>
      {[0, 120, 240].map((a) => <polygon key={a} points="0,0 26,-70 -20,-72" fill="#aeb6cc" transform={`rotate(${a})`} />)}
    </g>
    <rect x="-10" y="92" width="20" height="120" fill="#b9bfd0" />
  </g>
);

const Teras = ({ frame }: { frame: number }) => (
  <svg width={1080} height={1920} viewBox="0 0 1080 1920">
    <rect width="1080" height="1500" fill="#c9cfae" />
    <polygon points="760,0 1080,0 1080,1500 760,1420" fill="#aab48f" />
    <polygon points="0,1130 760,1130 1080,1160 1080,1500 760,1420 0,1480" fill="#8fa27e" />
    <polygon points="0,1480 760,1420 1080,1500 1080,1920 0,1920" fill="#c58f6b" />
    {[0, 1, 2, 3].map((i) => <polygon key={i} points={`${i * 260},1470 ${i * 260 + 12},1470 ${i * 340 - 110},1920 ${i * 340 - 140},1920`} fill="#b07d5b" />)}
    <rect x="60" y="560" width="350" height="890" fill="#6e4a34" />
    <rect x="84" y="584" width="302" height="866" fill="#a56f48" />
    <polygon points="110,620 360,620 360,960 110,990" fill="#b98156" />
    <polygon points="110,1040 360,1010 360,1400 110,1410" fill="#94613d" />
    <circle cx="352" cy="1030" r="17" fill="#e8c469" />
    <rect x="185" y="660" width="100" height="70" fill="#f3ead2" />
    <text x="235" y="712" textAnchor="middle" fontSize="50" fontWeight="900" fill="#5b3a29" fontFamily="DejaVu Sans">07</text>
    <rect x="520" y="640" width="200" height="270" fill="#26345c" stroke="#7a5438" strokeWidth="20" />
    {[570, 620, 670].map((x) => <rect key={x} x={x} y="640" width="8" height="270" fill="#7a5438" />)}
    <path d="M400 420 Q740 500 1080 400" stroke="#f3ead2" strokeWidth="6" fill="none" />
    {[["#d98282", 560], ["#8fa6d8", 730], ["#e6b25c", 900]].map(([c, x], i) => (
      <polygon key={String(x)} points="-55,0 55,0 65,130 -60,125" fill={String(c)} transform={`translate(${x} ${455 - i * 6}) rotate(${3 * Math.sin(frame / 22 + i)})`} />
    ))}
    <circle cx="470" cy="480" r="190" fill="#ffd88a" opacity="0.25" />
    <circle cx="470" cy="480" r="34" fill="#fff0bd" />
    <polygon points="880,1300 1010,1300 990,1440 900,1440" fill="#b5654a" />
    {[-40, 0, 40].map((a) => <polygon key={a} points="945,1310 915,1160 945,1080 975,1160" fill="#5f8f68" transform={`rotate(${a} 945 1310)`} />)}
    <ellipse cx="470" cy="1500" rx="50" ry="16" fill="#4f7fa8" /><ellipse cx="580" cy="1512" rx="50" ry="16" fill="#4f7fa8" />
  </svg>
);

export const Back = ({ place, frame }: { place: Place; frame: number }) =>
  place === "teras" ? <Teras frame={frame} /> : place === "kamar" ? (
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
    {place !== "kantor" ? (
      <g>
        <polygon points="930,1920 960,1700 1080,1690 1080,1920" fill="#b5654a" />
        {[[950, 1600], [1010, 1540], [1060, 1620]].map(([x, y]) => <polygon key={x} points={`${x},1710 ${x - 50},${y} ${x + 20},${y - 40} ${x + 45},${y + 50}`} fill="#5f8f68" />)}
      </g>
    ) : (
      <polygon points="0,1760 330,1720 360,1800 0,1860" fill="#8a5f3c" />
    )}
  </svg>
);
