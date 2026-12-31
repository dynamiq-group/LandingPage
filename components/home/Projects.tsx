"use client";

import Link from "next/link";
import { useEffect, useRef } from "react";
import type { Project } from "@/content/site";
import { onEnter } from "@/lib/motion";
import { Eyebrow, SplitHeading } from "../TextFx";
import { PillLink } from "./Bits";

/** Two-column staggered project grid. Media un-clips as it scrolls in; the cursor turns into "View". */
export function Projects({ projects }: { projects: Project[] }) {
  return (
    <section aria-labelledby="proj-title" className="portfolio py-24 md:py-36">
      <div className="container-page">
        <div className="grid gap-6 md:grid-cols-12 md:items-end">
          <div className="md:col-span-7">
            <Eyebrow>Selected work</Eyebrow>
            <SplitHeading id="proj-title" lines={["A look at", "recent builds"]} className="display-sec mt-6" />
          </div>
          <p className="portfolio-copy leading-relaxed md:col-span-5">
            A few sample builds to show the range: a member app, a plant&apos;s operations system, a travel desk and a set of brand sites.
            Real case studies will replace these soon.
          </p>
        </div>

        <ul className="mt-16 grid gap-x-8 gap-y-16 md:grid-cols-2">
          {projects.map((p, i) => (
            <li key={p.slug} className={i % 2 === 1 ? "md:mt-28" : ""}>
              <ProjectTile project={p} />
            </li>
          ))}
        </ul>

        <div className="mt-16 flex justify-center">
          <PillLink href="/work" tone="cream">
            All projects
          </PillLink>
        </div>
      </div>
    </section>
  );
}

function ProjectTile({ project: p }: { project: Project }) {
  const ref = useRef<HTMLAnchorElement>(null);
  useEffect(() => (ref.current ? onEnter(ref.current, () => ref.current?.classList.add("is-in")) : undefined), []);

  return (
    <Link ref={ref} href={`/work/${p.slug}`} className="proj group block" data-cursor="View">
      <div className="proj-media aspect-[5/4] [container-type:inline-size]">
        <span className="proj-tag">{p.tag}</span>
        {p.sample && (
          <span className="absolute right-4 top-4 z-[2] rounded-full bg-ink px-2.5 py-1 font-mono text-[0.62rem] font-bold uppercase tracking-[0.14em] text-paper">
            Sample
          </span>
        )}
        <div className="proj-inner absolute inset-0 grid place-items-center pt-[12cqw]" aria-hidden="true">
          <Cover layout={p.layout} slug={p.slug} />
        </div>
      </div>
      <div className="mt-6 flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
        <h3 className="text-[1.75rem] font-extrabold tracking-[-0.035em] transition-colors group-hover:text-pixel">{p.title}</h3>
        <p className="portfolio-copy text-sm">{p.summary}</p>
      </div>
    </Link>
  );
}

/** Illustrative covers drawn with HTML so sample projects need no screenshots. */
function Cover({ layout, slug }: { layout: Project["layout"]; slug: string }) {
  if (layout === "phones") {
    return (
      <div className="flex items-end gap-4 bg-[radial-gradient(60%_60%_at_50%_100%,var(--color-mist-2),transparent)] px-6">
        {[0, 1, 2].map((i) => (
          <div key={i} className="phone !w-[25cqw] max-w-[9.5rem]" style={{ translate: `0 ${i === 1 ? -18 : 0}px` }}>
            <div className="space-y-1.5 px-2 pt-6 text-[0.5rem]">
              <div className={`rounded-lg p-2 ${i === 1 ? "bg-accent text-paper" : "bg-ink text-paper"}`}>
                <b className="block text-[0.7rem]">{["Today", "Rewards", "Classes"][i]}</b>
                <span className="opacity-70">{["3 sessions", "2,150 pts", "12 open"][i]}</span>
              </div>
              {[0, 1, 2, 3].map((r) => (
                <div key={r} className="flex items-center gap-1.5 rounded-md bg-paper p-1">
                  <span className={`h-3.5 w-3.5 rounded ${r % 2 ? "bg-mist" : "bg-ink-3"}`} />
                  <span className="h-1 flex-1 rounded bg-rule" />
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    );
  }
  if (layout === "grid") {
    return (
      <div className="grid w-[82%] grid-cols-2 gap-3">
        {["bg-ink", "bg-mist-2", "bg-paper", "bg-plum"].map((bg, i) => (
          <div key={i} className={`mock aspect-[4/3] p-3 ${bg}`}>
            <span className={`block h-1.5 w-10 rounded ${i % 3 === 0 ? "bg-paper/70" : "bg-ink/60"}`} />
            <span className={`mt-4 block h-3.5 w-3/4 rounded ${i % 3 === 0 ? "bg-paper" : "bg-ink"}`} />
            <span className={`mt-1.5 block h-3.5 w-1/2 rounded ${i % 3 === 0 ? "bg-paper/60" : "bg-accent"}`} />
          </div>
        ))}
      </div>
    );
  }
  const travel = slug.includes("travel");
  return (
    <div className="mock w-[84%]">
      <div className="flex">
        <div className={`flex w-14 flex-col items-center gap-2 py-4 ${travel ? "bg-plum" : "bg-ink"}`}>
          <span className="h-5 w-5 rounded-full bg-paper/90" />
          {[0, 1, 2, 3].map((i) => (
            <span key={i} className="h-1 w-5 rounded-full bg-paper/40" />
          ))}
        </div>
        <div className="flex-1 p-4">
          <b className="text-sm">{travel ? "Upcoming trips" : "Plant overview"}</b>
          <div className="mt-3 grid grid-cols-3 gap-2">
            {(travel ? [["Trips", "18"], ["Travellers", "342"], ["Paid", "91%"]] : [["Intake (t)", "64"], ["In stock", "1.2k"], ["Dispatched", "41"]]).map(([k, v]) => (
              <div key={k} className="mock-kpi">
                <span className="text-[0.55rem] text-slate">{k}</span>
                <b className="!text-base">{v}</b>
              </div>
            ))}
          </div>
          <div className="mt-3 space-y-1.5">
            {[0, 1, 2].map((r) => (
              <div key={r} className="flex items-center gap-2 rounded-md bg-paper p-1.5">
                <span className="h-3 w-3 rounded bg-ink-3" />
                <span className="h-1.5 flex-1 rounded bg-rule" />
                <span className="mock-pill">{["Live", "Due", "Done"][r]}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
