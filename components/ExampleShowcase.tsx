"use client";

import Link from "next/link";
import { useId, useRef, useState } from "react";
import { Check } from "lucide-react";
import { examples } from "@/content/site";

function AssistantMock() {
  return (
    <div className="flex h-full flex-col rounded-[var(--radius-lg)] border border-white/10 bg-ink p-4 sm:p-5">
      <div className="flex items-center gap-2 border-b border-white/10 pb-3">
        <span className="h-2.5 w-2.5 rounded-full bg-signal" />
        <span className="font-mono text-sm text-mist-2">Support assistant</span>
        <span className="ml-auto text-xs text-mist">online</span>
      </div>
      <div className="mt-4 flex flex-1 flex-col gap-3 text-[0.95rem]">
        <p className="max-w-[80%] self-end rounded-2xl rounded-br-md bg-paper px-4 py-2.5 text-ink">
          Do you deliver to Pune on weekends?
        </p>
        <p className="max-w-[85%] rounded-2xl rounded-bl-md bg-ink-3 px-4 py-2.5 text-paper">
          Yes, Saturday deliveries to Pune leave our warehouse at 11am. Want me to check your pincode?
        </p>
        <p className="max-w-[80%] self-end rounded-2xl rounded-br-md bg-paper px-4 py-2.5 text-ink">I need to change an order I placed.</p>
        <div className="flex items-center gap-2 rounded-xl border border-dashed border-signal/40 px-3 py-2 text-sm text-mist-2">
          <span className="h-1.5 w-1.5 rounded-full bg-signal" /> Passed to your team with the full chat
        </div>
        <div className="typing mt-auto flex gap-1 self-start rounded-full bg-ink-3 px-3 py-2" aria-hidden="true">
          <span className="h-1.5 w-1.5 rounded-full bg-mist-2" />
          <span className="h-1.5 w-1.5 rounded-full bg-mist-2" />
          <span className="h-1.5 w-1.5 rounded-full bg-mist-2" />
        </div>
      </div>
    </div>
  );
}

function BookingMock() {
  const days = ["Mon", "Tue", "Wed", "Thu", "Fri"];
  const slots = ["10:00", "11:30", "14:00", "16:30"];
  const taken = new Set(["Mon-10:00", "Tue-14:00", "Wed-11:30", "Thu-10:00", "Thu-16:30", "Fri-14:00"]);
  return (
    <div className="flex h-full flex-col rounded-[var(--radius-lg)] bg-paper p-4 text-ink sm:p-5">
      <div className="flex items-baseline justify-between">
        <p className="font-semibold">Choose a time</p>
        <p className="text-sm text-slate">Consultation · 45 min</p>
      </div>
      <div className="mt-4 grid grid-cols-5 gap-1.5 text-center text-sm sm:gap-2">
        {days.map((d) => (
          <div key={d} className="space-y-1.5 sm:space-y-2">
            <p className="font-mono text-xs text-slate">{d}</p>
            {slots.map((s) => {
              const k = `${d}-${s}`;
              const selected = k === "Wed-14:00";
              const isTaken = taken.has(k);
              return (
                <div
                  key={k}
                  className={`rounded-md py-2 font-mono text-[0.7rem] sm:text-xs ${
                    selected
                      ? "bg-accent text-paper"
                      : isTaken
                        ? "bg-paper-2 text-slate/50 line-through"
                        : "border border-rule bg-surface"
                  }`}
                >
                  {s}
                </div>
              );
            })}
          </div>
        ))}
      </div>
      <div className="mt-auto flex items-center justify-between gap-3 border-t border-rule pt-4">
        <p className="text-sm text-slate">Wed, 14:00 · deposit due now</p>
        <span className="rounded-full bg-ink px-4 py-2 text-sm font-semibold text-paper">Pay & confirm</span>
      </div>
    </div>
  );
}

