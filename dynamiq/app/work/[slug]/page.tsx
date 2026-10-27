import type { Metadata } from "next";
import Image from "next/image";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft } from "lucide-react";
import { ClosingCta } from "@/components/ClosingCta";
import { categoryLabel, getProject, visibleProjects } from "@/lib/projects";

export function generateStaticParams() {
  return visibleProjects().map((p) => ({ slug: p.slug }));
}

export const dynamicParams = false;

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const { slug } = await params;
  const p = getProject(slug);
  if (!p) return {};
  return {
    title: `${p.title} — ${categoryLabel[p.category]} case study`,
    description: p.summary,
    alternates: { canonical: `/work/${p.slug}` },
    openGraph: { url: `/work/${p.slug}`, title: p.title, description: p.summary, type: "article" },
    robots: p.isDraft ? { index: false, follow: false } : undefined,
  };
}

function Block({ title, text, draft }: { title: string; text: string; draft: boolean }) {
  return (
    <section className="grid gap-4 border-t border-rule py-10 md:grid-cols-12">
      <h2 className="text-2xl font-bold tracking-tight md:col-span-4">{title}</h2>
      <div className="md:col-span-8">
        {text ? (
          <p className="text-lg leading-relaxed text-slate">{text}</p>
        ) : draft ? (
          <p className="draft-field">Draft: add the {title.toLowerCase()} in content/site.ts</p>
        ) : null}
      </div>
    </section>
  );
}

export default async function CaseStudyPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const p = getProject(slug);
  if (!p) notFound();

  return (
    <>
      <article>
        <header className="on-dark">
          <div className="container-page pb-14 pt-[calc(var(--header-h)+2.5rem)] md:pb-20 md:pt-[calc(var(--header-h)+3.5rem)]">
            <Link href="/work" className="link-arrow text-mist-2 hover:text-paper">
              <ArrowLeft className="h-4 w-4" aria-hidden="true" /> All work
            </Link>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <span className="tag">{categoryLabel[p.category]}</span>
              {p.isDraft && <span className="draft-badge">DRAFT · hidden on live site</span>}
            </div>
            <h1 className="display-lg mt-5 max-w-4xl">{p.title}</h1>
            <p className="lede mt-5 text-mist-2">{p.summary}</p>
            <p className="mt-6 text-mist">
              Client: {p.client || <span className="draft-field inline-block">Draft: add client name or “Confidential client”</span>}
            </p>
          </div>
        </header>

        {p.image && (
          <div className="container-page -mb-4 pt-12">
            <div className="relative aspect-[16/9] overflow-hidden rounded-[var(--radius-lg)] ring-1 ring-rule">
              <Image src={p.image} alt={`${p.title} screenshot`} fill sizes="(min-width: 1216px) 1216px, 100vw" className="object-cover" priority />
            </div>
          </div>
        )}

        <div className="container-page py-12 md:py-16">
          <Block title="Challenge" text={p.challenge} draft={p.isDraft} />
          <Block title="Approach" text={p.approach} draft={p.isDraft} />
          <Block title="Solution" text={p.solution} draft={p.isDraft} />

          <section className="grid gap-4 border-t border-rule py-10 md:grid-cols-12">
            <h2 className="text-2xl font-bold tracking-tight md:col-span-4">Technology</h2>
            <div className="md:col-span-8">
              {p.technology.length ? (
                <ul className="flex flex-wrap gap-2">
                  {p.technology.map((t) => (
                    <li key={t} className="tag">
                      {t}
                    </li>
                  ))}
                </ul>
              ) : (
                p.isDraft && <p className="draft-field">Draft: list the technology used</p>
              )}
            </div>
          </section>

          <section className="grid gap-4 border-t border-b border-rule py-10 md:grid-cols-12">
            <h2 className="text-2xl font-bold tracking-tight md:col-span-4">Results</h2>
            <div className="md:col-span-8">
              {p.results.length ? (
                <ul className="space-y-3">
                  {p.results.map((r) => (
                    <li key={r} className="text-lg font-semibold">
                      {r}
                    </li>
                  ))}
                </ul>
              ) : (
                p.isDraft && <p className="draft-field">Draft: add real, verifiable results only</p>
              )}
            </div>
          </section>
        </div>
      </article>
      <ClosingCta />
    </>
  );
}
