import { NextResponse } from "next/server";
import { antiSpamSchema, inquirySchema, type Inquiry } from "@/lib/contact-schema";
import { serviceOptions } from "@/content/site";

export const runtime = "nodejs";

/* ── Simple in-memory rate limit (per server instance) ─────────────── */
const WINDOW_MS = 10 * 60 * 1000;
const MAX_PER_WINDOW = 5;
const hits = new Map<string, number[]>();

function rateLimited(ip: string) {
  const now = Date.now();
  const recent = (hits.get(ip) ?? []).filter((t) => now - t < WINDOW_MS);
  recent.push(now);
  hits.set(ip, recent);
  if (hits.size > 5000) hits.clear();
  return recent.length > MAX_PER_WINDOW;
}

function json(status: number, body: Record<string, unknown>) {
  return NextResponse.json(body, { status, headers: { "Cache-Control": "no-store" } });
}

const escape = (s: string) =>
  s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);

async function verifyTurnstile(token: string, ip: string) {
  const secret = process.env.TURNSTILE_SECRET_KEY;
  if (!secret) return true; // not configured
  if (!token) return false;
  const res = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ secret, response: token, remoteip: ip }),
  });
  const data = (await res.json().catch(() => ({}))) as { success?: boolean };
  return data.success === true;
}

async function sendEmail(inq: Inquiry) {
  const key = process.env.RESEND_API_KEY;
  const to = process.env.CONTACT_TO_EMAIL;
  const from = process.env.CONTACT_FROM_EMAIL;
  if (!key || !to || !from) return null; // channel not configured

  const serviceLabel = serviceOptions.find((s) => s.value === inq.service)?.label ?? inq.service;
  const rows: [string, string][] = [
    ["Name", inq.name],
    ["Email", inq.email],
    ["Company", inq.company || "—"],
    ["Service", serviceLabel],
    ["Budget", inq.budget || "Not specified"],
  ];
  const html = `
    <h2 style="font-family:sans-serif">New project inquiry</h2>
    <table style="font-family:sans-serif;border-collapse:collapse">
      ${rows.map(([k, v]) => `<tr><td style="padding:4px 12px 4px 0;color:#555">${k}</td><td style="padding:4px 0"><strong>${escape(v)}</strong></td></tr>`).join("")}
    </table>
    <p style="font-family:sans-serif;white-space:pre-wrap;margin-top:16px">${escape(inq.message)}</p>`;
  const text = `${rows.map(([k, v]) => `${k}: ${v}`).join("\n")}\n\n${inq.message}`;

  const res = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: { Authorization: `Bearer ${key}`, "Content-Type": "application/json" },
    body: JSON.stringify({
      from,
      to: to.split(",").map((s) => s.trim()),
      reply_to: inq.email,
      subject: `New inquiry: ${serviceLabel} — ${inq.name}${inq.company ? ` (${inq.company})` : ""}`,
      html,
      text,
    }),
  });
  if (!res.ok) {
    console.error("[contact] Resend error", res.status, await res.text().catch(() => ""));
    return false;
  }
  return true;
}

async function sendWebhook(inq: Inquiry) {
  const url = process.env.CONTACT_WEBHOOK_URL;
  if (!url) return null;
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...inq, source: "dynamiq-website", submittedAt: new Date().toISOString() }),
  });
  if (!res.ok) {
    console.error("[contact] Webhook error", res.status);
    return false;
  }
  return true;
}

export async function POST(req: Request) {
  // Same-origin check (browsers always send Origin on POST)
  const origin = req.headers.get("origin");
  const host = req.headers.get("x-forwarded-host") ?? req.headers.get("host");
  if (origin && host && new URL(origin).host !== host) {
    return json(403, { ok: false, error: "This form can only be submitted from the Dynamiq website." });
  }

  const ip = (req.headers.get("x-forwarded-for") ?? "").split(",")[0].trim() || req.headers.get("x-real-ip") || "unknown";
  if (rateLimited(ip)) {
    return json(429, { ok: false, error: "Too many inquiries from this connection. Wait a few minutes, or email us directly." });
  }

  let body: unknown;
  try {
    body = await req.json();
  } catch {
    return json(400, { ok: false, error: "The form data couldn't be read. Refresh the page and try again." });
  }

  const spam = antiSpamSchema.safeParse(body);
  if (!spam.success) return json(400, { ok: false, error: "The form data couldn't be read. Refresh the page and try again." });

  // Honeypot filled → silently accept and drop (bots only).
  if (spam.data.website) return json(200, { ok: true });

  // Submitted implausibly fast → likely automated.
  if (spam.data.startedAt && Date.now() - spam.data.startedAt < 2500) {
    return json(400, { ok: false, error: "That was sent very quickly. Please check your details and send again." });
  }

  if (!(await verifyTurnstile(spam.data.turnstileToken, ip))) {
    return json(400, { ok: false, error: "We couldn't verify you're human. Complete the check above the button and try again." });
  }

  const parsed = inquirySchema.safeParse(body);
  if (!parsed.success) {
    const fieldErrors: Record<string, string> = {};
    for (const issue of parsed.error.issues) {
      const key = String(issue.path[0]);
      fieldErrors[key] ??= issue.message;
    }
    return json(422, { ok: false, error: "Some fields need attention.", fieldErrors });
  }

  try {
    const results = await Promise.all([sendEmail(parsed.data), sendWebhook(parsed.data)]);
    const configured = results.filter((r) => r !== null);
    if (configured.length === 0) {
      console.error("[contact] No delivery channel configured. Set RESEND_API_KEY + CONTACT_TO_EMAIL + CONTACT_FROM_EMAIL, or CONTACT_WEBHOOK_URL.");
      return json(503, { ok: false, error: "Online inquiries aren't set up yet. Please email or WhatsApp us instead." });
    }
    if (!configured.some(Boolean)) {
      return json(502, { ok: false, error: "Your inquiry couldn't be delivered. Try again in a minute, or email or WhatsApp us." });
    }
    return json(200, { ok: true });
  } catch (err) {
    console.error("[contact] Delivery failed", err);
    return json(502, { ok: false, error: "Your inquiry couldn't be delivered. Try again in a minute, or email or WhatsApp us." });
  }
}
