import { projects, type Project, type ServiceId } from "@/content/site";

const REQUIRED: (keyof Project)[] = ["title", "client", "summary", "challenge", "approach", "solution", "technology", "results"];

export const showDrafts =
  process.env.NODE_ENV !== "production" || process.env.NEXT_PUBLIC_SHOW_DRAFTS === "true";

export function missingFields(p: Project): string[] {
  return REQUIRED.filter((key) => {
    const v = p[key];
    return Array.isArray(v) ? v.length === 0 : !String(v ?? "").trim();
  }) as string[];
}

export function isComplete(p: Project) {
  return p.status === "published" && missingFields(p).length === 0;
}

/** Projects visible in this build: complete ones always, drafts only in development. */
export function visibleProjects(): (Project & { isDraft: boolean })[] {
  return projects
    .map((p) => ({ ...p, isDraft: !isComplete(p) }))
    .filter((p) => showDrafts || !p.isDraft);
}

export function getProject(slug: string) {
  return visibleProjects().find((p) => p.slug === slug);
}

export const categoryLabel: Record<ServiceId, string> = {
  erp: "Business & ERP",
  platform: "Online Platform",
  mobile: "Mobile App",
  web: "Website Design",
};
