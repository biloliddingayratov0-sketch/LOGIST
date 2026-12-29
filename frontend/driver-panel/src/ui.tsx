import type { SVGProps } from "react";
const P: Record<string, string> = {
  home: "M3 11l9-8 9 8M5 10v10h14V10",
  orders: "M2 6h12v10H2zM14 9h4l4 4v3h-8M6 19a2 2 0 100-.1M17 19a2 2 0 100-.1",
  history: "M12 7v5l3 2M3 12a9 9 0 109-9 9 9 0 00-8 5M3 4v4h4",
  notes: "M6 16V10a6 6 0 0112 0v6l2 2H4zM10 21h4",
  music: "M9 18V5l11-2v13M9 18a3 3 0 11-1-2M20 16a3 3 0 11-1-2",
  video: "M7 4l13 8-13 8z",
  profile: "M12 12a4 4 0 100-8 4 4 0 000 8zM4 21a8 8 0 0116 0",
};

export const Icon = ({ name, size = 22 }: { name: string; size?: number }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={P[name]} /></svg>
);

export const THEMES: Record<string, [string, string]> = {
  Sapphire: ["#1e2a78", "#3b4fd0"], Emerald: ["#0b4f3a", "#15936a"], Rubellite: ["#7a0f4c", "#c0196f"],
  Topaz: ["#8a3200", "#d35400"], Amethyst: ["#3f1d7a", "#7c3fd0"], Aquamarine: ["#0b4a63", "#1893b8"],
  Peridot: ["#3f5200", "#6f8f00"], Tourmaline: ["#06434a", "#0e7c86"], Onyx: ["#111111", "#444444"],
  Diamond: ["#475569", "#64748b"],
};

export function setTheme(name: string) {
  const [deep, accent] = THEMES[name] ?? THEMES.Sapphire;
  document.documentElement.style.setProperty("--deep", deep);
  document.documentElement.style.setProperty("--accent", accent);
  try { localStorage.setItem("theme", name); } catch { /* saqlanmasa ham ishlaydi */ }
}
try { setTheme(localStorage.getItem("theme") ?? "Sapphire"); } catch { setTheme("Sapphire"); }

const grad = (id: string, stops: [number, string][], x2 = 0, y2 = 1) => (
  <linearGradient id={id} x2={x2} y2={y2}>{stops.map(([o, c]) => <stop key={o} offset={o} stopColor={c} />)}</linearGradient>
);

