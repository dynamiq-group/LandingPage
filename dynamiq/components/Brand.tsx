import Image from "next/image";
import Link from "next/link";

/** "DynamIQ" with a subtle accent on IQ. Set in the logo's monospace. */
export function Wordmark({ className = "" }: { className?: string }) {
  return (
    <span className={`font-mono font-bold tracking-[-0.03em] ${className}`}>
      Dynam<span className="text-accent [.on-dark_&]:text-signal">IQ</span>
    </span>
  );
}

export function Logo({ tone = "dark" }: { tone?: "dark" | "light" }) {
  return (
    <Link href="/" className="group inline-flex min-h-11 items-center gap-2.5 rounded-md" aria-label="DynamIQ home">
      <Image
        src={tone === "dark" ? "/brand/mark-cream.png" : "/brand/mark-crimson.png"}
        alt=""
        width={30}
        height={35}
        priority
        className="h-8 w-auto transition-transform duration-300 group-hover:-rotate-6"
      />
      <Wordmark className="text-[1.3rem]" />
    </Link>
  );
}
