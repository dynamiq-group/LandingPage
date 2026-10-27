"use client";

import { useEffect, useRef } from "react";
import logoPaths from "@/lib/logo-paths.json";
import { INTRO_DONE, loadGsap } from "@/lib/motion";

/**
 * First-visit brand intro. The brush paints the DynamIQ mark stroke by stroke, the wordmark wipes
 * in, then the painted mark flies from the centre of the screen onto the header logo
 * ([data-header-mark]) while the cream backdrop fades away.
 *
 * An inline script in app/layout.tsx decides before paint whether it plays: it adds
 * `intro-playing` to <html>, or `intro-skip` (already seen this session, or reduced motion).
 * Click, Escape or any key skips straight to the end.
 */

// brush-stroke.png is the stroke cut out of the logo; logo-paths.json holds its brush centrelines.
const STROKE_W = 1070;
const STROKE_H = 1246;
const SEEN_KEY = "dq-intro";

const length = (pts: number[][]) =>
  pts.slice(1).reduce((sum, p, i) => sum + Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]), 0);
const toD = (pts: number[][]) => pts.map((p, i) => `${i ? "L" : "M"}${p[0]} ${p[1]}`).join(" ");

function preload(src: string) {
  return new Promise<void>((resolve) => {
    const img = new window.Image();
    img.onload = img.onerror = () => resolve();
    img.src = src;
    setTimeout(resolve, 1800);
  });
}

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
      const [{ gsap, ScrollTrigger }] = await Promise.all([
        loadGsap(),
        preload("/brand/intro/brush-stroke.png"),
        preload("/brand/intro/wordmark.png"),
      ]);
      if (cancelled || done) return;

      const q = gsap.utils.selector(el);
      const mark = q<HTMLElement>(".bi-mark")[0];
      const word = q(".bi-word");
      const backdrop = q(".bi-backdrop");

      // 1. Paint the strokes. The brush lifts briefly between strokes that don't join.
      const paint = gsap.timeline();
      let t = 0.25;
      q<SVGPathElement>(".bi-seg").forEach((seg, i) => {
        const len = length(logoPaths[i].points);
        const w = logoPaths[i].width;
        // Park the dash one stroke-width before the path start so the round cap stays hidden.
        gsap.set(seg, { strokeDasharray: `${len} ${len + 2 * w}`, strokeDashoffset: len + w });
        const prev = logoPaths[i - 1];
        const joined =
          prev &&
          Math.hypot(
            prev.points[prev.points.length - 1][0] - logoPaths[i].points[0][0],
            prev.points[prev.points.length - 1][1] - logoPaths[i].points[0][1],
          ) < 2;
        if (i) t += joined ? 0.03 : 0.14;
        const dur = ((6 + 1.15 * Math.sqrt(len)) / 30) * 0.42;
        paint.to(seg, { strokeDashoffset: 0, duration: dur, ease: "power2.inOut" }, t);
        t += dur;
      });
      paint.to(q(".bi-fill"), { opacity: 1, duration: 0.45 }, t - 0.2);
      paint.fromTo(
        word,
        { autoAlpha: 0, yPercent: 40, clipPath: "inset(0 0 100% 0)" },
        { autoAlpha: 1, yPercent: 0, clipPath: "inset(0 0 0% 0)", duration: 0.7, ease: "expo.out" },
        t - 0.1,
      );
      paint.to({}, { duration: 0.35 });

      // 2. Hand-off: measure the header slot now (layout is final) and fly the mark onto it.
      paint.eventCallback("onComplete", () => {
        const target = document.querySelector<HTMLElement>("[data-header-mark]");
        if (!target || target.getBoundingClientRect().width === 0) return finish();
        const s = mark.getBoundingClientRect();
        const d = target.getBoundingClientRect();
        const fly = gsap.timeline({ onComplete: finish });
        fly.to(word, { autoAlpha: 0, x: 24, duration: 0.45, ease: "power2.in" }, 0);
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
    })();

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
        <div className="bi-mark">
          <svg viewBox={`0 0 ${STROKE_W} ${STROKE_H}`}>
            <defs>
              {/* Static noise roughens the mask edge so the leading edge reads as bristles. */}
              <filter id="bi-bristles" filterUnits="userSpaceOnUse" x={-100} y={-100} width={STROKE_W + 200} height={STROKE_H + 200}>
                <feTurbulence type="fractalNoise" baseFrequency="0.045 0.11" numOctaves={3} seed={7} />
                <feDisplacementMap in="SourceGraphic" scale={26} xChannelSelector="R" yChannelSelector="G" />
              </filter>
              <mask id="bi-paint" maskUnits="userSpaceOnUse" x={-100} y={-100} width={STROKE_W + 200} height={STROKE_H + 200}>
                <g filter="url(#bi-bristles)">
                  {logoPaths.map((p, i) => (
                    <path
                      key={i}
                      className="bi-seg"
                      d={toD(p.points)}
                      fill="none"
                      stroke="white"
                      strokeWidth={p.width}
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeDasharray="1 99999"
                      strokeDashoffset={99999}
                    />
                  ))}
                </g>
              </mask>
            </defs>
            <image href="/brand/intro/brush-stroke.png" width={STROKE_W} height={STROKE_H} mask="url(#bi-paint)" />
            {/* Fills any specks the mask paths miss once the brush is done. */}
            <image className="bi-fill" href="/brand/intro/brush-stroke.png" width={STROKE_W} height={STROKE_H} opacity={0} />
          </svg>
        </div>
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img className="bi-word invisible" src="/brand/intro/wordmark.png" width={390} height={130} alt="" />
      </div>
      <p className="bi-skip">Click or press any key to skip</p>
    </div>
  );
}
