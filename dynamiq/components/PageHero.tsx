/** Dark intro band used at the top of inner pages. */
export function PageHero({ title, intro, children }: { title: string; intro: string; children?: React.ReactNode }) {
  return (
    <section className="on-dark relative overflow-hidden">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0"
        style={{ background: "radial-gradient(50% 90% at 90% 0%, rgb(255 255 255 / 0.12), transparent 70%)" }}
      />
      <div className="container-page relative pb-16 pt-[calc(var(--header-h)+3.5rem)] md:pb-24 md:pt-[calc(var(--header-h)+5rem)]">
        <h1 className="display-lg hero-line max-w-4xl">{title}</h1>
        <p className="lede hero-line mt-6 text-mist-2" style={{ "--i": 1 } as React.CSSProperties}>
          {intro}
        </p>
        {children}
      </div>
    </section>
  );
}
