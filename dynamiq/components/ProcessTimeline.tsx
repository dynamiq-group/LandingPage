import { process } from "@/content/site";

export function ProcessTimeline({ tone = "light" }: { tone?: "light" | "dark" }) {
  const muted = tone === "dark" ? "text-mist-2" : "text-slate";
  const rule = tone === "dark" ? "border-white/15" : "border-rule";
  return (
    <ol className="relative grid gap-0 md:grid-cols-4">
      {process.map((step, i) => (
        <li key={step.name} className={`relative border-l pb-10 pl-8 md:border-l-0 md:border-t md:pb-0 md:pl-0 md:pr-6 md:pt-8 ${rule}`}>
          <span
            aria-hidden="true"
            className={`absolute -left-[0.4rem] top-0 h-3 w-3 rounded-full md:-top-[0.4rem] md:left-0 ${
              i === process.length - 1 ? "bg-accent [.on-dark_&]:bg-signal" : tone === "dark" ? "bg-paper" : "bg-ink"
            }`}
          />
          <p className={`font-mono text-sm ${muted}`}>Step {i + 1}</p>
          <h3 className="mt-1 text-2xl font-bold tracking-tight">{step.name}</h3>
          <p className={`mt-3 leading-relaxed ${muted}`}>{step.detail}</p>
          <p className="mt-4 text-sm font-semibold">You get: {step.output}</p>
        </li>
      ))}
    </ol>
  );
}
