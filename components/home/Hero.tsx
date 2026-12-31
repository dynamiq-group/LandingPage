"use client";

import { useEffect, useRef } from "react";
import { hero, statement } from "@/content/site";
import { onIntroDone } from "@/lib/motion";
import { HeroParticles } from "../HeroParticles";
import { Eyebrow, ScrubText, SplitHeading } from "../TextFx";
import { PillLink } from "./Bits";

const FLOAT_DOTS = [
  { l: "6%", t: "22%", s: 6, c: "bg-mist", fx: "14px", fy: "-20px", d: "0s" },
  { l: "44%", t: "14%", s: 4, c: "bg-ink-3", fx: "-10px", fy: "16px", d: "-2s" },
  { l: "52%", t: "78%", s: 8, c: "bg-mist", fx: "18px", fy: "-12px", d: "-4s" },
  { l: "90%", t: "12%", s: 5, c: "bg-plum", fx: "-16px", fy: "18px", d: "-1s" },
  { l: "3%", t: "70%", s: 5, c: "bg-ink", fx: "12px", fy: "12px", d: "-3s" },
  { l: "36%", t: "52%", s: 3, c: "bg-slate", fx: "-8px", fy: "-16px", d: "-5s" },
];

export function Hero() {
  const ref = useRef<HTMLElement>(null);
  useEffect(() => onIntroDone(() => ref.current?.classList.add("is-live")), []);

  return (
    <section ref={ref} id="top" aria-labelledby="hero-title" className="hero-soft">
      {FLOAT_DOTS.map((d, i) => (
        <span
          key={i}
          aria-hidden="true"
          className={`float-dot ${d.c}`}
          style={{ left: d.l, top: d.t, width: d.s, height: d.s, "--fx": d.fx, "--fy": d.fy, "--d": d.d } as React.CSSProperties}
        />
      ))}
      <div className="container-page relative grid w-full items-center gap-12 lg:grid-cols-12">
        <div className="lg:col-span-7">
          <div className="hero-in">
            <Eyebrow>{hero.eyebrow}</Eyebrow>
          </div>
          <SplitHeading as="h1" id="hero-title" lines={hero.headline} className="display-hero mt-7" accentLast waitIntro />
          <p className="hero-in mt-8 max-w-[38rem] text-[clamp(1.08rem,1.4vw,1.3rem)] leading-relaxed text-slate" style={{ "--i": 3 } as React.CSSProperties}>
            {hero.copy}
          </p>
          <div className="hero-in mt-9 flex flex-col gap-3 sm:flex-row sm:items-center" style={{ "--i": 4 } as React.CSSProperties}>
            <PillLink href={hero.primaryCta.href}>{hero.primaryCta.label}</PillLink>
            <PillLink href={hero.secondaryCta.href} tone="soft">
              {hero.secondaryCta.label}
            </PillLink>
          </div>
          <ul className="hero-in mt-8 flex flex-wrap gap-2.5" style={{ "--i": 5 } as React.CSSProperties}>
            {hero.chips.map((c) => (
              <li key={c} className="chip-soft">
                {c}
              </li>
            ))}
          </ul>
        </div>
        <div className="hero-in lg:col-span-5" style={{ "--i": 2 } as React.CSSProperties}>
          <HeroParticles />
        </div>
      </div>
      <a href="#intro" className="scroll-cue hero-in absolute bottom-6 left-1/2 hidden -translate-x-1/2 md:inline-flex" style={{ "--i": 6 } as React.CSSProperties}>
        <i aria-hidden="true" />
        Scroll
      </a>
    </section>
  );
}

export function Statement() {
  return (
    <section id="intro" aria-label={statement.eyebrow} className="on-dark relative overflow-clip py-24 md:py-40">
      <span className="soft-disc opacity-10 -left-40 top-24 hidden h-[22rem] w-[22rem] md:block" aria-hidden="true" />
      <div className="container-page relative">
        <div className="mx-auto max-w-6xl">
          <Eyebrow>{statement.eyebrow}</Eyebrow>
          <ScrubText text={statement.text} className="mt-8 text-[clamp(1.8rem,4.2vw,4.4rem)] font-extrabold leading-[1.1] tracking-[-0.035em]" />
          <PillLink href={statement.link.href} tone="cream" size="sm" className="mt-12">
            {statement.link.label}
          </PillLink>
        </div>
      </div>
    </section>
  );
}
