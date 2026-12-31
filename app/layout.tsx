import type { Metadata, Viewport } from "next";
import { Analytics } from "@vercel/analytics/next";
import "@fontsource-variable/schibsted-grotesk";
import "@fontsource-variable/jetbrains-mono";
import "./globals.css";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { JsonLd } from "@/components/JsonLd";
import { SmoothScroll } from "@/components/SmoothScroll";
import { BrandIntro } from "@/components/BrandIntro";
import { PageTransition } from "@/components/PageTransition";
import { ChatFab, Cursor, ScrollTopRing } from "@/components/FloatingUI";

// Runs before first paint: marks JS as available (scroll reveals can start hidden) and decides
// whether the brand intro plays (once per session, never with reduced motion).
const BOOT = `(function(){var d=document.documentElement;d.classList.add('js');try{var rm=!matchMedia('(prefers-reduced-motion: no-preference)').matches;if(rm||sessionStorage.getItem('dq-intro')){d.classList.add('intro-skip')}else{d.classList.add('intro-playing')}}catch(e){d.classList.add('intro-skip')}})()`;
import { contact, site } from "@/content/site";
import { siteUrl } from "@/lib/site-url";

export const metadata: Metadata = {
  metadataBase: new URL(siteUrl()),
  title: { default: "Dynamiq — Business Systems, Platforms, Apps & Websites", template: "%s | Dynamiq" },
  description: site.description,
  applicationName: "Dynamiq",
  alternates: { canonical: "/" },
  openGraph: {
    type: "website",
    siteName: "Dynamiq",
    locale: site.locale,
    url: "/",
    title: "Dynamiq — Build smarter. Grow stronger.",
    description: site.description,
  },
  twitter: { card: "summary_large_image", title: "Dynamiq — Build smarter. Grow stronger.", description: site.description },
  robots: { index: true, follow: true },
};

export const viewport: Viewport = {
  colorScheme: "light dark",
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#F5EBDD" },
    { media: "(prefers-color-scheme: dark)", color: "#181714" },
  ],
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  const url = siteUrl();
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        {/* Without JS, none of these classes are set and everything stays visible. */}
        <script dangerouslySetInnerHTML={{ __html: BOOT }} />
        {process.env.NEXT_PUBLIC_VOQALIZE_KEY && (
          <script
            async
            src="https://cdn.voqalize.com/sites/site.js"
            data-key={process.env.NEXT_PUBLIC_VOQALIZE_KEY}
          />
        )}
      </head>
      <body className="min-h-dvh">
        <JsonLd
          data={{
            "@context": "https://schema.org",
            "@type": "ProfessionalService",
            name: "Dynamiq",
            url,
            logo: `${url}/brand/dynamiq.png`,
            description: site.description,
            email: contact.email,
            areaServed: "Worldwide",
            address: { "@type": "PostalAddress", addressCountry: "IN" },
            sameAs: contact.socials.map((s) => s.href),
            knowsAbout: ["Artificial intelligence", "Machine learning", "Workflow automation", "Web development", "Search engine optimization"],
          }}
        />
        <SmoothScroll />
        <BrandIntro />
        <Header />
        <main id="main">{children}</main>
        <Footer />
        <ScrollTopRing />
        <ChatFab />
        <Cursor />
        <PageTransition />
        <Analytics />
      </body>
    </html>
  );
}
