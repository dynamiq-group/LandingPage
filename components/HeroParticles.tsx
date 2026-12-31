"use client";

import { useEffect, useRef, useState } from "react";
import paths from "@/lib/brand-paths.json";
import { hero } from "@/content/site";
import { onIntroDone, prefersReducedMotion } from "@/lib/motion";

/**
 * Canvas particle field. ~900 dots spring towards target points sampled from a shape: the Dynamiq
 * connected iq mark, then a dashboard, a phone and a browser window.
 * Shapes morph on a timer; the pointer pushes dots away. Pauses off-screen and in hidden tabs.
 */

type Pt = [number, number];
const N = 900;
const rand = (a: number, b: number) => a + Math.random() * (b - a);

function rectFill(x: number, y: number, w: number, h: number, n: number): Pt[] {
  return Array.from({ length: n }, () => [x + Math.random() * w, y + Math.random() * h] as Pt);
}
function rectLine(x: number, y: number, w: number, h: number, n: number, jitter = 0.006): Pt[] {
  const per = 2 * (w + h);
  return Array.from({ length: n }, (_, i) => {
    let d = (i / n) * per;
    let p: Pt;
    if (d < w) p = [x + d, y];
    else if ((d -= w) < h) p = [x + w, y + d];
    else if ((d -= h) < w) p = [x + w - d, y + h];
    else p = [x, y + h - (d - w)];
    return [p[0] + rand(-jitter, jitter), p[1] + rand(-jitter, jitter)] as Pt;
  });
}
function disc(cx: number, cy: number, r: number, n: number): Pt[] {
  return Array.from({ length: n }, () => {
    const a = Math.random() * Math.PI * 2;
    const rr = r * Math.sqrt(Math.random());
    return [cx + Math.cos(a) * rr, cy + Math.sin(a) * rr] as Pt;
  });
}
/** Splits N across parts by weight. */
function compose(parts: [number, (n: number) => Pt[]][]): Pt[] {
  const total = parts.reduce((s, [w]) => s + w, 0);
  let left = N;
  const out: Pt[] = [];
  parts.forEach(([w, gen], i) => {
    const n = i === parts.length - 1 ? left : Math.round((w / total) * N);
    left -= n;
    out.push(...gen(n));
  });
  return out;
}

const SHAPES: Record<string, () => Pt[]> = {
  mark: () => {
    // Sample the same outlines as the wordmark, leaving the play cutout empty.
    const ctx = document.createElement("canvas").getContext("2d")!;
    const logo = new Path2D(paths.iq + paths.pixel);
    const pts: Pt[] = [];
    const scale = 0.82 / 472;
    for (let row = 0; row < 48; row++) {
      for (let col = 0; col < 43; col++) {
        const x = 1477 + (col + 0.5) * 417 / 43;
        const y = 165 + (row + 0.5) * 472 / 48;
        if (ctx.isPointInPath(logo, x, y, "evenodd")) {
          pts.push([0.5 + (x - 1685.5) * scale, 0.5 + (y - 401) * scale]);
        }
      }
    }
    return Array.from({ length: N }, (_, i) => pts[Math.floor(i * pts.length / N)]);
  },
  dashboard: () =>
    compose([
      [3, (n) => rectLine(0.08, 0.2, 0.84, 0.6, n)],
      [2.2, (n) => rectFill(0.08, 0.2, 0.12, 0.6, n)],
      [1, (n) => rectFill(0.25, 0.26, 0.19, 0.1, n)],
      [1, (n) => rectFill(0.48, 0.26, 0.19, 0.1, n)],
      [1, (n) => rectFill(0.71, 0.26, 0.17, 0.1, n)],
      ...[0.2, 0.32, 0.26, 0.4, 0.34, 0.44].map(
        (h, i) => [h * 4, (n: number) => rectFill(0.27 + i * 0.1, 0.74 - h * 0.7, 0.06, h * 0.7, n)] as [number, (n: number) => Pt[]],
      ),
    ]),
  phone: () =>
    compose([
      [3.2, (n) => rectLine(0.31, 0.08, 0.38, 0.84, n)],
      [0.5, (n) => rectFill(0.44, 0.11, 0.12, 0.025, n)],
      [2.2, (n) => rectFill(0.35, 0.2, 0.3, 0.16, n)],
      [0.8, (n) => rectFill(0.35, 0.41, 0.3, 0.07, n)],
      [0.8, (n) => rectFill(0.35, 0.52, 0.3, 0.07, n)],
      [0.8, (n) => rectFill(0.35, 0.63, 0.3, 0.07, n)],
      [0.6, (n) => disc(0.5, 0.84, 0.03, n)],
    ]),
  browser: () =>
    compose([
      [3, (n) => rectLine(0.08, 0.17, 0.84, 0.66, n)],
      [0.9, (n) => rectFill(0.08, 0.17, 0.84, 0.05, n)],
      [0.3, (n) => disc(0.12, 0.195, 0.012, n)],
      [0.3, (n) => disc(0.15, 0.195, 0.012, n)],
      [0.3, (n) => disc(0.18, 0.195, 0.012, n)],
      [2.2, (n) => rectFill(0.14, 0.29, 0.42, 0.06, n)],
      [1.4, (n) => rectFill(0.14, 0.39, 0.3, 0.04, n)],
      [1.2, (n) => rectFill(0.14, 0.5, 0.17, 0.07, n)],
      [2.2, (n) => rectFill(0.62, 0.29, 0.24, 0.29, n)],
      [1.2, (n) => rectFill(0.14, 0.64, 0.22, 0.13, n)],
      [1.2, (n) => rectFill(0.39, 0.64, 0.22, 0.13, n)],
      [1.2, (n) => rectFill(0.64, 0.64, 0.22, 0.13, n)],
    ]),
};

