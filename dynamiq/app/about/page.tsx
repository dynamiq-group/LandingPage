import type { Metadata } from "next";
import Image from "next/image";
import { about } from "@/content/site";
import { PageHero } from "@/components/PageHero";
import { ClosingCta } from "@/components/ClosingCta";
import { ProcessTimeline } from "@/components/ProcessTimeline";
import { Reveal } from "@/components/Reveal";
import { SocialIcon } from "@/components/SocialIcon";
import { showDrafts } from "@/lib/projects";

export const metadata: Metadata = {
  title: "About: A Founder-Led Software Studio",
  description: "DynamIQ is a founder-led startup focused on practical engineering, clear communication, and ongoing collaboration.",
  alternates: { canonical: "/about" },
  openGraph: { url: "/about", title: "About DynamIQ" },
};

export default function AboutPage() {
  const founders = about.founders.filter((f) => showDrafts || (f.name && f.bio));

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

      {founders.length > 0 && (
        <section aria-labelledby="founders-title" className="py-20 md:py-28">
          <div className="container-page">
            <h2 id="founders-title" className="display-lg">
              {founders.length > 1 ? "The founders" : "The founder"}
            </h2>
            <ul className="mt-12 grid gap-12 md:grid-cols-2">
              {founders.map((f) => (
                <li key={f.name} className="grid gap-6 sm:grid-cols-[10rem_1fr]">
                  <div className="relative aspect-[4/5] w-40 overflow-hidden rounded-[var(--radius-lg)] bg-paper-2 ring-1 ring-rule">
                    {f.photo ? (
                      <Image src={f.photo} alt={`Portrait of ${f.name}`} fill sizes="160px" className="object-cover" />
                    ) : (
                      <div className="flex h-full items-center justify-center p-4 text-center text-sm text-slate">Add photo</div>
                    )}
                  </div>
                  <div>
                    <h3 className="text-2xl font-bold tracking-tight">{f.name}</h3>
                    <p className="text-slate">{f.role}</p>
                    {f.bio ? (
                      <p className="mt-4 text-lg leading-relaxed text-slate">{f.bio}</p>
                    ) : (
                      <p className="draft-field mt-4">Draft: add a 2–3 sentence bio in content/site.ts. Hidden on the live site until filled in.</p>
                    )}
                    {f.linkedin && (
                      <a href={f.linkedin} target="_blank" rel="noopener noreferrer" className="link-arrow mt-3 gap-2 text-accent">
                        <SocialIcon platform="linkedin" className="h-4 w-4" /> LinkedIn
                      </a>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          </div>
        </section>
      )}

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
