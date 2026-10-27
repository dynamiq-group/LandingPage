import Link from "next/link";
import { closingCta, contact } from "@/content/site";
import { SocialIcon } from "./SocialIcon";

export function ClosingCta() {
  return (
    <section aria-labelledby="closing-cta" className="on-dark hero-shell relative overflow-hidden">
      <div aria-hidden="true" className="hero-aurora pointer-events-none absolute inset-0" />
      <div className="container-page relative py-5 md:py-8">
        <div className="hero-card apple-rise rounded-[1.75rem] px-6 py-16 md:rounded-[2.25rem] md:px-14 md:py-24">
          <p className="sec-label">Let&apos;s talk</p>
          <h2 id="closing-cta" className="display-lg mt-5 max-w-4xl">
            <span className="block text-mist-2">{closingCta.headline[0]}</span>
            <span className="block">{closingCta.headline[1]}</span>
          </h2>
          <p className="lede mt-6 text-mist-2">{closingCta.copy}</p>
          <div className="mt-10 flex flex-col gap-3 sm:flex-row">
            <Link href="/contact" className="btn btn-primary">
              Discuss Your Project
            </Link>
            <a
              href={`https://wa.me/${contact.whatsapp.number}?text=${encodeURIComponent(contact.whatsapp.prefill)}`}
              target="_blank"
              rel="noopener noreferrer"
              className="btn btn-ghost"
            >
              <SocialIcon platform="whatsapp" className="h-5 w-5" />
              Message on WhatsApp
            </a>
          </div>
        </div>
      </div>
    </section>
  );
}
