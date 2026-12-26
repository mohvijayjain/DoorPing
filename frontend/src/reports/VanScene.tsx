// Buildings: [x, width, height]
const FAR = [[20, 46, 92], [78, 38, 128], [128, 54, 80], [204, 40, 142], [256, 50, 100], [330, 44, 150], [386, 56, 112], [462, 40, 136], [514, 60, 88]];
const NEAR = [[0, 58, 54], [64, 48, 78], [150, 62, 60], [296, 46, 74], [430, 58, 66], [500, 44, 92], [552, 68, 58]];
const GROUND = 246;

export function VanScene() {
  return (
    <svg viewBox="0 0 620 290" className="block h-full max-h-[290px] w-full self-end overflow-visible" role="img" aria-label="A golden DoorPing van on its way to a delivery">
      <defs>
        <radialGradient id="glow">
          <stop offset="0" stopColor="#f5b82e" stopOpacity="0.42" />
          <stop offset="1" stopColor="#f5b82e" stopOpacity="0" />
        </radialGradient>
        <linearGradient id="vanSide" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#ffd05c" />
          <stop offset="1" stopColor="#f0a91c" />
        </linearGradient>
      </defs>

      {/* Low sun and skyline */}
      <circle cx="395" cy="190" r="210" fill="url(#glow)" />
      <circle cx="395" cy="172" r="66" fill="#f5b82e" opacity="0.2" />
      {FAR.map(([x, w, h]) => <rect key={x} x={x} y={GROUND - h} width={w} height={h} rx="2" fill="#8d3154" opacity="0.6" />)}
      {NEAR.map(([x, w, h]) => <rect key={x} x={x} y={GROUND - h} width={w} height={h} rx="2" fill="#43091f" opacity="0.75" />)}
      {NEAR.map(([x, w, h]) => <path key={x} d={`M${x + 12} ${GROUND - h + 14}h8M${x + w - 20} ${GROUND - h + 14}h8M${x + 12} ${GROUND - h + 30}h8`} stroke="#f5b82e" strokeWidth="7" opacity="0.38" />)}

      {/* Road. It is wider than the drawing, so it always reaches both edges of the banner */}
      <rect x="-1000" y={GROUND} width="2600" height="60" fill="#380719" />
      <path d="M-1000 269h2600" stroke="#a35a75" strokeWidth="3" strokeDasharray="34 26" opacity="0.6" />

      {/* Route from the depot to the customer */}
      <path d="M48 112C96 28 178 30 250 48s150 34 208-4 84-14 96 22" fill="none" stroke="#ffe3a1" strokeWidth="4" strokeLinecap="round" strokeDasharray="0.1 12" />
      <circle cx="48" cy="112" r="8" fill="#5c1230" stroke="#ffe3a1" strokeWidth="4" />
      <ellipse cx="554" cy="110" rx="17" ry="5" fill="#2c0513" opacity="0.5" />
      <path d="M554 108c-7-13-25-27-25-46a25 25 0 0 1 50 0c0 19-18 33-25 46Z" fill="#f5b82e" />
      <path d="M554 37a25 25 0 0 1 25 25c0 19-18 33-25 46Z" fill="#dc9812" />
      <circle cx="554" cy="62" r="10" fill="#5c1230" />

      {/* Van */}
      <ellipse cx="318" cy="258" rx="172" ry="9" fill="#1f030d" opacity="0.6" />
      <path d="M92 176h50M74 200h62M100 224h36" stroke="#ffe3a1" strokeWidth="5" strokeLinecap="round" opacity="0.65" />
      <path d="M158 116a12 12 0 0 1 12-12h188v142H158Z" fill="url(#vanSide)" />
      <path d="M158 116a12 12 0 0 1 12-12h188v10H158Z" fill="#ffe08c" />
      <path d="M358 120h50c10 0 17 4 22 13l25 42 20 9c7 3 11 9 11 17v45H358Z" fill="#ffc944" />
      <path d="M374 134h33c6 0 10 2 13 8l19 34h-65Z" fill="#fff3d6" />
      <path d="M374 134h17l-17 26Z" fill="#fff" />
      <path d="M158 222h328v24H158Z" fill="#c67f0d" />
      <path d="M358 104v142M366 192h72" stroke="#c67f0d" strokeWidth="3" />
      <path d="M378 200h16" stroke="#7a1f42" strokeWidth="5" strokeLinecap="round" />
      <path d="M474 190c8 2 12 6 12 12v7h-13Z" fill="#fff7e2" />
      <path d="M486 236h8a4 4 0 0 1 4 4v6h-26v-10Z" fill="#7d4c05" />
      <path d="M158 196h7v20h-7Z" fill="#c0392b" />
      {/* Door logo and name */}
      <path d="M180 200v-34a17 15 0 0 1 34 0v34Z" fill="#5c1230" />
      <path d="M187 200v-32a10 9 0 0 1 20 0v32Z" fill="#ffd05c" />
      <circle cx="202" cy="184" r="2.2" fill="#5c1230" />
      <text x="224" y="190" fontSize="29" fontWeight="700" fill="#5c1230">DoorPing</text>
      {[218, 424].map((x) => (
        <g key={x}>
          <path d={`M${x - 34} 246a34 34 0 0 1 68 0Z`} fill="#7d4c05" />
          <circle cx={x} cy="244" r="25" fill="#241a1d" />
          <circle cx={x} cy="244" r="13" fill="#efe3d3" />
          <circle cx={x} cy="244" r="5" fill="#7a1f42" />
        </g>
      ))}
    </svg>
  );
}
