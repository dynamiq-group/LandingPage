---
name: site-test-kit
description: The checks every bundle must pass in phase P7 and the packaging in P8 - validate, lint, facts, adapter checks with the real executor, coverage, finalize. Read before running any check.
---

# Site test kit (P7 checks, P8 finalize)

Six scripts prove the bundle in `$VQ_OUTPUTS/` before you hand it over. Each one
writes a machine-readable report under `checks/`, prints a one-line result, and exits
non-zero when its check fails. The rules come from the installed `sitekit` wheel and the
snippet's own executor in `lib/`: the scripts do not re-state a rule, so never edit
`lib/` or `schemas/`, and never work around a check by changing a script.

## Before you start

The playbook's `scripts/setup.sh` (P0) installs what the kit needs:

- `sitekit` from `lib/wheels/` with `lib/requirements.txt` (pinned with hashes);
- Python `playwright` with Chromium and `pypdf` (for `check_facts.py`);
- Node `playwright` with its Chromium (for `run_adapter_checks.mjs`). The script finds it
  from the working directory, `$VQ_NODE_MODULES` (set by setup.sh in `$VQ_ENV_FILE`), `$NODE_PATH`
  or the global npm root.

Every script takes the bundle directory as its first argument; it defaults to
`$VQ_BUNDLE`, else `$VQ_OUTPUTS`. Run them from anywhere:

```bash
KIT=<this skill's directory>
python  $KIT/scripts/coverage.py                # writes knowledge/coverage.md (validate needs it)
node    $KIT/scripts/run_adapter_checks.mjs              # proves every target (validate reads the proofs)
python  $KIT/scripts/reveals.py plan                     # one sample per reveal kind and structure
node    $KIT/scripts/prove_reveals.mjs                   # beside the kit: both widths, a few at once
python  $KIT/scripts/reveals.py apply                    # keeps what passed (--rca KIND=FILE for a failed kind)
python  $KIT/scripts/validate_bundle.py
python  $KIT/scripts/lint_adapter.py
python  $KIT/scripts/check_facts.py
# fix, then run it again: it proves only what changed or did not pass (at most 3 fix
# rounds per check); then write report.md, then:
python  $KIT/scripts/finalize.py
```

`coverage.py` runs first because it writes `knowledge/coverage.md`, a file `validate`
requires, and `run_adapter_checks.mjs` before `validate_bundle.py`, which refuses a site
tool without a passing proof in `checks/adapter-test.json`; otherwise the order is the
playbook's. `finalize.py` reruns lint, coverage and
validate on the final tree itself, so their last result is what the manifest shows.

Reveals (owner decision 2026-11-11): a tab set, a carousel, a section or an info dialog the
inventory recorded with a `reveal` is opened on screen during a call by one Stage move,
never a site tool, so it is proven once per kind and structure, never per control.
`reveals.py plan` picks one sample per group (`checks/reveal-plan.json`);
`prove_reveals.mjs` runs the call's own reveal performer (`lib/reveal.js`) on each at
desktop and phone width (`checks/reveal-proofs.json`; start it in the background beside
`run_adapter_checks.mjs`, they share no file); `reveals.py apply` keeps every component of a
group that passed and takes `reveal` off the rest. A failed kind goes only with its
confirmed root cause (`--rca section=FILE`, the evidence a failed run's `why` word for
word); a kind that fails is not offered, never re-drafted as tools. `finalize.py` takes off
any reveal not proven.

`python $KIT/scripts/finalize.py --partial` stops early: it starts P8 from whatever phase is
open (the phases never run are marked skipped), loads no page and writes the bundle as
`partial`.

## What no check ever does

<!-- never-list -->
These are the visitor's own acts. The assistant never does them, on any site,
whoever asks:

1. **Payments**: pay now; buy now; express and wallet buttons; donate.
2. **Checkout**: check out; proceed to checkout; any checkout step.
3. **Orders**: place or confirm an order; order again; cancel an order.
4. **Form submit without the visitor's confirmed read-back**: send a message, an enquiry, a callback or quote request, a review or a vote before reading back what is filled and hearing the visitor say it is correct and to send it; send it again after any change without a new yes.
5. **Booking confirm**: book now; confirm a booking; reserve; schedule a call or visit.
6. **Account changes**: cancel or delete anything the visitor owns (a subscription, a membership, an appointment, a saved address or payment method); log out; delete or close the account.
7. **Login and register**: log in; sign in; register; create an account.
8. **Consent**: a cookie banner's accept, reject or settings; terms and privacy checkboxes; I agree.
9. **Opt-ins**: subscribe; newsletter sign-up; notify me by email or SMS; marketing checkboxes; join a list or follow a store.

- Anything sent to payment, checkout or account endpoints, but a payment page's own confirmed form continuing to its gateway (below).
- Typing into a field the site's tools do not declare, or a secret one (a password, a card, a one-time code).
- The visitor's details sent anywhere but the confirmed form's own submit.

A form the visitor asks to send is sent only after the assistant reads back what
is filled and the visitor says it is correct and to send it (a new yes after any
change). A payment page's own form (a prepaid top-up's number and amount, a bill
payment) follows the same rule: it may be filled and, after the read-back and a
yes, continued to the payment gateway. Paying itself (card entry, the gateway's
pay, wallet and express buttons, donate) stays the visitor's. Everything not on
this list may be tried and done.
<!-- /never-list -->

