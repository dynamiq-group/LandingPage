"use client";

import { Fragment, useEffect, useRef, useState } from "react";
import { loadGsap, onEnter, onIntroDone, prefersReducedMotion } from "@/lib/motion";

const GLYPHS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/#";

/** Mono section label that decodes from random glyphs into its text when it scrolls into view. */
export function Eyebrow({ children, className = "" }: { children: string; className?: string }) {
  const ref = useRef<HTMLParagraphElement>(null);
  const [shown, setShown] = useState(children);

  useEffect(() => {
    const el = ref.current;
    if (!el || prefersReducedMotion()) return;
    const target = children;
    const scramble = (n: number) =>
      target
        .split("")
        .map((c, i) => (i < n || c === " " ? c : GLYPHS[Math.floor(Math.random() * GLYPHS.length)]))
        .join("");
    setShown(scramble(0));
    let raf = 0;
    const stop = onEnter(el, () => {
      const start = performance.now();
      const dur = 700 + target.length * 18;
      const tick = (now: number) => {
        const k = Math.min(1, (now - start) / dur);
        setShown(k >= 1 ? target : scramble(Math.floor(k * target.length)));
        if (k < 1) raf = requestAnimationFrame(tick);
      };
      raf = requestAnimationFrame(tick);
    });
    return () => {
      stop();
      cancelAnimationFrame(raf);
    };
  }, [children]);

  return (
    <p ref={ref} className={`eyebrow ${className}`} aria-label={children}>
      <span aria-hidden="true">{shown}</span>
    </p>
  );
}

/**
 * Heading whose words rise out of per-word masks. `lines` render on separate rows; the last line
 * ends with an accent full stop. With `waitIntro` it holds until the brand intro hands off.
 */
export function SplitHeading({
  lines,
  as: Tag = "h2",
  className = "display-sec",
  id,
  accentLast = false,
  stop = true,
  waitIntro = false,
}: {
  lines: readonly string[];
  as?: "h1" | "h2" | "h3";
  className?: string;
  id?: string;
  accentLast?: boolean;
  stop?: boolean;
  waitIntro?: boolean;
}) {
  const ref = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const show = () => el.classList.add("is-in");
    if (waitIntro) return onIntroDone(() => requestAnimationFrame(show));
    return onEnter(el, show);
  }, [waitIntro]);

  let i = 0;
  return (
    <Tag ref={ref} id={id} className={`sw ${className}`} aria-label={lines.join(" ")}>
      {lines.map((line, li) => {
        const last = li === lines.length - 1;
        const words = line.split(" ");
        return (
          <span key={li} className={`block ${last && accentLast ? "text-accent" : ""}`} aria-hidden="true">
            {words.map((w, wi) => (
              <Fragment key={wi}>
                <span className="sw-mask">
                  <span className="sw-word" style={{ "--i": i++ } as React.CSSProperties}>
                    {w}
                    {last && stop && wi === words.length - 1 && <span className="accent-stop">.</span>}
                  </span>
                </span>
                {wi < words.length - 1 && " "}
              </Fragment>
            ))}
          </span>
        );
      })}
    </Tag>
  );
}

/**
 * Large statement where each word fills from faint to full as the reader scrolls through it.
 * Words wrapped in *asterisks* fill to the accent colour.
 */
export function ScrubText({ text, className = "" }: { text: string; className?: string }) {
  const ref = useRef<HTMLParagraphElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el || prefersReducedMotion()) return;
    let revert = () => {};
    let cancelled = false;
    loadGsap().then(({ gsap }) => {
      if (cancelled) return;
      const ctx = gsap.context(() => {
        gsap.fromTo(
          el.querySelectorAll(".scrub-w"),
          { opacity: 0.16 },
          {
            opacity: 1,
            stagger: 0.08,
            ease: "none",
            scrollTrigger: { trigger: el, start: "top 80%", end: "bottom 45%", scrub: 0.6 },
          },
        );
      }, el);
      revert = () => ctx.revert();
    });
    return () => {
      cancelled = true;
      revert();
    };
  }, []);

  const plain = text.replace(/\*/g, "");
  let accent = false;
  const tokens = text.split(/(\s+)/);
  return (
    <p ref={ref} className={className} aria-label={plain}>
      {tokens.map((tok, i) => {
        if (/^\s+$/.test(tok)) return " ";
        const starts = tok.startsWith("*");
        if (starts) accent = true;
        const isAccent = accent;
        if (tok.replace(/[.,!?;:]+$/, "").endsWith("*")) accent = false;
        return (
          <span key={i} aria-hidden="true" className={`scrub-w ${isAccent ? "is-accent" : ""}`}>
            {tok.replace(/\*/g, "")}
          </span>
        );
      })}
    </p>
  );
}
