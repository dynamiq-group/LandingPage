"use client";

import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { ArrowUpRight, Menu, X } from "lucide-react";
import { nav, contact } from "@/content/site";
import { Wordmark } from "./Brand";

/**
 * Floating pill header. The brush mark carries `data-header-mark`: the brand intro measures it
 * and flies the painted logo onto it. Hides while scrolling down, returns on scroll up.
 */
export function Header() {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const [hidden, setHidden] = useState(false);
  const [indicator, setIndicator] = useState<{ l: number; r: number; show: boolean }>({ l: 0, r: 0, show: false });
  const buttonRef = useRef<HTMLButtonElement>(null);
  const linksRef = useRef<HTMLUListElement>(null);

  const isActive = (href: string) => (href === "/" ? pathname === "/" : pathname.startsWith(href));

  useEffect(() => setOpen(false), [pathname]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setOpen(false);
        buttonRef.current?.focus();
      }
    };
    document.addEventListener("keydown", onKey);
    document.documentElement.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.documentElement.style.overflow = "";
    };
  }, [open]);

  // Hide on scroll down, show on scroll up.
  useEffect(() => {
    let last = window.scrollY;
    const onScroll = () => {
      const y = window.scrollY;
      if (Math.abs(y - last) < 6) return;
      setHidden(y > last && y > 160);
      last = y;
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  // Sliding white indicator: sits under the hovered link, or the active one.
  const moveTo = useCallback((el: HTMLElement | null) => {
    const list = linksRef.current;
    if (!list || !el) return setIndicator((s) => ({ ...s, show: false }));
    const a = el.getBoundingClientRect();
    const b = list.getBoundingClientRect();
    setIndicator({ l: a.left - b.left, r: b.right - a.right, show: true });
  }, []);
  const toActive = useCallback(() => {
    moveTo(linksRef.current?.querySelector<HTMLElement>('[aria-current="page"]') ?? null);
  }, [moveTo]);

  useLayoutEffect(() => {
    toActive();
    const onResize = () => toActive();
    window.addEventListener("resize", onResize);
    document.fonts?.ready.then(toActive);
    return () => window.removeEventListener("resize", onResize);
  }, [pathname, toActive]);

  return (
    <header className={`site-header ${hidden && !open ? "is-hidden" : ""}`}>
      <a
        href="#main"
        className="sr-only pointer-events-auto focus:not-sr-only focus:absolute focus:left-4 focus:top-3 focus:z-50 focus:rounded-md focus:bg-ink focus:px-4 focus:py-2 focus:text-paper"
      >
        Skip to content
      </a>
      <div className="hdr-pill">
        <Link href="/" className="hdr-logo group inline-flex min-h-11 items-center gap-2.5 rounded-full pr-2" aria-label="DynamIQ home">
          <Image
            data-header-mark=""
            src="/brand/mark-crimson.png"
            alt=""
            width={30}
            height={35}
            priority
            className="h-8 w-auto transition-transform duration-300 group-hover:-rotate-6"
          />
          <Wordmark className="text-[1.05rem] text-ink min-[380px]:text-[1.2rem]" />
        </Link>

        <nav aria-label="Main" className="hidden lg:block">
          <ul ref={linksRef} className="hdr-links" onMouseLeave={toActive}>
            <span aria-hidden="true" className="hdr-indicator" style={{ opacity: indicator.show ? 1 : 0 }}>
              <i style={{ clipPath: `inset(0 ${indicator.r}px 0 ${indicator.l}px round 999px)` }} />
            </span>
            {nav.map((item) => (
              <li key={item.href}>
                <Link
                  href={item.href}
                  aria-current={isActive(item.href) ? "page" : undefined}
                  className="hdr-link"
                  onMouseEnter={(e) => moveTo(e.currentTarget)}
                  onFocus={(e) => moveTo(e.currentTarget)}
                >
                  {item.label}
                </Link>
              </li>
            ))}
          </ul>
        </nav>

        <div className="flex items-center gap-2">
          <Link href="/contact" className="pbtn pbtn-ink pbtn-sm hidden sm:inline-flex">
            Let&apos;s talk
            <span className="pbtn-chip">
              <ArrowUpRight aria-hidden="true" />
            </span>
          </Link>
          <button
            ref={buttonRef}
            type="button"
            className="inline-flex h-11 w-11 items-center justify-center rounded-full bg-ink text-paper lg:hidden"
            aria-expanded={open}
            aria-controls="mobile-menu"
            aria-label={open ? "Close menu" : "Open menu"}
            onClick={() => setOpen((v) => !v)}
          >
            {open ? <X className="h-5 w-5" aria-hidden="true" /> : <Menu className="h-5 w-5" aria-hidden="true" />}
          </button>
        </div>
      </div>

      <div id="mobile-menu" hidden={!open} data-lenis-prevent className="hdr-menu pointer-events-auto lg:hidden">
        <nav aria-label="Mobile" className="flex min-h-full flex-col">
          <ul className="flex flex-col">
            {nav.map((item) => (
              <li key={item.href} className="border-b border-rule">
                <Link
                  href={item.href}
                  aria-current={isActive(item.href) ? "page" : undefined}
                  className="flex min-h-16 items-center justify-between text-3xl font-bold tracking-tight text-ink aria-[current=page]:text-accent"
                >
                  {item.label}
                  <ArrowUpRight className="h-6 w-6" aria-hidden="true" />
                </Link>
              </li>
            ))}
          </ul>
          <div className="mt-auto flex flex-col gap-3 pt-10">
            <Link href="/contact" className="pbtn pbtn-ink justify-between">
              Let&apos;s talk
              <span className="pbtn-chip">
                <ArrowUpRight aria-hidden="true" />
              </span>
            </Link>
            <a
              href={`https://wa.me/${contact.whatsapp.number}?text=${encodeURIComponent(contact.whatsapp.prefill)}`}
              className="pbtn pbtn-soft justify-between"
              target="_blank"
              rel="noopener noreferrer"
            >
              Message on WhatsApp
              <span className="pbtn-chip">
                <ArrowUpRight aria-hidden="true" />
              </span>
            </a>
          </div>
        </nav>
      </div>
    </header>
  );
}
