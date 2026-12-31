"use client";

import { useEffect } from "react";

/**
 * Site-wide inertial scrolling: a long, soft glide (Lenis) kept in step with GSAP's ticker so
 * ScrollTrigger scenes read the same smoothed position. Skipped for reduced motion and touch,
 * where native scrolling is already inertial.
 */
export function SmoothScroll() {
  useEffect(() => {
    if (!window.matchMedia("(prefers-reduced-motion: no-preference)").matches) return;

    let cleanup = () => {};
    let cancelled = false;

    (async () => {
      const [{ gsap }, { ScrollTrigger }, { default: Lenis }] = await Promise.all([
        import("gsap"),
        import("gsap/ScrollTrigger"),
        import("lenis"),
      ]);
      if (cancelled) return;
      gsap.registerPlugin(ScrollTrigger);

      const lenis = new Lenis({
        duration: 1.6,
        // Fast out of the gate, then a long settle, like the system scroll on Apple devices.
        easing: (t) => Math.min(1, 1.001 - Math.pow(2, -10 * t)),
        wheelMultiplier: 0.85,
        anchors: true,
      });
      lenis.on("scroll", ScrollTrigger.update);
      const tick = (t: number) => lenis.raf(t * 1000);
      gsap.ticker.add(tick);
      gsap.ticker.lagSmoothing(0);
      // Shared with the page transition and back-to-top button (lib/motion.ts).
      (window as unknown as { __lenis?: typeof lenis }).__lenis = lenis;

      cleanup = () => {
        gsap.ticker.remove(tick);
        delete (window as unknown as { __lenis?: typeof lenis }).__lenis;
        lenis.destroy();
      };
    })();

    return () => {
      cancelled = true;
      cleanup();
    };
  }, []);

  return null;
}