export function HeroParticles() {
  const wrap = useRef<HTMLDivElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const [active, setActive] = useState(0);
  const api = useRef<{ setShape: (i: number) => void } | null>(null);
  const userPick = useRef(0);

  useEffect(() => {
    const cv = canvas.current!;
    const box = wrap.current!;
    const ctx = cv.getContext("2d")!;
    const reduced = prefersReducedMotion();
    const css = getComputedStyle(document.documentElement);
    const scheme = matchMedia("(prefers-color-scheme: dark)");
    const readPalette = () => ["--color-ink", "--color-ink-3", "--color-slate", "--color-pixel"]
      .map((token) => css.getPropertyValue(token).trim());
    let palette = readPalette();
    const recolor = () => {
      palette = readPalette();
      if (reduced) draw();
    };
    scheme.addEventListener("change", recolor);

    let w = 0, h = 0, dpr = 1;
    const px = new Float32Array(N), py = new Float32Array(N), vx = new Float32Array(N), vy = new Float32Array(N);
    const tx = new Float32Array(N), ty = new Float32Array(N), k = new Float32Array(N), size = new Float32Array(N);
    const color = Array.from({ length: N }, () => Math.floor(Math.random() * 3));
    let hasTarget = false;
    let shapeIndex = 0;
    const mouse = { x: -1e4, y: -1e4 };

    const resize = () => {
      const r = box.getBoundingClientRect();
      dpr = Math.min(2, window.devicePixelRatio || 1);
      w = r.width;
      h = r.height;
      cv.width = Math.round(w * dpr);
      cv.height = Math.round(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      if (hasTarget) setShape(shapeIndex, true);
    };

    for (let i = 0; i < N; i++) {
      // Start scattered in a loose ring so the first assembly swirls in.
      const a = Math.random() * Math.PI * 2;
      const r = rand(0.35, 0.75);
      px[i] = 0.5 + Math.cos(a) * r;
      py[i] = 0.5 + Math.sin(a) * r;
      k[i] = rand(0.035, 0.075);
      size[i] = rand(0.8, 1.35);
    }

    function setShape(index: number, keep = false) {
      shapeIndex = index;
      const pts = SHAPES[hero.shapes[index].id]();
      // Shuffle so dots cross the canvas instead of sliding in rows.
      for (let i = pts.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [pts[i], pts[j]] = [pts[j], pts[i]];
      }
      for (let i = 0; i < N; i++) {
        tx[i] = pts[i][0];
        ty[i] = pts[i][1];
        if (!keep && hasTarget) {
          vx[i] += rand(-0.004, 0.004);
          vy[i] += rand(-0.004, 0.004);
        }
      }
      hasTarget = true;
      if (reduced) {
        for (let i = 0; i < N; i++) {
          px[i] = tx[i];
          py[i] = ty[i];
        }
        draw();
      }
    }

    function draw() {
      ctx.clearRect(0, 0, w, h);
      const base = Math.max(1.4, w / 230);
      for (let i = 0; i < N; i++) {
        const pixel = hero.shapes[shapeIndex].id === "mark" && ty[i] < 0.26;
        ctx.fillStyle = palette[pixel ? 3 : color[i]];
        ctx.beginPath();
        ctx.arc(px[i] * w, py[i] * h, base * size[i], 0, Math.PI * 2);
        ctx.fill();
      }
    }

    function step() {
      const mx = mouse.x / w, my = mouse.y / h, R = 70 / w;
      for (let i = 0; i < N; i++) {
        if (hasTarget) {
          vx[i] += (tx[i] - px[i]) * k[i];
          vy[i] += (ty[i] - py[i]) * k[i];
        } else {
          // Idle drift before the intro hands off.
          vx[i] += (0.5 - px[i]) * 0.0006 + (py[i] - 0.5) * 0.0009;
          vy[i] += (0.5 - py[i]) * 0.0006 - (px[i] - 0.5) * 0.0009;
        }
        const dx = px[i] - mx, dy = py[i] - my, d2 = dx * dx + dy * dy;
        if (d2 < R * R) {
          const f = (1 - Math.sqrt(d2) / R) * 0.012;
          vx[i] += dx * f * 8;
          vy[i] += dy * f * 8;
        }
        vx[i] *= 0.8;
        vy[i] *= 0.8;
        px[i] += vx[i];
        py[i] += vy[i];
      }
      draw();
    }

    let raf = 0, running = false, visible = true;
    const loop = () => {
      step();
      raf = requestAnimationFrame(loop);
    };
    const start = () => {
      if (reduced || running || !visible || document.hidden) return;
      running = true;
      raf = requestAnimationFrame(loop);
    };
    const stop = () => {
      running = false;
      cancelAnimationFrame(raf);
    };

    resize();
    const ro = new ResizeObserver(resize);
    ro.observe(box);
    const io = new IntersectionObserver(([e]) => {
      visible = e.isIntersecting;
      if (visible) start();
      else stop();
    });
    io.observe(box);
    const onVis = () => (document.hidden ? stop() : start());
    document.addEventListener("visibilitychange", onVis);
    const onMove = (e: PointerEvent) => {
      const r = box.getBoundingClientRect();
      mouse.x = e.clientX - r.left;
      mouse.y = e.clientY - r.top;
    };
    const onLeave = () => {
      mouse.x = mouse.y = -1e4;
    };
    box.addEventListener("pointermove", onMove);
    box.addEventListener("pointerleave", onLeave);

    api.current = {
      setShape: (i) => {
        setActive(i);
        setShape(i);
      },
    };

    let timer = 0;
    const off = onIntroDone(() => {
      setShape(0);
      setActive(0);
      timer = window.setInterval(() => {
        if (reduced || Date.now() - userPick.current < 12000 || !visible) return;
        const next = (shapeIndex + 1) % hero.shapes.length;
        setActive(next);
        setShape(next);
      }, 5600);
    });
    if (reduced) draw();
    else start();

    return () => {
      off();
      stop();
      clearInterval(timer);
      scheme.removeEventListener("change", recolor);
      ro.disconnect();
      io.disconnect();
      document.removeEventListener("visibilitychange", onVis);
      box.removeEventListener("pointermove", onMove);
      box.removeEventListener("pointerleave", onLeave);
    };
  }, []);

  return (
    <div ref={wrap} className="hero-canvas-wrap" role="img" aria-label={`Particles forming: ${hero.shapes[active].label}`}>
      <canvas ref={canvas} aria-hidden="true" />
      <div className="shape-switch" role="group" aria-label="Choose a shape">
        <span className="icon-tile !h-7 !w-7 !rounded-full is-accent" aria-hidden="true">
          <span className="h-1.5 w-1.5 rounded-full bg-paper" />
        </span>
        <span className="min-w-[7.5rem]" aria-live="polite">
          {hero.shapes[active].label}
        </span>
        <span className="shape-switch-dots">
          {hero.shapes.map((s, i) => (
            <button
              key={s.id}
              type="button"
              className="shape-switch-dot"
              aria-pressed={active === i}
              aria-label={s.label}
              onClick={() => {
                userPick.current = Date.now();
                api.current?.setShape(i);
              }}
            />
          ))}
        </span>
      </div>
    </div>
  );
}