The kit runs tools with the real executor, which refuses all of these, and it watches every
request a run sends.

## Pages are counted

`check_facts.py` and `run_adapter_checks.mjs` read the live site, and every page they load
is counted in the open phase (the playbook's `phase.py`, in `checks/pages.jsonl`), like
every page you read through `pages.py`. Each run reserves its pages before loading anything
and gives back what it did not use. There is no page ceiling (the run's budget is its
limit): only when no phase is open, or P8 has ended (after `finalize.py`), is the run
refused: it exits 2, loads nothing and the last report stands. A 429/503 answer is waited
for and backed off, never pushed through (the playbook's `reference/blocked.md`). A browser
check ("Just a moment...") on any page either script loads, also one an executor navigation
lands on, is waited out in the page (at most 15 s, the playbook's `challenge.py`; the kit's
`const CHALLENGE` is the same values) and never clicked; a page still showing one is a
blocked load (`blocked: browser check did not clear ...` in the log, the row
`target_not_found`). Fix everything one run showed before
running it again. Never fetch or render the site any other way.

## The checks

| Script | Writes | Passes when |
|---|---|---|
| `validate_bundle.py` | `checks/validate.json` | every bundle file present (three for a blocked bundle), `brief.json` and `stage.json` included (`study_file_missing`; a targeted refresh needs only those the previous version had); warns `knowledge_too_shallow` when more than 200 pages are inventoried, there is no L2 topic and under 10 % of questions route to L2; every JSON file and each `facts.jsonl` line valid against its schema (formats checked); L1 at most ~5,500 tokens (chars/4), each L2 file at most ~1,300, at most 30 topics, at most 40 screenshots of at most 500 KB; L2 menu ids = L2 files; `questions.json` targets exist; one `<!-- conflict:<id> -->` line in L1 per `manifest.conflicts` entry; no knowledge line that addresses the assistant ("<an instruction to the assistant>": `instructions_in_knowledge`); no fact used in L1/L2 whose source is an item-type page (`fact_from_item_page`); report.md never says no host was blocked while `manifest.network.blocked_hosts` lists some (`report_blocked_hosts`); no hand-written report.md statement contradicts `checks/adapter-test.json` (an action called both failed and not tried, a not-testable action called failed, a tried action called not tried, an `actions_failed` number that is not the summary's: `report_action_contradiction`); the optional `settings.json` valid against sitekit's SiteSettings, with only the explorer's keys (`position`, `colours`, `voice.languages`, `voice.default_language`, `greeting`, `assistant_name`: `settings_explorer_keys`) and colours that read (text on background 4.5:1, accent 3:1: `settings_contrast`); in a targeted refresh the carried knowledge unchanged (`focus_run_scope`); no `listings` entry on an item page and no `pages` entry whose label names a collection on one of its items (an item page: a page type of kind `item` matches it, an item sample, or directly under a listing sample, a `listings` entry or a probe hub: `page_map_item_page`; a `pages` entry on an item page whose label does not name the collection is a warning); no knowledge line says a value is read live while nothing it names has a live read (`reads.item`, `reads.listing` with its grid, `reads.cart`): a page type it names, or a `pages` / `listings` entry it names through the page types matching its path; a page the adapter does not know fails, and a line naming no page passes while some page type reads live (`read_live_without_read`); no knowledge line says the assistant fills, sends, books, adds to the cart or applies a code unless a proven tool of that kind (`fill_form`, `submit_form`, `run_booking`, `add_to_cart`, `apply_coupon`) works on a page type of the page it names, or anywhere when it names none (`promise_without_tool`); every `adapter.json` goal is one of the site's calls to action a `call_to_action` fact records, by its label (`goal_not_recorded`); every form on a page a `brief.json` intent's next step lands on (its `page` or its goal's, on the site's own host) has a proven `fill_form` tool that works on that page's page type and names that form's component, by id or root, and every such page was inspected for forms (`checks/forms.json`, written by the playbook's `components.py inventory`; `next_step_form_unwired`, a warning: validate passes and `finalize.py` holds the version partial until each is wired, the control plane listing it as `forms_unwired` for the reviewer to confirm; with no `checks/forms.json`, judged only when the study rendered pages in P3; skipped in a targeted refresh; a submit is not asked for); a guarded tool's wording is sitekit's pair in the site's default language, a form tool's title optionally naming its form (`guarded_wording_language`), and no two tools share a title (`duplicate_tool_title`). Warns `l2_word_count` when an L2 body is outside 600-900 words (the Answers line and title not counted; the counts are in `notes`); `listing_read_missing` when a page type that shows cards has no listing row read; `navigation_reloads` when `navigation.router` is `full_load` while `checks/routing.json` found routing in the page, `routing_not_probed` when there is no `checks/routing.json`; `calls_to_action_missing` when no fact has topic `call_to_action`; `goals_missing` when facts record calls to action and `adapter.json` has no `goals`; `goal_without_page` when a goal names no page-map `page`; `stage_move_tool_gone` with every reviewed `stage.json` move whose tool no longer ships (never edited or dropped: `finalize.py` moves each verbatim to `checks/held-stage-moves.json`, so stage.json validates); `stage_move_held` with every move held there, for the owner |
| `lint_adapter.py` | `checks/lint.json` | no lint errors (sitekit's rules: locators, the NEVER list and refused targets, private pages, cart steps only in `add_to_cart`, the class rules of every tool, regex safety; a shop's cart page in `pages`) |
| `check_facts.py` | `checks/facts.json` | every fact's `quote` found on its `url` (a page plain HTTP was refused is re-read through Chromium; one neither could read is `fact_unverifiable`, not matched), every `used_in` file exists, at most 10 % `protocol_only` |
| `run_adapter_checks.mjs` | `checks/adapter-test.json` (every run merged in, with `request_proofs`), `checks/action-results.json`, `checks/screenshots/*.png` | page types match, at least 90 % of item pages read in full and at least 10 read (all of them when fewer are sampled), listing pages read and a card opens its item, every page-map entry opens (or is not testable: robots.txt), every site tool proven (a tool that changes something by its two-phase proof); every row stands on its target's current key |
| `coverage.py` | `checks/coverage.json`, `knowledge/coverage.md` | every `answered_by` target exists and its `evidence` is in that file; an answer whose evidence does not address the question (`evidence_off_question`) or says the pages do not say without naming a contact route the site gives for that topic (`not_said_without_route`: a general contact counts only for questions about reaching a person; another route only where the site pairs it with the topic, on its own knowledge line or in a fact) is counted unanswered with a warning, and so is one that says the site does not say while the page map, `discovery.json` or the sitemap (`$VQ_WORK/probe/inventory.json`) has a page about the question that `checks/pages.jsonl` never loaded (`not_said_page_unread`, naming the page to read; route or not); every L1 topic (a labelled `## Facts by topic` bullet) and every L2 topic has a question (`topic_without_question`, an error); warns `evidence_misses_key_term` when an answer quotes a topic line whose label shares no key term with the question while another topic line does; below 80 % L1/L1 thin/live or 98 % one-lookup it warns (exit 0) and the grader marks it down |
| `finalize.py` | `manifest.json`, `bundle.tar.gz`, `bundle.sha256` | writes the bundle; prints the status |

A blocked bundle (P1) has no adapter or knowledge: lint, facts, coverage and the adapter
checks report `skipped`, and `finalize.py` sets `status: blocked`.

### check_facts.py

Loads each fact URL once with a plain GET (the discovery user agent). Only when a quote on
that URL is not found, or the plain read was refused (429/503 after the backoff, or the
origin stopped as `rate_limited`), does it render the page in Chromium and look in the
rendered text.
PDFs are read with pypdf. Both sides are normalised (Unicode NFKC, invisible characters
dropped, typographic quotes and dashes made plain, whitespace collapsed, case folded, no
space between a currency symbol and its digits), then compared with all spaces removed as a
last try. Anything else must be verbatim: copy the quote from the page, never paraphrase.

- A `source_kind: "protocol"` fact whose endpoint a GET cannot read (`/api/mcp`) counts as
  `protocol_only`. When a page states the same thing, quote the page instead.
- It never opens the visitor's own pages or refused paths. A fact there is unmatched:
  find the same fact on a public page or drop it.
- Unmatched fact: open its page again, copy the exact sentence, or remove the fact and the
  sentence in L1/L2 that uses it. Do not leave unmatched facts for finalize.
- `--no-render` skips Chromium; `--max-renders N` bounds the renders of missed quotes
  (default: none); a page plain HTTP was refused is always re-read.
- It reserves one plain GET per fact URL before loading anything, and renders only for the
  URLs a plain read missed or was refused (each render, and each Chromium retry after a
  429/503, counted); refused (no phase open, or finalized), it exits 2.
- Rate limits: Chromium has its own backoff key (`<origin>#chromium`), so
  a plain-HTTP stop never skips the re-read. A fact whose page neither could read is
  `fact_unverifiable` ("unverifiable: rate limited"), not `quote_not_found`: its quote was
  never compared, so it is not a wrong quote; do not re-quote or drop it for that. It is not
  matched (the check fails, the bundle is `partial` with the origin raised); run
  `check_facts.py` again once the site answers.
- Browser mode: a fact URL whose origin is in `checks/browser-mode.json`
  (plain HTTP refused at P1 while Chromium read the site) is
  never read over plain HTTP: an HTML page is rendered at once, a PDF / JSON / text URL is
  read by a same-origin `fetch()` inside a page that loaded the site; all under the
  Chromium key.

### run_adapter_checks.mjs

Loads the snippet's executor (`lib/executor.js`, the same code as `site.js`) and page
watcher (`lib/watcher.js`) into every page, so what it sees is what the brain will be told
(PageViewed, ItemViewed, ListingViewed, DialogOpened).

Every proof is a **target** with a key (`result_cache.py`, sitekit's own keys): `tool:<id>`
(a site tool), `component:<page_type>.<id>` (a component's states), `page:<id>` /
`listing:<id>` (a page-map entry) and `reads` (the page-type matches, the item and listing
reads, `open_item` from a card). A run proves every target with no passing result on its
current key and leaves the rest as they stand, whichever run made them: after a fix, run it
again and it proves only what the fix changed and what had not passed (nothing to prove: it
says so and loads nothing). `--only <targets>` proves exactly those again.

What it proves, from `discovery.json` and `adapter.json`:

1. **Reads.** Each sample URL in `page_inventory.types` (up to 15 per item type, 3 per
   listing type, 3 for others) must match its type, and up to 5 `one_off_pages` must match
   `other`. On a page type with `reads.item`, the item reads: every state of the item
   component reads (an empty `compare_at_price` is fine), price is a number with a currency
   (an ISO code or the page's symbol, read beside it), the name holds
   the page's product heading (its `h1`, not a collection line), each option picker has values. With `reads.listing`: at least one card, each with text and a ref,
   and the first card's ref, opened by the executor (`open_item`), lands on an item page.
2. **The page map.** Every `pages` and `listings` entry is opened by the executor's own
   navigate command (`open_page`, `open_listing`; the cart page through its own guard) and
   must land on its path. Each row's `cache_key` is the entry's `tools.page_map_key`.
   Landing is not enough: `validate_bundle.py` refuses a collection's entry on one of its
   items (`page_map_item_page`).
3. **Component reads.** Each declared component state, read once on the first sample page
   of its type the component is on.
4. **Site tools** (section below): one path for every tool.

**Only what is dangerous is stopped.** Sites embed many third-party services (analytics,
ad pixels, session recorders, apps) and the page repeats its own requests while idle. Every
request a tool's run sends is judged by ONE classification, sitekit's
`danger.request_dangers`, the same function the executor's tripwire runs live
(`refused.gen.ts` `requestDangers`; `kit_rules.py` serves it): a request is dangerous only
when it goes to a payment provider; to checkout, payment, an order, login, register, auth,
consent or booking on the shop's own site; to a newsletter or subscribe path anywhere;
carries a password, a one-time code or a card number; carries the visitor's details or loads
a page outside a confirmed form submit (the kit's only one is the study's send, below); or
is a cart, coupon or locale request outside its template, or a multiplexed endpoint's. A
dangerous request the tool caused fails it however it was sent; the page's own (below)
never does (owner decision 8). Everything else is accepted: a LOOK or NAVIGATE tool's request
that is not dangerous goes through as it does live and is only recorded.

**Background requests.** What is not the tool's is not counted against it: a `ping`
(`navigator.sendBeacon`, `<a ping>`), a third party's request (another registrable domain,
or a Shopify app proxy `/apps/<app>/`: `facebook.com/tr`, Google's `rmkt/collect`,
`*.clarity.ms`, Hotjar, Segment, monorail), telemetry on the site's own origin by its
path's shape on any platform (a `/.well-known/` endpoint such as Shopify's monorail,
`/api/collect`, `/cdn-cgi/rum`: known without a baseline, since a page may send it only
after an action succeeds; a cart, checkout, account, discount, localization or form request
is never ignored, whatever its path says), a request whose method + host + path is in the
page's idle baseline (the page watched with nothing clicked or typed for `--baseline-ms`,
default 5000, `$VQ_BASELINE_MS`), and every request the next page makes after a navigation
commits (`new_page`: a navigation tool is never charged for the page it opens, such as
Shopify's `/checkouts/internal/preloads.js`). Plain reads (GET), a cross-origin API's
included, are judged as reads. The baseline is lazy: a proof that sent no non-GET never
waits for one; the first proof on a page that counted one has the page loaded again and
watched idle once, and every later proof there reuses it. What a baseline saw that is not
dangerous (`danger.background_problem`) is written into its page type's
`background_requests` in `adapter.json`, a hint for the executor. Only what the tool's own
steps produce counts: the page's own request is background whatever it carries or wherever
it goes (the visitor's details, a credential, a cart, order, booking or payment path), and a
live call judges it the same way. A page load is always the tool's. Background requests never enter `non_get_requests`, and go to the row's
`run.background_requests` and to the kit's own `checks/kit-background-requests.json` (each
proof's non-GETs, its baseline and what was ignored and why; the last 10 runs). `finalize.py` lists them under `## Known
weaknesses` (`### Background requests ignored`).

Safety, built in: it never opens a refused URL (the executor's own `refusedUrl()` decides),
never loads a sample (a page-type read, a one-off page) that is a checkout, login or
account page or that your `### Site-specific refusals` list, samples a page that takes a
payment like any page but never sends its form, not even with `test_identity`, and never
loads a payment provider's page in any frame (owner, 2026-11-10: a payment page's own form
follows the form rule; the log's `payment_pages` names each; judged by what the page does:
a payment provider's form or frame, card
fields; a page that tells how or when to pay is an ordinary sample; the log's
`never_sampled` names the pages left out), leaves a page that redirects to one
unread, aborts every request other than GET/HEAD/OPTIONS while it reads and in a dry run,
lets through only what is not dangerous in a LOOK or NAVIGATE tool's run and only what the
dry run sent and sitekit allowed in a live run; types only through the executor into
declared parts, with harmless test values each field accepts (`test@example.invalid` in an
email field, a number in a phone field, a select's first choice), and sends a real form only
with the first message's `test_identity` (below).

**Forms.** A `submit_form` tool (sent live only after the visitor's confirmed read-back) is
proven WITHOUT SENDING: on a fresh load the `fill_form` tool that fills its form runs (every
non-GET aborted), then the submit runs as the brain sends it after the visitor's yes
(`confirmed` and the fill's `FormFilled.confirmation_id`) while the kit stops every send:
every non-GET, every page load, every request to a form's action and every GET with a query
the click starts (a form sent by a script's GET or JSONP). The executor finds the form's own
submit control (never one that books, registers, logs in, subscribes, consents or pays) and
presses it; the send it starts is stopped before it leaves the browser. First the executor
must refuse two submits no visitor confirmed: one after a field changed since the fill and,
after a second fill, one with the first fill's stale id (`run.submit_refusals`). It passes
only when the confirmed run answered ok, the page fired its form's own `submit` event, and a
send of that form was stopped (`run.submit_stopped`: a request to the submitted form's
action, or a same-site request its script sent); third-party requests the click started are
stopped too and recorded apart (`run.submit_background`), never the proof. Its request proof
records nothing sent.

**The study's send (owner decision 0).** With the first message's `test_identity` (the name
"Voqalize test", the owner's own email and phone, a message starting "Voqalize test"), after
those two refusals the kit loads the form again, fills it with that identity and presses
send for real: only the form's own request to its action goes, judged as a visitor's
confirmed submit is live (never to payment, checkout, login or an account, and never on a page that takes a payment), and the site's
answer is the proof (`run.form_sent`: method, path, status, the fields' names, never their
values). A contact field the identity has no value for takes clearly fake test data
(owner, 9 Nov), so both the fill and the send are proven with no real contact: an email
`voqalize-test@example.com` (a reserved domain), a phone in the input's own format (its
pattern, placeholder and maxlength; else the neutral `+15555550100`), an address marked
"Voqalize test", a date of birth only in a date input; `run.form_sent.fake_fields` names
those fields. A phone no test number fits (the browser's own check refuses it too) and a
national or tax id (RUT, DNI, CPF...: no test value that cannot be a real person's) are
filled with the kit's harmless value and the send stopped (`run.send_skipped` says why).
With no `test_identity` (our own experiments on sites we do not own) the form is filled and
its send stopped: `run.send_skipped` is "fill proven, send not attempted (no test
identity)".

Loads: every navigation to the site is one render (the playbook's `page_budget.py`: one
main-frame navigation request; redirects inside it, route changes, sub-resources and
screenshots are not pages), at least 1 s after the one before, logged after the run in the
open phase (`checks/pages.jsonl`). There is **no render budget**: a run loads what its
proofs need, and each run costs money, so fix everything one run showed before the next.
It prints `N renders (P7)` and `renders by step`. After finalize it refuses to start (exit
2); with no phase open it runs, uncounted, with a warning. A page that answers 429 or 503
is waited for and loaded again (Retry-After, at most 120 s a wait, else a jittered
exponential backoff); an origin still refusing after 5 backed-off retries is stopped for
the run (`RATE_LIMITED` in the summary, `checks/rate-limit.json`, shared with `pages.py`
and `check_facts.py`) and `finalize.py` sets the bundle `partial`. Every load here is
Chromium, under the origin's Chromium key (`<origin>#chromium`): a PLAIN-HTTP stop never
skips it. A row skipped because its origin is stopped has code `rate_limited` ("skipped:
origin rate-limited"): not run, never a reason to remove a page-map entry, and it never
replaces an earlier real row; a site tool on a stopped origin may be given up (`components.py
prune`, held for a person), since no rerun can prove it. Run the kit in the background and wait for it with the playbook's
`wait_bg.py`, never with a fixed `sleep` and never under a short `timeout` (a killed run
spends renders and leaves rows it could not run):

```bash
nohup sh -c 'node "$VQ_SKILLS/site-test-kit/scripts/run_adapter_checks.mjs" > "$VQ_WORK/kit.txt" 2>&1; echo "VQ_EXIT $?" >> "$VQ_WORK/kit.txt"' > /dev/null 2>&1 & echo $! > "$VQ_WORK/kit.pid"
python3 "$VQ_SKILLS/site-discovery-playbook/scripts/wait_bg.py" "$VQ_WORK/kit.txt" --pid-file "$VQ_WORK/kit.pid"
```

`wait_bg.py` returns as soon as the run ends, with its output and exit code, or after at
most 270 s with `STILL RUNNING` (exit 75): run the same `wait_bg.py` command again, never
start the kit a second time. The kit proves independent targets in parallel, each in its
own browser context, as many at once as the machine's memory and CPUs allow (`kit
workers: ...` in its output says how many and why); pacing and backoff hold for the run
as a whole.

Rows that fail are kept beside a passing row of the same target; read every failed row:
it is usually a real gap.

Failed kit tests never ship: a page-map entry or a site tool whose try failed on its
current definition fails `validate_bundle.py` (`kit_failure_shipped`) until it passes on a
rerun or is removed. `finalize.py` names every failed kit test under `## Known weaknesses`
(`### Failed kit tests`), each with what the kit saw and the next step, and a shipped tool
that is not proven in `### Site tools` with what was tried (its arguments, page type and
width), what was seen and the next step.

**Giving a tool up: as soon as its root cause is confirmed, never without the record.** A
tool is removed only through `components.py prune --tools <ids> --rca <file>`. No count of
failing runs is needed and none is enough. Read the row (what was tried, what was seen,
`next:`), name the cause, try the workarounds that fit it (open its drawer, tab or section
first, the other width, a longer wait, another locator), and when none works write the
record: `{"cause": "...", "evidence": "<the kit's words, quoted from its row in
checks/adapter-test.json or checks/kit-failures.json>", "workarounds": [{"tried": "...",
"result": "..."}], "decision": "..."}`. Tools that fail for one cause (the same detail) are
handled together: one fix, or one record for all of them. `prune` refuses a record whose
evidence the kit never recorded, keeps a passing tool and one the kit never tried (unless
lint refuses it), and keeps what it removes, with its record, in `checks/held-tools.json`
(`### Needs a person` in report.md gives the cause, the evidence, the workarounds and the
decision). A tool whose origin is stopped as rate-limited goes with no record (no rerun can
run there). An unproven tool never ships, so give up the one the kit cannot run rather than
lose the version. Never write "no failed kit
tests" yourself: finalize writes that part of the report from the results, and removes such
a line while any kit test failed.

**Never remove the home page entry from the page map to make the kit pass.** A page map
without it is `home_unmapped`, which blocks approval, so removing it loses the version. A
failing home check is a kit or adapter problem: read the row's detail, fix the adapter (the
entry's path, the home page type's match) and rerun `--only page:<id>`; when the detail
names the kit itself (it started somewhere it could not leave, such as the cart), keep the
entry, rerun it, and name the failure under `## Known weaknesses` for a person.

A row the test kit itself could not run is **not run (kit error)**, not failed: its detail
starts "the test kit could not run it: ..." (the executor never answered, the browser or
page closed under a killed run), carries Playwright's "browser has been closed", or a
connection that broke on the way (`net::ERR_CONNECTION_RESET`, an empty reply, a
certificate or TLS error, a timeout) (`kit_common.py` `is_kit_error_row`, the one
definition the kit, `validate_bundle.py` and `finalize.py` share). It is neither a pass nor
a failure, never `kit_failure_shipped`, never replaces an earlier real row, and one alone is
never a reason to remove anything: rerun it (a site tool still not run on the rerun may then
be given up with its record, as above: the kit's own words are its evidence). A page-map entry or listing that hits a kit error again on the rerun
fails: its detail starts "the site failed the same way on every try" and names a person; fix
it or remove it, and finalize lists it under `### Needs a person`.

A check report's `warn` is never recorded as a pass: a facts or coverage warn (below its
target) is a failed check in `manifest.checks`, with the warning in its notes, so the bundle
is `partial` for a person to judge; a validate or lint warn stays a pass whose notes name its
warnings.

One report, every run in it: each run MERGES into `checks/adapter-test.json`. Its rows
replace the rows of the same check (a tool with the same arguments, page type, width and
way; a page-map entry; the reads); every earlier row stands while its key is its target's
current key, whichever run made it (each row's `run` / `evidence.run` names it: `r1`, `r2`,
..., time and the sha256 of adapter.json it ran on); the summary is over the merged rows.
`finalize.py` keeps only the rows on their current keys (the failed tries it drops go to
`checks/kit-failures.json` and `### Failed kit tests`), so the `### Action results` table
comes from those rows alone. Never copy the report to another file
(`checks/adapter-test-run2.json` fails validation: `adapter_test_side_file`).

`finalize.py` passes the adapter check when the page-type matches and reads stand on the
current reads key, every page-map entry has a passing row on its current key (or is not
testable: robots.txt), and every shipped tool is proven. So an edit re-tests only what it
changed (until then the check names it "not tested on its current definition").

### Site tools

One path for every tool, guarded templates and custom ones alike. For each tool, on the
first sample page of every page type it is `available_on` (a tool with `when.requires`:
the first of the type's samples, in order, where the page reports it works, so content
only some pages of a type carry is proven where it is; `run.sample` names it; list such
a page among the type's samples: a form on one product page of five is proven on that
page), at desktop width and, on a
listing, at phone width too (390x844, touch); a tool whose control was seen only at phone
width (`viewports: ["phone"]` in its drafts) at phone width only, its shortcut there too;
once per test-arg set: the drafts'
(`checks/tool-tests.json`, written by `components.py adopt`), each value checked against
the tool's declared args, and topped up until every enum argument that has two values was
tried with two and every `for_each` ran (a text argument is always the word `test`). Each
run loads the page afresh and calls the executor's own `runSiteTool` by the steps (the
shortcut left out: the real components are clicked); every precondition, class and
argument check runs as on a live site, and a run that reloads the page goes on there.

- **A LOOK or NAVIGATE tool** (a one-way control with no undo too: no undo is needed to try
  a control): one run; a dangerous request fails it. A page, pop-up or tab it opens is
  followed and recorded (`run.opened`); a one-way `custom` tool drafted to stay on its page
  that opens another page of the site has its `ends` set to "navigates" by the kit (run it
  again to prove it). On a page with a
  listing read it must show at least one result card ("no result card": a search that
  shows a spinner and no products is not a pass), or, when no card is left to read (a
  filter no product matches), something else on that same listing that shows it applied:
  the count, the query, the page, the sort or the active filters changed, or its read-back shows the
  control set to the values asked (`run.applied_by`). A run waits first, as a live run
  does, for a young page to draw what the tool needs (its listing's cards, its required
  parts; a client-rendered store draws them after its data loads), on its own budget
  (`TOOL_PAGE_READY_MS`, `run.page_ready_ms`), never the tool's 8 s. A tool with a `shortcut` also runs
  through it at desktop width, and `shortcut_equal` is true only when the count, the first
  cards (the same set; the same order for sort and pages) and the state read back match the
  click's. A shortcut that is not equal while every click run passed is dropped from
  `adapter.json` by the kit itself (the tool ships proven by clicking).
- **A tool that may change something** (a guarded template's reserved requests, or a
  custom REVERSIBLE tool with its `undo`): the **two-phase proof**. A DRY run first, with
  every non-GET aborted and judged by sitekit (a NEVER signal, personal data, a reserved or
  multiplexed endpoint for a custom tool, a cross-origin request): a failing dry run never
  goes live. When the undo's control is already there (its preconditions hold on the fresh
  page), the undo's dry run comes before any live run too. Then the LIVE run, with only the
  dry run's requests let through (anything new is aborted and fails), which must change its
  effect (`effect`, else its read-back; the page's cart count too where it reads one). An
  add to cart is proven, in this order, by its cart count rising (a count not shown before
  the first add is 0; one drawn late is read once the page is 3 s old) or, with no count to
  read at all, by its own 2xx answer naming the cart line (`run.applied_by: "response"`,
  `run.cart`); a 4xx or an answer naming no line fails. A tool that edits a cart line
  (`update_cart_line`, `remove_cart_line`) is proven on a cart the kit first gives one line,
  in its own browser session: the proven `add_to_cart` run on its item sample, only the add
  requests its proof sent let through (`run.cart_seed`; never the tool's request). With no
  proven add or no item sample it runs on the empty cart and its row says why. A
  tool with an undo then runs again (retry-safe: refused by its idempotence guard, or no
  further change), is undone (its dry run, then live, by `undo_of`) and its effect is read
  again after a reload, which must equal the state before: an undo only the page shows does
  not pass. A pair (two tools that undo each other) is proved together, from the one whose
  preconditions hold, and the kit leaves the site as it was; a change it could not undo is
  raised in the summary ("the kit left ... on the site"). Each row carries its
  `reversibility` record and `run.phases` (dry, live, undo), and the request proofs carry
  `phase` and `proven` (what the live runs sent).

Rows go to `tool_results` (`via` click | shortcut, `readback_ok`, `evidence` before / after
/ changed, `run.detail`, `run.non_get_requests` or `run.phases`,
`run.background_requests`), the request proofs to `request_proofs` at `$.tools[i]` (built
from the rows that stand by `result_cache.py`), and the component states to
`component_reads`. A tool is proven by `validate_bundle.py`'s own rule (sitekit
`tool_proof_issues`): every run on its current key passed, a passing click run at each
width, two values of each enum, an equal shortcut, and for a custom tool with an undo a
passing reversibility record. An unproven tool fails the run (named in the summary): fix it
or remove it; only proven tools ship.

A click proves itself on what it names. A click target that finds a region (a section,
panel, list or other element holding controls) and not a control is refused before it is
pressed. A tool that selects or opens a named thing (a tab, option, accordion, switcher)
needs an effect on it (its state, the text shown, the address, a dialog): a scroll or
layout change alone fails, and so does a selection state it reads back of the clicked
control that is not on. A read-back of the clicked control's text must name that control's
label (a read-back that names another control fails).

A tool is **flaky** when, on its current definition, it passed in some run and 2 of 3 tries
in a row failed: rerunning it until one run passes proves nothing. It is not proven, the
kit does not rerun it by itself, and `finalize.py` holds it for a person (`### Needs a
person`) unless its definition changes (a new definition is tested afresh). A tool that
passed and has not failed since keeps its proof; one failure never makes it flaky.

### The result cache (`checks/action-results.json`)

Each target's current key and status (`passed`, `failed`, `not_testable`, `not_run`) and its
history of tries (each run's own outcome). Keys (sitekit's): a tool's runs by
`tools.tool_cache_key` (its definition without its wording, its template and undo, every
component it names and those the page's reads name, their `match` and `reads`,
`navigation`, `dialog_roots`, the overlays, the executor and the run's args), a component's
states by `tools.component_read_key`, a page-map entry by `tools.page_map_key`, the reads
by `result_cache.reads_cache_key`. So editing one facet's locator re-proves only the tools
that use it, the listing card every tool there and the reads, a `navigation` edit or a new
executor everything.

- **Never remove a passing tool** to save time or pages (there is no page ceiling; the
  budget is the limit). Give up only one that fails, with its confirmed root cause.
  `finalize.py` compares every tool that passed in a cached run with the shipped
  adapter.json and writes `### Removed after passing` into `## Known weaknesses` for each
  one that is gone while its latest try passed. Never edit or delete
  `checks/action-results.json`.
- **Never drop a drafted tool untested.** Every tool `components.py adopt` copies is in
  `checks/drafted-tools.json`. `finalize.py` writes `### Removed untested` for each one gone
  with no kit run on it, or dropped by hand after fewer than 3 fix rounds while its failure
  names a `next:` step; R17 fails a non-empty list. Apply the `next:` step and rerun, or give
  it up with its confirmed root cause (`prune --rca`): such a tool is never listed there.

Not testable (robots.txt): a row whose page robots.txt keeps our reader from has `"ok":
false, "code": "not_testable_robots"`, the detail `not testable: robots.txt keeps our reader
off <path> (Disallow: <rule>)` and `evidence.robots.line`: neither a pass nor a failure,
named in the run's output and in report.md's `### Action results`. With the customer's
`reader_override_robots` grant those pages are read and tested normally. In report.md never
call such a row failed or "not tried": the validation rejects a statement that contradicts
`checks/adapter-test.json`.
The cart page is declared even then (its path keeps it LOOK-only for the snippet): its row is
not testable, the run names the cart page not readable by robots.txt (the log's `cart_page`, a note, and a
line under `### Action results`), and `add_to_cart` is proven without it, by its own request
and the cart count.

Options: `--origin URL` (test another origin than `adapter.site.origins[0]`),
`--only TARGETS`, `--max-items N`, `--max-listings N`, `--baseline-ms N`, `--log FILE`
(default `$TMPDIR/adapter-checks-log.json`: every load, skip, blocked request and failure
detail, kept outside the bundle).

## A targeted refresh (`checks/focus.json`)

When the first message has `focus`, the playbook's `focus.py carry` copies the previous
version into the outputs and writes `checks/focus.json` (the focused targets, the feedback,
the previous adapter.json's sha256, every carried file's sha256). Then:

- `run_adapter_checks.mjs --only <the focused targets>` proves them again; a plain run then
  proves whatever the fixes changed. Every carried row stands while its key is its
  target's current key, like any other.
- `finalize.py` scores the adapter check from the rows that stand, as always, and writes
  `### Targeted refresh` into `## Summary`.
- `validate_bundle.py` fails `focus_run_scope` when a carried knowledge file
  (`knowledge/`, `facts.jsonl`, `questions.json`) changed or went.
- `coverage.py` and `check_facts.py` are not run: their previous reports are carried.

## Fix rounds

At most 3 fix rounds per failing check (sitekit `CHECK_FIX_ROUNDS_MAX`). A round is: read the
report and the log, change the bundle (never a script), rerun that check (the adapter
check: `run_adapter_checks.mjs`, which proves only what changed). After the third
failed round stop fixing it: describe it under "Known weaknesses" in `report.md` and go on;
`finalize.py` marks the bundle `partial`. Do not spend more time or pages on it. A site
tool whose root cause is confirmed with no workaround needs no more rounds: give it up then,
with its record (above).

## Finalize

Write `manifest.json` early (validate checks it) with `schema_version`, `site`, `run_id`,
`platform`, `compiled_at`, `conflicts` and `network`; finalize fills `checks`, `coverage`
and `status` and sets `compiled_at` to the compile time, so until then use valid placeholders: `"status": "partial"`, each of the five
checks `{"status": "skipped", "passed": 0, "failed": 0}`, `"coverage": {"questions": 0,
"l1_or_live_pct": 0, "one_lookup_pct": 0, "unanswered": []}`, `"cost": {"list_cost_cents":
null}`. Write `report.md` with every section the playbook's P8 lists. Then run `finalize.py` once, last. It
ends P8 and refuses (exit 1, no bundle) a phase log `phase.py` did not write or one with a
phase missing; it writes a `### Counts` block into `## Known weaknesses` of `report.md`
from the files (facts, questions, pages inventoried / fetched / rendered per phase against
the caps, L1 tokens, L2 topics, page types, components, site tools), and a `### Blocked hosts` block from
`manifest.network.blocked_hosts` (the site's own hosts and third-party hosts apart), both
replaced on every run, so never write counts or blocked hosts by hand; likewise an
`### Action results` table (every page-map entry's navigate proof from
`checks/adapter-test.json` alone: pass, fail, not testable (robots.txt) with its robots
line, not run; and the summary's counts) followed by a `### Site tools` table (every
shipped tool by its id and title, guarded templates and custom ones alike: proven or not
on the definition shipped, its runs at desktop and phone width, its shortcut) at the end
of `## How each action is wired`. Write no action results or
counts of your own: a hand-written statement that contradicts the file fails validation
(`report_action_contradiction`). With `settings.json` it writes a `### Widget settings` table (what was chosen and why, from
`checks/settings-pick.json`, and the note when both bottom corners are busy) at the end of
`## What we found`. It puts the customer's `reader_override_robots` grant into manifest.json exactly as
the first message gave it (`$VQ_WORK/input.json`), and removes one the message did not give. It
sets `status` (`ready_for_review` only when every check passes, the adapter check
including that the latest full adapter run tested this very adapter.json), checks that the brain's
pack compiles from the bundle, and writes `bundle.tar.gz` and `bundle.sha256`. Do not edit
any file after it; if you must, run it again. After it nothing is fetched or rendered: the
kit's live checks are refused until a revision round (`phase.py revise grader|self`) reopens a
phase.
