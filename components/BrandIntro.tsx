"use client";

import { useEffect, useRef } from "react";
import { Wordmark } from "./Brand";
import { INTRO_DONE, loadGsap } from "@/lib/motion";

const SEEN_KEY = "dq-intro";

export function BrandIntro() {
  const root = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = root.current;
    const html = document.documentElement;
    if (!el || !html.classList.contains("intro-playing")) return;

    let cancelled = false;
    let done = false;
    let kill = () => {};

    const finish = () => {
      if (done) return;
      done = true;
      kill();
      el.style.display = "none";
      html.classList.remove("intro-playing");
      html.classList.add("intro-skip");
      try {
        sessionStorage.setItem(SEEN_KEY, "1");
      } catch {}
      window.dispatchEvent(new Event(INTRO_DONE));
    };

    const onKey = () => finish();
    el.addEventListener("click", finish);
    window.addEventListener("keydown", onKey);

    (async () => {
      const { gsap, ScrollTrigger } = await loadGsap();
      if (cancelled) return;
      const mark = el.querySelector<SVGSVGElement>(".bi-mark")!;
      const backdrop = el.querySelector(".bi-backdrop");
      const paint = gsap.timeline();
      paint.fromTo(mark, { clipPath: "inset(0 100% 0 0)" }, {
        clipPath: "inset(0 0% 0 0)", duration: 0.8, ease: "power3.out",
      });
      paint.from(mark.lastElementChild, { opacity: 0, y: -22, duration: 0.35, ease: "back.out" }, 0.5);

      // Hand-off: measure the header slot now (layout is final) and fly the mark onto it.
      paint.eventCallback("onComplete", () => {
        const target = document.querySelector<HTMLElement>("[data-header-mark]");
        if (!target || target.getBoundingClientRect().width === 0) return finish();
        const s = mark.getBoundingClientRect();
        const d = target.getBoundingClientRect();
        const fly = gsap.timeline({ onComplete: finish });
        fly.to(
          mark,
          { x: d.left - s.left, y: d.top - s.top, scale: d.height / s.height, duration: 1.15, ease: "expo.inOut" },
          0.1,
        );
        fly.to(backdrop, { autoAlpha: 0, duration: 0.9, ease: "power2.inOut" }, 0.35);
        // Reveal the real header (its links stagger in via CSS), then drop the flying copy.
        fly.add(() => {
          html.classList.remove("intro-playing");
          ScrollTrigger.refresh();
        }, 1.2);
        fly.to(mark, { autoAlpha: 0, duration: 0.2 }, 1.25);
        kill = () => fly.kill();
      });
      kill = () => paint.kill();
    })().catch(() => { if (!cancelled) finish(); });

    return () => {
      cancelled = true;
      kill();
      el.removeEventListener("click", finish);
      window.removeEventListener("keydown", onKey);
    };
  }, []);

  return (
    <div ref={root} className="brand-intro" aria-hidden="true">
      <div className="bi-backdrop absolute inset-0 bg-paper" />
      <div className="bi-stage">
        <Wordmark className="bi-mark" />
      </div>
      <p className="bi-skip">Click or press any key to skip</p>
    </div>
  );
}