const Truck = (props: SVGProps<SVGSVGElement>) => (
  <svg viewBox="0 0 340 130" className="truck" {...props} aria-hidden="true">
    <defs>
      {grad("box", [[0, "#ffffff"], [0.7, "#dfe3ea"], [1, "#aab1bf"]])}
      {grad("cab", [[0, "#ff6a4d"], [0.45, "#d6261c"], [1, "#7d0f0c"]])}
      {grad("glass", [[0, "#cfe9ff"], [0.5, "#3d5a80"], [1, "#101c33"]], 1, 1)}
      {grad("metal", [[0, "#f4f6f8"], [0.5, "#8b929e"], [1, "#4a505b"]])}
      {grad("beam", [[0, "#fff3c4"], [1, "#fff3c400"]], 1, 0)}
    </defs>
    <ellipse cx="170" cy="120" rx="168" ry="5" fill="#000" opacity=".5" />
    <path d="M326 88l60-8v40z" fill="url(#beam)" opacity=".7" />
    <g className="body">
      <rect x="4" y="12" width="226" height="76" rx="3" fill="url(#box)" />
      {Array.from({ length: 17 }, (_, i) => <path key={i} d={`M${18 + i * 12.5} 16v68`} stroke="#8d95a5" strokeOpacity=".35" />)}
      <rect x="4" y="12" width="226" height="4" fill="url(#metal)" />
      <rect x="4" y="84" width="226" height="6" fill="url(#metal)" />
      <text x="117" y="60" textAnchor="middle" fontSize="30" fontWeight="800" fontStyle="italic" fill="#1b2559">LOGIX</text>
      <rect x="4" y="74" width="4" height="9" fill="#e0261c" />
      <path d="M8 90h222v7H96l-4 6H72V97H8z" fill="#2a2f3a" />
      <path d="M224 90h100v10H224z" fill="#1d212a" />
      <path d="M238 24q0-6 6-6h44q9 0 13 9l12 28q10 4 12 12l2 29h-89z" fill="url(#cab)" />
      <path d="M240 20q22-14 56 0z" fill="url(#cab)" />
      <path d="M270 28h19q5 0 7 5l11 25h-37z" fill="url(#glass)" />
      <path d="M278 30l14 26" stroke="#fff" strokeOpacity=".45" strokeWidth="3" />
      <path d="M264 28v68M270 66h9" stroke="#5c0a08" strokeWidth="1.5" fill="none" />
      <path d="M311 46h7v17h-6z" fill="#1d212a" />
      <rect x="317" y="80" width="10" height="9" rx="2" fill="#fff6cf" />
      <rect x="300" y="94" width="29" height="11" rx="3" fill="url(#metal)" />
      <rect x="236" y="94" width="38" height="14" rx="7" fill="url(#metal)" />
    </g>
    <g className="body">
      {[[13, 74], [198, 259], [285, 323]].map(([a, b]) => <path key={a} d={`M${a} 103q2-17 17-17h${b - a - 34}q15 0 17 17`} fill="none" stroke="#151922" strokeWidth="5" />)}
      {[20, 70, 120, 170, 218].map((x) => <circle key={x} className="lamp" cx={x} cy="87" r="2" fill="#ffb020" />)}
      <rect x="3" y="66" width="5" height="9" rx="2" fill="#ff2d20" />
      <path d="M313 34h9v12" stroke="#151922" strokeWidth="2" fill="none" />
      <path d="M243 26q30-8 50-1" stroke="#fff" strokeOpacity=".5" strokeWidth="2" fill="none" />
    </g>
    {[30, 57, 215, 242, 304].map((x) => (
      <g key={x}>
        <circle cx={x} cy="104" r="15" fill="#0b0d12" stroke="#343a46" strokeWidth="2" />
        <g className="wheel">
          <circle cx={x} cy="104" r="8.5" fill="url(#metal)" />
          {[0, 60, 120, 180, 240, 300].map((a) => <circle key={a} cx={x + 5 * Math.cos(a * Math.PI / 180)} cy={104 + 5 * Math.sin(a * Math.PI / 180)} r="1.5" fill="#1d212a" />)}
          <circle cx={x} cy="104" r="2" fill="#1d212a" />
        </g>
      </g>
    ))}
  </svg>
);

export const Loader = ({ text, full }: { text: string; full?: boolean }) => (
  <div role="status" className={full ? "loader splash" : "loader"}>
    {full && <div className="brand">LOGIX<i /></div>}
    <div className="scene">
      <div className="moon" />
      <div className="hills" />
      <div className="city" />
      <div className="highway" />
      <div className="wind"><i /><i /><i /></div>
      <Truck />
    </div>
    <p className="font-semibold">{text}</p>
    <div className="bar" aria-hidden="true"><i /></div>
  </div>
);

export const Art = () => (
  <svg viewBox="0 0 400 230" className="art" preserveAspectRatio="xMidYMax slice" aria-hidden="true">
    <rect width="400" height="230" fill="#cfe3fb" />
    <circle cx="320" cy="55" r="24" fill="#ffd27a" />
    <path d="M0 180L90 80l60 70 70-105 100 125 80-60v120H0z" fill="var(--accent)" opacity=".55" />
    <path d="M0 185q100-35 200 0t200-5v50H0z" fill="var(--deep)" />
    <Truck className="parked" x="55" y="78" width="290" height="111" />
  </svg>
);