function SeoMock() {
  return (
    <div className="flex h-full flex-col gap-4 rounded-[var(--radius-lg)] bg-paper p-4 text-ink sm:p-5">
      <div className="rounded-full border border-rule bg-surface px-4 py-2.5 text-sm text-slate">emergency plumber near indiranagar</div>
      <div>
        <p className="text-xs text-slate">yourbusiness.in › services › repairs</p>
        <p className="mt-1 text-lg font-semibold leading-snug text-accent">Plumbing Repairs in Indiranagar | Same-Day Visits</p>
        <p className="mt-1 text-sm leading-relaxed text-slate">
          Leaks, blocked drains and fittings fixed by licensed plumbers. See prices, check slots and book online.
        </p>
      </div>
      <ul className="mt-auto grid gap-2 border-t border-rule pt-4 text-sm sm:grid-cols-2">
        {["Structured data", "Mobile friendly", "Fast first load", "Clean URLs & titles"].map((t) => (
          <li key={t} className="flex items-center gap-2">
            <Check className="h-4 w-4 text-accent" aria-hidden="true" /> {t}
          </li>
        ))}
      </ul>
    </div>
  );
}

const mocks: Record<string, () => React.JSX.Element> = { assistant: AssistantMock, booking: BookingMock, "seo-site": SeoMock };

export function ExampleShowcase() {
  const [active, setActive] = useState(0);
  const tabsRef = useRef<(HTMLButtonElement | null)[]>([]);
  const uid = useId();
  const ex = examples[active];
  const Mock = mocks[ex.id];

  const onKeyDown = (e: React.KeyboardEvent, i: number) => {
    const last = examples.length - 1;
    let next = i;
    if (e.key === "ArrowDown" || e.key === "ArrowRight") next = i === last ? 0 : i + 1;
    else if (e.key === "ArrowUp" || e.key === "ArrowLeft") next = i === 0 ? last : i - 1;
    else if (e.key === "Home") next = 0;
    else if (e.key === "End") next = last;
    else return;
    e.preventDefault();
    setActive(next);
    tabsRef.current[next]?.focus();
  };

  return (
    <div className="grid gap-8 lg:grid-cols-12 lg:gap-12">
      <div role="tablist" aria-label="Example solutions" aria-orientation="vertical" className="flex gap-2 overflow-x-auto pb-2 lg:col-span-4 lg:flex-col lg:overflow-visible lg:pb-0">
        {examples.map((e, i) => {
          const selected = i === active;
          return (
            <button
              key={e.id}
              ref={(el) => {
                tabsRef.current[i] = el;
              }}
              role="tab"
              id={`${uid}-tab-${e.id}`}
              aria-selected={selected}
              aria-controls={`${uid}-panel`}
              tabIndex={selected ? 0 : -1}
              onClick={() => setActive(i)}
              onKeyDown={(ev) => onKeyDown(ev, i)}
              className={`group shrink-0 rounded-[var(--radius-md)] border px-4 py-4 text-left transition-colors duration-300 lg:px-5 lg:py-5 ${
                selected ? "border-signal/60 bg-ink-2" : "border-white/10 hover:border-white/25"
              }`}
            >
              <span className={`block text-lg font-semibold lg:text-xl ${selected ? "text-paper" : "text-mist-2"}`}>{e.title}</span>
              <span className="mt-1 hidden text-sm text-mist lg:block">{e.involves[0]}</span>
            </button>
          );
        })}
      </div>

      <div
        role="tabpanel"
        id={`${uid}-panel`}
        aria-labelledby={`${uid}-tab-${ex.id}`}
        tabIndex={0}
        className="grid gap-8 rounded-[var(--radius-lg)] md:grid-cols-2 lg:col-span-8"
      >
        <div key={`${ex.id}-mock`} className="panel-enter relative min-h-[22rem]" aria-hidden="true">
          <Mock />
        </div>
        <div key={`${ex.id}-copy`} className="panel-enter flex flex-col">
          <span className="w-fit rounded-full border border-white/20 px-3 py-1 text-xs font-semibold text-mist-2">
            Example solution, not a client project
          </span>
          <h3 className="mt-4 text-2xl font-bold tracking-tight">{ex.title}</h3>
          <p className="mt-3 text-mist-2">{ex.pitch}</p>
          <ul className="mt-5 space-y-2.5">
            {ex.involves.map((item) => (
              <li key={item} className="flex gap-3 text-paper/90">
                <Check className="mt-0.5 h-5 w-5 shrink-0 text-signal" aria-hidden="true" />
                {item}
              </li>
            ))}
          </ul>
          <ul className="mt-6 flex flex-wrap gap-2" aria-label="Typical technology">
            {ex.stack.map((s) => (
              <li key={s} className="tag">
                {s}
              </li>
            ))}
          </ul>
          <div className="mt-auto pt-7">
            <Link href={`/contact?service=${ex.service}`} className="link-arrow text-signal">
              Discuss something like this
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
