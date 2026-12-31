"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Minus, Plus } from "lucide-react";
import { contact, coverage, cta, faqs, homeFaq, industries, marquee, process, whyUs } from "@/content/site";
import { loadGsap, onEnter, prefersReducedMotion } from "@/lib/motion";
import { Eyebrow, SplitHeading } from "../TextFx";
import { ICONS, PillLink } from "./Bits";

/* ── Why us: crimson band, line draws across the steps as you scroll ─── */
export function WhyUs() {
  const ref = useRef<HTMLDivElement>(null);
  const [on, setOn] = useState(0);

  useEffect(() => {
    const el = ref.current;
    if (!el || prefersReducedMotion()) return setOn(3);
    let revert = () => {};
    loadGsap().then(({ gsap }) => {
      const ctx = gsap.context(() => {
        gsap.to(el.querySelector(".why-fill"), {
          scaleX: 1,
          ease: "none",
          scrollTrigger: {
            trigger: el,
            start: "top 75%",
            end: "bottom 55%",
            scrub: 0.6,
            onUpdate: (st) => setOn(st.progress < 0.02 ? 0 : st.progress < 0.5 ? 1 : st.progress < 0.98 ? 2 : 3),
          },
        });
      }, el);
      revert = () => ctx.revert();
    });
    return () => revert();
  }, []);

  return (
    <section aria-labelledby="why-title" className="dot-grid relative overflow-hidden py-24 md:py-36">
      <div className="container-page relative">
        <div className="grid gap-6 md:grid-cols-12 md:items-end">
          <div className="md:col-span-7">
            <Eyebrow>{whyUs.eyebrow}</Eyebrow>
            <SplitHeading id="why-title" lines={whyUs.title} className="display-sec mt-6" />
          </div>
          <p className="leading-relaxed text-slate md:col-span-5">{whyUs.lead}</p>
        </div>

        <div ref={ref} className="relative mt-20">
          <div className="why-track hidden md:block" aria-hidden="true">
            <span className="why-fill" />
          </div>
          <ol className="grid gap-14 md:grid-cols-3 md:gap-8">
            {whyUs.steps.map((s, i) => (
              <li key={s.n} className="why-step relative text-center" data-on={on > i || on === 3}>
                <span className="why-num">{s.n}</span>
                <h3 className="mx-auto mt-8 max-w-[16rem] text-xl font-bold tracking-tight">{s.title}</h3>
                <p className="mx-auto mt-3 max-w-[18rem] leading-relaxed text-slate">{s.text}</p>
              </li>
            ))}
          </ol>
        </div>
      </div>
    </section>
  );
}

/* ── Industries grid ─────────────────────────────────────────────────── */
export function Industries() {
  return (
    <section aria-labelledby="ind-title" className="py-24 md:py-32">
      <div className="container-page">
        <Eyebrow>{industries.eyebrow}</Eyebrow>
        <SplitHeading id="ind-title" lines={industries.title} className="display-sec mt-6 max-w-3xl" />
        <ul className="mt-14 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {industries.items.map((it, i) => {
            const Icon = ICONS[it.icon];
            return (
              <li key={it.title} className="soft soft-hover apple-rise flex items-center gap-4 p-5" style={{ animationDelay: `${i * 60}ms` }}>
                <span className={`icon-tile ${it.highlight ? "is-accent" : ""}`}>
                  <Icon className="h-5 w-5" aria-hidden="true" />
                </span>
                <div>
                  <h3 className="font-bold tracking-tight">{it.title}</h3>
                  <p className={`mt-1 flex items-center gap-2 text-sm ${it.highlight ? "font-semibold text-accent" : "text-slate"}`}>
                    <span className={`h-1.5 w-1.5 rounded-full ${it.highlight ? "bg-accent" : "bg-ink-3"}`} aria-hidden="true" />
                    {it.pain}
                  </p>
                </div>
              </li>
            );
          })}
        </ul>
      </div>
    </section>
  );
}

