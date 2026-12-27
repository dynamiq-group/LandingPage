# Blocked sites: signals, the challenge wait, the one retry, the blocked bundle; rate limits: the bounded backoff, rate limited at P1

Some sites refuse automated readers (bot protection by Akamai, Cloudflare, Imperva, AWS WAF
and others). Our egress IPs change per run and are cloud addresses, so this can happen on
one run and not the next. A blocked run must end early and cheaply: it is a normal outcome,
not a failure to work around.

## Never

- No other user agent than `$VQ_UA`, no proxies, no CAPTCHA solving (a "verify you are
  human" checkbox is never clicked: it is a block), no cookies copied from
  anywhere, no headless-detection evasion, no cached or archived copies of the site, no
  alternate hosts the customer did not list. The customer fixes a block by allowlisting our
  reader (the report says how).
- No retry loops of your own: a block gets exactly one retry, after the wait (P1); a rate
  limit gets the wrappers' bounded backoff below, never a loop you write.

## Signals

P1 is browser first. Checked on the Chromium load of `/`, under the origin's own Chromium
backoff key, after the challenge wait below:

| Signal | Means |
|---|---|
| HTTP 401 or 403 on `/` | blocked (with or without vendor text) |
| a challenge page on `/`, also one served with HTTP 429 or 503 (Cloudflare's `Just a moment`) | blocked |
| `Access Denied`, `Reference #` | Akamai (`Server: AkamaiGHost`, `_abck` / `bm_sz` cookies) |
| `cf-chl`, `Attention Required`, `Just a moment` | Cloudflare (`Server: cloudflare`, `cf-ray`) |
| `Incapsula incident`, `x-iinfo` header, `incap_ses` cookie | Imperva |
| `Request blocked`, `x-amzn-waf-action`, `awswaf` | AWS WAF |
| `px-captcha`, `captcha-delivery`, DataDome / PerimeterX markers | other vendors |
| a 200 page with a challenge script and almost no visible text (≤ 300 chars) | a JS challenge |
| no HTTP answer from the site (reset, timeout, TLS failure) | treated as blocked, status 0 |

**The challenge wait.** A browser-check interstitial (Cloudflare's `Just a moment...`, the
challenge markers above: `_cf_chl_opt`, `challenge-platform`, the other vendors' JS checks)
often clears by itself: its script runs and the page navigates to the real one. EVERY
Chromium page load of the run waits for that in the SAME page (`probe.py` at P1 and its
in-page reads, `pages.py render`, `check_facts.py`'s renders, the test kit's loads and the
pages its navigations land on), polling every 0.5 s for at most `CHALLENGE_WAIT_S` (15 s)
until the document has navigated away, the title has changed or the signals are gone, then
reads the page again. The signals and the wait have one copy, `scripts/challenge.py` (the
test kit's `const CHALLENGE` is pinned equal to it by a test). Only a page still showing the
challenge is a blocked load: at P1 a Chromium block, later that page's load is blocked
(`pages.py`: `error ...: blocked: browser check did not clear ...`, nothing saved; the kit:
a skipped load, the row `target_not_found`). Nothing on the page is clicked or typed into:
a checkbox or a captcha stays a block.

**If any method reads the page, the site is not blocked.** An origin is blocked only when
Chromium shows a signal AND the plain GET of `/` does not read the page either.

Not a block: a load that never reached the site (no DNS answer, connection refused, no
route, the proxy tunnel failed). The origin is `unreachable`: skipped with a weakness line,
never in `blocked_hosts`. When every origin is blocked or unreachable, the blocked bundle is
written; with none blocked, its report says the site was not reached and there is nothing
to allowlist.

A 429 or 503 (no challenge page) is NOT a block signal, at P1 as anywhere: it is the site
asking us to slow down. Chromium waits through the same RateLimiter as the other wrappers
(the bounded backoff under "Rate limited" below) and tries again; an origin that still
refuses after the backoff is stopped as `rate_limited` and raised (not in `blocked_hosts`),
and the run goes on with what the other origins give (status `partial`). When EVERY origin
refuses so (nothing was read), see "Rate limited at P1" below.

One plain GET of `/` per origin is kept as `plain_http: ok | refused(<status>) | blocked` (no
backoff; sent again only with the one block retry). It decides whether later data reads of
the origin go plain or through Chromium (browser mode, below), and whether the site is read
at all when Chromium is blocked ("Browser blocked, plain HTTP reads", below).

`manifest.network.blocked_hosts` lists only hosts that refuse us (every method blocked at
P1, or blocking mid-run): never a host our environment could not reach for another reason,
never one plain HTTP reads, and never a rate-limited one.

## Browser blocked, plain HTTP reads

When Chromium is still blocked after the challenge wait but the plain GET reads `/`, the
origin is NOT blocked and the run goes on:

- `probe.py` records it in `checks/browser-mode.json` under `chromium_blocked` (`mode:
  "browser blocked, plain HTTP reads"`, the reason, both statuses; a
  `VQ_CHROMIUM_BLOCKED {...}` line; `phase.py status` lists it), beside browser mode. It is
  not browser mode: plain HTTP is the way in, so P2 reads the origin over plain HTTP (the
  plain home page stands in for the rendered one) and `pages.py fetch` works as always.
- No 60 s wait and no blocked bundle; `probe.py` prints `BROWSER BLOCKED, PLAIN HTTP READS
  <origin>` and puts a line under `## Known weaknesses` (renders and the test kit may get
  the check page until it clears; allowlisting the reader lets Chromium read it).
- Chromium is retried at the next phase start: `phase.py start P3` (to `P7`) prints
  `browser blocked, plain HTTP reads: ...` with the command,
  `python3 "$VQ_SKILLS/site-discovery-playbook/scripts/probe.py" --chromium-retry`. Run it
  once then: one counted Chromium load of `/` per such origin (the challenge wait included),
  at most once a phase. `CHROMIUM READS <origin> again` clears the record; `CHROMIUM STILL
  BLOCKED` records the try, and you keep reading that origin over plain HTTP. Never retry
  it any other way.

## Browser mode

When P1's plain GET of an origin is not `ok` while Chromium reads `/`, `probe.py` puts the
origin in browser mode: `checks/browser-mode.json` (`phase.py browser-mode`), a
`VQ_BROWSER_MODE {...}` line. From then on no script reads that origin over plain HTTP, and none retries it there:

- P2 (`probe.py`): robots.txt, the protocol answers, sitemaps,
  llms.txt, a `tools/list` POST: each a same-origin `fetch()` evaluated inside a page that
  loaded the site (its cookies and challenge state apply; that page, the origin's `/`, is one
  counted render, each fetch a counted GET); an HTML page is a page load (a counted render);
- `pages.py fetch`: the same (lines say `(browser mode)`); `pages.py render` as always;
- `check_facts.py`: an HTML page rendered at once, a PDF / JSON / text URL by an in-page
  `fetch()`;
- the test kit: Chromium only, as always.

All of it is counted, paced and checked (robots.txt, private and refused paths) as before,
with no ceiling, and backed off on the origin's Chromium key
(`<origin>#chromium`). If Chromium is refused too, the backoff below applies and the origin
is stopped as `rate_limited`, as before.

The evidence of each refusal is kept (in `checks/rate-limit.json` on the origin's record,
and in the `VQ_RATE_LIMITED {...}` line when it is stopped): the status, `Retry-After`, the
`Server` header, whether a `cf-ray` header was present (yes or no, never its value) and at
most 300 characters of the body, scrubbed of anything that looks like a token or a cookie.

Not a signal: the word "captcha" on a normal, full page. Many stores load a reCAPTCHA
script for their newsletter or contact form; a 200 home page with real content is
readable. `probe.py` only counts block text on a block status or a challenge-sized page.

## Procedure (P1)

`probe.py` does this; you only read its result.

1. Per origin: one Chromium load of `/` (a browser check waited for in the page, at most
   15 s) and one plain GET of `/`.
2. If any method reads the page on any origin, the site is **not** blocked: Chromium read
   it, or (browser blocked, plain HTTP reads) the plain GET did.
3. If every method shows a signal on every origin: wait `BLOCK_RETRY_WAIT_S` (60 s, from
   sitekit) once, then load each `/` in Chromium and with a plain GET once more (a
   challenge can be transient).
4. Still blocked by every method → write the blocked bundle, run `finalize.py`, stop.
   `probe.py` exits 3 and says so. The whole blocked run is: `setup.sh`, `probe.py`, `finalize.py`, done. A handful
   of tool calls; it must stay far below its budget (a blocked eval run is capped at $2).

If only some origins are blocked, `probe.py` continues with the reachable ones and lists the
blocked hosts in `manifest.network.blocked_hosts`.

## The blocked bundle

Written by `probe.py`, validated against sitekit's schemas before it is written:

- `discovery.json`: `platform` (declared or `unknown`), `protocols: []`, and
  `blocked = {at, http_status, signals[], vendor_guess, body_excerpt ≤ 500 chars}`.
- `manifest.json`: `status: "blocked"`, every check `skipped` with notes `blocked at P1`,
  coverage zero, `network.blocked_hosts`, `network.user_agent`, `cost.list_cost_cents: null`
  (the control plane fills cost).
- `report.md`: the report's sections, each saying "not reached", plus `## Blocked` with the
  evidence (time of first try and retry; per try the Chromium status, whether the browser
  check cleared in the wait, the signals and the plain GET's result; headers that identify
  the vendor, the body excerpt) and the allowlist instructions:

  > To allow the reader, ask the site's administrator to allowlist the user agent `<UA>` in
  > their bot-protection settings. Our source IP addresses are not fixed, so an IP allowlist
  > will not work. Then press "I've allowlisted it — try again".

Then `python3 "$VQ_SKILLS/site-test-kit/scripts/finalize.py"` packs `bundle.tar.gz` and
`bundle.sha256` and keeps status `blocked`. Stop there: no knowledge, no adapter, no checks.

## Rate limited at P1 (every origin)

When every origin kept answering 429/503 to Chromium through the backoff and the plain GET
read none of them, nothing was read and a `partial` bundle could never validate. `probe.py` RAISES it as a
terminal blocked bundle, exit 3, `BLOCKED (rate_limited)`, with no schema
change:

- `discovery.json` `blocked`: `signals` start with `rate_limited` (then `HTTP 429 after the
  backoff`, `Retry-After ...`), `http_status` the last refusal's, `vendor_guess` from its
  headers, `body_excerpt` the scrubbed evidence body (at most 300 characters).
- `manifest.json`: `status: "blocked"`, checks `skipped`; the hosts are NOT listed in
  `network.blocked_hosts` (a rate limit is not a bot block).
- `report.md`: the report's sections and `## Blocked` with the evidence (the reason, the time,
  each origin's last answers, `Retry-After`, `Server`, cf-ray present or not, the body
  excerpt) and, for the customer, instead of allowlist steps (there is nothing to
  allowlist): "The site kept asking us to slow down. Try the study again later."

Then `finalize.py` as for any blocked bundle (its `### Rate-limited origins` block says the
bundle is `blocked` with the reason rate_limited) and stop. The grader passes it: rerunning in the same session cannot fix it.

## Blocked later, or stopped by the budget

- **Rate limited** (HTTP 429 Too Many Requests or 503 Service Unavailable, mid-run): the
  site asks us to slow down, and we obey it. The wrappers (`probe.py`
  at P1 and P2, `pages.py`, `check_facts.py`, the test kit) do this for you, per origin, sharing one state in
  `checks/rate-limit.json` (page_budget.py `RateLimiter`):
  1. wait what `Retry-After` asks (seconds or an HTTP date), at most 120 s for one wait;
     without it, back off exponentially with jitter (steps of 4, 8, 16, 32, 64 s, each
     waited for between half and all of it);
  2. try the page again (each try is a counted page); any other answer ends the streak;
  3. still refused after 5 backed-off retries in a row, or once the waits for that origin
     would pass 10 minutes in all: the origin is **stopped for the run**, recorded as
     `rate_limited` (a `RATE_LIMITED ...` line, a `VQ_RATE_LIMITED {...}` line, the record
     in `checks/rate-limit.json`), and nothing more is loaded from it. Never push through:
     no retry of your own, no other host, no other way in.

  Chromium loads have a backoff key of their own (`<origin>#chromium`, page_budget.py
  `chromium_key`): every Chromium load (`probe.py`'s P1, `pages.py render`, every browser-mode
  read, `check_facts.py`'s re-read, the test kit) obeys the same three steps on that key, and
  a stop of the PLAIN key never stops a Chromium load (a plain stop must never skip the
  test kit's pages). A test-kit row skipped because
  its origin's Chromium key is stopped has code `rate_limited` ("skipped: origin
  rate-limited ..."): not run, and it never replaces an earlier pass. A fact whose page
  neither could read is `fact_unverifiable` ("unverifiable: rate limited") in
  `checks/facts.json`, not `quote_not_found`: its quote was never compared, so do not
  re-quote or drop it for that; the facts check stays failed and the bundle `partial`.

  Then finish the step with what you have (go to P8 when it is the site's main origin).
  `finalize.py` RAISES it: a `### Rate-limited origins` block in `## Known weaknesses` says
  which origin, which status, how many retries and how long was waited, the bundle is
  `partial` (never `ready_for_review`), and finalize prints the same line. A 429/503 is not
  a block: do not list the host in `manifest.network.blocked_hosts` for it.
- **Blocked mid-run** (401/403 or challenge pages on most requests in P3-P7, not 429/503):
  stop fetching, record the hosts in `manifest.network.blocked_hosts`, note it under
  `## Known weaknesses`, go to P8 and finish `partial`. Do not wait and retry in a loop.
- The budget can stop the session at any point without warning. That is why `probe.py`
  writes a checkpoint after P2 (`manifest.json` with status `partial`, checks `skipped`, a
  `report.md` with every required section) and why each later phase updates `report.md`
  before moving on. A run cut off at its cap then still leaves a correct partial bundle:
  the files on disk say exactly how far it got.
