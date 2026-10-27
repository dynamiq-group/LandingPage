import type { Metadata } from "next";
import Link from "next/link";
import { Check } from "lucide-react";
import { services } from "@/content/site";
import { PageHero } from "@/components/PageHero";
import { ClosingCta } from "@/components/ClosingCta";
import { JsonLd } from "@/components/JsonLd";
import { siteUrl } from "@/lib/site-url";

export const metadata: Metadata = {
  title: "Services: Business & ERP Systems, Online Platforms, Mobile Apps, Websites",
  description:
    "Custom business and ERP systems, online platforms, iOS and Android apps, and company websites for growing teams. Every project is priced by written proposal.",
  alternates: { canonical: "/services" },
  openGraph: { url: "/services", title: "DynamIQ services: systems, platforms, apps and websites" },
};

export default function ServicesPage() {
  return (
    <>
      <JsonLd
        data={{
          "@context": "https://schema.org",
          "@type": "ItemList",
          itemListElement: services.map((s, i) => ({
            "@type": "ListItem",
            position: i + 1,
            item: { "@type": "Service", name: s.name, description: s.summary, provider: { "@type": "Organization", name: "DynamIQ", url: siteUrl() } },
          })),
        }}
      />
      <PageHero
        title="Four kinds of software, one studio behind them."
        intro="Back-office systems, customer platforms, mobile apps and websites, designed together so your data and your brand stay connected."
      >
        <nav aria-label="Jump to a service" className="mt-10">
          <ul className="flex flex-wrap gap-2">
            {services.map((s) => (
              <li key={s.id}>
                <a href={`#${s.id}`} className="tag !min-h-11 !px-4 !text-[0.95rem] hover:!border-signal hover:!text-paper">
                  {s.name}
                </a>
              </li>
            ))}
          </ul>
        </nav>
      </PageHero>

      {services.map((s, idx) => {
        const dark = idx % 2 === 1;
        const muted = dark ? "text-mist-2" : "text-slate";
        const rule = dark ? "border-white/12" : "border-rule";
        return (
          <section
            key={s.id}
            id={s.id}
            aria-labelledby={`${s.id}-title`}
            className={`scroll-mt-20 py-20 md:py-28 ${dark ? "on-dark" : ""}`}
          >
            <div className="container-page">
              <div className="grid gap-8 md:grid-cols-12">
                <div className="md:col-span-7">
                  <h2 id={`${s.id}-title`} className="display-lg">
                    {s.name}
                  </h2>
                  <p className={`lede mt-6 ${muted}`}>{s.intro}</p>
                </div>
                <div className="md:col-span-5 md:pt-3">
                  <h3 className="text-sm font-semibold">What you get out of it</h3>
                  <ul className="mt-4 space-y-3">
                    {s.benefits.map((b) => (
                      <li key={b} className="flex gap-3 text-lg font-medium">
                        <Check className={`mt-1 h-5 w-5 shrink-0 ${dark ? "text-signal" : "text-accent"}`} aria-hidden="true" />
                        {b}
                      </li>
                    ))}
                  </ul>
                </div>
              </div>

              <div className={`mt-16 grid gap-12 border-t pt-12 md:grid-cols-12 ${rule}`}>
                <div className="md:col-span-4">
                  <h3 className="text-2xl font-bold tracking-tight">Problems we solve</h3>
                  <ul className="mt-6 space-y-4">
                    {s.problems.map((p) => (
                      <li key={p} className={`border-l pl-4 leading-relaxed ${dark ? "border-white/20 text-mist-2" : "border-rule text-slate"}`}>
                        {p}
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="md:col-span-8">
                  <h3 className="text-2xl font-bold tracking-tight">Example deliverables</h3>
                  <dl className="mt-6 grid gap-x-8 gap-y-7 sm:grid-cols-2">
                    {s.deliverables.map((d) => (
                      <div key={d.title}>
                        <dt className="text-lg font-semibold">{d.title}</dt>
                        <dd className={`mt-1.5 leading-relaxed ${muted}`}>{d.detail}</dd>
                      </div>
                    ))}
                  </dl>
                </div>
              </div>

              <div className={`mt-16 border-t pt-12 ${rule}`}>
                <h3 className="text-2xl font-bold tracking-tight">How we approach it</h3>
                <ol className="mt-8 grid gap-8 sm:grid-cols-2 lg:grid-cols-4">
                  {s.approach.map((a, i) => (
                    <li key={a.title}>
                      <span className={`font-mono text-sm ${muted}`}>{i + 1}</span>
                      <p className="mt-1 text-lg font-semibold">{a.title}</p>
                      <p className={`mt-2 leading-relaxed ${muted}`}>{a.detail}</p>
                    </li>
                  ))}
                </ol>
              </div>

              <div
                className={`mt-16 flex flex-col gap-5 rounded-[var(--radius-lg)] p-6 sm:flex-row sm:items-center sm:justify-between md:p-8 ${
                  dark ? "bg-ink-2 ring-1 ring-white/10" : "bg-paper-2"
                }`}
              >
                <p className="max-w-xl text-lg font-semibold">
                  Pricing is by custom proposal, based on your scope. Tell us what you need and we&apos;ll suggest a sensible first step.
                </p>
                <Link href={`/contact?service=${s.id}`} className="btn btn-primary shrink-0">
                  Discuss Your Project
                </Link>
              </div>
            </div>
          </section>
        );
      })}

      <ClosingCta />
    </>
  );
}
