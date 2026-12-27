import type { Metadata } from "next";
import { about } from "@/content/site";
import { PageHero } from "@/components/PageHero";
import { ClosingCta } from "@/components/ClosingCta";
import { ProcessTimeline } from "@/components/ProcessTimeline";
import { Reveal } from "@/components/Reveal";

export const metadata: Metadata = {
  title: "About: A Founder-Led Software Studio",
  description: "DynamIQ is a founder-led startup focused on practical engineering, clear communication, and ongoing collaboration.",
  alternates: { canonical: "/about" },
  openGraph: { url: "/about", title: "About DynamIQ" },
};

export default function AboutPage() {
  return (
    <>
      <PageHero title={about.headline} intro={about.intro} />

      <section aria-labelledby="mission-title" className="py-20 md:py-28">
        <div className="container-page grid gap-10 md:grid-cols-12">
          <h2 id="mission-title" className="text-2xl font-bold tracking-tight md:col-span-4">
            Our mission
          </h2>
          <Reveal className="md:col-span-8">
            <p className="display-md">{about.mission}</p>
          </Reveal>
        </div>
      </section>

      <section aria-labelledby="principles-title" className="on-dark py-20 md:py-28">
        <div className="container-page">
          <h2 id="principles-title" className="display-lg max-w-3xl">
            How we work with clients
          </h2>
          <dl className="mt-14 grid gap-x-12 gap-y-12 md:grid-cols-2">
            {about.principles.map((p) => (
              <div key={p.title} className="border-t border-white/15 pt-6">
                <dt className="text-2xl font-bold tracking-tight">{p.title}</dt>
                <dd className="mt-3 max-w-md text-lg leading-relaxed text-mist-2">{p.detail}</dd>
              </div>
            ))}
          </dl>
        </div>
      </section>

      <section aria-labelledby="process-title" className="border-t border-rule bg-paper-2 py-20 md:py-28">
        <div className="container-page">
          <h2 id="process-title" className="display-lg max-w-3xl">
            What working together looks like
          </h2>
          <div className="mt-14">
            <ProcessTimeline />
          </div>
        </div>
      </section>

      <ClosingCta />
    </>
  );
}
