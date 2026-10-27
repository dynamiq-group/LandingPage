/** Shared helpers for the motion layer. Client-only. */

export const prefersReducedMotion = () =>
  typeof window === "undefined" || !window.matchMedia("(prefers-reduced-motion: no-preference)").matches;

export async function loadGsap() {
  const [{ gsap }, { ScrollTrigger }] = await Promise.all([import("gsap"), import("gsap/ScrollTrigger")]);
  gsap.registerPlugin(ScrollTrigger);
  return { gsap, ScrollTrigger };
}

export const INTRO_DONE = "dq:intro-done";

/** Runs `cb` once the brand intro has handed the logo to the header (or immediately if it isn't playing). */
export function onIntroDone(cb: () => void) {
  if (!document.documentElement.classList.contains("intro-playing")) {
    cb();
    return () => {};
  }
  const handler = () => cb();
  window.addEventListener(INTRO_DONE, handler, { once: true });
  return () => window.removeEventListener(INTRO_DONE, handler);
}

/** Calls `cb` the first time `el` scrolls into view. */
export function onEnter(el: Element, cb: () => void, rootMargin = "0px 0px -12% 0px") {
  const io = new IntersectionObserver(
    (entries) => {
      if (entries.some((e) => e.isIntersecting)) {
        io.disconnect();
        cb();
      }
    },
    { rootMargin, threshold: 0.05 },
  );
  io.observe(el);
  return () => io.disconnect();
}

type LenisLike = { scrollTo: (t: number | string | HTMLElement, o?: { immediate?: boolean; duration?: number }) => void };

export function scrollToTop(immediate = false) {
  const lenis = (window as unknown as { __lenis?: LenisLike }).__lenis;
  if (lenis) lenis.scrollTo(0, { immediate, duration: 1.4 });
  else window.scrollTo({ top: 0, behavior: immediate ? "auto" : "smooth" });
}
