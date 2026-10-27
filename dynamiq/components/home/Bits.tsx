import Link from "next/link";
import {
  ArrowUpRight,
  Briefcase,
  Dumbbell,
  Factory,
  Rocket,
  ShoppingCart,
  Smile,
  Store,
  type LucideIcon,
} from "lucide-react";

export const ICONS: Record<string, LucideIcon> = {
  smile: Smile,
  store: Store,
  factory: Factory,
  rocket: Rocket,
  dumbbell: Dumbbell,
  cart: ShoppingCart,
  briefcase: Briefcase,
};

/** Pill button with a round arrow chip. `tone`: ink (dark), soft (neumorphic) or cream (on red). */
export function PillLink({
  href,
  children,
  tone = "ink",
  size,
  external,
  className = "",
}: {
  href: string;
  children: React.ReactNode;
  tone?: "ink" | "soft" | "cream";
  size?: "sm";
  external?: boolean;
  className?: string;
}) {
  const cls = `pbtn pbtn-${tone} ${size === "sm" ? "pbtn-sm" : ""} ${className}`;
  const inner = (
    <>
      {children}
      <span className="pbtn-chip">
        <ArrowUpRight aria-hidden="true" />
      </span>
    </>
  );
  return external ? (
    <a href={href} className={cls} target="_blank" rel="noopener noreferrer">
      {inner}
    </a>
  ) : (
    <Link href={href} className={cls}>
      {inner}
    </Link>
  );
}
