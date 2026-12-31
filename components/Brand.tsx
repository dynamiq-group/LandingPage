import paths from "@/lib/brand-paths.json";

export function Wordmark({ className = "", compact = false }: { className?: string; compact?: boolean }) {
  return (
    <svg
      viewBox={compact ? "1477 165 417 472" : "90 165 1804 472"}
      className={`brand-mark ${className}`}
      role="img"
      aria-label="Dynamiq"
      fill="currentColor"
      fillRule="evenodd"
    >
      {!compact && <path d={paths.dynam} />}
      <path d={paths.iq} />
      <path d={paths.pixel} fill="var(--color-pixel)" />
    </svg>
  );
}