/* ── Marquee: drifts on its own, speeds up and flips with the scroll ─── */
export function Marquee() {
  const track = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = track.current;
    if (!el || prefersReducedMotion()) return;
    let revert = () => {};
    loadGsap().then(({ gsap, ScrollTrigger }) => {
      const ctx = gsap.context(() => {
        const loop = gsap.to(el, { xPercent: -50, duration: 38, ease: "none", repeat: -1 });
        let dir = 1;
        ScrollTrigger.create({
          trigger: el,
          start: "top bottom",
          end: "bottom top",
          onUpdate: (st) => {
            if (st.direction !== dir) dir = st.direction;
            const boost = Math.min(5, 1 + Math.abs(st.getVelocity()) / 400);
            gsap.to(loop, { timeScale: dir * boost, duration: 0.25, overwrite: true });
            gsap.to(loop, { timeScale: dir, duration: 1.2, delay: 0.25, overwrite: false });
          },
        });
      });
      revert = () => ctx.revert();
    });
    return () => revert();
  }, []);

  const words = [...marquee, ...marquee];
  return (
    <section aria-label={marquee.join(", ")} className="marquee pb-16 md:pb-24">
      <div ref={track} className="marquee-track" aria-hidden="true">
        {[...words, ...words].map((w, i) => (
          <span key={i} className="marquee-item">
            {w}
          </span>
        ))}
      </div>
    </section>
  );
}

/* ── Coverage: abstract dot field with city pins + the process row ───── */
const COLS = 44;
const ROWS = 24;

