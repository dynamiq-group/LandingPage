import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { services } from "@/content/site";

/** Home-page service summaries as three rounded cards, each led by the problem it solves. */
export function ServiceCards() {
  return (
    <ul className="grid gap-4 md:grid-cols-3 md:gap-5">
      {services.map((s, i) => (
        <li key={s.id} className="service-card glass-light apple-rise group flex flex-col rounded-[1.75rem] p-7 md:p-8">
          <p className="sec-label">{String(i + 1).padStart(2, "0")}</p>
          <h3 className="mt-6 text-lg font-bold tracking-tight">{s.name}</h3>
          <p className="mt-3 text-2xl font-bold leading-[1.15] tracking-tight transition-colors duration-300 group-hover:text-accent md:text-[1.7rem]">
            {s.problem}
          </p>
          <p className="mt-4 leading-relaxed text-slate">{s.summary}</p>
          <ul className="mt-6 flex flex-wrap gap-2" aria-label={`${s.name} includes`}>
            {s.tags.map((t) => (
              <li key={t} className="tag">
                {t}
              </li>
            ))}
          </ul>
          <Link
            href={`/services#${s.id}`}
            className="mt-auto inline-flex items-center gap-2 pt-8 font-semibold text-accent"
            aria-label={`Learn more about ${s.name}`}
          >
            Learn more
            <span className="service-arrow inline-flex h-9 w-9 items-center justify-center rounded-full">
              <ArrowUpRight className="h-4 w-4" aria-hidden="true" />
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}
