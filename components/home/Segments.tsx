"use client";

import { useEffect, useRef, useState } from "react";
import { Bell, CalendarCheck, ChevronRight, Heart, MessageSquare, Pause, Play, Star, Zap } from "lucide-react";
import { segments } from "@/content/site";
import { Eyebrow, SplitHeading } from "../TextFx";
import { ICONS, PillLink } from "./Bits";

const STEP_ICONS = [CalendarCheck, MessageSquare, Zap, Heart];

/** Tabbed segment picker that autoplays; the panel tells each segment's story as a tiny animated UI. */
export function Segments() {
  const [active, setActive] = useState(0);
  const [paused, setPaused] = useState(false);
  const [inView, setInView] = useState(false);
  const ref = useRef<HTMLElement>(null);
  const item = segments.items[active];
  const s = item.story;

  useEffect(() => {
    const io = new IntersectionObserver(([e]) => setInView(e.isIntersecting), { threshold: 0.25 });
    if (ref.current) io.observe(ref.current);
    return () => io.disconnect();
  }, []);

  const next = () => setActive((i) => (i + 1) % segments.items.length);
  const onKey = (e: React.KeyboardEvent, i: number) => {
    const n = segments.items.length;
    const to = e.key === "ArrowDown" || e.key === "ArrowRight" ? (i + 1) % n : e.key === "ArrowUp" || e.key === "ArrowLeft" ? (i - 1 + n) % n : -1;
    if (to < 0) return;
    e.preventDefault();
    setActive(to);
    document.getElementById(`seg-tab-${to}`)?.focus();
  };

  return (
    <section ref={ref} id="who-we-serve" aria-labelledby="seg-title" className="py-24 md:py-36">
      <div className="container-page grid items-start gap-12 lg:grid-cols-12 lg:gap-10">
        <div className="lg:col-span-5">
          <Eyebrow>{segments.eyebrow}</Eyebrow>
          <SplitHeading id="seg-title" lines={segments.title} className="display-sec mt-6" />
          <p className="mt-6 max-w-md leading-relaxed text-slate">{segments.lead}</p>

          <div role="tablist" aria-label="Business types" aria-orientation="vertical" className="mt-9 flex flex-col gap-3.5">
            {segments.items.map((it, i) => {
              const Icon = ICONS[it.icon];
              const on = i === active;
              return (
                <button
                  key={it.id}
                  id={`seg-tab-${i}`}
                  role="tab"
                  type="button"
                  aria-selected={on}
                  aria-controls="seg-panel"
                  tabIndex={on ? 0 : -1}
                  className="seg-tab"
                  onClick={() => setActive(i)}
                  onKeyDown={(e) => onKey(e, i)}
                >
                  <span className="icon-tile">
                    <Icon className="h-5 w-5" aria-hidden="true" />
                  </span>
                  <span className="min-w-0">
                    <span className={`block text-[1.05rem] font-bold tracking-tight ${on ? "text-accent" : ""}`}>{it.title}</span>
                    <span className="mt-0.5 block text-sm text-slate">{it.oneLiner}</span>
                  </span>
                  <span className="seg-chev" aria-hidden="true">
                    <ChevronRight className="h-4 w-4" />
                  </span>
                  {on && (
                    <span className="seg-progress" data-paused={paused || !inView} aria-hidden="true">
                      <span key={active} onAnimationEnd={next} />
                    </span>
                  )}
                </button>
              );
            })}
          </div>

          <div className="mt-7 flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={() => setPaused((p) => !p)}
              className="inline-flex min-h-11 items-center gap-2 rounded-full px-4 text-sm font-semibold text-slate transition-colors hover:text-ink"
              aria-pressed={paused}
            >
              {paused ? <Play className="h-4 w-4" aria-hidden="true" /> : <Pause className="h-4 w-4" aria-hidden="true" />}
              {paused ? "Play stories" : "Pause stories"}
            </button>
            <PillLink href={segments.link.href} tone="soft" size="sm">
              {segments.link.label}
            </PillLink>
          </div>
        </div>

        {/* Story panel. Re-keyed per segment so every animation restarts. */}
        <div
          id="seg-panel"
          role="tabpanel"
          aria-labelledby={`seg-tab-${active}`}
          className="soft-raise dot-grid relative overflow-hidden p-6 text-ink sm:p-9 lg:col-span-7 lg:mt-24"
        >
          <div key={active}>
            <h3 className="story-pop text-2xl font-bold tracking-tight sm:text-[1.75rem]">{s.panelTitle}</h3>
            <p className="story-pop mt-2 max-w-md leading-relaxed text-slate" style={{ "--d": "0.08s" } as React.CSSProperties}>
              {s.panelLead}
            </p>
            <span className="story-pop mt-4 inline-flex rounded-full bg-mist-2 px-3 py-1 font-mono text-[0.7rem] font-semibold uppercase tracking-[0.14em] text-accent" style={{ "--d": "0.14s" } as React.CSSProperties}>
              {s.tag}
            </span>

            <div className="relative mt-8 flex min-h-[10.5rem] flex-wrap items-start gap-4">
              <div className="story-pop w-44 rounded-2xl bg-surface p-4 shadow-[var(--shadow-soft)]" style={{ "--d": "0.35s" } as React.CSSProperties}>
                <span className="icon-tile !h-8 !w-8 !rounded-lg">
                  <CalendarCheck className="h-4 w-4" aria-hidden="true" />
                </span>
                <p className="mt-3 font-bold leading-tight">{s.card.title}</p>
                <p className="mt-1 text-xs text-slate">{s.card.meta}</p>
                <span className="mock-pill mt-3">✓ {s.card.badge}</span>
              </div>
              <div className="story-pop mt-10 w-44 rounded-2xl bg-surface/80 p-4 shadow-[var(--shadow-soft)]" style={{ "--d": "1.1s" } as React.CSSProperties}>
                <span className="icon-tile !h-8 !w-8 !rounded-lg is-accent">
                  <Bell className="h-4 w-4" aria-hidden="true" />
                </span>
                <p className="mt-3 font-bold leading-tight">{s.toast.title}</p>
                <p className="mt-1 text-xs text-slate">{s.toast.meta}</p>
              </div>
            </div>

            <ol className="relative mt-8 grid grid-cols-4 gap-2 text-center">
              <span className="story-line" aria-hidden="true">
                <span />
              </span>
              {s.steps.map((step, i) => {
                const Icon = STEP_ICONS[i];
                return (
                  <li key={step} className="relative flex flex-col items-center gap-2.5">
                    <span className={`story-node ${i === 0 ? "is-first" : ""}`} style={{ "--d": `${0.5 + i * 0.6}s` } as React.CSSProperties}>
                      <Icon className="h-5 w-5" aria-hidden="true" />
                    </span>
                    <span className="text-xs font-semibold sm:text-sm">{step}</span>
                  </li>
                );
              })}
            </ol>

            <div className="story-pop mt-8 flex items-center justify-between gap-4 rounded-2xl bg-mist-2 px-5 py-4" style={{ "--d": "2.6s" } as React.CSSProperties}>
              <p className="font-bold">{s.outcome}</p>
              <span className="flex gap-1" aria-label="Five stars">
                {Array.from({ length: 5 }, (_, i) => (
                  <Star key={i} className="story-star h-4 w-4 fill-current" style={{ "--d": `${2.8 + i * 0.12}s` } as React.CSSProperties} aria-hidden="true" />
                ))}
              </span>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
