"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { nav } from "@/content/site";
import { loadGsap, prefersReducedMotion, scrollToTop } from "@/lib/motion";

const TITLES: Record<string, string> = Object.fromEntries(nav.map((n) => [n.href, n.label]));
const titleFor = (path: string) => {
  if (TITLES[path]) return TITLES[path];
  const first = "/" + (path.split("/")[1] ?? "");
  return TITLES[first] ?? "DynamIQ";
};

/**
 * Route-change cover: intercepts same-site link clicks, slides a crimson panel up over the page
 * (mark in an orbiting ring + the destination's name), navigates underneath, then lifts away.
 * Links with modifiers, new-tab targets, downloads, hashes on the same page and reduced motion
 * all fall through to normal navigation.
 */
export function PageTransition() {
  const router = useRouter();
  const pathname = usePathname();
  const root = useRef<HTMLDivElement>(null);
  const pending = useRef<null | (() => void)>(null);
  const busy = useRef(false);
  const [title, setTitle] = useState("DynamIQ");
  const [dest, setDest] = useState("/");

  // Cover in, then navigate.
  useEffect(() => {
    const onClick = (e: MouseEvent) => {
      if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      const a = (e.target as Element | null)?.closest?.("a");
      if (!a || a.target === "_blank" || a.hasAttribute("download") || a.dataset.noTransition !== undefined) return;
      const url = new URL(a.href, location.href);
      if (url.origin !== location.origin) return;
      if (url.pathname === location.pathname) return; // same page (hash links, logo on home)
      if (prefersReducedMotion() || busy.current) return;

      e.preventDefault();
      e.stopPropagation(); // keep next/link's own handler from navigating first
      busy.current = true;
      const href = url.pathname + url.search + url.hash;
      setTitle(titleFor(url.pathname));
      setDest(url.pathname);

      loadGsap().then(({ gsap }) => {
        const el = root.current!;
        const q = gsap.utils.selector(el);
        el.classList.add("is-active");
        gsap.killTweensOf([el, q(".ptx-inner")]);
        gsap
          .timeline()
          .set(el, { autoAlpha: 1, yPercent: 100, clipPath: "inset(0 0 0 0 round 3rem 3rem 0 0)" })
          .to(el, { yPercent: 0, clipPath: "inset(0 0 0 0 round 0rem 0rem 0 0)", duration: 0.7, ease: "expo.inOut" })
          .fromTo(q(".ptx-inner"), { autoAlpha: 0, y: 30 }, { autoAlpha: 1, y: 0, duration: 0.5, ease: "expo.out" }, 0.4)
          .add(() => {
            const minHold = Date.now() + 450;
            pending.current = () => {
              const wait = Math.max(0, minHold - Date.now());
              setTimeout(() => uncover(), wait);
            };
            router.push(href, { scroll: false });
            // Never leave the cover stuck if the route doesn't change (e.g. a failed navigation).
            setTimeout(() => {
              if (pending.current) {
                pending.current = null;
                uncover();
              }
            }, 6000);
          });
      });
    };
    window.addEventListener("click", onClick, true);
    return () => window.removeEventListener("click", onClick, true);
  }, [router]);

  // Uncover once the new route has rendered.
  useEffect(() => {
    if (pending.current) {
      const run = pending.current;
      pending.current = null;
      run();
    }
  }, [pathname]);

  function uncover() {
    loadGsap().then(({ gsap, ScrollTrigger }) => {
      const el = root.current!;
      const q = gsap.utils.selector(el);
      scrollToTop(true);
      ScrollTrigger.refresh();
      gsap
        .timeline({
          onComplete: () => {
            el.classList.remove("is-active");
            gsap.set(el, { autoAlpha: 0 });
            busy.current = false;
          },
        })
        .to(q(".ptx-inner"), { autoAlpha: 0, y: -24, duration: 0.35, ease: "power2.in" })
        .to(el, { yPercent: -100, clipPath: "inset(0 0 0 0 round 0 0 3rem 3rem)", duration: 0.75, ease: "expo.inOut" }, 0.15);
    });
  }

  return (
    <div ref={root} className="ptx" aria-hidden="true">
      <div className="ptx-inner">
        <div className="ptx-ring">
          <svg viewBox="0 0 100 100" fill="none">
            <circle cx="50" cy="50" r="48" stroke="currentColor" strokeOpacity="0.25" strokeWidth="1" />
            <circle cx="50" cy="50" r="38" fill="currentColor" fillOpacity="0.06" />
          </svg>
          <span className="ptx-orbit" />
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/brand/mark-cream.png" alt="" width={58} height={68} />
        </div>
        <p className="ptx-title">
          {title}
          <span className="text-mist">.</span>
        </p>
        <p className="ptx-status">Loading {dest}</p>
      </div>
    </div>
  );
}
