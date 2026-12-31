import type { Metadata } from "next";
import { PageHero } from "@/components/PageHero";
import { WorkGrid } from "@/components/WorkGrid";
import { ClosingCta } from "@/components/ClosingCta";
import { visibleProjects, showDrafts } from "@/lib/projects";

export const metadata: Metadata = {
  title: "Work: Systems, Platforms, Apps and Websites",
  description: "Case studies from Dynamiq: the challenge, our approach, the solution, the technology, and the results.",
  alternates: { canonical: "/work" },
  openGraph: { url: "/work", title: "Dynamiq work and case studies" },
};

export default function WorkPage() {
  const projects = visibleProjects();
  const drafts = projects.filter((p) => p.isDraft).length;

  return (
    <>
      <PageHero
        title="Work"
        intro="Each case study covers the challenge, how we approached it, what we built, the technology, and what changed for the client."
      />
      <section className="py-16 md:py-24">
        <div className="container-page">
          {showDrafts && drafts > 0 && (
            <p className="draft-field mb-10 max-w-3xl">
              Preview mode: {drafts} draft project{drafts === 1 ? " is" : "s are"} shown here but hidden on the live site. Complete them in
              <code className="mx-1 font-mono">content/site.ts</code>and set <code className="font-mono">status: &quot;published&quot;</code>.
            </p>
          )}
          {projects.length > 0 ? (
            <WorkGrid projects={projects} />
          ) : (
            <div className="rounded-[var(--radius-lg)] border border-dashed border-rule p-10 md:p-14">
              <p className="display-md max-w-2xl">Case studies are on the way.</p>
              <p className="mt-4 max-w-xl text-lg text-slate">
                We&apos;re writing up recent projects with our clients&apos; permission. In the meantime, ask us on a call and we&apos;ll walk you
                through relevant examples.
              </p>
            </div>
          )}
        </div>
      </section>
      <ClosingCta />
    </>
  );
}
