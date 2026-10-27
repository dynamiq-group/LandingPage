import Image from "next/image";
import Link from "next/link";
import type { Project } from "@/content/site";
import { categoryLabel, missingFields } from "@/lib/projects";

export function ProjectCard({ project, tone = "light" }: { project: Project & { isDraft: boolean }; tone?: "light" | "dark" }) {
  const missing = missingFields(project);
  const muted = tone === "dark" ? "text-mist-2" : "text-slate";
  return (
    <article className="group relative flex h-full flex-col">
      <div
        className={`relative aspect-[4/3] overflow-hidden rounded-[var(--radius-lg)] ${
          tone === "dark" ? "bg-ink-2 ring-1 ring-white/10" : "bg-paper-2 ring-1 ring-rule"
        }`}
      >
        {project.image ? (
          <Image
            src={project.image}
            alt=""
            fill
            sizes="(min-width: 1024px) 33vw, (min-width: 640px) 50vw, 100vw"
            className="object-cover transition-transform duration-700 group-hover:scale-[1.03]"
          />
        ) : (
          <div className={`flex h-full flex-col items-center justify-center gap-2 p-6 text-center ${muted}`}>
            <span className="font-mono text-sm">{categoryLabel[project.category]}</span>
            <span className="text-sm">Add a cover image in content/site.ts</span>
          </div>
        )}
        {project.isDraft && (
          <span className="draft-badge absolute left-3 top-3">DRAFT · hidden on live site</span>
        )}
      </div>
      <div className="mt-5 flex flex-1 flex-col">
        <p className={`font-mono text-sm ${muted}`}>{categoryLabel[project.category]}</p>
        <h3 className="mt-1 text-xl font-bold tracking-tight">
          <Link href={`/work/${project.slug}`} className="after:absolute after:inset-0 after:content-['']">
            {project.title}
          </Link>
        </h3>
        <p className={`mt-2 leading-relaxed ${muted}`}>{project.summary}</p>
        {project.isDraft && missing.length > 0 && (
          <p className="draft-field mt-4">Still needed: {missing.join(", ")}</p>
        )}
      </div>
    </article>
  );
}
