import Image from "next/image";
import Link from "next/link";
import { contact, nav, services, site } from "@/content/site";
import { Wordmark } from "./Brand";
import { SocialIcon } from "./SocialIcon";

const resources = [
  { label: "FAQ", href: "/#faq" },
  { label: "Who we build for", href: "/#who-we-serve" },
  { label: "Sample work", href: "/work" },
  { label: "Start a project", href: "/contact" },
];

export function Footer() {
  const year = new Date().getFullYear();
  return (
    <footer className="on-dark dot-grid relative overflow-hidden">
      <span className="ring-arc -bottom-40 -right-32 h-[24rem] w-[24rem] opacity-60" aria-hidden="true" />
      <div className="container-page relative grid gap-12 pb-14 pt-20 md:grid-cols-2 md:pt-28 lg:grid-cols-12">
        <div className="lg:col-span-4">
          <div className="flex items-center gap-3">
            <Image src="/brand/mark-cream.png" alt="" width={36} height={42} className="h-10 w-auto" />
            <div>
              <Wordmark className="block text-2xl" />
              <span className="font-mono text-xs tracking-wide text-mist">{site.tagline}</span>
            </div>
          </div>
          <p className="mt-6 max-w-xs leading-relaxed text-mist-2">
            Business systems, online platforms, mobile apps and websites for growing teams. Studio in {site.location}.
          </p>
          <ul className="mt-6 flex gap-2" aria-label="Social media">
            {contact.socials.map((s) => (
              <li key={s.platform}>
                <a
                  href={s.href}
                  target="_blank"
                  rel="noopener noreferrer"
                  aria-label={s.label}
                  className="inline-flex h-11 w-11 items-center justify-center rounded-full bg-white/8 text-mist-2 transition-colors hover:bg-paper hover:text-ink"
                >
                  <SocialIcon platform={s.platform} />
                </a>
              </li>
            ))}
          </ul>
        </div>

        <nav aria-label="Footer" className="grid grid-cols-2 gap-8 sm:grid-cols-3 md:order-last md:col-span-2 lg:order-none lg:col-span-5">
          <FootCol title="Pages" links={nav} />
          <FootCol title="Services" links={services.map((s) => ({ label: s.short, href: `/services#${s.id}` }))} />
          <FootCol title="Resources" links={resources} />
        </nav>

        <div className="lg:col-span-3">
          <h2 className="foot-h">Contact</h2>
          <ul className="mt-4 space-y-2 text-mist-2">
            <li>
              <a href={`tel:${contact.phone.replace(/\s/g, "")}`} className="inline-flex min-h-10 items-center font-semibold text-paper hover:underline">
                {contact.phone}
              </a>
            </li>
            <li>
              <a href={`mailto:${contact.email}`} className="inline-flex min-h-10 items-center break-all font-semibold text-paper hover:underline">
                {contact.email}
              </a>
            </li>
            <li className="max-w-[16rem] leading-relaxed">{contact.address}</li>
          </ul>
        </div>
      </div>
      <div className="container-page relative flex flex-col gap-2 border-t border-white/12 py-6 text-sm text-mist sm:flex-row sm:items-center sm:justify-between">
        <p className="eyebrow !text-[0.68rem]">
          Est. {site.founded} · {site.location}
        </p>
        <p>© {year} DynamIQ. All rights reserved.</p>
      </div>
    </footer>
  );
}

function FootCol({ title, links }: { title: string; links: { label: string; href: string }[] }) {
  return (
    <div>
      <h2 className="foot-h">{title}</h2>
      <ul className="mt-4 space-y-1">
        {links.map((n) => (
          <li key={n.href}>
            <Link href={n.href} className="inline-flex min-h-10 items-center text-mist-2 transition-colors hover:text-paper">
              {n.label}
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}
