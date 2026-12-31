"use client";

import { useState } from "react";
import { services, servicesSection, type Service } from "@/content/site";
import { Eyebrow, SplitHeading } from "../TextFx";
import { PillLink } from "./Bits";

/** Horizontal accordion: one wide open card, the rest collapse to slim tabs with a rotated title. */
export function ServicesAccordion() {
  const [open, setOpen] = useState(0);

  return (
    <section aria-labelledby="svc-title" className="pb-24 md:pb-36">
      <div className="container-page">
        <div className="grid gap-6 md:grid-cols-12 md:items-end">
          <div className="md:col-span-7">
            <Eyebrow>{servicesSection.eyebrow}</Eyebrow>
            <SplitHeading id="svc-title" lines={servicesSection.title} className="display-sec mt-6" />
          </div>
          <p className="leading-relaxed text-slate md:col-span-5">{servicesSection.lead}</p>
        </div>

        <div className="svc-row mt-14 lg:h-[34rem]">
          {services.map((s, i) => {
            const isOpen = i === open;
            return (
              <article key={s.id} className="svc-card" data-open={isOpen} aria-labelledby={`svc-${s.id}`}>
                <button
                  type="button"
                  className="svc-closed hidden lg:flex"
                  onClick={() => setOpen(i)}
                  aria-expanded={isOpen}
                  aria-controls={`svc-body-${s.id}`}
                  tabIndex={isOpen ? -1 : 0}
                >
                  <span className="font-mono text-xs font-semibold text-accent">{String(i + 1).padStart(2, "0")}</span>
                  <b>{s.name}</b>
                  <span className="sr-only">Show {s.name}</span>
                </button>

                <div id={`svc-body-${s.id}`} className="svc-open grid h-full items-center gap-10 xl:grid-cols-[1fr_1.05fr]">
                  <div>
                    <p className="font-mono text-xs font-semibold tracking-[0.12em] text-accent">
                      {String(i + 1).padStart(2, "0")} / {String(services.length).padStart(2, "0")}
                    </p>
                    <h3 id={`svc-${s.id}`} className="mt-4 text-[2.1rem] font-extrabold leading-[1.02] tracking-[-0.035em] sm:text-[2.5rem]">
                      {s.name}
                    </h3>
                    <p className="mt-4 font-semibold">{s.summary}</p>
                    <ul className="mt-5 space-y-2.5">
                      {s.bullets.map((b) => (
                        <li key={b} className="flex items-center gap-3 text-slate">
                          <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-accent" aria-hidden="true" />
                          {b}
                        </li>
                      ))}
                    </ul>
                    <PillLink href={`/services#${s.id}`} className="mt-8">
                      Explore {s.short}
                    </PillLink>
                  </div>
                  <div aria-hidden="true" className="hidden justify-center sm:flex lg:hidden xl:flex">
                    <Mock kind={s.mock} />
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      </div>
    </section>
  );
}

function Mock({ kind }: { kind: Service["mock"] }) {
  if (kind === "dashboard") {
    return (
      <div className="mock flex w-full max-w-[28rem]">
        <div className="flex w-12 flex-col items-center gap-2.5 bg-ink py-4">
          <span className="h-5 w-5 rounded-full bg-paper/90" />
          {[1, 0, 0, 0, 0].map((on, i) => (
            <span key={i} className={`h-1 w-5 rounded-full ${on ? "bg-paper" : "bg-paper/30"}`} />
          ))}
        </div>
        <div className="flex-1 p-4">
          <div className="flex items-center justify-between">
            <b className="text-sm">Overview</b>
            <span className="mock-pill">LIVE</span>
          </div>
          <div className="mt-3 grid grid-cols-3 gap-2">
            {[
              ["Stock items", "1,284"],
              ["Open orders", "96"],
              ["On time", "98%"],
            ].map(([k, v]) => (
              <div key={k} className="mock-kpi">
                <span className="text-[0.6rem] text-slate">{k}</span>
                <b>{v}</b>
              </div>
            ))}
          </div>
          <div className="mt-3 flex h-24 items-end gap-1.5 rounded-lg bg-paper px-2 pt-2">
            {[34, 52, 44, 70, 62, 84, 76, 92].map((h, i) => (
              <span key={i} className="mock-bar" style={{ height: `${h}%`, "--i": i } as React.CSSProperties} />
            ))}
          </div>
          <div className="mt-3 space-y-1.5">
            {[
              ["#4471", "Steel brackets", "Shipped"],
              ["#4472", "Panel kit", "In production"],
              ["#4473", "Fasteners", "New"],
            ].map(([id, name, st]) => (
              <div key={id} className="flex items-center justify-between border-b border-rule/60 pb-1.5 text-[0.65rem]">
                <span className="text-slate">{id}</span>
                <span className="flex-1 px-3">{name}</span>
                <span className="mock-pill">{st}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }
  if (kind === "platform") {
    return (
      <div className="mock w-full max-w-[28rem]">
        <div className="flex items-center gap-1.5 bg-paper-2 px-3 py-2">
          {[0, 1, 2].map((i) => (
            <span key={i} className="h-2 w-2 rounded-full bg-rule" />
          ))}
          <span className="ml-3 flex-1 rounded-full bg-surface px-3 py-0.5 text-[0.6rem] text-slate">portal.yourbrand.com</span>
        </div>
        <div className="grid grid-cols-[1.3fr_1fr] gap-3 p-4">
          <div>
            <b className="text-sm">Book a session</b>
            <div className="mt-2 grid grid-cols-7 gap-1">
              {Array.from({ length: 21 }, (_, i) => (
                <span
                  key={i}
                  className={`grid aspect-square place-items-center rounded text-[0.55rem] ${
                    i === 9 ? "bg-accent text-paper" : [3, 12, 16].includes(i) ? "bg-mist-2 text-accent" : "bg-paper"
                  }`}
                >
                  {i + 1}
                </span>
              ))}
            </div>
          </div>
          <div className="rounded-lg bg-paper p-3">
            <span className="text-[0.6rem] text-slate">Checkout</span>
            <b className="mt-1 block text-base">₹ 2,400</b>
            <div className="mt-2 space-y-1">
              <span className="block h-1.5 w-full rounded bg-rule" />
              <span className="block h-1.5 w-2/3 rounded bg-rule" />
            </div>
            <span className="mt-3 block rounded-md bg-ink py-1.5 text-center text-[0.6rem] font-bold text-paper">Pay now</span>
          </div>
        </div>
      </div>
    );
  }
  if (kind === "phone") {
    return (
      <div className="relative">
        <div className="story-pop absolute -left-24 top-10 z-10 flex items-center gap-2 rounded-xl bg-surface px-3 py-2 text-[0.65rem] shadow-[var(--shadow-soft)]">
          <span className="h-5 w-5 rounded-md bg-accent" />
          <span>
            <b className="block">Your class starts soon</b>
            <span className="text-slate">Studio 2 · 6:30 PM</span>
          </span>
        </div>
        <div className="phone">
          <div className="px-3 pt-7 text-[0.62rem]">
            <span className="text-slate">Good evening</span>
            <b className="block text-sm">Hi, Riya</b>
            <div className="mt-2 rounded-xl bg-ink p-3 text-paper">
              <span className="text-[0.55rem] text-mist">Member · Gold</span>
              <b className="block text-lg">2,150 pts</b>
            </div>
            <div className="mt-2 space-y-1.5">
              {["Spin class", "Strength 101", "Yoga flow"].map((c, i) => (
                <div key={c} className="flex items-center gap-2 rounded-lg bg-paper p-1.5">
                  <span className={`h-5 w-5 rounded-md ${i === 0 ? "bg-accent" : "bg-mist"}`} />
                  <span className="flex-1">{c}</span>
                  <span className="mock-pill">Join</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    );
  }
  // Sites: four abstract site thumbnails.
  return (
    <div className="grid w-full max-w-[28rem] grid-cols-2 gap-3">
      {[
        ["bg-ink", "bg-paper/80"],
        ["bg-mist-2", "bg-accent"],
        ["bg-paper-2", "bg-ink"],
        ["bg-plum", "bg-mist"],
      ].map(([bg, fg], i) => (
        <div key={i} className={`mock aspect-[4/3] p-3 ${bg}`}>
          <span className={`block h-1.5 w-8 rounded ${fg}`} />
          <span className={`mt-3 block h-3 w-3/4 rounded ${fg}`} />
          <span className={`mt-1.5 block h-3 w-1/2 rounded ${fg} opacity-70`} />
          <span className={`mt-3 inline-block h-3 w-10 rounded-full ${fg}`} />
        </div>
      ))}
    </div>
  );
}