export function Coverage() {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => (ref.current ? onEnter(ref.current, () => ref.current?.classList.add("is-in")) : undefined), []);

  const hq = coverage.points.find((p) => p.hq)!;
  const dots = useMemo(
    () =>
      Array.from({ length: COLS * ROWS }, (_, i) => {
        const x = ((i % COLS) + 0.5) / COLS * 100;
        const y = (Math.floor(i / COLS) + 0.5) / ROWS * 100;
        const near = Math.min(...coverage.points.map((p) => Math.hypot((p.x - x) * 1.8, p.y - y)));
        const d = Math.hypot((hq.x - x) * 1.8, hq.y - y);
        return { hot: near < 7 ? 2 : near < 15 ? 1 : 0, delay: (d / 160).toFixed(2) };
      }),
    [hq.x, hq.y],
  );

  return (
    <section aria-labelledby="cov-title" className="pb-24 md:pb-36">
      <div className="container-page">
        <div className="grid gap-10 md:grid-cols-12">
          <div className="md:col-span-6">
            <Eyebrow>{coverage.eyebrow}</Eyebrow>
            <SplitHeading id="cov-title" lines={coverage.title} className="display-sec mt-6" />
          </div>
          <div className="md:col-span-6 md:pt-12">
            <p className="text-lg leading-relaxed text-slate">{coverage.copy}</p>
            <ul className="mt-6 flex flex-wrap gap-2.5" aria-label="Cities we work with">
              {coverage.cities.map((c) => (
                <li key={c} className="chip-soft chip-plain">
                  {c}
                </li>
              ))}
            </ul>
            <PillLink href={coverage.link.href} tone="soft" className="mt-8">
              {coverage.link.label}
            </PillLink>
          </div>
        </div>

        <div ref={ref} className="soft-raise relative mt-14 p-5 sm:p-8">
          <div className="relative">
            <div className="dmap" style={{ gridTemplateColumns: `repeat(${COLS}, 1fr)` }} aria-hidden="true">
              {dots.map((d, i) => (
                <i key={i} className={d.hot === 2 ? "is-hotter" : d.hot === 1 ? "is-hot" : ""} style={{ "--d": `${d.delay}s` } as React.CSSProperties} />
              ))}
            </div>
            <ul aria-label="Client locations (illustrative)">
              {coverage.points.map((p) => (
                <li key={p.name} className={`dmap-pin ${p.hq ? "is-hq" : ""}`} style={{ left: `${p.x}%`, top: `${p.y}%` }}>
                  <b aria-hidden="true" />
                  <span className={p.hq ? "" : "max-sm:sr-only"}>{p.hq ? `${p.name} · Studio` : p.name}</span>
                </li>
              ))}
            </ul>
          </div>
          <p className="mt-5 flex flex-wrap gap-5 text-xs text-slate">
            <span className="inline-flex items-center gap-2">
              <span className="h-2.5 w-2.5 rounded-full bg-accent" aria-hidden="true" /> Dynamiq studio
            </span>
            <span className="inline-flex items-center gap-2">
              <span className="h-2.5 w-2.5 rounded-full bg-ink" aria-hidden="true" /> Client cities
            </span>
            <span className="font-mono">Illustrative map</span>
          </p>
        </div>

        <ol className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {process.map((p, i) => (
            <li key={p.name} className="soft apple-rise p-6">
              <span className="font-mono text-xs font-semibold text-accent">{String(i + 1).padStart(2, "0")}</span>
              <h3 className="mt-3 text-lg font-bold tracking-tight">{p.name}</h3>
              <p className="mt-2 text-[0.95rem] leading-relaxed text-slate">{p.detail}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}

/* ── FAQ ─────────────────────────────────────────────────────────────── */
export function HomeFaq() {
  const [open, setOpen] = useState(0);
  return (
    <section id="faq" aria-labelledby="faq-title" className="scroll-mt-28 bg-paper-2 py-24 md:py-36">
      <div className="container-page grid gap-12 lg:grid-cols-12">
        <div className="lg:col-span-5">
          <div className="lg:sticky lg:top-32">
            <Eyebrow>{homeFaq.eyebrow}</Eyebrow>
            <SplitHeading id="faq-title" lines={homeFaq.title} className="display-sec mt-6" />
            <p className="mt-6 max-w-sm leading-relaxed text-slate">{homeFaq.note}</p>
            <div className="mt-8 flex flex-col items-start gap-3">
              <PillLink href="/contact">Ask us anything</PillLink>
              <PillLink
                href={`https://wa.me/${contact.whatsapp.number}?text=${encodeURIComponent(contact.whatsapp.prefill)}`}
                tone="soft"
                external
              >
                WhatsApp us
              </PillLink>
            </div>
          </div>
        </div>
        <div className="flex flex-col gap-4 lg:col-span-7">
          {faqs.map((f, i) => {
            const isOpen = open === i;
            return (
              <div key={f.q} className="qa">
                <h3>
                  <button
                    type="button"
                    className="qa-btn"
                    aria-expanded={isOpen}
                    aria-controls={`qa-${i}`}
                    id={`qa-btn-${i}`}
                    onClick={() => setOpen(isOpen ? -1 : i)}
                  >
                    {f.q}
                    <span className="qa-icon" aria-hidden="true">
                      {isOpen ? <Minus className="h-4 w-4" /> : <Plus className="h-4 w-4" />}
                    </span>
                  </button>
                </h3>
                <div id={`qa-${i}`} role="region" aria-labelledby={`qa-btn-${i}`} className="qa-panel" data-open={isOpen}>
                  <div>
                    <p className="px-6 pb-6 leading-relaxed text-slate">{f.a}</p>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}

/* ── Closing CTA card ────────────────────────────────────────────────── */
export function CtaCard() {
  return (
    <section aria-labelledby="cta-title" className="py-24 md:py-32">
      <div className="container-page">
        <div className="on-dark dot-grid relative overflow-hidden rounded-[2.5rem] px-6 py-16 sm:px-12 md:px-16 md:py-24">
          <span className="ring-arc -right-24 -top-32 h-[26rem] w-[26rem]" aria-hidden="true" />
          <div className="relative">
            <Eyebrow>{cta.eyebrow}</Eyebrow>
            <SplitHeading id="cta-title" lines={cta.title} className="display-hero mt-6 max-w-3xl !text-[clamp(2.6rem,6vw,5rem)]" stop={false} />
            <div className="mt-10 flex flex-col gap-3 sm:flex-row">
              <PillLink href="/contact" tone="cream">
                Let&apos;s talk
              </PillLink>
              <PillLink
                href={`https://wa.me/${contact.whatsapp.number}?text=${encodeURIComponent(contact.whatsapp.prefill)}`}
                tone="soft"
                external
              >
                WhatsApp now
              </PillLink>
            </div>
            <ul className="mt-12 space-y-1.5 font-mono text-sm text-mist">
              <li>{contact.phone}</li>
              <li>{contact.email}</li>
            </ul>
          </div>
        </div>
      </div>
    </section>
  );
}
