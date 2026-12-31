import Link from "next/link";

export default function NotFound() {
  return (
    <section className="on-dark">
      <div className="container-page flex min-h-[60vh] flex-col justify-center py-24">
        <p className="font-mono text-mist">404</p>
        <h1 className="display-lg mt-3 max-w-3xl">This page doesn&apos;t exist, or it moved.</h1>
        <div className="mt-10 flex flex-col gap-3 sm:flex-row">
          <Link href="/" className="btn btn-primary">
            Go to the homepage
          </Link>
          <Link href="/contact" className="btn btn-ghost">
            Contact us
          </Link>
        </div>
      </div>
    </section>
  );
}
