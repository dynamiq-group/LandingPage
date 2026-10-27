/**
 * Decorative hero visual: a frosted glass cube floating among thin perspective lines.
 * Pure CSS 3D + SVG; the cube only drifts for visitors who allow motion.
 */
const FACES = ["front", "back", "right", "left", "top", "bottom"] as const;

export function HeroCube() {
  return (
    <div className="hero-cube-scene" aria-hidden="true">
      <svg viewBox="0 0 520 440" className="hero-cube-lines" fill="none" stroke="currentColor" strokeWidth="1">
        <path d="M-20 330 L540 150" />
        <path d="M-20 392 L540 212" opacity="0.5" />
        <path d="M250 70 L400 30 L400 250 L250 230 Z" opacity="0.7" />
        <path d="M400 30 L492 58 L492 290 L400 250" opacity="0.45" />
        <path d="M470 205 Q500 235 478 300" opacity="0.6" />
        <circle cx="96" cy="86" r="1.5" fill="currentColor" stroke="none" />
        <circle cx="420" cy="372" r="1.5" fill="currentColor" stroke="none" />
        <circle cx="206" cy="326" r="1.5" fill="currentColor" stroke="none" />
        <circle cx="468" cy="116" r="1.5" fill="currentColor" stroke="none" />
      </svg>
      <div className="hero-cube-float">
        <div className="hero-cube">
          {FACES.map((f) => (
            <span key={f} className={`hero-cube-face hero-cube-${f}`} />
          ))}
        </div>
        <span className="hero-cube-shadow" />
      </div>
    </div>
  );
}
