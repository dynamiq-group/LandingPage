import { Plus } from "lucide-react";
import { faqs } from "@/content/site";

export function Faq() {
  return (
    <div className="border-t border-rule">
      {faqs.map((f) => (
        <details key={f.q} className="group border-b border-rule">
          <summary className="flex min-h-16 cursor-pointer items-center justify-between gap-6 py-5 text-lg font-semibold tracking-tight md:text-xl">
            {f.q}
            <span className="faq-icon inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-rule group-hover:border-ink">
              <Plus className="h-4 w-4" aria-hidden="true" />
            </span>
          </summary>
          <p className="max-w-2xl pb-6 pr-12 text-lg leading-relaxed text-slate">{f.a}</p>
        </details>
      ))}
    </div>
  );
}

export function faqJsonLd() {
  return {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    mainEntity: faqs.map((f) => ({ "@type": "Question", name: f.q, acceptedAnswer: { "@type": "Answer", text: f.a } })),
  };
}
