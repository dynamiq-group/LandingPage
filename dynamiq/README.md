# DynamIQ website

Next.js 16 (App Router) · TypeScript · Tailwind CSS v4. Pages: Home, Services, Work (+ case study pages), About, Contact.

## Run it

```bash
npm install
cp .env.example .env.local   # fill in values (see below)
npm run dev                  # http://localhost:3000
npm run build && npm start   # production build
```

Node 20.9+ required.

## Where things live

| What | Where |
|---|---|
| All copy, services, examples, FAQ, founders, projects, contact details | `content/site.ts` (search for `TODO`) |
| Colours, fonts, spacing tokens | `app/globals.css` (`@theme` block) |
| Logo files | `public/brand/`, favicon `app/icon.png`, `app/apple-icon.png` |
| Contact form handler | `app/api/contact/route.ts` |
| Social share image | `app/opengraph-image.tsx` (generated) |
| Sitemap / robots | `app/sitemap.ts`, `app/robots.ts` |

**Changing the accent colour:** the accent is the logo crimson. To use a different accent (e.g. cyan), change `--color-accent` (used on light sections) and `--color-signal` (used on dark sections) in `app/globals.css`, and the matching hex values in `components/HeroGraph.tsx`.

## Case studies (draft vs. live)

Each project in `content/site.ts` has `status: "draft" | "published"`. A project only appears on the live site when it is **published and every field is filled in** (client, challenge, approach, solution, technology, results). In `npm run dev`, incomplete projects show with a yellow DRAFT label listing what's missing. Add cover images to `public/work/` and reference them as `image: "/work/name.jpg"`.

To preview drafts on a deployed URL, set `NEXT_PUBLIC_SHOW_DRAFTS=true` on that deployment only (it also blocks search engines via robots.txt).

The same rule hides a founder on the About page until their bio is filled in.

## Contact form setup (required before launch)

The form validates on the client and again on the server, and only shows "Inquiry sent" after delivery succeeds. Configure **at least one** channel in your hosting environment variables:

1. **Email via Resend** – create an account at resend.com, verify your domain, then set `RESEND_API_KEY`, `CONTACT_TO_EMAIL` (comma-separate multiple), and `CONTACT_FROM_EMAIL` (must use your verified domain). Replies go straight to the person who filled in the form.
2. **Webhook** – set `CONTACT_WEBHOOK_URL` to receive each inquiry as JSON (GoHighLevel inbound webhook, Zapier, Make, n8n, Slack workflow…). Fields: `name, email, company, service, budget, message, source, submittedAt`.

If neither is configured, visitors see an error pointing them to email/WhatsApp instead of a false success.

**Spam protection** is built in: hidden honeypot field, minimum fill time, same-origin check, and a per-IP rate limit (5 per 10 minutes, per server instance). For stronger protection add Cloudflare Turnstile: set `NEXT_PUBLIC_TURNSTILE_SITE_KEY` and `TURNSTILE_SECRET_KEY`; the widget appears automatically. On serverless hosts the in-memory rate limit resets per instance, so Turnstile is recommended for production.

## Deploy

Vercel is the simplest: import the repo, add the environment variables, deploy. Any Node host works with `npm run build && npm start`. Set `NEXT_PUBLIC_SITE_URL` to your final domain so canonical URLs, the sitemap, and social cards are correct. After launch, submit `https://yourdomain/sitemap.xml` in Google Search Console.

## Pre-launch checklist

- [ ] `NEXT_PUBLIC_SITE_URL` set to the real domain
- [ ] Contact delivery configured and a test inquiry received
- [ ] Email, WhatsApp number, social links in `content/site.ts`
- [ ] Location and response-time promise in `content/site.ts`
- [ ] Budget ranges/currency match how you price
- [ ] Founder name, role, bio, photo, LinkedIn
- [ ] At least one complete, published case study (or leave Work in its honest "on the way" state)
- [ ] Check FAQ answers match how you actually work (timelines, ownership, support)
