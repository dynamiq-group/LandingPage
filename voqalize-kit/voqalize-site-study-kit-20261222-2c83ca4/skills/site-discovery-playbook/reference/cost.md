# Cost discipline: no page count, only the budget and the time cap

The session has a hard DOLLAR budget, and you cannot see how much of it is spent. What you
can control is how many model turns you take, how much text each tool result puts into your
context, and how many pages you fetch or render. Context is the cost: every byte a tool
prints is read again on every later turn (a rendered page costs about $0.03; tokens
dominate). A complete bundle for a large site should cost a few dollars, not tens.

## Loads

A **page** is one top-level load of a site URL (`scripts/page_budget.py`): a plain GET, or
one main-frame navigation in Chromium (an action's navigation in the test kit counts too;
redirects inside it, route changes, sub-resources and screenshots do not).

- **There is no page count to stay under.** The run's hard limits are its dollar budget and
  its time cap. Every load goes through the load wrapper (`phase.py load`, which `pages.py`,
  `probe.py`, `check_facts.py` and the test kit use): it is paced, logged in the open phase
  (`checks/pages.jsonl`, the cost per phase) and refused only when no phase is open or the
  bundle is finalized.
- **A targeted refresh** (the first message's `focus`) has a much lower session budget (the
  control plane's): it re-checks only the focused actions and reuses everything else, so
  P3-P5 are skipped.
- **Pacing**: the helpers load site pages at least 1 s apart.
- **Rate limits** (`blocked.md`): when the site answers 429 or 503 the helpers wait what its
  `Retry-After` asks (at most 120 s a wait) or back off in steps of 4, 8, 16, 32, 64 s (each
  jittered to between half and all of it), then try again; an origin still refusing after 5
  backed-off retries in a row (or past 10 min waited in all) is stopped for the run as
  `rate_limited`, and the bundle is `partial`.
- **Every page goes through the helpers** (robots.txt, the refused paths, the pacing, the
  log). The eval stops a run that loads site pages any other way.

| Phase | Minutes | What it reads |
|---|---|---|
| P0 Setup | 5 | `setup.sh` only; package downloads are not site requests |
| P1 Reachability | 5 | per origin: 1 Chromium load of `/` (a browser check waited for, at most 15 s) and 1 plain GET |
| P2 Protocols | 10 | `probe.py` only: fixed probes, every sitemap file (a safety bound of 200), JSON-LD on 3 pages |
| P3 Inventory | 20 | the page types' samples rendered with the inspector (private pages logged out and read-only), one-off pages |
| P4 Questions | 5 | reuse pages already read; render only a page type you have not seen |
| P5 Knowledge | 30 | policy, FAQ, help, about, contact pages; ≤ 5 PDFs, first 20 pages each |
| P6 Adapter | 15 | DOM inspection for locators on the sample pages |
| P7 Checks | 25 | the test kit's runs and fact checks; a tool is fixed or given up with its confirmed root cause |
| P8 Report | 5 | `report.md`, `finalize.py` |

Total: 120 min. Past it, stop exploring, go to P8 and finish as `partial`, so the first
`finalize.py` lands well before 140 min: the grader looks, and a revision round starts, only
before 140 min of run time (later the finalized bundle ships as it is), and the control plane
interrupts at 180 min. Screenshots are taken only by the test kit.

A revision round (`phase.py revise grader|self`, refused past 140 min) logs into the same run.
Inside it, finish each fix with P8 and `finalize.py` at once, then `start` the next phase it
redoes: an interrupt at 180 min stores the last finalized bundle, never the work since. With no phase open
nothing is fetched or rendered, and after `finalize.py` has ended P8 nothing is, except inside
a revision round.

## Rules

1. **Published first, rendered last.** Read what the site publishes for agents and crawlers
   (UCP, store MCP, llms.txt, the store API, sitemaps, JSON-LD) before any page.
   `probe.py` does all of P2 in one command.
2. **Chromium only for the sample pages each page type needs**: one or two per page type to
   learn its structure in P3/P6, plus the test kit's samples in P7. Never render a page only
   to read text that a plain GET returns.
3. **Sample, never crawl.** Inventory comes from sitemaps and published lists, read
   without fetching each URL (`probe.py` reads every sitemap file and parses ≤ 5,000 URLs,
   shared fairly across the files; it keeps ≤ 500: the home page's navigation, hub pages and
   shallow pages first, then a spread across URL patterns). On a large
   site pick the samples from `$VQ_WORK/probe/inventory.json`; do not walk categories page by
   page. Items are read live by the brain, so the bundle never needs every item.
4. **Keep tool output small.** Never `cat` an HTML page, a sitemap or a JSON answer into the
   conversation. Fetch to a file, then extract with a short script (`python3 - <<'EOF'`,
   `grep -o`, `jq`, `head -c 2000`) and print only what you need, at most ~4 KB per call.
   Batch: one script that reads ten pages beats ten tool calls.
5. **Write as you go.** Files on disk survive a budget stop; your context does not.
   `probe.py` writes a checkpoint `manifest.json` (status `partial`) and `report.md` after
   P2; update `report.md` at the end of each later phase so a stopped run still leaves a
   correct partial bundle.
6. **At most 3 fix rounds per failing check** in P7. A round = edit, rerun that check and
   the ones after it. After the third failed round, mark it failed, set status `partial`,
   go to P8. A site tool needs no more runs once its root cause is confirmed and no
   workaround works: give it up then with its root cause recorded (`components.py prune
   --rca`), never by rerunning it until the rounds run out.
7. **Do not re-read.** Keep what you learned in `$VQ_WORK/notes.md` (short) rather than
   fetching a page again. Re-run a script only after changing its input.
8. **Blocked is cheap.** A blocked site ends in P1 with the blocked bundle: one GET, one
   Chromium load, one retry, `finalize.py`, stop (`blocked.md`).

## Markers the eval reads

Mark every phase, also when stopping early or blocked:

```bash
python3 "$VQ_SKILLS/site-discovery-playbook/scripts/phase.py" start P3
# ... the phase ...
python3 "$VQ_SKILLS/site-discovery-playbook/scripts/phase.py" end P3 --pages-inventoried 480
```

Each mark appends one line to `checks/phase-log.jsonl`
(`{"phase": "P3", "event": "start"|"end", "at": "...Z"}`, the format `eval/README.md` defines)
and prints the same object as a `VQ_PHASE {...}` line. Every end line carries the phase's
`pages_fetched` (plain GETs) and `pages_rendered` (Chromium pages) from the counters; P3's
also `pages_inventoried` (URLs listed from sitemaps and llms.txt, the one count you
give). The grader checks that every load went through the wrappers (the plan is not graded), and `finalize.py` writes them into
`report.md` (`### Counts`). `setup.sh` marks P0, `probe.py` marks P1 and P2, `finalize.py`
ends P8. `phase.py` refuses a mark out of order and `finalize.py` refuses a log that is
malformed or incomplete, so every phase is marked. The eval attributes model tokens, tool
calls, minutes and dollars to each phase from these marks (the requests just before a
start, which decide to run it, count in that phase).
