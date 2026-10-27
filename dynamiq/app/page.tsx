import { JsonLd } from "@/components/JsonLd";
import { faqJsonLd } from "@/components/Faq";
import { Hero, Statement } from "@/components/home/Hero";
import { Segments } from "@/components/home/Segments";
import { ServicesAccordion } from "@/components/home/ServicesAccordion";
import { Projects } from "@/components/home/Projects";
import { Coverage, CtaCard, HomeFaq, Industries, Marquee, WhyUs } from "@/components/home/Sections";
import { visibleProjects } from "@/lib/projects";

export default function HomePage() {
  const featured = visibleProjects().filter((p) => p.featured).slice(0, 4);

  return (
    <>
      <JsonLd data={faqJsonLd()} />
      <Hero />
      <Statement />
      <Segments />
      <ServicesAccordion />
      <Projects projects={featured} />
      <WhyUs />
      <Industries />
      <Marquee />
      <Coverage />
      <HomeFaq />
      <CtaCard />
    </>
  );
}
