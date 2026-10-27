"use client";

import { useState } from "react";
import type { Project, ServiceId } from "@/content/site";
import { ProjectCard } from "./ProjectCard";

const filters: { id: "all" | ServiceId; label: string }[] = [
  { id: "all", label: "All" },
  { id: "erp", label: "Business & ERP" },
  { id: "platform", label: "Online Platform" },
  { id: "mobile", label: "Mobile App" },
  { id: "web", label: "Website Design" },
];

export function WorkGrid({ projects }: { projects: (Project & { isDraft: boolean })[] }) {
  const [filter, setFilter] = useState<"all" | ServiceId>("all");
  const shown = filter === "all" ? projects : projects.filter((p) => p.category === filter);

  return (
    <div>
      <div role="group" aria-label="Filter projects" className="flex flex-wrap gap-2">
        {filters.map((f) => {
          const count = f.id === "all" ? projects.length : projects.filter((p) => p.category === f.id).length;
          return (
            <button
              key={f.id}
              type="button"
              aria-pressed={filter === f.id}
              onClick={() => setFilter(f.id)}
              className="inline-flex min-h-11 items-center gap-2 rounded-full border border-rule px-4 text-[0.95rem] font-medium transition-colors hover:border-ink aria-pressed:border-ink aria-pressed:bg-ink aria-pressed:text-paper"
            >
              {f.label}
              <span className="font-mono text-xs opacity-60">{count}</span>
            </button>
          );
        })}
      </div>

      <p className="sr-only" aria-live="polite">
        Showing {shown.length} project{shown.length === 1 ? "" : "s"}
      </p>

      {shown.length > 0 ? (
        <ul className="mt-10 grid gap-x-8 gap-y-14 sm:grid-cols-2 lg:grid-cols-3">
          {shown.map((p) => (
            <li key={p.slug}>
              <ProjectCard project={p} />
            </li>
          ))}
        </ul>
      ) : (
        <p className="mt-10 rounded-[var(--radius-lg)] border border-dashed border-rule p-10 text-center text-slate">
          No published projects in this category yet. Ask us for relevant examples on a call.
        </p>
      )}
    </div>
  );
}
