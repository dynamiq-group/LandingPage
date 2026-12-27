"use client";

import { useEffect, useRef, useState } from "react";
import { ArrowUp } from "lucide-react";
import { contact } from "@/content/site";
import { prefersReducedMotion, scrollToTop } from "@/lib/motion";
import { SocialIcon } from "./SocialIcon";

/**
 * Custom cursor: a dot plus a lagging ring. Over anything with [data-cursor="Label"] the ring
 * grows into a filled disc showing the label. Fine pointers only, off for reduced motion.
 */
export function Cursor() {
  const dot = useRef<HTMLDivElement>(null);
  const ring = useRef<HTMLDivElement>(null);
  const [label, setLabel] = useState("");
  const [enabled, setEnabled] = useState(false);

  useEffect(() => {
    if (prefersReducedMotion() || !window.matchMedia("(pointer: fine)").matches) return;
    setEnabled(true);
    const html = document.documentElement;
    html.classList.add("cursor-off");
    let x = -100, y = -100, rx = x, ry = y, raf = 0;
    const move = (e: PointerEvent) => {
      x = e.clientX;
      y = e.clientY;
      html.classList.remove("cursor-off");
      const t = (e.target as Element | null)?.closest?.<HTMLElement>("[data-cursor]");
      setLabel(t?.dataset.cursor ?? "");
    };
    const leave = () => html.classList.add("cursor-off");
    const loop = () => {
      rx += (x - rx) * 0.18;
      ry += (y - ry) * 0.18;
      if (dot.current) dot.current.style.transform = `translate3d(${x}px, ${y}px, 0)`;
      // `translate`, not `transform`: the ring's CSS `scale` would otherwise shrink the position too.
      if (ring.current) ring.current.style.translate = `${rx}px ${ry}px`;
      raf = requestAnimationFrame(loop);
    };
    window.addEventListener("pointermove", move, { passive: true });
    document.addEventListener("pointerleave", leave);
    raf = requestAnimationFrame(loop);
    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("pointermove", move);
      document.removeEventListener("pointerleave", leave);
      html.classList.remove("cursor-off");
    };
  }, []);

  if (!enabled) return null;
  return (
    <>
      <div ref={ring} className={`cursor-ring ${label ? "is-big" : ""}`} aria-hidden="true">
        <span>{label}</span>
      </div>
      <div ref={dot} className="cursor-dot" aria-hidden="true" style={{ opacity: label ? 0 : undefined }} />
    </>
  );
}

/** Back-to-top button whose ring fills with scroll progress. */
export function ScrollTopRing() {
  const [p, setP] = useState(0);
  useEffect(() => {
    const onScroll = () => {
      const max = document.documentElement.scrollHeight - window.innerHeight;
      setP(max > 0 ? window.scrollY / max : 0);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => {
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
    };
  }, []);
  const C = 2 * Math.PI * 22;
  return (
    <button type="button" className="to-top" data-shown={p > 0.04} aria-label="Back to top" onClick={() => scrollToTop()}>
      <svg className="to-top-ring" viewBox="0 0 48 48" fill="none" aria-hidden="true">
        <circle cx="24" cy="24" r="22" stroke="var(--color-rule)" strokeWidth="2" />
        <circle cx="24" cy="24" r="22" stroke="var(--color-accent)" strokeWidth="2" strokeLinecap="round" strokeDasharray={C} strokeDashoffset={C * (1 - p)} />
      </svg>
      <ArrowUp className="h-4 w-4" aria-hidden="true" />
    </button>
  );
}

export function ChatFab() {
  return (
    <a
      className="chat-fab"
      href={`https://wa.me/${contact.whatsapp.number}?text=${encodeURIComponent(contact.whatsapp.prefill)}`}
      target="_blank"
      rel="noopener noreferrer"
      aria-label="Message DynamIQ on WhatsApp"
    >
      <SocialIcon platform="whatsapp" className="h-6 w-6" />
    </a>
  );
}
