"use client";

import { useEffect, useRef } from "react";
import { introStory } from "@/content/site";
import logoPaths from "@/lib/logo-paths.json";

/**
 * Scroll-scrubbed intro: a pinned stage where scrolling paints the logo, zooms through it,
 * then plays each scene in turn while the background colour shifts. One GSAP timeline
 * drives everything; the smoothed scroll position comes from <SmoothScroll />. Without JS or with reduced motion, the CSS lays the scenes out as a
 * plain stacked section instead (see "Intro story" in globals.css).
 */

// brush-stroke.png is the stroke cut out of the logo; paths are its brush centrelines.
const STROKE_W = 1070;
const STROKE_H = 1246;
const WORD_W = 390;
const WORD_H = 130;
const ZOOM_ORIGIN = { x: 640, y: 690 }; // a gap in the stroke, so the zoom flies through the logo

const TONES = { ink: "#9d0e21", plum: "#7d0a19", crimson: "#b01a2f" } as const;
const PAPER = "#f5f3ee";

const length = (pts: number[][]) =>
  pts.slice(1).reduce((sum, p, i) => sum + Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]), 0);

const toD = (pts: number[][]) => pts.map((p, i) => `${i ? "L" : "M"}${p[0]} ${p[1]}`).join(" ");

export function IntroStory() {
  const root = useRef<HTMLElement>(null);

  useEffect(() => {
    const el = root.current;
    if (!el || !window.matchMedia("(prefers-reduced-motion: no-preference)").matches) return;

    let cleanup = () => {};
    let cancelled = false;

    (async () => {
      const [{ gsap }, { ScrollTrigger }] = await Promise.all([import("gsap"), import("gsap/ScrollTrigger")]);
      if (cancelled) return;
      gsap.registerPlugin(ScrollTrigger);

      const q = gsap.utils.selector(el);
      const ctx = gsap.context(() => {
        const tl = gsap.timeline({
          defaults: { ease: "none" },
          scrollTrigger: {
            trigger: el,
            start: "top 72px", // sits under the 4.5rem sticky header
            end: "+=620%",
            pin: true,
            scrub: 1.2,
            anticipatePin: 1,
          },
        });

        // Scene 1: the brush paints the logo, stroke by stroke.
        let t = 0;
        const segs = q<SVGPathElement>(".is-seg");
        segs.forEach((seg, i) => {
          const len = length(logoPaths[i].points);
          // Park the dash fully before the path start (by one stroke width) so its round cap stays hidden.
          const w = logoPaths[i].width;
          gsap.set(seg, { strokeDasharray: `${len} ${len + 2 * w}`, strokeDashoffset: len + w });
          const prev = logoPaths[i - 1];
          const joined =
            prev &&
            Math.hypot(
              prev.points[prev.points.length - 1][0] - logoPaths[i].points[0][0],
              prev.points[prev.points.length - 1][1] - logoPaths[i].points[0][1],
            ) < 2;
          if (i) t += joined ? 0.08 : 0.4; // brush lifts between separate strokes
          const dur = (6 + 1.15 * Math.sqrt(len)) / 30;
          tl.to(seg, { strokeDashoffset: 0, duration: dur, ease: "power2.inOut" }, t);
          t += dur;
        });
        tl.to(q(".is-hint"), { autoAlpha: 0, duration: 0.3 }, 0.1);
        tl.to(q(".is-fill"), { opacity: 1, duration: 0.6 }, t - 0.3);
        tl.fromTo(
          q(".is-word"),
          { autoAlpha: 0, yPercent: 40, clipPath: "inset(0 0 100% 0)" },
          { autoAlpha: 1, yPercent: 0, clipPath: "inset(0 0 0% 0)", duration: 0.9, ease: "expo.out" },
          t,
        );
        t += 1.3;

        // Zoom through the logo into the first scene while the paper turns to ink.
        const stage = q(".is-stage");
        tl.set(q(".is-logo"), { transformOrigin: `${(ZOOM_ORIGIN.x / STROKE_W) * 100}% ${(ZOOM_ORIGIN.y / STROKE_H) * 100}%` }, t);
        tl.to(q(".is-logo"), { scale: 26, duration: 2, ease: "power3.in" }, t);
        tl.to(q(".is-word"), { autoAlpha: 0, duration: 0.5 }, t);
        tl.to(stage, { backgroundColor: TONES.ink, duration: 1.4 }, t + 0.5);
        tl.to(q(".is-logo"), { autoAlpha: 0, duration: 0.3 }, t + 1.7);
        t += 2;

        // Scenes: each fades up word by word, holds, then lifts away as the colour changes.
        introStory.scenes.forEach((scene, i) => {
          const sc = q(`.is-scene-${i}`);
          const words = q(`.is-scene-${i} .is-w`);
          if (i) tl.to(stage, { backgroundColor: TONES[scene.tone], duration: 1.1 }, t - 0.3);
          tl.set(sc, { autoAlpha: 1 }, t);
          tl.fromTo(
            q(`.is-scene-${i} .is-kicker`),
            { autoAlpha: 0, y: 14 },
            { autoAlpha: 1, y: 0, duration: 0.5, ease: "power2.out" },
            t,
          );
          tl.fromTo(
            words,
            { autoAlpha: 0, yPercent: 60 },
            { autoAlpha: 1, yPercent: 0, duration: 0.7, stagger: 0.06, ease: "power3.out" },
            t + 0.2,
          );
          t += 2.4;
          tl.to(sc, { autoAlpha: 0, y: -40, duration: 0.6, ease: "power2.in" }, t);
          t += 0.5;
        });

        // Land on the ink the hero below uses, so the pin releases without a seam.
        tl.to(stage, { backgroundColor: TONES.ink, duration: 0.6 }, t - 0.6);
        tl.to({}, { duration: 0.4 }, t);
      }, el);

      cleanup = () => ctx.revert();
    })();

    return () => {
      cancelled = true;
      cleanup();
    };
  }, []);

  return (
    <section ref={root} aria-label="Dynamiq" className="intro">
      <div className="is-stage intro-stage">
        <div className="is-logo-wrap intro-logo-wrap" role="img" aria-label="Dynamiq. Ideating future.">
          <div className="is-logo intro-logo">
            <svg viewBox={`0 0 ${STROKE_W} ${STROKE_H}`} className="intro-svg">
              <defs>
                {/* Static noise roughens the mask edge so the leading edge reads as bristles. */}
                <filter
                  id="is-bristles"
                  filterUnits="userSpaceOnUse"
                  x={-100}
                  y={-100}
                  width={STROKE_W + 200}
                  height={STROKE_H + 200}
                >
                  <feTurbulence type="fractalNoise" baseFrequency="0.045 0.11" numOctaves={3} seed={7} />
                  <feDisplacementMap in="SourceGraphic" scale={26} xChannelSelector="R" yChannelSelector="G" />
                </filter>
                <mask
                  id="is-paint"
                  maskUnits="userSpaceOnUse"
                  x={-100}
                  y={-100}
                  width={STROKE_W + 200}
                  height={STROKE_H + 200}
                >
                  <g filter="url(#is-bristles)">
                    {logoPaths.map((p, i) => (
                      <path
                        key={i}
                        className="is-seg"
                        d={toD(p.points)}
                        fill="none"
                        stroke="white"
                        strokeWidth={p.width}
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      />
                    ))}
                  </g>
                </mask>
              </defs>
              <image href="/brand/intro/brush-stroke.png" width={STROKE_W} height={STROKE_H} mask="url(#is-paint)" />
              {/* Fills any specks the mask paths miss once the brush is done. */}
              <image
                className="is-fill"
                href="/brand/intro/brush-stroke.png"
                width={STROKE_W}
                height={STROKE_H}
                opacity={0}
              />
            </svg>
          </div>
          <img
            className="is-word intro-word"
            src="/brand/intro/wordmark.png"
            width={WORD_W}
            height={WORD_H}
            alt=""
          />
        </div>

        {introStory.scenes.map((scene, i) => (
          <div key={scene.kicker} className={`is-scene-${i} intro-scene on-dark`} data-tone={scene.tone}>
            <div className="container-page">
              <p className="is-kicker intro-kicker">{scene.kicker}</p>
              <p className="intro-line display-lg">
                {scene.line.split(" ").map((w, j) => (
                  <span key={j} className="intro-word-mask">
                    <span className="is-w">{w}&nbsp;</span>
                  </span>
                ))}
              </p>
            </div>
          </div>
        ))}

        <p className="is-hint intro-hint" aria-hidden="true">
          {introStory.scrollHint}
          <span />
        </p>
      </div>
    </section>
  );
}
