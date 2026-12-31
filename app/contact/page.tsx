import type { Metadata } from "next";
import { Mail } from "lucide-react";
import { contact } from "@/content/site";
import { ContactForm } from "@/components/ContactForm";
import { SocialIcon } from "@/components/SocialIcon";

export const metadata: Metadata = {
  title: "Contact: Discuss Your Project",
  description: "Tell Dynamiq about your business system, platform, app or website project. We reply with honest next steps and a custom proposal if it's a good fit.",
  alternates: { canonical: "/contact" },
  openGraph: { url: "/contact", title: "Discuss your project with Dynamiq" },
};

const steps = [
  { title: "We read it properly", detail: `A real person replies ${contact.responseTime}, usually with a question or two.` },
  { title: "A short call", detail: "Around 30 minutes to understand the goal, constraints, and timing." },
  { title: "A clear proposal", detail: "Scope, timeline, and cost in writing. No obligation to go ahead." },
];

export default async function ContactPage({ searchParams }: { searchParams: Promise<{ service?: string }> }) {
  const { service = "" } = await searchParams;
  const whatsappHref = `https://wa.me/${contact.whatsapp.number}?text=${encodeURIComponent(contact.whatsapp.prefill)}`;

  return (
    <>
      <section className="on-dark">
        <div className="container-page pb-14 pt-[calc(var(--header-h)+3rem)] md:pb-20 md:pt-[calc(var(--header-h)+4.5rem)]">
          <h1 className="display-lg hero-line max-w-4xl">Tell us what you&apos;re building.</h1>
          <p className="lede hero-line mt-6 text-mist-2" style={{ "--i": 1 } as React.CSSProperties}>
            A few details are enough to start. If you&apos;re not sure what you need yet, describe the problem and we&apos;ll help shape it.
          </p>
        </div>
      </section>

      <section className="py-14 md:py-20">
        <div className="container-page grid gap-12 lg:grid-cols-12">
          <div className="lg:col-span-7 lg:order-2">
            <ContactForm defaultService={service} />
          </div>

          <aside className="lg:col-span-5 lg:order-1" aria-label="What happens next and other ways to reach us">
            <h2 className="text-2xl font-bold tracking-tight">What happens next</h2>
            <ol className="mt-6 space-y-6">
              {steps.map((s, i) => (
                <li key={s.title} className="grid grid-cols-[2rem_1fr] gap-3">
                  <span className="flex h-8 w-8 items-center justify-center rounded-full bg-ink font-mono text-sm text-paper">{i + 1}</span>
                  <div>
                    <p className="text-lg font-semibold">{s.title}</p>
                    <p className="mt-1 leading-relaxed text-slate">{s.detail}</p>
                  </div>
                </li>
              ))}
            </ol>

            <h2 className="mt-14 text-2xl font-bold tracking-tight">Prefer to message directly?</h2>
            <ul className="mt-5 space-y-3">
              <li>
                <a
                  href={whatsappHref}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex min-h-14 items-center gap-4 rounded-[var(--radius-md)] border border-rule bg-surface px-4 transition-colors hover:border-ink"
                >
                  <SocialIcon platform="whatsapp" className="h-6 w-6 text-accent" />
                  <span>
                    <span className="block font-semibold">WhatsApp</span>
                    <span className="block text-sm text-slate">{contact.whatsapp.display}</span>
                  </span>
                </a>
              </li>
              <li>
                <a
                  href={`mailto:${contact.email}`}
                  className="flex min-h-14 items-center gap-4 rounded-[var(--radius-md)] border border-rule bg-surface px-4 transition-colors hover:border-ink"
                >
                  <Mail className="h-6 w-6 text-accent" aria-hidden="true" />
                  <span>
                    <span className="block font-semibold">Email</span>
                    <span className="block break-all text-sm text-slate">{contact.email}</span>
                  </span>
                </a>
              </li>
            </ul>
            <ul className="mt-6 flex gap-2" aria-label="Social media">
              {contact.socials.map((s) => (
                <li key={s.platform}>
                  <a
                    href={s.href}
                    target="_blank"
                    rel="noopener noreferrer"
                    aria-label={s.label}
                    className="inline-flex h-11 w-11 items-center justify-center rounded-full border border-rule text-slate transition-colors hover:border-ink hover:text-ink"
                  >
                    <SocialIcon platform={s.platform} />
                  </a>
                </li>
              ))}
            </ul>
          </aside>
        </div>
      </section>
    </>
  );
}
