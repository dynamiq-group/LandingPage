/**
 * Abstract hero illustration: the pieces of a business (website, bookings,
 * AI assistant, search, data) connected into one system, with small pulses
 * travelling along the paths. Pure SVG; pulses are hidden for reduced motion.
 */

type Node = { id: string; label: string; x: number; y: number; w: number; tone: "signal" | "mist" };

const nodes: Node[] = [
  { id: "web", label: "Website", x: 40, y: 88, w: 136, tone: "mist" },
  { id: "ai", label: "AI assistant", x: 350, y: 50, w: 196, tone: "signal" },
  { id: "book", label: "Bookings", x: 420, y: 266, w: 150, tone: "mist" },
  { id: "seo", label: "Search", x: 24, y: 356, w: 124, tone: "mist" },
  { id: "data", label: "Your data", x: 316, y: 450, w: 160, tone: "signal" },
];

const CX = 280;
const CY = 270;

const paths: { d: string; from: string }[] = [
  { from: "web", d: `M 176 112 C 250 120, 240 210, ${CX - 40} ${CY - 26}` },
  { from: "ai", d: `M 410 96 C 380 170, 340 190, ${CX + 34} ${CY - 34}` },
  { from: "book", d: `M 420 290 C 390 292, 360 280, ${CX + 48} ${CY + 4}` },
  { from: "seo", d: `M 148 380 C 200 376, 210 320, ${CX - 44} ${CY + 22}` },
  { from: "data", d: `M 380 450 C 360 380, 330 350, ${CX + 20} ${CY + 46}` },
];

export function HeroGraph({ className = "" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 600 540"
      className={`graph-ready h-auto w-full ${className}`}
      role="img"
      aria-label="Illustration: a website, bookings, an AI assistant, search and your data, all connected to your business"
    >
      <defs>
        <radialGradient id="core-glow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#ff5c6e" stopOpacity="0.35" />
          <stop offset="55%" stopColor="#2a1a4a" stopOpacity="0.35" />
          <stop offset="100%" stopColor="#0b1730" stopOpacity="0" />
        </radialGradient>
        <linearGradient id="path-grad" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#c8cfdc" stopOpacity="0.5" />
          <stop offset="100%" stopColor="#ff5c6e" stopOpacity="0.9" />
        </linearGradient>
        {paths.map((p) => (
          <path key={p.from} id={`p-${p.from}`} d={p.d} />
        ))}
      </defs>

      {/* faint orbit rings */}
      <g fill="none" stroke="#c8cfdc" strokeOpacity="0.08">
        <circle cx={CX} cy={CY} r="120" />
        <circle cx={CX} cy={CY} r="200" strokeDasharray="2 8" />
      </g>

      <circle cx={CX} cy={CY} r="150" fill="url(#core-glow)" />

      {/* connections */}
      <g fill="none" strokeWidth="1.6" strokeLinecap="round">
        {paths.map((p, i) => (
          <path
            key={p.from}
            d={p.d}
            pathLength={1}
            stroke="url(#path-grad)"
            className="graph-path"
            style={{ "--i": i } as React.CSSProperties}
          />
        ))}
      </g>

      {/* pulses */}
      <g className="graph-pulses" fill="#ff7a88">
        {paths.map((p, i) => (
          <circle key={p.from} r="3.2">
            <animateMotion dur={`${2.6 + (i % 3) * 0.5}s`} begin={`${i * 0.45}s`} repeatCount="indefinite" calcMode="spline" keyTimes="0;1" keySplines="0.4 0 0.2 1">
              <mpath href={`#p-${p.from}`} />
            </animateMotion>
          </circle>
        ))}
      </g>

      {/* core */}
      <g className="graph-node" style={{ transformOrigin: `${CX}px ${CY}px`, "--i": 0 } as React.CSSProperties}>
        <circle cx={CX} cy={CY} r="58" fill="#111f3d" stroke="#ff5c6e" strokeOpacity="0.8" strokeWidth="1.5" />
        <circle cx={CX} cy={CY} r="70" fill="none" stroke="#ff5c6e" strokeOpacity="0.18" />
        <text x={CX} y={CY - 4} textAnchor="middle" fill="#f5f3ee" fontFamily="var(--font-mono)" fontSize="17" fontWeight="700">
          Your
        </text>
        <text x={CX} y={CY + 16} textAnchor="middle" fill="#f5f3ee" fontFamily="var(--font-mono)" fontSize="17" fontWeight="700">
          business
        </text>
      </g>

      {/* satellites */}
      {nodes.map((n, i) => (
        <g
          key={n.id}
          className="graph-node"
          style={{ transformOrigin: `${n.x + n.w / 2}px ${n.y + 22}px`, "--i": i + 1 } as React.CSSProperties}
        >
          <rect x={n.x} y={n.y} width={n.w} height="44" rx="22" fill="#111f3d" stroke="#ffffff" strokeOpacity="0.16" />
          <circle cx={n.x + 20} cy={n.y + 22} r="5" fill={n.tone === "signal" ? "#ff5c6e" : "#9aa6bd"} />
          <text x={n.x + 36} y={n.y + 28} fill="#e6e9f0" fontFamily="var(--font-mono)" fontSize="17" fontWeight="500">
            {n.label}
          </text>
        </g>
      ))}
    </svg>
  );
}
