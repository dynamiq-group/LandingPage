"use client";

import Script from "next/script";
import { useEffect, useRef, useState } from "react";
import { AlertCircle, CheckCircle2, LoaderCircle } from "lucide-react";
import { budgetRanges, contact, serviceOptions } from "@/content/site";
import { inquirySchema, type InquiryField } from "@/lib/contact-schema";

type Status = "idle" | "submitting" | "success" | "error";
type Values = Record<InquiryField, string>;

const TURNSTILE_SITE_KEY = process.env.NEXT_PUBLIC_TURNSTILE_SITE_KEY;

declare global {
  interface Window {
    turnstile?: {
      render: (el: HTMLElement, opts: Record<string, unknown>) => string;
      reset: (id?: string) => void;
    };
  }
}

const fieldOrder: InquiryField[] = ["name", "email", "company", "service", "budget", "message"];

function validateField(name: InquiryField, values: Values): string | undefined {
  const res = inquirySchema.safeParse(values);
  if (res.success) return undefined;
  return res.error.issues.find((i) => i.path[0] === name)?.message;
}

export function ContactForm({ defaultService = "" }: { defaultService?: string }) {
  const [values, setValues] = useState<Values>({
    name: "",
    email: "",
    company: "",
    service: serviceOptions.some((s) => s.value === defaultService) ? defaultService : "",
    budget: "",
    message: "",
  });
  const [errors, setErrors] = useState<Partial<Record<InquiryField, string>>>({});
  const [touched, setTouched] = useState<Partial<Record<InquiryField, boolean>>>({});
  const [status, setStatus] = useState<Status>("idle");
  const [serverError, setServerError] = useState("");
  const [turnstileToken, setTurnstileToken] = useState("");
  const startedAt = useRef<number>(0);
  const formRef = useRef<HTMLFormElement>(null);
  const successRef = useRef<HTMLDivElement>(null);
  const errorRef = useRef<HTMLDivElement>(null);
  const turnstileRef = useRef<HTMLDivElement>(null);
  const turnstileId = useRef<string | undefined>(undefined);

  useEffect(() => {
    startedAt.current = Date.now();
  }, []);

  const renderTurnstile = () => {
    if (!TURNSTILE_SITE_KEY || !window.turnstile || !turnstileRef.current || turnstileId.current) return;
    turnstileId.current = window.turnstile.render(turnstileRef.current, {
      sitekey: TURNSTILE_SITE_KEY,
      theme: "light",
      callback: (token: string) => setTurnstileToken(token),
      "expired-callback": () => setTurnstileToken(""),
    });
  };

  useEffect(() => {
    if (status === "success") successRef.current?.focus();
    if (status === "error") errorRef.current?.focus();
  }, [status]);

  const update = (name: InquiryField, value: string) => {
    const next = { ...values, [name]: value };
    setValues(next);
    if (touched[name]) setErrors((e) => ({ ...e, [name]: validateField(name, next) }));
  };

  const blur = (name: InquiryField) => {
    setTouched((t) => ({ ...t, [name]: true }));
    setErrors((e) => ({ ...e, [name]: validateField(name, values) }));
  };

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (status === "submitting") return;
    setServerError("");

    const res = inquirySchema.safeParse(values);
    if (!res.success) {
      const next: Partial<Record<InquiryField, string>> = {};
      for (const issue of res.error.issues) {
        const k = issue.path[0] as InquiryField;
        next[k] ??= issue.message;
      }
      setErrors(next);
      setTouched(Object.fromEntries(fieldOrder.map((f) => [f, true])));
      const first = fieldOrder.find((f) => next[f]);
      if (first) formRef.current?.querySelector<HTMLElement>(`[name="${first}"]`)?.focus();
      return;
    }

    if (TURNSTILE_SITE_KEY && !turnstileToken) {
      setServerError("Complete the verification check above the button, then send again.");
      setStatus("error");
      return;
    }

    setStatus("submitting");
    const honeypot = (formRef.current?.elements.namedItem("website") as HTMLInputElement | null)?.value ?? "";

    try {
      const r = await fetch("/api/contact", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...values, website: honeypot, startedAt: startedAt.current, turnstileToken }),
      });
      const data = (await r.json().catch(() => ({}))) as { ok?: boolean; error?: string; fieldErrors?: Record<string, string> };
      if (r.ok && data.ok) {
        setStatus("success");
        return;
      }
      if (data.fieldErrors) setErrors(data.fieldErrors as Partial<Record<InquiryField, string>>);
      setServerError(data.error || "Your inquiry couldn't be sent. Try again, or email or WhatsApp us.");
      setStatus("error");
      if (turnstileId.current) {
        window.turnstile?.reset(turnstileId.current);
        setTurnstileToken("");
      }
    } catch {
      setServerError("You seem to be offline, so the inquiry wasn't sent. Check your connection and try again.");
      setStatus("error");
    }
  }

  const whatsappHref = `https://wa.me/${contact.whatsapp.number}?text=${encodeURIComponent(contact.whatsapp.prefill)}`;

  if (status === "success") {
    return (
      <div
        ref={successRef}
        tabIndex={-1}
        role="status"
        className="rounded-[var(--radius-lg)] border border-rule bg-surface p-8 outline-none md:p-10"
      >
        <CheckCircle2 className="h-10 w-10 text-accent" aria-hidden="true" />
        <h2 className="mt-5 text-3xl font-bold tracking-tight">Inquiry sent. Thanks, {values.name.split(" ")[0]}.</h2>
        <p className="mt-3 text-lg leading-relaxed text-slate">
          We&apos;ll reply to <strong className="text-ink">{values.email}</strong> {contact.responseTime} to set up a short call. If it&apos;s urgent,
          message us on WhatsApp.
        </p>
        <div className="mt-8 flex flex-col gap-3 sm:flex-row">
          <a href={whatsappHref} target="_blank" rel="noopener noreferrer" className="btn btn-ghost">
            Message on WhatsApp
          </a>
          <button
            type="button"
            className="btn btn-ghost"
            onClick={() => {
              setValues({ name: "", email: "", company: "", service: "", budget: "", message: "" });
              setTouched({});
              setErrors({});
              setStatus("idle");
              startedAt.current = Date.now();
              turnstileId.current = undefined;
            }}
          >
            Send another inquiry
          </button>
        </div>
      </div>
    );
  }

  const fieldClass = (name: InquiryField) =>
    `mt-2 block w-full rounded-[var(--radius-md)] border bg-surface px-4 py-3 text-base text-ink placeholder:text-slate/70 transition-colors focus:outline-none focus-visible:outline-2 focus-visible:outline-offset-2 ${
      errors[name] ? "border-accent focus-visible:outline-accent" : "border-rule hover:border-slate focus-visible:outline-ink"
    }`;

  const describedBy = (name: InquiryField, hint?: boolean) =>
    [hint ? `${name}-hint` : null, errors[name] ? `${name}-error` : null].filter(Boolean).join(" ") || undefined;

  const ErrorText = ({ name }: { name: InquiryField }) =>
    errors[name] ? (
      <p id={`${name}-error`} className="mt-2 flex items-start gap-1.5 text-sm font-medium text-accent">
        <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        {errors[name]}
      </p>
    ) : null;

  const charCount = values.message.trim().length;

  return (
    <form ref={formRef} noValidate onSubmit={onSubmit} data-stage-thing="inquiry-form" className="rounded-[var(--radius-lg)] border border-rule bg-surface/60 p-6 md:p-8">
      {TURNSTILE_SITE_KEY && (
        <Script src="https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit" strategy="afterInteractive" onReady={renderTurnstile} />
      )}

      <div className="grid gap-6 sm:grid-cols-2">
        <div>
          <label htmlFor="name" className="font-semibold">
            Name
          </label>
          <input
            id="name"
            name="name"
            autoComplete="name"
            value={values.name}
            onChange={(e) => update("name", e.target.value)}
            onBlur={() => blur("name")}
            aria-invalid={!!errors.name}
            aria-describedby={describedBy("name")}
            className={fieldClass("name")}
          />
          <ErrorText name="name" />
        </div>
        <div>
          <label htmlFor="email" className="font-semibold">
            Email
          </label>
          <input
            id="email"
            name="email"
            type="email"
            inputMode="email"
            autoComplete="email"
            value={values.email}
            onChange={(e) => update("email", e.target.value)}
            onBlur={() => blur("email")}
            aria-invalid={!!errors.email}
            aria-describedby={describedBy("email")}
            className={fieldClass("email")}
          />
          <ErrorText name="email" />
        </div>
        <div className="sm:col-span-2">
          <label htmlFor="company" className="font-semibold">
            Company <span className="font-normal text-slate">(optional)</span>
          </label>
          <input
            id="company"
            name="company"
            autoComplete="organization"
            value={values.company}
            onChange={(e) => update("company", e.target.value)}
            onBlur={() => blur("company")}
            aria-invalid={!!errors.company}
            aria-describedby={describedBy("company")}
            className={fieldClass("company")}
          />
          <ErrorText name="company" />
        </div>

        <fieldset className="sm:col-span-2" aria-describedby={errors.service ? "service-error" : undefined}>
          <legend className="font-semibold">Service needed</legend>
          <div className="mt-2 grid gap-2 sm:grid-cols-2">
            {serviceOptions.map((opt) => (
              <label
                key={opt.value}
                className={`flex min-h-12 cursor-pointer items-center gap-3 rounded-[var(--radius-md)] border bg-surface px-4 py-3 transition-colors has-[:checked]:border-ink has-[:checked]:bg-ink has-[:checked]:text-paper has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-accent ${
                  errors.service ? "border-accent" : "border-rule hover:border-slate"
                }`}
              >
                <input
                  type="radio"
                  name="service"
                  value={opt.value}
                  checked={values.service === opt.value}
                  onChange={(e) => {
                    update("service", e.target.value);
                    setTouched((t) => ({ ...t, service: true }));
                    setErrors((er) => ({ ...er, service: undefined }));
                  }}
                  className="h-4 w-4 accent-[var(--color-accent)]"
                />
                {opt.label}
              </label>
            ))}
          </div>
          <ErrorText name="service" />
        </fieldset>

        <div className="sm:col-span-2">
          <label htmlFor="budget" className="font-semibold">
            Budget range <span className="font-normal text-slate">(optional)</span>
          </label>
          <p id="budget-hint" className="mt-1 text-sm text-slate">
            A rough range helps us suggest the right scope. Every project gets a custom proposal.
          </p>
          <select
            id="budget"
            name="budget"
            value={values.budget}
            onChange={(e) => update("budget", e.target.value)}
            onBlur={() => blur("budget")}
            aria-invalid={!!errors.budget}
            aria-describedby={describedBy("budget", true)}
            className={`${fieldClass("budget")} appearance-none bg-[url('data:image/svg+xml;utf8,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 24 24%22 fill=%22none%22 stroke=%22%234a5670%22 stroke-width=%222%22><path d=%22m6 9 6 6 6-6%22/></svg>')] bg-[length:1.25rem] bg-[right_1rem_center] bg-no-repeat pr-12`}
          >
            <option value="">Prefer not to say</option>
            {budgetRanges.map((b) => (
              <option key={b} value={b}>
                {b}
              </option>
            ))}
          </select>
          <ErrorText name="budget" />
        </div>

        <div className="sm:col-span-2">
          <label htmlFor="message" className="font-semibold">
            Project description
          </label>
          <p id="message-hint" className="mt-1 text-sm text-slate">
            What are you trying to fix or build? Mention any deadline or tools you already use.
          </p>
          <textarea
            id="message"
            name="message"
            rows={6}
            value={values.message}
            onChange={(e) => update("message", e.target.value)}
            onBlur={() => blur("message")}
            aria-invalid={!!errors.message}
            aria-describedby={describedBy("message", true)}
            className={`${fieldClass("message")} min-h-40 resize-y leading-relaxed`}
          />
          <div className="flex items-start justify-between gap-4">
            <ErrorText name="message" />
            <p className={`ml-auto mt-2 font-mono text-xs ${charCount > 5000 ? "text-accent" : "text-slate"}`} aria-hidden="true">
              {charCount}/5000
            </p>
          </div>
        </div>

        {/* Honeypot: hidden from people and assistive tech; bots tend to fill it. */}
        <div aria-hidden="true" className="absolute -left-[9999px] h-px w-px overflow-hidden">
          <label htmlFor="website">Website</label>
          <input id="website" name="website" type="text" tabIndex={-1} autoComplete="off" defaultValue="" />
        </div>

        {TURNSTILE_SITE_KEY && <div ref={turnstileRef} className="sm:col-span-2" />}
      </div>

      {status === "error" && serverError && (
        <div
          ref={errorRef}
          tabIndex={-1}
          role="alert"
          className="mt-6 flex gap-3 rounded-[var(--radius-md)] border border-accent/40 bg-accent/5 p-4 text-ink outline-none"
        >
          <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-accent" aria-hidden="true" />
          <div>
            <p className="font-semibold">{serverError}</p>
            <p className="mt-1 text-sm text-slate">
              Your details are still in the form. You can also reach us at{" "}
              <a href={`mailto:${contact.email}`} className="underline">
                {contact.email}
              </a>{" "}
              or on{" "}
              <a href={whatsappHref} target="_blank" rel="noopener noreferrer" className="underline">
                WhatsApp
              </a>
              .
            </p>
          </div>
        </div>
      )}

      <div className="mt-8 flex flex-col items-start gap-4 sm:flex-row sm:items-center sm:justify-between">
        <button type="submit" className="btn btn-primary w-full sm:w-auto disabled:cursor-wait disabled:opacity-80" disabled={status === "submitting"}>
          {status === "submitting" ? (
            <>
              <LoaderCircle className="h-5 w-5 animate-spin motion-reduce:animate-none" aria-hidden="true" />
              Sending inquiry…
            </>
          ) : (
            "Send Project Inquiry"
          )}
        </button>
        <p className="text-sm text-slate">We reply {contact.responseTime}. No newsletter, no spam.</p>
      </div>
      <p className="sr-only" aria-live="polite">
        {status === "submitting" ? "Sending your inquiry" : ""}
      </p>
    </form>
  );
}
