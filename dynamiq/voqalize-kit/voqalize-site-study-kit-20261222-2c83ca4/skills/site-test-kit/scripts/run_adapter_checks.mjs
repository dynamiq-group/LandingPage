#!/usr/bin/env node
// P7 check 4: the adapter works on the live site, run by the real executor
// -> checks/adapter-test.json (spec §4.2.6, §5.8) + checks/screenshots/*.png.
//
//   node run_adapter_checks.mjs [BUNDLE] [--origin URL] [--max-items N] [--max-listings N]
//                               [--only TARGET[,TARGET...]] [--baseline-ms N] [--log FILE]
//                               [--workers N] [--headed]
//
// Every proof is a TARGET with a key (result_cache.py `plan`, sitekit's own keys; the kit
// computes none): `tool:<id>` (a site tool), `component:<page_type>.<id>` (a component's
// states), `page:<id>` / `listing:<id>` (a page-map entry, opened by the executor's own
// navigate command) and `reads` (the page-type matches, the item and listing reads and
// `open_item` from a listing card). A run proves every target with no passing row on its
// current key and leaves the rest as they stand (Suta v14 F5: a re-run reuses proven rows,
// whatever run made them). Nothing to prove: it loads nothing and says so.
//
//   --only   prove these targets again, whatever they hold now.
//   --workers  how many units run at once (default: KIT_WORKERS_DEFAULT, or $VQ_KIT_WORKERS),
//            never more than the machine holds (its cgroup memory and CPUs; see Units).
//   --baseline-ms  the idle window of a page's baseline (default 5000, or $VQ_BASELINE_MS):
//            the page is watched with no interaction and what it sends on its own is its
//            baseline (W7, below). Taken only when a proof counted a non-GET request, once
//            per page, and reused without waiting (K3).
//
// Every run MERGES into checks/adapter-test.json (never a side file): its rows replace the
// rows of the same check (a tool with the same arguments, page type, width and way; a
// page-map entry; the reads), an earlier row stands while its key is its target's current
// key, and a kit error never replaces an earlier real row. Each row says which run made it
// (`run`: id r1, r2, ..., time, loads, the sha256 of adapter.json it ran on). The summary
// is over the merged rows. checks/action-results.json keeps each target's key, status and
// history (finalize.py reads it for "removed after passing").
//
// BUNDLE defaults to $VQ_BUNDLE, $VQ_OUTPUTS or /mnt/session/outputs. Needs Node's `playwright` package
// with its Chromium (the playbook's setup.sh installs it; found from the working directory,
// $VQ_NODE_MODULES, $NODE_PATH or the global npm root) and the sitekit wheel.
//
// What runs in each page is the snippet's own code, built by build.sh: lib/executor.js
// (window.voqalizeExecutor, the same executor as site.js) and lib/watcher.js
// (window.voqalizeWatcher: page-type matching and the PageViewed / ItemViewed /
// ListingViewed / DialogOpened reads the brain gets).
//
// What it proves:
//   1. reads: every sample URL in discovery.json page_inventory.types matches its type (up
//      to N per type) and up to 5 one-off pages match none of them; on a page type with
//      `reads.item`, the item reads (>= ADAPTER_ITEM_READ_MIN_PCT % in full over at least 10
//      item pages, or every one listed); with `reads.listing`, >= 1 card with text and a
//      ref, and `open_item` from the first card lands on an item page;
//   2. page map: every `adapter.pages` and `adapter.listings` entry opened by the executor's
//      navigate command (open_page / open_listing; the cart page through its own guard)
//      lands on its path; it starts on the home sample, except the entry that IS that page
//      (opening the page you are on moves nothing): it starts on another page of the site
//      (never a cart or checkout page, which the executor leaves only with confirmed_leave),
//      and with none, or when that navigate does not stand, a direct load of it that a page
//      view follows on its own path is its proof (`evidence.proof: "direct_load"`);
//   3. component reads: each declared state of a component, read once on the first sample
//      page of its type it is on (test run 2, #6: a section only some pages carry);
//   4. site tools (CURRENT RULES 21, 23): every tool by its steps through the executor's
//      runSiteTool on a sample page of each type it is available on (for a tool with
//      `when.requires`, the first sample where the page reports it works, `sampleFor`;
//      `run.sample` names it), at desktop width and on
//      a listing at phone width too (Call 5 A); a tool on a control seen only at phone width
//      at phone width only (390x844, touch), its shortcut there too; once per test-arg set
//      (C1), each on a fresh load. ONE path for every tool:
//      - a LOOK or NAVIGATE tool sends nothing dangerous (sitekit danger.request_dangers,
//        the executor tripwire's own classification: a dangerous request is aborted and
//        fails it; anything else goes through, as live, and is recorded); on a
//        page with a listing read it must show at least one result card (Suta v14 F2: a
//        spinner with no products is not a pass); a tool with a URL shortcut also runs
//        through it, which must equal the click (count, cards, applied state) or is dropped
//        from adapter.json (W8-B'). A one-way control (a custom tool with no undo: owner
//        decision 0, no undo is needed to try a control) is such a tool: a pop-up or tab
//        it opens is followed and recorded (`run.opened`, then closed), and a page it opens
//        in the same tab too; one drafted with `ends` "same_page" that opened another page
//        of the site has its `ends` set to "navigates" in adapter.json (the next run proves it);
//      - a tool that may change something (a guarded template's reserved requests, a custom
//        REVERSIBLE tool: sitekit lint.request_proofs `reversible`) takes the two-phase
//        proof (UNIFY §7.4): a DRY run with every non-GET aborted and judged by sitekit
//        (kit_rules.py: danger.request_dangers, a reserved or multiplexed request outside
//        its template, personal data, checkout, payment, login, opt-ins) before anything
//        reaches the site; when its undo's control is already there (a paired undo tool
//        whose preconditions hold), the undo's dry run too, BEFORE the forward live run;
//        then the LIVE run with only the dry run's requests let through (anything new is
//        aborted and fails), which must change its effect; a tool with an undo is then run
//        again (retry-safe: refused by its idempotence guard or no further change), undone
//        (its own dry run first unless done already, then live, by `undo_of`) and its effect
//        read again after a reload, which must equal the state before (a client-only undo
//        does not pass; the effect includes the page's cart count where it reads one). A
//        failed undo is tried once more; a change still left is raised in the log and the
//        summary ("the kit left ... on the site"). The row carries the reversibility record
//        and the dry / live / undo request proofs (`proven`: what the live runs sent);
//      - a `submit_form` tool (CONFIRMED: live only after the visitor's confirmed read-back)
//        is proven WITHOUT SENDING (runSubmit): the fill_form tool that fills its form runs
//        with every non-GET aborted, then the submit runs with `confirmed` and the fill's
//        confirmation id while every send is stopped (non-GETs, page loads, a form's action,
//        GETs with a query); the executor must first refuse a submit after a field changed
//        and one with a stale id; it passes when the confirmed run answered ok, the form's
//        own submit event fired and that form's send (to its action, or same-site by its
//        script) was stopped. With the first message's `test_identity` (owner decision 0,
//        result_cache.py `send_args`) the study really sends it: after those refusals, a
//        fresh load, a fill with the marked identity, and only the form's own request to its
//        action let through when sitekit judges it as a confirmed submit's (kit_rules.py
//        `send`); the site's answer is the proof (`run.form_sent`). A contact detail the
//        identity lacks takes a clearly fake test value (fix.md Part 3 decision 10: a phone
//        shaped to the input's own pattern, placeholder and maxlength, kit_rules.py
//        `test_phone`; `run.form_sent.fake_fields` names them, never a value). Without one
//        (or a required field no valid test value exists for, or a generated value the
//        browser's own checks refuse) the kit never sends a real form (`run.send_skipped`).
//      - a tool that edits a cart line (result_cache.py `needs_cart_line`: update_cart_line,
//        remove_cart_line, or a tool naming a `cart_lines` component) is proven on a cart
//        the kit SEEDED with one line first (`seedCartLine`; Adagio 2026-11-12: a fresh
//        context's cart is empty and its line controls are not drawn). The seed is the kit's
//        own setup, in this unit's own browser context (never a visitor's cart): the
//        `add_to_cart` tool, run by the executor on its first item sample, with only the add
//        requests its passing live proof sent let through (any other non-GET aborted). It is
//        never the proven tool's request, never the page's background and never a row; the
//        row carries `run.cart_seed`. Those units run after every other unit, so an add
//        proven in this run seeds them. With no add_to_cart tool, no item sample or no
//        passing add proof, the proof runs on the empty cart as before and its row says why.
//      Rows are keyed by sitekit's tool_cache_key and proven only by sitekit's own
//      tool_proof_issues (result_cache.py tool-issues): an unproven tool fails the run.
//   A screenshot after each navigate proof (<= 40, <= 500 KB each, sitekit limits).
//
// Units: the run's work is split into units (the home load, the reads, each page-map entry,
// each page type's component reads, each site tool with its undo partner), each in a fresh
// browser context of one Chromium (its own cookies, cart and storage), a few at once. How
// many is what the machine allows: its free memory (cgroup memory.max / memory.current,
// else the host's) less AGENT_RESERVE_MB for the agent and BROWSER_MB, at WORKER_MB a unit,
// at most one per CPU (cgroup cpu.max, else the host's) that other work leaves free (its
// CPU pressure, else the load average), and no more than
// KIT_WORKERS_DEFAULT unless asked; the line `kit workers: ...` says what it chose and why.
// A unit starts only while the memory free still has room for it; a unit whose page
// crashed runs again with one unit fewer at once, and a second crash leaves its failed rows
// as kit errors. The component reads and the site tools wait for this run's reads (they
// run on the samples the reads matched). Rows, the log and the files are merged in unit
// order, never in the order units finished, so the report is the same however they ran.
//
// Loads: every main-frame navigation to the site is one render (page_budget.py's
// definition), paced at least MIN_LOAD_INTERVAL_S apart across the whole run (every unit
// takes the next free slot; a 429/503 backoff holds every unit off that origin) and logged after the run in the
// open phase (`phase.py load render --n N`, checks/pages.jsonl). There is no render budget:
// a run loads what its proofs need. The run asks the playbook's load wrapper first
// (`phase.py gate`): after finalize (P8 ended) it refuses to start (exit 2) and the last
// report stands; with no phase open it runs, uncounted, with a warning.
// Rate limits (CURRENT RULES 20, page_budget.RateLimiter through `phase.py rate-limit`): a
// page that answers 429 or 503 is waited for and loaded again; an origin still refusing
// after the backoff is stopped for the run (rate_limited, in checks/rate-limit.json): its
// rows say "skipped: origin rate-limited", neither passed nor failed, and never replace an
// earlier real row (W6-D). Chromium keys only (`<origin>#chromium`, W6-A).
//
// Not testable: a row whose page robots.txt keeps our reader from has code
// not_testable_robots with the robots.txt line: neither a pass nor a failure. With the
// customer's reader_override_robots grant the page is tested. Not run (kit error): a row the
// kit itself could not run (kit_common.py KIT_ERROR_PREFIX / KIT_ERROR_PATTERN): neither a
// pass nor a failure; rerun it, never remove it. The same kit error on the rerun (the
// FAILED_TRIES_TO_REMOVE-th try in a row on that key) is the site's own: its row fails
// (kit_common.mark_lasting, through result_cache.py lasting) and names a person.
//
// Safety: no URL the executor's own refusedUrl() refuses (checkout, payment, account
// changes, cart changes outside the cart's own templates) or a private page is opened,
// before each load and for every main-frame navigation (discovery reads may open a private
// page logged out, read-only: CURRENT RULES 7); no sample page (a page-type read, the
// page a tool or a component is proven on) is a refused checkout or payment path, a checkout,
// login or account page or one the site's own refusals list (kit_rules.py `never_sample`, the
// playbook's read_rules.never_sample; test run 2, #12); a sample whose served HTML takes a
// payment (`payment_page`: judged by what it does, never by a word in its URL) is sampled
// and its form proven like any form (owner 2026-11-10: payment-page forms follow the form
// rule), its send never made, and no payment provider's page is loaded in any frame
// (`payment_host`); every request other than GET / HEAD /
// OPTIONS is aborted while reading and in a dry run or a submit proof; a LOOK or NAVIGATE
// tool's run lets through what is not dangerous (as the executor does live); a live run only
// the requests the tool's own dry run sent and sitekit allowed; robots.txt holds for this
// reader too (probe.py's saved copy per origin).
//
// Background requests (DECISIONS W7, 2026-10-19; owner decision 8, 2026-11-09: only what the
// tool's own steps produce counts): a request a proof saw is not the tool's (written to
// checks/kit-background-requests.json and the row's evidence) when sitekit's rule says so
// (kit_rules.py, `danger.page_own_reason`, the rule the live tripwire applies too): a
// method + host + path of the page's idle baseline, a ping, a third party's request
// (another registrable domain or a Shopify app proxy: pixels, analytics, maps, chat, apps),
// or telemetry on the site's own origin by its path's shape, any platform (a /.well-known/
// endpoint such as Shopify's monorail, /api/collect; known with no baseline: a page may
// send it only after an action succeeds, Adagio 2026-11-12; never a cart, checkout,
// account, discount, localization or form request),
// whatever it carries or wherever it goes (a credential, the visitor's details, a cart,
// order or booking path); and every request the next page makes after a navigation
// commits (`new_page`). A page load is always the tool's. A dangerous request of the
// page's own is still stopped, never counted.
// The baseline learns the page's rhythm: past --baseline-ms it keeps watching (up to
// BASELINE_LEARN_MAX_MS, $VQ_BASELINE_LEARN_MS) for each request the proof counted (any
// of them may be one the page sends on its own). The baseline is lazy (K3): a proof that sent nothing never waits; a proof that counted a
// non-GET has its page loaded again and watched idle once (per page, reused), then is
// judged again. What a baseline saw that is not dangerous (`danger.background_problem`) is
// recorded into its page type's `background_requests` in adapter.json (a hint for the
// executor) and given to the executor in this run's pages at once.
//
// Exit 0 when the summary status is pass, 1 when it is fail, 2 on a setup error or a
// refusal. The log (default $TMPDIR/adapter-checks-log.json, outside the bundle) lists every
// load, skip, blocked request and failure detail for the fix round.

import { execFileSync, spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { mkdir, readFile, readdir, rm, writeFile } from "node:fs/promises";
import { createRequire } from "node:module";
import { availableParallelism, cpus, freemem, homedir, loadavg, tmpdir, totalmem } from "node:os";
import { delimiter, dirname, join, resolve } from "node:path";
import { createInterface } from "node:readline";
import { fileURLToPath, pathToFileURL } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));

// W7: how long a page is watched idle for its baseline (--baseline-ms, $VQ_BASELINE_MS).
const BASELINE_MS_DEFAULT = 5_000;
const BASELINE_MS_MAX = 60_000;
// How long a baseline keeps watching for a request a proof counted that the page has not
// yet sent idle (TARGETGRID problem 14: telemetry every 20-30 s, GTD needed 30 s by hand).
// $VQ_BASELINE_LEARN_MS sets it (0 to 60000; tests use a short one).
const BASELINE_LEARN_MAX_MS = process.env.VQ_BASELINE_LEARN_MS ? baselineMs(process.env.VQ_BASELINE_LEARN_MS, "VQ_BASELINE_LEARN_MS") : 30_000;
const BACKGROUND_FILE = "kit-background-requests.json";
// The runs checks/kit-background-requests.json keeps (the latest last).
const BACKGROUND_RUNS_KEPT = 10;
function baselineMs(value, name) {
  const n = Number(value);
  if (!Number.isInteger(n) || n < 0 || n > BASELINE_MS_MAX) throw new Error(`${name} needs a whole number of ms from 0 to ${BASELINE_MS_MAX}`);
  return n;
}

const KIT = resolve(here, "..");
const LIB = join(KIT, "lib");
const HARNESS_ORIGIN = "https://harness.test-kit.invalid";
// The guard page: the executor alone on a stand-in origin, for refusedUrl().
const GUARD_HTML = '<!doctype html><html><head><meta charset="utf-8"><title>guard</title><script src="executor.js"></script></head><body></body></html>';
const CACHE_FILE = "checks/action-results.json";
const LOAD_TIMEOUT_MS = 45_000;
// Browser-check interstitials (Cloudflare's "Just a moment...", the other vendors' JS checks):
// the same signals and bounded wait as the playbook's challenge.py SIGNALS (a test pins this
// line equal to it). Every page load waits one out in the same page, never clicking anything;
// a page still showing one after the wait is a blocked load (skipped, reported).
const CHALLENGE = {"markers": ["cf-chl", "_cf_chl_opt", "challenge-platform", "/_sec/cp_challenge", "bm-verify", "px-captcha", "captcha-delivery", "_incapsula_resource", "awswaf"], "titles": ["just a moment", "attention required", "please wait", "one moment"], "statuses": [401, 403, 429, 503], "visible_max_chars": 300, "wait_s": 15.0, "poll_ms": 500};
const EVENT_GRACE_MS = 8_000;
// How long a run that left its page waits for the next page's own view (a slow server).
const NEXT_PAGE_WAIT_MS = 30_000;
const ACTION_TIMEOUT_MS = 60_000;
const VIEWPORT = { width: 1280, height: 900 };
const PHONE = { width: 390, height: 844 };
const PHONE_TOUCH_POINTS = 5; // a phone run is a touch screen too (pointer: coarse, hover: none)
const SHOT_CLIPS = [null, { x: 0, y: 0, width: 960, height: 640 }, { x: 0, y: 0, width: 640, height: 420 }];
const ONE_OFF_SAMPLES = 5;
// How many of a page type's samples are tried, in order, for the one a tool's required
// components (or a component) are on (test run 2, #6): a section only some pages of the
// type carry is proven where it is; the rest of the type's samples are not loaded.
const SAMPLE_CHOICE_MAX = 5;
// The item-read minimum: the fewest item pages on which the ADAPTER_ITEM_READ_MIN_PCT
// (90 %) rule still tolerates one failed read, i.e. ceil(100 / (100 - 90)) = 10 (fewer
// when the inventory lists fewer item samples).
const ITEM_READS_REQUIRED = 10;
// The sort and paging templates keep the card order; the rest compare the set of cards.
const ORDERED = new Set(["sort_listing", "go_to_page", "next_page", "prev_page"]);
/** Page kinds the executor leaves only with the visitor's OK (steps.ts leaveProblem, confirmed_leave). */
const LEAVE_GUARDED_KINDS = new Set(["cart", "checkout"]);
const READS = "reads";
// Summary failures finalize.py works out again from the rows that stand (the page map's,
// kit_common.action_outcomes; the site tools', tool_issues; request proofs, validate).
const RECOMPUTED_FAILURE = /^(not run: kit error|page-map entries never opened|site tools not proven|request proofs failed)/;
// The steps a run's renders are counted by, in the order the summary names them.
const STEP_ORDER = ["home", "reads", "page map", "component reads", "site tools"];
// How many units run at once (one browser, a context each): what the machine the run is on
// can hold. A unit costs about WORKER_MB (a context with a heavy store page: its renderer,
// images and scripts; a local fixture shop's context measured ~35 MB PSS, a real store's
// renderer often ten times that), Chromium itself and the kit's helpers BROWSER_MB (Chromium
// alone measured ~65 MB), and the agent's own work (its bash and Python, the next tool call)
// keeps AGENT_RESERVE_MB free. At most one unit per CPU that other work leaves free
// (cpuBusy), and KIT_WORKERS_DEFAULT unless --workers / $VQ_KIT_WORKERS asks for another
// number (never more than the machine allows).
const KIT_WORKERS_DEFAULT = 4;
const WORKER_MB = 400;
const BROWSER_MB = 300;
const AGENT_RESERVE_MB = 1024;

// ─── Arguments, inputs, limits ───────────────────────────────────────────────

function parseArgs(argv) {
  const opts = { bundle: null, origin: null, maxItems: null, maxListings: null, log: null, headed: false, only: null, baselineMs: null, workers: null };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    const next = () => {
      if (i + 1 >= argv.length) throw new Error(`${a} needs a value`);
      return argv[++i];
    };
    if (a === "--origin") opts.origin = next();
    else if (a === "--max-items") opts.maxItems = Number(next());
    else if (a === "--max-listings") opts.maxListings = Number(next());
    else if (a === "--log") opts.log = next();
    else if (a === "--baseline-ms") opts.baselineMs = baselineMs(next(), a);
    else if (a === "--workers") opts.workers = workerAsk(next(), a);
    else if (a === "--only") {
      opts.only = next().split(",").map((x) => x.trim()).filter(Boolean);
      if (!opts.only.length) throw new Error("--only needs one or more targets");
    } else if (a === "--headed") opts.headed = true;
    else if (a === "-h" || a === "--help") opts.help = true;
    else if (a.startsWith("--")) throw new Error(`unknown option ${a}`);
    else if (opts.bundle === null) opts.bundle = a;
    else throw new Error(`unexpected argument ${a}`);
  }
  opts.bundle = resolve(
    opts.bundle ?? process.env.VQ_BUNDLE ?? (process.env.VQ_OUTPUTS || "/mnt/session/outputs"),
  );
  opts.log ??= join(tmpdir(), "adapter-checks-log.json");
  opts.baselineMs ??= process.env.VQ_BASELINE_MS ? baselineMs(process.env.VQ_BASELINE_MS, "VQ_BASELINE_MS") : BASELINE_MS_DEFAULT;
  opts.workers ??= process.env.VQ_KIT_WORKERS ? workerAsk(process.env.VQ_KIT_WORKERS, "VQ_KIT_WORKERS") : null;
  return opts;
}

function workerAsk(value, name) {
  const n = Number(value);
  if (!Number.isInteger(n) || n < 1) throw new Error(`${name} needs a whole number of units at once, 1 or more`);
  return n;
}

// ─── The machine: memory and CPUs (the cgroup's, else the host's) ────────────

/** This process's cgroup v2 directory, or null. */
function cgroupDir() {
  try {
    const line = readFileSync("/proc/self/cgroup", "utf8").split("\n").find((l) => l.startsWith("0::"));
    if (!line) return null;
    const dir = join("/sys/fs/cgroup", line.slice(3).trim());
    if (existsSync(join(dir, "memory.max")) || existsSync(join(dir, "cpu.max"))) return dir;
    return existsSync("/sys/fs/cgroup/cgroup.controllers") ? "/sys/fs/cgroup" : null;
  } catch {
    return null;
  }
}
function readNumber(path) {
  try {
    const t = readFileSync(path, "utf8").trim();
    return /^\d+$/.test(t) ? Number(t) : null;
  } catch {
    return null;
  }
}
/** {limitMb, availMb, source}: the memory this run may use and what is free of it now. */
function memoryFacts() {
  const MB = 1024 * 1024;
  const total = totalmem();
  const dir = cgroupDir();
  const capped = (n) => (n !== null && n > 0 && n < total ? n : null);
  const limit =
    capped(dir ? readNumber(join(dir, "memory.max")) : null) ??
    capped(readNumber("/sys/fs/cgroup/memory/memory.limit_in_bytes")) ??
    capped(typeof process.constrainedMemory === "function" ? process.constrainedMemory() : null);
  const used = limit === null ? null : ((dir ? readNumber(join(dir, "memory.current")) : null) ?? readNumber("/sys/fs/cgroup/memory/memory.usage_in_bytes"));
  let avail = typeof process.availableMemory === "function" ? process.availableMemory() : freemem();
  if (limit !== null && used !== null) avail = Math.min(avail, limit - used);
  return { limitMb: Math.round((limit ?? total) / MB), availMb: Math.max(0, Math.round(avail / MB)), source: limit === null ? "host" : "cgroup" };
}
/** {cpus, source}: the CPUs this run may use (the cgroup's quota, else the host's). */
function cpuFacts() {
  const dir = cgroupDir();
  let quota = null;
  try {
    const [q, period] = readFileSync(join(dir ?? "/sys/fs/cgroup", "cpu.max"), "utf8").trim().split(/\s+/);
    if (q !== "max" && Number(period) > 0) quota = Number(q) / Number(period);
  } catch {
    const q = readNumber("/sys/fs/cgroup/cpu/cpu.cfs_quota_us");
    const period = readNumber("/sys/fs/cgroup/cpu/cpu.cfs_period_us");
    if (q !== null && period) quota = q / period;
  }
  const host = typeof availableParallelism === "function" ? availableParallelism() : cpus().length;
  const own = quota !== null && quota > 0 && quota < host;
  const n = own ? quota : host;
  return { cpus: n, source: own ? "cgroup" : "host", busy: Math.min(n, cpuBusy(dir, n)) };
}
/**
 * How many of `n` CPUs other work keeps busy now: the cgroup's CPU pressure (the share of
 * time some task waited for a CPU, last 10 s) where the kernel reports it, else the host's
 * one-minute load average. A machine already running other browsers (a CI runner's other
 * test workers) gets fewer units: oversubscribed, every page and tool times out instead.
 */
function cpuBusy(dir, n) {
  try {
    const m = /some avg10=([\d.]+)/.exec(readFileSync(join(dir ?? "/sys/fs/cgroup", "cpu.pressure"), "utf8"));
    if (dir && m) return (n * Number(m[1])) / 100;
  } catch {
    /* no pressure file: the load average */
  }
  return loadavg()[0] ?? 0;
}
/** The machine's safe maximum of units at once, and the number this run uses (`asked`: --workers / $VQ_KIT_WORKERS). */
function kitWorkers(asked) {
  const mem = memoryFacts();
  const cpu = cpuFacts();
  const byMemory = Math.floor((mem.availMb - AGENT_RESERVE_MB - BROWSER_MB) / WORKER_MB);
  const safeMax = Math.max(1, Math.min(Math.floor(cpu.cpus - cpu.busy), byMemory));
  const workers = Math.max(1, Math.min(asked ?? KIT_WORKERS_DEFAULT, safeMax));
  const line =
    `${workers} at once (safe maximum ${safeMax}: ${mem.availMb} MB free of ${mem.limitMb} MB (${mem.source}), ${Math.round(cpu.cpus * 10) / 10} CPUs (${cpu.source}), ${Math.round(cpu.busy * 10) / 10} busy;` +
    ` ${WORKER_MB} MB a unit, ${BROWSER_MB} MB for Chromium, ${AGENT_RESERVE_MB} MB kept for the agent${asked ? `; asked ${asked}` : ""})`;
  return { workers, safe_max: safeMax, asked: asked ?? null, memory: mem, cpu, worker_mb: WORKER_MB, browser_mb: BROWSER_MB, reserve_mb: AGENT_RESERVE_MB, line };
}
/** Whether one more unit fits in the memory free now (the units running are in its use already). */
function roomForAnotherWorker() {
  return memoryFacts().availMb - AGENT_RESERVE_MB >= WORKER_MB;
}

const python = () => process.env.VQ_PYTHON || "python3";

/** Numbers and the user agent from the installed sitekit (never restated here). */
function sitekitLimits() {
  const names = ["SCHEMA_VERSION", "DISCOVERY_USER_AGENT", "SCREENSHOTS_MAX", "SCREENSHOT_MAX_BYTES", "ADAPTER_ITEM_READ_MIN_PCT", "ADAPTER_SAMPLE_ITEM_PAGES", "ADAPTER_SAMPLE_LISTINGS", "SETTLE_DEFAULT_MS", "BACKGROUND_REQUESTS_MAX", "COMPONENT_LABEL_MAX_CHARS", "TOOL_STATE_LIST_MAX", "TOOL_STATE_KEYS_MAX", "TOOL_EFFECT_READS_MAX", "TOOL_TIMEOUT_MS", "TOOL_PAGE_READY_MS"];
  // NAV_PLATFORM_SCRIPT: the context init script for the navigator.platform a real visitor
  // reports (sitekit limits.nav_platform_init_script, $VQ_NAV_PLATFORM; null keeps Chromium's).
  const code = `import json, os; from sitekit import limits as l; print(json.dumps({**{k: getattr(l, k) for k in ${JSON.stringify(names)}}, "NAV_PLATFORM_SCRIPT": l.nav_platform_init_script(os.environ)}))`;
  try {
    return JSON.parse(execFileSync(python(), ["-c", code], { encoding: "utf8" }));
  } catch (e) {
    throw new Error(`cannot read sitekit limits with ${python()} (run setup.sh): ${String(e.message ?? e).split("\n")[0]}`);
  }
}

/** result_cache.py, which owns every key and the request proofs: `command` with `rows` on stdin. */
function resultCache(command, bundle, rows, extra = []) {
  try {
    return JSON.parse(execFileSync(python(), [join(here, "result_cache.py"), command, bundle, ...extra], {
      encoding: "utf8", input: JSON.stringify({ rows }), env: { ...process.env, PYTHONDONTWRITEBYTECODE: "1" }, maxBuffer: 64 * 1024 * 1024,
    }));  // prettier-ignore
  } catch (e) {
    throw new Error(`result_cache.py ${command} failed (adapter.json must validate first: lint_adapter.py): ${String(e.stderr || e.message || e).trim().split("\n").pop()}`);
  }
}

/** The kit-error definition from kit_common.py (one owner; never restated here). */
function kitErrorDefinition() {
  const code = "import json, sys; sys.path.insert(0, sys.argv[1]); import kit_common as k; print(json.dumps({'prefix': k.KIT_ERROR_PREFIX, 'pattern': k.KIT_ERROR_PATTERN, 'rate_skip': k.RATE_LIMITED_SKIP_PREFIX, 'rate_code': k.RATE_LIMITED_CODE}))";
  try {
    const d = JSON.parse(execFileSync(python(), ["-c", code, here], { encoding: "utf8" }));
    return { prefix: d.prefix, re: new RegExp(d.pattern, "i"), rateSkip: d.rate_skip, rateCode: d.rate_code };
  } catch (e) {
    throw new Error(`cannot read kit_common.py's kit-error definition with ${python()}: ${String(e.message ?? e).split("\n")[0]}`);
  }
}

/** The playbook's phase.py (the phase log and the load wrapper have one owner). */
function phaseScript() {
  const places = [process.env.VQ_SKILLS && join(process.env.VQ_SKILLS, "site-discovery-playbook", "scripts"), join(KIT, "..", "site-discovery-playbook", "scripts")].filter(Boolean);
  const found = places.map((d) => join(d, "phase.py")).find((p) => existsSync(p));
  if (!found) throw new Error(`the playbook's scripts/phase.py is not next to the test kit (looked in ${places.join(", ")})`);
  return found;
}

/** Run phase.py; its JSON answer and exit code. */
function phaseCall(script, args) {
  try {
    const out = execFileSync(python(), [script, ...args], { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] });
    return { code: 0, answer: JSON.parse(out.trim().split("\n").pop() || "{}") };
  } catch (e) {
    const out = String(e.stdout ?? "").trim().split("\n").pop() || "{}";
    let answer = {};
    try {
      answer = JSON.parse(out);
    } catch {
      answer = { refused: String(e.stderr ?? e.message ?? e).split("\n")[0] };
    }
    return { code: e.status ?? 2, answer };
  }
}

/** A number from the playbook's page budget (phase.py re-exports page_budget.py's). */
function phaseConstant(script, name) {
  const code = `import sys; sys.path.insert(0, sys.argv[1]); import phase; print(getattr(phase, sys.argv[2], None) or getattr(phase.page_budget, sys.argv[2]))`;
  return Number(execFileSync(python(), ["-c", code, dirname(script), name], { encoding: "utf8" }).trim());
}

/**
 * kit_rules.py serve: sitekit's own rules in one long-lived Python (the kit never restates
 * a rule). `ask(question)` resolves to its answer (null when it could not answer).
 */
function kitRules(bundle) {
  const child = spawn(python(), [join(here, "kit_rules.py"), "serve", bundle], { stdio: ["pipe", "pipe", "pipe"], env: { ...process.env, PYTHONDONTWRITEBYTECODE: "1" } });
  const waiting = [];
  let dead = false;
  createInterface({ input: child.stdout }).on("line", (line) => {
    const next = waiting.shift();
    if (!next) return;
    try {
      next(JSON.parse(line));
    } catch {
      next(null);
    }
  });
  const fail = () => {
    dead = true;
    for (const w of waiting.splice(0)) w(null);
  };
  child.on("error", fail);
  child.on("exit", fail);
  return {
    ask(question) {
      if (dead) return Promise.resolve(null);
      return new Promise((res) => {
        waiting.push(res);
        child.stdin.write(JSON.stringify(question) + "\n");
      });
    },
    close() {
      child.removeAllListeners("exit");
      child.stdin.end();
      child.kill();
    },
  };
}

/**
 * In a session (as phase.py's session_outputs): missing robots copies refuse, not allow.
 * $VQ_OUTPUTS (the sandbox's, or the study kit's own) counts first.
 */
function inSession() {
  const local = process.env.VQ_LOCAL_TEST === "1";
  if (process.env.VQ_OUTPUTS && !local) return true;
  if (existsSync("/mnt/session/outputs")) return true;
  if (local) return false;
  return Boolean(process.env.VQ_OUTPUTS);
}

/**
 * robots.txt for our reader, decided by the playbook's pages.py (the same rule, from
 * probe.py's saved copies): one long-lived Python answering a URL per line with
 * {why, line}: null (allowed) or why not, and the robots.txt line that says so
 * (`Disallow: /cart`, the evidence of a not_testable_robots row). `why(url)` resolves to
 * the why, `line(url)` to the line; cached per URL.
 */
function robotsChecker(phasePy, origins) {
  const work = process.env.VQ_WORK || join(homedir(), "vq-work");
  const code = [
    "import json, sys",
    "sys.dont_write_bytecode = True",
    "sys.path.insert(0, sys.argv[1])",
    "from pathlib import Path",
    "import pages",
    "rule = pages.RobotsRule(Path(sys.argv[2]), json.loads(sys.argv[3]), strict=sys.argv[4] == '1')",
    "for line in sys.stdin:",
    "    u = line.strip()",
    "    print(json.dumps({'why': rule.why_not(u), 'line': rule.disallow_line(u)}), flush=True)",
  ].join("\n");
  const child = spawn(python(), ["-c", code, dirname(phasePy), work, JSON.stringify(origins), inSession() ? "1" : "0"], {
    stdio: ["pipe", "pipe", "pipe"],
  });
  let failed = null;
  let stderr = "";
  child.stderr.on("data", (d) => (stderr += d));
  const waiting = [];
  const rl = createInterface({ input: child.stdout });
  rl.on("line", (line) => {
    const next = waiting.shift();
    if (!next) return;
    try {
      const a = JSON.parse(line);
      next(a && typeof a === "object" ? { why: a.why ?? null, line: a.line ?? null } : { why: `robots check answered ${clip(line, 80)}`, line: null });
    } catch {
      next({ why: `robots check answered ${clip(line, 80)}`, line: null });
    }
  });
  const fail = (why) => {
    failed = why;
    for (const w of waiting.splice(0)) w({ why: failed, line: null });
  };
  child.on("error", (e) => fail(`robots check unavailable: ${clip(e.message ?? e, 120)}`));
  child.on("exit", () => fail(`robots check stopped: ${clip(stderr.trim().split("\n").pop() ?? "", 160)}`));
  const cache = new Map();
  const ask = (url) => {
    if (cache.has(url)) return cache.get(url);
    const answer = failed
      ? Promise.resolve({ why: failed, line: null })
      : new Promise((res) => {
          waiting.push(res);
          child.stdin.write(url.replace(/[\r\n]/g, "") + "\n");
        });
    cache.set(url, answer);
    return answer;
  };
  return {
    why: (url) => ask(url).then((a) => a.why),
    line: (url) => ask(url).then((a) => a.line),
    close() {
      child.removeAllListeners("exit");
      child.stdin.end();
      child.kill();
    },
  };
}

function schemaErrors(path) {
  const code =
    "import json, sys; from sitekit.validate import validate_json, validate_model;" +
    "d = json.load(open(sys.argv[1], encoding='utf-8'));" +
    "print(json.dumps(validate_json('adapter-test', d) or validate_model('adapter-test', d)))";
  const out = JSON.parse(execFileSync(python(), ["-c", code, path], { encoding: "utf8" }));
  return out.length ? out : null;
}

async function loadPlaywright() {
  const nodePath = (process.env.NODE_PATH || "").split(delimiter);
  const bases = [process.cwd(), process.env.VQ_NODE_MODULES, ...nodePath, here].filter(Boolean);
  try {
    bases.push(execFileSync("npm", ["root", "-g"], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] }).trim());
  } catch {
    /* no npm: the other places only */
  }
  for (const base of bases) {
    const req = createRequire(join(resolve(base), "noop.js"));
    for (const name of ["playwright", "playwright-core"]) {
      let path;
      try {
        path = req.resolve(name);
      } catch {
        try {
          path = req.resolve(join(resolve(base), name));
        } catch {
          continue;
        }
      }
      const mod = await import(pathToFileURL(path).href);
      const chromium = mod.chromium ?? mod.default?.chromium;
      if (chromium) return chromium;
    }
  }
  throw new Error("Node playwright not found (setup.sh installs it; or set VQ_NODE_MODULES to its node_modules)");
}

async function readJson(path) {
  return JSON.parse(await readFile(path, "utf8"));
}

async function optionalJson(path) {
  return existsSync(path) ? readJson(path) : null;
}

const isoNow = () => new Date().toISOString().replace(/\.\d{3}Z$/, "Z");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
/** The executor's CART_COUNT_SETTLE_MS (steps.ts): a cart count not shown yet is read again until the page is this old. */
const CART_COUNT_SETTLE_MS = 3000;

/** The challenge signals of one page state (challenge.py `signals`); [] when not a challenge. */
const challengeSignals = (status, html, title, visible) => {
  const low = String(html ?? "").toLowerCase();
  const found = CHALLENGE.markers.filter((m) => low.includes(m));
  const t = String(title ?? "").trim().toLowerCase();
  if (CHALLENGE.titles.some((x) => t.startsWith(x))) found.push(`title '${String(title).trim().slice(0, 60)}'`);
  if (!found.length) return [];
  return CHALLENGE.statuses.includes(status) || visible <= CHALLENGE.visible_max_chars ? found : [];
};

/** Watch the main frame's document responses of `page` (attach before goto). */
const watchNav = (page) => {
  const w = { last: null };
  const on = (r) => {
    try {
      if (r.request().isNavigationRequest() && r.frame() === page.mainFrame()) w.last = r;
    } catch {
      /* the frame went away */
    }
  };
  page.on("response", on);
  w.stop = () => page.off("response", on);
  return w;
};

/**
 * Right after goto: when the page is a browser check, wait (at most CHALLENGE.wait_s, in
 * this page, looking every CHALLENGE.poll_ms) for it to clear by itself. Never clicks or
 * types. {res: the latest document response, waitedS: null when none was seen, still:
 * the signals left after the wait}.
 */
const waitOutChallenge = async (page, nav, first) => {
  const latest = () => nav.last ?? first;
  const look = async () => {
    let st;
    try {
      st = await page.evaluate(() => ({ title: document.title || "", html: document.documentElement ? document.documentElement.outerHTML.slice(0, 300000) : "", visible: document.body ? (document.body.innerText || "").trim().length : 0 }));
    } catch {
      return null; // navigating
    }
    return challengeSignals(latest()?.status() ?? null, st.html, st.title, st.visible);
  };
  try {
    const found = await look();
    if (found !== null && !found.length) return { res: latest(), waitedS: null, still: [] };
    const t0 = Date.now();
    let still = found ?? [];
    while (Date.now() - t0 < CHALLENGE.wait_s * 1000) {
      await sleep(CHALLENGE.poll_ms);
      const now = await look();
      if (now === null) continue;
      still = now;
      if (!still.length) {
        await page.waitForLoadState("domcontentloaded", { timeout: 10_000 }).catch(() => {});
        break;
      }
    }
    return { res: latest(), waitedS: Math.round((Date.now() - t0) / 100) / 10, still };
  } finally {
    nav.stop();
  }
};
const challengeNote = (ch) =>
  ch.waitedS === null ? null : ch.still.length ? `browser check did not clear in ${ch.waitedS} s (${ch.still.join(", ")}); never clicked` : `browser check cleared after ${ch.waitedS} s`;
// Test run 2 fix 3: an element that is no control itself and holds this many controls is a
// region (a card strip, a panel), whatever its tag: a click on it presses none of them.
const REGION_CONTROLS_MIN = 3;
const clip = (s, n) => (String(s ?? "").length > n ? String(s).slice(0, n - 1) + "…" : String(s ?? ""));
const pathOf = (u) => {
  try {
    const x = new URL(u);
    return x.pathname + x.search;
  } catch {
    return String(u);
  }
};
const normPath = (p) => (p.split(/[?#]/)[0].replace(/\/+$/, "") || "/");


// ─── The page stack: executor + watcher in every top document ────────────────

/** Runs in every frame at document start; acts only in the site's top document. */
function bootstrap(cfg) {
  if (window.top !== window || !cfg.origins.includes(location.origin)) return;
  if (window.__vq) return;
  const vq = (window.__vq = { ready: false });
  const emit = (e) => {
    try {
      window.__vqEmit(e);
    } catch {
      /* the binding is gone while the page unloads */
    }
  };
  // The REVERSIBLE runs of this kit session, across page loads (as the call bundle keeps a
  // call's): an undo sent with `undo_of` one of them runs after a reload too.
  const RUNS_KEY = "__vq_kit_reversible_runs";
  const runs = () => {
    try {
      return JSON.parse(sessionStorage.getItem(RUNS_KEY) ?? "[]");
    } catch {
      return [];
    }
  };
  const reversibleRuns = {
    add: (ref, id) => {
      try {
        sessionStorage.setItem(RUNS_KEY, JSON.stringify([...runs().filter(([r]) => r !== ref), [ref, id]].slice(-50)));
      } catch {
        /* storage blocked */
      }
    },
    toolOf: (ref) => runs().find(([r]) => r === ref)?.[1] ?? null,
  };
  const start = () => {
    const ex = window.voqalizeExecutor;
    const w = window.voqalizeWatcher;
    if (!ex || !w) return;
    let watcher = null;
    const ctx = {
      emit,
      pageType: () => (watcher ? watcher.pageType() : "other"),
      reread: (what) => watcher && watcher.reread(what),
      markAgentAction: () => watcher && watcher.markAgentAction(),
      reversibleRuns,
      // A full load starts after runAction has returned, so the result is never lost.
      assign: (u) => setTimeout(() => location.assign(u), 30),
      // A page move to another of the site's own origins (a page-map entry on the store's
      // host, or home on the primary from there; owner decision 6): the kit has no call to
      // carry over, so it is a plain full load of that address, after the executor's own
      // refusals at that host (navigate.ts hopTo). Never another site: hopTo only runs for
      // one of `site.origins`, and the kit's guard checks every main-frame load again.
      hop: async (u) => ({ url: u }),
    };
    watcher = w.startWatcher({
      adapter: cfg.adapter,
      emit,
      pageTypeOverride: () => null,
      // A site tool that went on across a full page load answers from here (its
      // continuation, as the call bundle resumes it): the kit waits for this event.
      onView: ({ first }) => {
        if (!first || typeof ex.resumeSiteTool !== "function") return;
        ex.resumeSiteTool(cfg.adapter, ctx)
          .then((r) => {
            if (r && !r.continued && !r.aborted) emit({ event: "__kit_tool_result", payload: r });
          })
          .catch(() => undefined);
      },
    });
    const pt = (id) => cfg.adapter.page_types.find((p) => p.id === id);
    const opts = { platform: cfg.adapter.site?.platform };
    vq.ctx = ctx;
    // A page-map navigation (open_page, open_listing, open_item) through the executor.
    vq.run = (action) => ex.runAction(cfg.adapter, action, ctx);
    // A site tool by its steps (`click`: the adapter's shortcut left out, so the real
    // components are clicked) or by its proven shortcut, through the executor's own
    // runSiteTool: every precondition, class and argument check runs as on a live site.
    vq.runTool = (cmd, click) => {
      const adapter = !click ? cfg.adapter : { ...cfg.adapter, tools: (cfg.adapter.tools ?? []).map((t) => (t.id === cmd.tool_id ? Object.fromEntries(Object.entries(t).filter(([k]) => k !== "shortcut")) : t)) };
      return ex.runSiteTool(adapter, cmd, ctx);
    };
    // Wait (as a live run does, ready.ts) until the page has drawn what the tool needs:
    // its listing's cards, its required parts. The ms waited; 0 when it was all there.
    vq.pageReady = async (toolId, pageType) => {
      const tool = (cfg.adapter.tools ?? []).find((t) => t.id === toolId);
      return tool && typeof ex.waitPageReady === "function" ? ex.waitPageReady(cfg.adapter, tool, pageType) : 0;
    };
    // Whether a tool's preconditions hold here now (null) or why not.
    vq.whenHolds = async (toolId, pageType) => {
      const tool = (cfg.adapter.tools ?? []).find((t) => t.id === toolId);
      return tool ? ex.whenHolds(cfg.adapter, tool, pageType) : { detail: `no tool ${toolId}` };
    };
    // A REVERSIBLE tool's effect reads now, as the executor reads them (guarded.ts
    // readEffect): a component state, the listing's count, the cart count (the visitor's
    // own session: the cart is the server's).
    vq.readEffect = async (pageType, reads) => {
      const p = pt(pageType);
      const out = {};
      for (const r of reads) {
        if (r === "cart_count") out.cart_count = ex.asCount(await ex.readListingState(p, p?.reads?.cart_count, { ...opts, cartSession: true }));
        else if (r === "listing") {
          const listing = ex.listingOf(p);
          out.listing = listing ? (ex.asCount(await ex.readListingState(p, listing.read.count, opts)) ?? ex.listingCards(listing).length) : null;
        } else out[`${r.component}.${r.state}`] = await ex.readComponentState(p, r.component, r.state, opts);
      }
      return out;
    };
    // One declared component state, read now (never a typed value: the watcher's rule).
    vq.readState = async (pageType, component, name) => ex.readComponentState(pt(pageType), component, name, opts);
    // Whether the component's root is on the page (shown or not: a drawer's facets are hidden until it opens).
    vq.componentFound = (pageType, component) => {
      const r = ex.resolveTarget({ component }, pt(pageType));
      if (!r.ok) return false;
      if (ex.locateAll(r.locator).length || (ex.locateGroup(r.locator) ?? []).length) return true;
      const roots = r.locator.within ? ex.locateAll(r.locator.within) : [document];
      return roots.some((root) => r.locator.any_of.some((st) => ex.strategyMatches(st, root).length > 0));
    };
    // Test run 2 fix 3 (Think41's cai / dev41 / recruit41: a button's locator cut back to its
    // section's): what each of a tool's own click steps would press here, as an element a
    // visitor presses or a region that only holds controls. Only fixed targets (no
    // placeholder, not a for_each's item); one not found here is the executor's to report.
    vq.clickTargets = (toolId, pageType) => {
      const tool = (cfg.adapter.tools ?? []).find((t) => t.id === toolId);
      const p = pt(pageType);
      const CONTROL =
        "a[href], button, input, select, textarea, summary, label, option, [onclick], [contenteditable=''], [contenteditable=true], " +
        "[tabindex]:not([tabindex^='-']), [role=button], [role=tab], [role=link], [role=menuitem], [role=menuitemradio], [role=menuitemcheckbox], " +
        "[role=option], [role=radio], [role=checkbox], [role=switch], [role=treeitem], [role=combobox], [role=slider], [role=spinbutton]";
      const REGION =
        "html, body, main, section, article, aside, nav, form, header, footer, [role=region], [role=main], [role=article], [role=document], " +
        "[role=tabpanel], [role=tablist], [role=navigation], [role=complementary], [role=banner], [role=contentinfo], [role=form], [role=group], [role=list], [role=grid]";
      const out = [];
      for (const step of tool?.steps ?? []) {
        if (step?.type !== "click" || !step.target || /"[^"]*\{[^"]*\}[^"]*"/.test(JSON.stringify(step.target))) continue;
        const r = ex.resolveTarget(step.target, p);
        if (!r.ok) continue;
        const found = ex.locate(r.locator);
        const el = found.ok ? found.el : null;
        if (!el) continue;
        const controls = el.querySelectorAll(CONTROL).length;
        const id = el.getAttribute("id");
        out.push({
          target: step.target.component ? `${step.target.component}${step.target.part ? `.${step.target.part}` : ""}` : "its locator",
          // The tag from the prototype chain: a form's control named tagName stands in for form.tagName (DOM clobbering).
          element: `<${String(Object.getOwnPropertyDescriptor(Element.prototype, "tagName").get.call(el)).toLowerCase()}${id ? ` id="${id}"` : ""}${el.getAttribute("role") ? ` role="${el.getAttribute("role")}"` : ""}>`,
          control: el.matches(CONTROL),
          region: el.matches(REGION),
          controls,
        });
      }
      return out;
    };
    // A typing part's own input format (fix.md Part 3 decision 10: the study's generated test
    // phone follows the page's input), and whether its value passes the browser's own checks.
    // Never its value.
    vq.fieldAttrs = (pageType, component, part) => {
      const r = ex.resolveTarget({ component, part }, pt(pageType));
      if (!r.ok) return null;
      const found = ex.locate(r.locator);
      const el = found.ok ? found.el : ex.locateAll(r.locator)[0];
      if (!el) return null;
      const attr = (n) => el.getAttribute(n);
      return { type: attr("type"), pattern: attr("pattern"), placeholder: attr("placeholder"), maxlength: attr("maxlength"), minlength: attr("minlength"), valid: typeof el.checkValidity === "function" ? el.checkValidity() : true };
    };
    // A page type's background requests (its idle baseline, K3) for the executor's tripwire.
    vq.setBackground = (byType) => {
      for (const [id, patterns] of Object.entries(byType)) {
        const p = pt(id);
        if (p) p.background_requests = patterns;
      }
    };
    vq.ready = true;
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start, { once: true });
  else start();
}

// ─── Main ────────────────────────────────────────────────────────────────────

async function main() {
  let opts;
  try {
    opts = parseArgs(process.argv.slice(2));
  } catch (e) {
    console.error(`run_adapter_checks: ${e.message}`);
    return 2;
  }
  if (opts.help) {
    const text = await readFile(fileURLToPath(import.meta.url), "utf8");
    const lines = text.split("\n").slice(1);
    const header = lines.slice(0, lines.findIndex((l) => !l.startsWith("//")));
    console.log(header.map((l) => l.replace(/^\/\/ ?/, "")).join("\n"));
    return 0;
  }
  const bundle = opts.bundle;
  const out = join(bundle, "checks", "adapter-test.json");
  const shotsDir = join(bundle, "checks", "screenshots");
  const log = { started_at: isoNow(), bundle, loads: [], skipped: [], blocked_requests: [], refused_navigations: [], robots_skipped: [], notes: [], left_changed: [], baselines_taken: [], rate_limited: [] };

  let limits;
  let chromium;
  try {
    limits = sitekitLimits();
    KIT_ERROR = kitErrorDefinition();
    chromium = await loadPlaywright();
  } catch (e) {
    console.error(`run_adapter_checks: ${e.message}`);
    return 2;
  }
  const maxItems = opts.maxItems ?? limits.ADAPTER_SAMPLE_ITEM_PAGES;
  const maxListings = opts.maxListings ?? limits.ADAPTER_SAMPLE_LISTINGS;

  const adapter = await optionalJson(join(bundle, "adapter.json"));
  const discovery = (await optionalJson(join(bundle, "discovery.json"))) ?? {};
  const manifest = await optionalJson(join(bundle, "manifest.json"));
  if (!adapter) {
    if (manifest?.status === "blocked" || (discovery.blocked && typeof discovery.blocked === "object")) {
      console.log("adapter checks skipped: the bundle is blocked (no adapter.json)");
      return 0;
    }
    console.error("run_adapter_checks: adapter.json is missing");
    return 1;
  }
  const executorVersion = (await readFile(join(LIB, "EXECUTOR_VERSION"), "utf8")).trim();
  const previous = await previousReport(out, log);
  const priorToolRows = Array.isArray(previous?.tool_results) ? previous.tool_results : [];
  let plan;
  try {
    plan = resultCache("plan", bundle, priorToolRows.map((r) => ({ tool_id: r?.tool_id, args: r?.args })), ["--executor-version", executorVersion]);
  } catch (e) {
    console.error(`run_adapter_checks: ${e.message}`);
    return 2;
  }
  const cachePath = join(bundle, CACHE_FILE);
  const cachePrev = asCache(await optionalJson(cachePath));

  // What this run proves: every target with no passing result on its current key (the
  // cache), or the --only ones.
  const targetsAll = Object.keys(plan.keys);
  // Test run 2 fix 4: a tool flaky on its current key (kit_common.flaky_detail) is not
  // rerun by itself: another pass would not prove it. It needs a person, a new definition
  // or --only.
  const flaky = plan.flaky ?? {};
  const standing = (t) => {
    const e = cachePrev.entries[t];
    return e?.key === plan.keys[t] && (e.status === "passed" || e.status === "not_testable" || (t.startsWith("tool:") && t.slice(5) in flaky));
  };
  for (const [id, why] of Object.entries(flaky)) {
    if (!opts.only?.includes(`tool:${id}`)) log.notes.push(`tool:${id}: not rerun: ${why}`);
  }
  if (opts.only) {
    const unknown = opts.only.filter((t) => !targetsAll.includes(t));
    if (unknown.length) {
      console.error(`run_adapter_checks: --only ${unknown.join(", ")}: not a target adapter.json declares (tool:<id>, component:<page_type>.<id>, page:<id>, listing:<id> or reads; it declares ${targetsAll.join(", ")})`);
      return 2;
    }
  }
  const toRun = new Set(opts.only ?? targetsAll.filter((t) => !standing(t)));
  if (!toRun.size && Object.keys(flaky).length) {
    console.log(
      `nothing to prove that a rerun could: the other targets pass on their current keys; nothing loaded\n` +
        `  site tools not proven (flaky; fix them, or drop them: only proven tools ship): ${Object.entries(flaky).map(([id, why]) => `${id} (${why})`).join("; ")}`,
    );
    return 1;
  }
  if (!toRun.size) {
    console.log(`nothing to prove: all ${targetsAll.length} targets pass on their current keys (${targetsAll.join(", ")}); nothing loaded`);
    return 0;
  }
  const runsReads = toRun.has(READS);
  const pagesSel = plan.pages.filter((p) => toRun.has(p.target));
  const toolsSel = plan.tools.filter((t) => toRun.has(t.target));
  const componentsSel = plan.components.filter((c) => toRun.has(c.target));
  const adapterSha = createHash("sha256").update(await readFile(join(bundle, "adapter.json"))).digest("hex");
  const runIds = [...(previous?.actions ?? []).map((r) => r.evidence?.run?.id), ...priorToolRows.map((r) => r?.run?.id), cachePrev.run ?? null];
  const runNo = 1 + Math.max(0, ...runIds.map((id) => Number(/^r(\d+)$/.exec(id ?? "")?.[1] ?? 0)));
  const run = { id: `r${runNo}`, at: null, adapter_sha256: adapterSha, loads: 0, only: opts.only ? [...opts.only] : null };

  // The load wrapper: after finalize nothing loads; outside a phase the run is uncounted.
  let phasePy;
  let phaseOpen = null;
  try {
    phasePy = phaseScript();
  } catch (e) {
    console.error(`run_adapter_checks: ${e.message}`);
    return 2;
  }
  {
    const { code, answer } = phaseCall(phasePy, ["gate", "--outputs", bundle]);
    if (code !== 0 && answer.finalized) {
      console.error(`run_adapter_checks: refused: ${answer.refused}`);
      return 2;
    }
    if (code !== 0) log.notes.push(`warning: ${answer.refused ?? `phase.py gate failed (exit ${code})`}; this run's loads are not counted`);
    phaseOpen = code === 0 ? (answer.phase ?? null) : null;
  }
  const loads = { used: 0, by_step: {}, settled: false };
  log.loads_counted = phaseOpen;
  // Politeness: site page loads at least MIN_LOAD_INTERVAL_S apart (loopback test sites not),
  // over the WHOLE run, however many units load at once: each load takes the next free slot
  // (taken synchronously, so two units never get the same one). While an origin is backed
  // off after a 429/503 (`holdUntil`), no unit loads from it.
  const paceMs = 1000 * phaseConstant(phasePy, "MIN_LOAD_INTERVAL_S");
  let nextSlot = 0;
  const holdUntil = new Map(); // origin -> ms epoch before which nothing loads from it
  const isLoopback = (url) => {
    try {
      return ["localhost", "127.0.0.1", "[::1]"].includes(new URL(url).hostname);
    } catch {
      return true;
    }
  };
  /** Wait out an origin's rate-limit hold (another unit's backoff). */
  const waitHold = async (url) => {
    for (;;) {
      const left = (holdUntil.get(originOf(url)) ?? 0) - Date.now();
      if (left <= 0) return;
      await sleep(left);
    }
  };
  const pace = async (url) => {
    if (isLoopback(url)) return;
    await waitHold(url);
    const now = Date.now();
    const at = Math.max(now, nextSlot);
    nextSlot = at + paceMs;
    if (at > now) await sleep(at - now);
  };
  // The site's slow-down signals (CURRENT RULES 20): one backoff per origin, shared with the
  // playbook's other wrappers through phase.py (checks/rate-limit.json). Only Chromium stops
  // count here (W6-A).
  const rateStatuses = new Set([429, 503]);
  const stoppedOrigins = new Map(); // site origin -> why
  for (const rec of phaseCall(phasePy, ["rate-limit", "stopped", "--chromium", "--outputs", bundle]).answer.origins ?? []) {
    const o = rec.site_origin ?? String(rec.origin).replace(/#chromium$/, "");
    stoppedOrigins.set(o, `rate_limited: ${o} (Chromium) kept answering HTTP ${rec.http_status} after the backoff`);
  }
  const originOf = (url) => {
    try {
      return new URL(url).origin.toLowerCase();
    } catch {
      return url;
    }
  };
  // Loads any unit skipped for a stopped origin (a tool with no sample says why by it).
  const rateSkipsInRun = { count: 0 };
  const settleLoads = () => {
    if (phaseOpen && loads.used > 0) phaseCall(phasePy, ["load", "render", "--n", String(loads.used), "--by", "run_adapter_checks.mjs", "--outputs", bundle]);
    loads.settled = true;
  };
  process.on("exit", () => {
    if (!loads.settled) settleLoads();
  });

  // The origin pages are opened on; the first load adopts where the site redirects
  // (apex -> www) when that is one of the adapter's own origins.
  let origin = new URL(opts.origin ?? adapter.site.origins[0]).origin;
  const siteOrigins = [...new Set([origin, ...adapter.site.origins.map((o) => new URL(o).origin)])];
  const executorJs = await readFile(join(LIB, "executor.js"), "utf8");
  const watcherJs = await readFile(join(LIB, "watcher.js"), "utf8");
  const pageTypes = adapter.page_types ?? [];
  const typeById = new Map(pageTypes.map((t) => [t.id, t]));
  const itemTypes = new Set(pageTypes.filter((t) => t.reads?.item).map((t) => t.id));
  const listingTypes = new Set(pageTypes.filter((t) => t.reads?.listing).map((t) => t.id));
  const itemKinds = new Set(pageTypes.filter((t) => t.kind === "item" || t.reads?.item).map((t) => t.id));
  const settle = adapter.navigation?.settle_ms ?? limits.SETTLE_DEFAULT_MS;
  await mkdir(shotsDir, { recursive: true });

  // The sandbox image's Chromium by path when setup.sh found one (VQ_CHROMIUM).
  const executablePath = process.env.VQ_CHROMIUM && existsSync(process.env.VQ_CHROMIUM) ? process.env.VQ_CHROMIUM : undefined;
  let browser = null;
  const launchBrowser = async () => {
    browser = await chromium.launch({ headless: !opts.headed, ...(executablePath ? { executablePath } : {}) });
    return browser;
  };
  // --origin: the site lives there for this run (a mirror, a local copy): the executor's
  // site-tool origin checks (when.origins, else site.origins) take it as the site's own.
  const mapped = opts.origin && !adapter.site.origins.some((o) => new URL(o).origin === origin);
  const pageAdapter = !mapped ? adapter : {
    ...adapter,
    site: { ...adapter.site, origins: [...adapter.site.origins, origin] },
    ...(adapter.tools ? { tools: adapter.tools.map((t) => (t.when?.origins ? { ...t, when: { ...t.when, origins: [...t.when.origins, origin] } } : t)) } : {}),
  };  // prettier-ignore
  const cfg = { origins: siteOrigins, adapter: pageAdapter };
  const rules = kitRules(bundle);
  process.on("exit", () => rules.close());
  const siteHosts = new Set(siteOrigins.map((o) => new URL(o).host));
  const robots = robotsChecker(phasePy, siteOrigins);
  process.on("exit", () => robots.close());
  /** Why robots.txt keeps our reader off this site URL (null: allowed, or not the site). */
  const robotsWhy = async (url) => {
    try {
      if (!siteHosts.has(new URL(url).host)) return null;
    } catch {
      return null;
    }
    return robots.why(url);
  };
  /**
   * A site URL as the kit keeps it to open again: a path on the origin pages are opened
   * on, the whole address on another of the site's origins (a page-map entry's or a
   * sample's own host: fix 3, a store host's item pages were opened at www).
   */
  const keep = (u) => {
    try {
      const x = new URL(u, origin);
      return x.origin === origin ? x.pathname + x.search : x.href;
    } catch {
      return String(u);
    }
  };
  // ─── W7: the page's own requests ─────────────────────────────────────────
  // Each page's idle baseline (K3: lazy): every non-GET its start page sent while watched
  // idle, as {method, host, path}; taken at most once per page and reused without waiting.
  const baselines = new Map();
  // What the baselines saw that sitekit allows, per page type: its background_requests.
  const bgByType = new Map();
  const asPattern = (r) => {
    try {
      const u = new URL(r.url);
      return { method: r.method, host: u.host.toLowerCase(), path: u.pathname };
    } catch {
      return null;
    }
  };
  const samePattern = (a, b) => a.method === b.method && a.host === b.host && a.path === b.path;
  const requiresOf = (id) => (adapter.tools ?? []).find((t) => t.id === id)?.when?.requires ?? [];
  const holdsAt = new Map(); // `${pageType}|${viewport}|${url}` -> Promise of Map(tool id -> why not | null), null: not loaded

  /** A unit's own log: merged into the run's log in unit order. */
  const unitLog = () => ({ loads: [], skipped: [], blocked_requests: [], refused_navigations: [], robots_skipped: [], notes: [], left_changed: [], baselines_taken: [], rate_limited: [] });
  const mergeLog = (part) => {
    for (const [k, v] of Object.entries(part)) {
      if (!Array.isArray(v)) continue;
      const have = (log[k] ??= []);
      for (const x of v) if (k !== "payment_pages" || !have.some((y) => normPath(y.url) === normPath(x.url))) have.push(x);
    }
  };

  // ─── One unit of work in its own browser context ─────────────────────────────
  // A unit (the home load, the reads, one page-map entry, one page type's component reads,
  // one site tool with its undo partner) runs in a fresh context: its own cookies, cart and
  // storage, so units that run at once never see each other's session. Its rows and log
  // come back to be merged in unit order, whatever order the units finished in.
  const runUnit = async (unit) => {
    const log = unitLog();
    let crashed = false;
    const rateSkip = { why: null, count: 0 };
    const rateSkipped = (url, why, forWhat) => {
      log.skipped.push({ url: pathOf(url), why, for: forWhat, rate_limited: true });
      rateSkip.why = why;
      rateSkip.count++;
      rateSkipsInRun.count++;
    };
    /** The detail of a row skipped for a stopped origin (W6-D). */
    const rateDetail = () => clip(`${KIT_ERROR.rateSkip} (${rateSkip.why ?? "rate_limited"})`, 300);
    const backingOff = new Set();
    /** After a 429/503: {retry: true} once the wait is over, or {retry: false, why} (stopped). */
    const rateRefused = async (url, status, retryAfter) => {
      const args = ["rate-limit", "refused", "--chromium", "--url", url, "--status", String(status), "--outputs", bundle];
      if (retryAfter) args.push("--retry-after", retryAfter);
      const { answer } = phaseCall(phasePy, args);
      backingOff.add(originOf(url));
      if (answer.retry) {
        log.notes.push(`rate-limited ${pathOf(url)}: ${answer.why}`);
        if (answer.wait_s > 0) {
          // Every unit holds off this origin while this one waits (the backoff is the run's).
          const until = Date.now() + 1000 * answer.wait_s;
          holdUntil.set(originOf(url), Math.max(holdUntil.get(originOf(url)) ?? 0, until));
          await sleep(1000 * answer.wait_s);
        }
        return { retry: true };
      }
      const why = answer.why ?? `rate_limited: ${originOf(url)}`;
      stoppedOrigins.set(originOf(url), why);
      log.rate_limited.push({ origin: originOf(url), url: pathOf(url), why });
      console.error(`VQ_RATE_LIMITED ${JSON.stringify({ origin: originOf(url), key: `${originOf(url)}#chromium`, status: "rate_limited", http_status: status, url: pathOf(url) })}`);
      return { retry: false, why };
    };
    const rateOk = (url) => {
      const o = originOf(url);
      if (!backingOff.has(o)) return;
      backingOff.delete(o);
      phaseCall(phasePy, ["rate-limit", "ok", "--chromium", "--url", url, "--outputs", bundle]);
    };
    let currentStep = "home";
    const step = (name) => {
      currentStep = name;
    };
    const context = await browser.newContext({
      userAgent: limits.DISCOVERY_USER_AGENT,
      viewport: VIEWPORT,
      bypassCSP: true, // the executor is injected the way the test kit needs, not as site.js would be
      serviceWorkers: "block",
    });
    if (limits.NAV_PLATFORM_SCRIPT) await context.addInitScript({ content: limits.NAV_PLATFORM_SCRIPT });
    const events = [];
    // Which main-frame document an event came from: a browser check's own page and the real
    // page it navigates to are told apart (open() reads the real page's events only).
    let docSeq = 0;
    // A renderer that crashed (out of memory, most often) fails everything after it in this
    // unit: the scheduler reruns the unit with fewer units at once (`crashed`).
    context.on("page", (pg) => pg.on("crash", () => (crashed = true)));
    await context.exposeBinding("__vqEmit", (_source, e) => {
      events.push({ ...e, at: Date.now(), doc: docSeq });
    });
    await context.addInitScript({
      content: `if (window.top === window && ${JSON.stringify(siteOrigins)}.includes(location.origin)) {\n${executorJs}\n${watcherJs}\n}\n(${bootstrap.toString()})(${JSON.stringify(cfg)});`,
    });

    // The guard page answers "may this URL be opened?" with the executor's own refusedUrl().
    // `state.tool`: the tool running now (its cart context for refusedUrl); `state.proof`:
    // a two-phase proof's phase ({mode: "dry" | "live", tool, allowed: Set of `liveKey`s its
    // dry run sent}).
    const state = { action: null, tool: null, proof: null, commits: 0 };
    let guard = null;
    const refusedWhy = async (url, spec = null) => {
      let base = origin;
      try {
        const o = new URL(url).origin;
        if (siteOrigins.includes(o)) base = o;
      } catch {
        /* refusedUrl says it is not a URL */
      }
      try {
        return await guard.evaluate(
          ([u, o, inside, cartEdit]) => window.voqalizeExecutor.refusedUrl(u, { base: new URL(o), insideAddToCart: inside, insideCartEdit: cartEdit }),
          [url, base, Boolean(spec?.inside_add_to_cart), Boolean(spec?.inside_cart_edit)],
        );
      } catch (e) {
        return `the guard could not decide (${String(e.message ?? e).slice(0, 80)})`;
      }
    };
    // DISCOVERY reads (the page-type samples and reads, not a tool or a navigation): a private
    // page may be opened logged out, read-only (CURRENT RULES 7); every other refusal stands.
    const privateRead = async (url) => Boolean(await rules.ask({ fn: "is_private_path", args: [url] })) && !(await rules.ask({ fn: "is_refused_path", args: [url] }));
    const readRefusedWhy = async (url) => {
      const why = await refusedWhy(url);
      if (why && (await privateRead(url))) return null;
      return why;
    };
    /**
     * The host of the page the kit tests now (sitekit judges a request against it): the
     * page's own when it is on one of the site's origins (a store host's sample page),
     * else the primary.
     */
    const pageHost = () => {
      try {
        const here = new URL(page.url()).origin;
        if (siteOrigins.includes(here)) return new URL(here).host.toLowerCase();
      } catch {
        /* no page yet, or not a URL */
      }
      return new URL(origin).host.toLowerCase();
    };
    /** A request's lower-case host ("" when it is not a URL). */
    const hostOf = (u) => {
      try {
        return new URL(u).host.toLowerCase();
      } catch {
        return "";
      }
    };
    /** The request is the main frame's (false when its frame went). */
    const isMainFrame = (req) => {
      try {
        return req.frame() === req.frame().page().mainFrame();
      } catch {
        return false;
      }
    };
    /** Resource types a submit proof lets through: they carry no form (styles, fonts, media). */
    const SUBMIT_PASSES = new Set(["stylesheet", "font", "media", "manifest", "texttrack"]);
    /**
     * What a submit proof stops (no form leaves without the study's test identity): every non-GET, every page
     * load, every request to the form's own resolved action (host and path, any method), and
     * every other GET with a query (a form a script sends by GET fetch, an image or JSONP),
     * but a style, font or media file's.
     */
    const submitStops = async (req, url, method, nav) => {
      if (nav || !["GET", "HEAD", "OPTIONS"].includes(method)) return true;
      if (formTarget(url)) return true;
      let query = "";
      try {
        query = new URL(url).search;
      } catch {
        return true;
      }
      return query.length > 1 && !SUBMIT_PASSES.has(req.resourceType());
    };
    /** The form action the URL goes to (same host, same path): its own send; null when none. */
    const formTarget = (url) => {
      const actions = state.proof?.actions ?? [];
      try {
        const u = new URL(url);
        return (
          actions.find((a) => {
            const f = new URL(a);
            return f.host === u.host && f.pathname === u.pathname;
          }) ?? null
        );
      } catch {
        return null;
      }
    };
    /** The field names a request body carries (form-encoded or a JSON object's top-level keys); never a value. */
    const bodyKeys = (body) => {
      const text = typeof body === "string" ? body.trim() : "";
      if (!text) return [];
      if (text.startsWith("{")) {
        try {
          const doc = JSON.parse(text);
          return doc && typeof doc === "object" && !Array.isArray(doc) ? Object.keys(doc) : [];
        } catch {
          return [];
        }
      }
      return [...new URLSearchParams(text).keys()];
    };
    /**
     * Fix 6: a confirmed send its form's own script makes (a link or plain button inside
     * the form; the executor's `scriptSendFields`): the request its press causes is the form's
     * send when it is a non-GET to the page's own host whose body names one of the form's
     * fields, judged exactly as the executor's tripwire judges it. Null for any other request,
     * and whenever the executor's send was a real submit control's.
     */
    const scriptTarget = async (req, url, method) => {
      if (["GET", "HEAD", "OPTIONS"].includes(method) || hostOf(url) !== pageHost()) return null;
      const fields = await page.evaluate(() => window.voqalizeExecutor?.scriptSendFields?.() ?? null).catch(() => null);
      if (!Array.isArray(fields) || !fields.length) return null;
      return bodyKeys(req.postData()).some((k) => fields.includes(k)) ? url : null;
    };

    // Routes: the last registered handles first. The guard sees every request except the
    // stand-in harness origin. One classification with the executor (sitekit
    // danger.request_dangers, DECISIONS 2026-10-19: only what is dangerous is stopped):
    // - a confirmed form submit's proof ("submit"): nothing leaves; every non-GET, every page
    //   load, every request to the form's own action and every GET with a query the click
    //   starts (a form a script sends by GET or JSONP; only styles, fonts and media pass) is
    //   stopped and recorded (with the study's test identity, the form's own send to its
    //   action goes: `sendTo` above);
    // - a dry run: every non-GET aborted (judged after the run);
    // - a live run: only what its dry run sent that sitekit allows (method + path template);
    // - a LOOK or NAVIGATE tool's run: what is not dangerous goes through, as the executor
    //   lets it live; a dangerous request is aborted and fails the tool;
    // - no tool running (reads, page loads, baselines): every non-GET aborted.
    // A request the next page makes after a navigation commits is that page's, never the
    // tool's: it is not judged as the tool's (a dangerous one is still aborted). While a tool
    // runs, every GET is judged by the executor's tripwire whoever sent it (a page load in any
    // frame as a page load: a payment provider's checkout iframe is one) and a dangerous one
    // is aborted; only whose it is depends on the next page.
    await context.route("**/*", async (route) => {
      const req = route.request();
      const url = req.url();
      const method = req.method();
      const p = state.proof;
      let nav = false;
      try {
        nav = req.isNavigationRequest();
      } catch {
        nav = false;
      }
      // The study's real send (owner decision 0, `send`: the form filled with the run's test
      // identity): only the request to the form's own resolved action goes, judged as the
      // executor judges a visitor's confirmed submit (kit_rules.py `send`); the site's answer
      // is recorded as the proof. Every other request is stopped below, as in any submit proof.
      // A form its own script sends (fix 6): the request its press causes carrying the form's fields.
      const sendTo = p?.mode === "submit" && p.send && /^https?:/.test(url) ? (formTarget(url) ?? (await scriptTarget(req, url, method))) : null;
      if (sendTo) {
        const dangers = await rules.ask({ fn: "send", method, url, body: req.postData() ?? null, document: nav, action: sendTo, page_host: pageHost() });
        if (Array.isArray(dangers) && !dangers.length) {
          try {
            const res = await route.fetch();
            p.sent.push({ method, url: shownUrl(url), status: res.status(), document: nav });
            return route.fulfill({ response: res });
          } catch (e) {
            p.sent.push({ method, url: shownUrl(url), status: null, error: clip(e.message ?? e, 120), document: nav });
            return route.abort("failed");
          }
        }
        p.refused.push({ method, url: shownUrl(url), dangers: Array.isArray(dangers) ? dangers : [String(dangers?.error ?? "no answer")] });
      }
      if (p?.mode === "submit" && /^https?:/.test(url) && (await submitStops(req, url, method, nav))) {
        p.stopped.push({ method, url: shownUrl(url), full: url, document: nav, main: isMainFrame(req), type: req.resourceType(), host: hostOf(url), keys: bodyKeys(req.postData()) });
        log.blocked_requests.push({ method, url: pathOf(url), during: state.action, phase: p.phase, why: "a form send: stopped (only the study's own send with its test identity goes)" });
        // A stopped page load is answered "204 No Content" by the kit itself (nothing reaches
        // the site): the browser then stays on the page, as an aborted load would not (it
        // shows an error page, and the executor's answer is lost with the page).
        if (nav) return route.fulfill({ status: 204, body: "" });
        return route.abort("blockedbyclient");
      }
      const ownRun = Boolean(state.tool) && recorder.on && commits === state.commits;
      if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
        const r = { method, url, body: req.postData(), type: req.resourceType(), document: nav };
        if (p?.mode === "live") {
          const verdict = await judge(p.spec, r, p.base);
          if (verdict && !verdict.background && !verdict.problem && !verdict.never?.length && p.allowed.has(liveKey(verdict))) return route.fallback();
        } else if (p?.mode === "seed") {
          // The kit's cart seed (`seedCartLine`): only an add request the add tool's passing
          // live proof sent goes; everything else is aborted. Never recorded as anyone's proof.
          const verdict = await judge(state.tool, r, null);
          if (verdict?.seen && !verdict.background && !verdict.problem && !verdict.never?.length && !verdict.personal && p.allowed.has(`${verdict.seen.method} ${verdict.template}`)) {
            p.sent.push(`${verdict.seen.method} ${verdict.template}`);
            return route.fallback();
          }
          log.blocked_requests.push({ method, url: pathOf(url), during: state.action, why: "cart seed: not an add request the add tool's proof sent" });
          return route.abort("blockedbyclient");
        } else if (!p && state.tool) {
          const verdict = await judge(state.tool, r, null);
          if (verdict?.seen && !verdict.problem && !verdict.never?.length) return route.fallback();
        }
        log.blocked_requests.push({ method, url: pathOf(url), during: state.action, ...(p ? { phase: p.phase } : {}) });
        return route.abort("blockedbyclient");
      }
      // A GET a tool's run sent (never a main-frame page load, never the next page's own) is
      // judged as the executor's tripwire judges it (kit_rules.py get): a dangerous one (a cart
      // GET outside its template, the visitor's details in a query) is aborted and counts as
      // the tool's own request, unless it is the page's own (kit_rules.py page_own: a ping or
      // a third party's pixel, map or chat request, whatever it carries; decision 8): then it
      // is stopped all the same but never counted, as a live call does not count it either.
      const mainNav = nav && isMainFrame(req);
      if (state.tool && !mainNav && /^https?:/.test(url)) {
        const type = req.resourceType();
        const why = await rules.ask({ fn: "get", tool: state.tool.index, url, page_host: pageHost(), document: nav });
        if (why) {
          const own = await rules.ask({ fn: "page_own", tool: state.tool.index, url, type, page_host: pageHost(), document: nav });
          if (ownRun) recorder.list.push({ method, url, type, getSignal: why, own: typeof own === "string" ? own : null });
          log.blocked_requests.push({ method, url: pathOf(url), during: state.action, why, ...(state.proof ? { phase: state.proof.phase } : {}) });
          return route.abort("blockedbyclient");
        }
      }
      // A payment provider's page in a frame (a card form's iframe, a gateway's checkout) is
      // never loaded by the study (owner 2026-11-10: the gateway and card entry stay the
      // visitor's): while a tool runs the GET judge above stops it as the tool's own; here,
      // whatever else runs (a read, a page load). The top frame never leaves the site
      // (refusedUrl).
      if (nav && !isMainFrame(req) && /^https?:/.test(url) && (await rules.ask({ fn: "payment_host", url, page_host: pageHost() })) === true) {
        log.blocked_requests.push({ method, url: shownUrl(url), during: state.action, why: "a payment provider's page in a frame: never loaded by the study" });
        return route.abort("blockedbyclient");
      }
      if (req.isNavigationRequest()) {
        // A pop-up or new tab's first load has no frame yet: it is that page's main frame, and
        // guarded like any other (owner decision 0: a tab a control opens is followed).
        let top = true;
        try {
          const frame = req.frame();
          top = frame === frame.page().mainFrame();
        } catch {
          top = true;
        }
        if (top) {
          const why = state.action === null ? await readRefusedWhy(url) : await refusedWhy(url, state.tool);
          if (why) {
            log.refused_navigations.push({ url: pathOf(url), why, during: state.action });
            return route.abort("blockedbyclient");
          }
          const robotsNo = await robotsWhy(url);
          if (robotsNo) {
            log.robots_skipped.push({ url: pathOf(url), why: robotsNo, line: await robots.line(url), during: state.action });
            return route.abort("blockedbyclient");
          }
          // Every site page Chromium loads is one render (page_budget.py's definition: one
          // main-frame navigation request; redirects inside it, route changes and
          // sub-resources are not pages).
          if (/^https?:/.test(url)) {
            if (stoppedOrigins.has(originOf(url))) {
              rateSkipped(url, stoppedOrigins.get(originOf(url)), state.action ?? "load");
              return route.abort("blockedbyclient");
            }
            await pace(url);
            // Stopped by another unit while this load waited its turn.
            if (stoppedOrigins.has(originOf(url))) {
              rateSkipped(url, stoppedOrigins.get(originOf(url)), state.action ?? "load");
              return route.abort("blockedbyclient");
            }
            loads.used++;
            loads.by_step[currentStep] = (loads.by_step[currentStep] ?? 0) + 1;
          }
        }
      }
      return route.fallback();
    });
    await context.route(`${HARNESS_ORIGIN}/**`, (route) => {
      const path = new URL(route.request().url()).pathname;
      if (path === "/guard.html") return route.fulfill({ status: 200, contentType: "text/html; charset=utf-8", body: GUARD_HTML });
      if (path === "/executor.js") return route.fulfill({ status: 200, contentType: "text/javascript; charset=utf-8", body: executorJs });
      return route.fulfill({ status: 404, body: "" });
    });

    // Every request a page makes while a proof listens: method, URL, type, body (judged by
    // sitekit: only the dispatcher keys and the body's key names are ever kept), and whether
    // it came after a main-frame navigation committed (`newPage`: the next page's own).
    const recorder = { on: false, list: [] };
    // Main-frame documents committed: a request made after one is the new page's, never the
    // tool's (item 4, owner 2026-10-19). Counted when the frame commits the new document
    // (`framenavigated` after a main-frame navigation's final response), not on the response:
    // what the old page sends while it unloads (pagehide beacons) is still the tool's run's,
    // and a same-document route change (history.pushState) is no new page.
    let commits = 0;
    const responded = new WeakSet();
    context.on("response", (res) => {
      try {
        const req = res.request();
        if (req.isNavigationRequest() && isMainFrame(req) && !(res.status() >= 300 && res.status() < 400)) responded.add(req.frame().page());
      } catch {
        /* the frame went */
      }
    });
    context.on("page", (pg) => {
      pg.on("framenavigated", (frame) => {
        if (frame !== pg.mainFrame() || !responded.has(pg)) return;
        responded.delete(pg);
        commits += 1;
      });
    });
    context.on("request", (req) => {
      if (!recorder.on) return;
      const url = req.url();
      try {
        const u = new URL(url);
        if (!/^https?:$/.test(u.protocol) || u.host.endsWith(".test-kit.invalid")) return;
      } catch {
        return;
      }
      const nav = req.isNavigationRequest();
      const method = req.method();
      recorder.list.push({ method, url, type: req.resourceType(), document: nav && isMainFrame(req), body: ["GET", "HEAD", "OPTIONS"].includes(method) ? null : req.postData(), newPage: commits !== state.commits });
    });
    const listen = () => {
      recorder.list = [];
      state.commits = commits;
      recorder.on = true;
    };
    const stopListening = () => {
      recorder.on = false;
      return recorder.list.splice(0);
    };
    const nonGet = (list) => list.filter((r) => !["GET", "HEAD", "OPTIONS"].includes(r.method));

    // The guard page (it has the executor loaded).
    guard = await context.newPage();
    await guard.goto(`${HARNESS_ORIGIN}/guard.html`);
    await guard.waitForFunction(() => window.voqalizeExecutor, null, { timeout: 15_000 }).catch(() => {
      log.notes.push("the guard page did not load the executor");
    });

    const page = await context.newPage();
    page.setDefaultTimeout(ACTION_TIMEOUT_MS);
    page.on("framenavigated", (f) => {
      if (f === page.mainFrame()) docSeq += 1;
    });
    // The page's width, and at phone width a touch screen (Chromium's touch emulation): the
    // controls a site shows only on phones are shown the way a phone shows them.
    const cdp = await context.newCDPSession(page).catch(() => null);
    const setWidth = async (viewport) => {
      const phone = viewport === "phone";
      await page.setViewportSize(phone ? PHONE : VIEWPORT).catch(() => undefined);
      await cdp?.send("Emulation.setTouchEmulationEnabled", { enabled: phone, ...(phone ? { maxTouchPoints: PHONE_TOUCH_POINTS } : {}) }).catch(() => undefined);
    };

    // ─── Helpers ──────────────────────────────────────────────────────────────

    const waitEvent = async (pred, ms, from) => {
      const end = Date.now() + ms;
      for (;;) {
        const e = events.slice(from).find(pred);
        if (e) return e;
        if (Date.now() > end) return null;
        await sleep(100);
      }
    };
    const lastEvent = (name, from) => [...events.slice(from)].reverse().find((e) => e.event === name) ?? null;
    const ready = () => page.waitForFunction(() => window.__vq && window.__vq.ready, null, { timeout: 10_000 }).catch(() => undefined);

    // A sample that takes a payment, judged from the HTML its server sent (kit_rules.py
    // `payment_page`, the playbook's read_rules.payment_page), never by a word in its URL. Owner
    // 2026-11-10 (payment-page forms follow the form rule): it is sampled like any page and its
    // form proven like any form, but its send is never made (runSubmit: stopped before it leaves
    // the browser, even with the study's test identity) and the payment provider's own pages
    // and frames are never loaded (the route below). Path -> why, or null; listed in
    // log.payment_pages.
    const paymentPages = new Map();
    const notePayment = (u, pays) => {
      if ((log.payment_pages ??= []).some((n) => normPath(n.url) === normPath(keep(u)))) return;
      log.payment_pages.push({ url: keep(u), why: pays });
      log.notes.push(`sample ${keep(u)}: ${pays}; its form is proven, never sent, and the payment provider is never loaded`);
    };
    /** The sample at `u` takes a payment (`paymentPages`): its form's send is never made. */
    const takesPayment = (u) => Boolean(paymentPages.get(normPath(keep(u))));
    /** Open a site path; null when refused or failed (logged). `sample`: a page-type read or
     * the page a tool or component is proven on (one that takes a payment is noted). */
    const open = async (path, why, { sample = false } = {}) => {
      let url;
      try {
        url = new URL(path, origin).href;
      } catch {
        log.skipped.push({ url: path, why: "not a URL", for: why });
        return null;
      }
      const refused = (await readRefusedWhy(url)) ?? (await robotsWhy(url));
      if (refused) {
        log.skipped.push({ url: pathOf(url), why: refused, for: why });
        return null;
      }
      let served = null;
      if (stoppedOrigins.has(originOf(url))) {
        rateSkipped(url, stoppedOrigins.get(originOf(url)), why);
        return null;
      }
      // Another unit's rate-limit backoff on this origin: wait it out before the load's own
      // timeout starts.
      if (!isLoopback(url)) await waitHold(url);
      let from = events.length;
      const t0 = Date.now();
      let status = null;
      let challenge = null;
      for (;;) {
        let res;
        try {
          const nav = watchNav(page);
          res = await page.goto(url, { waitUntil: "domcontentloaded", timeout: LOAD_TIMEOUT_MS });
          const ch = await waitOutChallenge(page, nav, res);
          res = ch.res;
          served = res ?? null;
          challenge = challengeNote(ch);
          status = res?.status() ?? null;
          if (ch.still.length) {
            // Still a browser check after the wait: a blocked load, never clicked.
            log.loads.push({ url: pathOf(url), for: why, status, challenge, blocked: true });
            log.skipped.push({ url: pathOf(url), why: `blocked: ${challenge}`, for: why, challenge: true });
            await page.goto("about:blank").catch(() => {});
            return null;
          }
          if (ch.waitedS !== null) {
            // The real page's events only, not the check page's.
            const doc = docSeq;
            const first = events.findIndex((e, i) => i >= from && e.doc === doc);
            from = first < 0 ? events.length : first;
          }
        } catch (e) {
          log.loads.push({ url: pathOf(url), for: why, error: clip(e.message ?? e, 200) });
          return null;
        }
        if (!rateStatuses.has(status)) {
          rateOk(url);
          break;
        }
        const verdict = await rateRefused(url, status, res?.headers()["retry-after"] ?? null);
        if (!verdict.retry) {
          await page.goto("about:blank").catch(() => {});
          rateSkipped(url, verdict.why, why);
          return null;
        }
      }
      const landed = page.url();
      const landedWhy = await readRefusedWhy(landed);
      if (landedWhy) {
        await page.goto("about:blank");
        log.skipped.push({ url: pathOf(url), why: `redirected to ${pathOf(landed)}: ${landedWhy}`, for: why });
        return null;
      }
      if (sample) {
        const at = normPath(keep(landed));
        if (!paymentPages.has(at)) {
          const html = served ? await served.text().catch(() => null) : null;
          const pays = html ? await rules.ask({ fn: "payment_page", url: landed, html }) : null;
          paymentPages.set(at, typeof pays === "string" && pays ? pays : null);
          if (at !== normPath(keep(url))) paymentPages.set(normPath(keep(url)), paymentPages.get(at));
        }
        if (paymentPages.get(at)) notePayment(url, paymentPages.get(at));
      }
      const pv = await waitEvent((e) => e.event === "page_viewed", settle + EVENT_GRACE_MS, from);
      log.loads.push({ url: pathOf(url), for: why, status, ms: Date.now() - t0, page_type: pv?.payload.page_type ?? null, ...(challenge ? { challenge } : {}) });
      await ready();
      await pushBackground();
      return { from, pageViewed: pv, url: keep(landed) };
    };
    /** Why a target could not be loaded, as a row says it: robots.txt, a stopped origin, else not found. */
    const notLoaded = (robotsFrom, skipFrom, what) => {
      const robotsHit = log.robots_skipped.slice(robotsFrom)[0] ?? null;
      if (robotsHit) return { code: NOT_TESTABLE_ROBOTS, detail: robotsDetail(robotsHit.url, robotsHit.line ?? robotsHit.why), robots: robotsHit };
      if (log.skipped.slice(skipFrom).some((x) => x.rate_limited)) return { code: KIT_ERROR.rateCode, detail: rateDetail() };
      const checked = log.skipped.slice(skipFrom).find((x) => x.challenge);
      if (checked) return { code: "target_not_found", detail: `not exercised: ${what} stayed behind a browser check (${checked.why}; see the log)` };
      return { code: "target_not_found", detail: `not exercised: ${what} did not load (see the log)` };
    };

    let shots = 0;
    const screenshot = async (name) => {
      if (shots >= limits.SCREENSHOTS_MAX || page.url() === "about:blank") return undefined;
      const file = `${run.id}-u${unit.index}-${name}`.toLowerCase().replace(/[^a-z0-9_-]+/g, "-").slice(0, 60);
      for (const region of SHOT_CLIPS) {
        try {
          const buf = await page.screenshot({ type: "png", ...(region ? { clip: region } : {}), timeout: 15_000 });
          if (buf.length <= limits.SCREENSHOT_MAX_BYTES) {
            await writeFile(join(shotsDir, `${file}.png`), buf);
            shots++;
            return `checks/screenshots/${file}.png`;
          }
        } catch {
          return undefined;
        }
      }
      return undefined;
    };

    const backgroundLog = [];
    async function pushBackground() {
      if (!bgByType.size) return;
      await page.evaluate((b) => window.__vq?.setBackground?.(b), Object.fromEntries(bgByType)).catch(() => undefined);
    }
    /** A page's baseline as known now, never waiting: {page, url, page_type, patterns, seen, taken}. */
    const baselineOf = (url, pageType) => {
      const key = keep(url);
      if (!baselines.has(key)) baselines.set(key, { page: key, url, page_type: pageType, patterns: [], seen: [], taken: false });
      return baselines.get(key);
    };
    /**
     * K3: take a page's idle baseline (once): load it again and watch it for --baseline-ms with
     * nothing clicked or typed. Only when a proof counted a non-GET request; what it saw that
     * sitekit allows becomes its page type's background_requests.
     */
    // Baselines are the run's (one per page, whichever unit needs it first): a unit that finds
    // one being taken waits for it (`ready`) before judging by it.
    const takeBaseline = (base, why, wanted = []) => {
      base.taken = true;
      base.ready = watchIdle(base, why, wanted);
      return base.ready;
    };
    const watchIdle = async (base, why, wanted) => {
      if (opts.baselineMs <= 0) return base;
      if (!(await open(base.url, `idle baseline for ${why}`))) return base;
      listen();
      const t0 = Date.now();
      await sleep(opts.baselineMs);
      // Learn the page's own rhythm (problem 14): while a request the proof counted has not
      // been seen idle, keep watching, up to BASELINE_LEARN_MAX_MS in all (a page whose
      // telemetry comes every 20-30 s no longer needs a hand-set --baseline-ms). A request
      // the page never sends idle is the tool's, and costs the wait once per page.
      const idleHas = (w) => nonGet(recorder.list).some((r) => {
        const p = asPattern(r);
        return p && samePattern(p, w);
      });
      while (wanted.some((w) => !idleHas(w)) && Date.now() - t0 < Math.max(opts.baselineMs, BASELINE_LEARN_MAX_MS)) await sleep(250);
      const learnedMs = Date.now() - t0;
      const seen = nonGet(stopListening());
      for (const r of seen) {
        const p = asPattern(r);
        if (p && !base.patterns.some((x) => samePattern(x, p))) base.patterns.push(p);
      }
      base.seen = seen.map((r) => ({ method: r.method, url: shownUrl(r.url), type: r.type }));
      log.baselines_taken.push({ page: base.page, page_type: base.page_type, ms: opts.baselineMs, watched_ms: learnedMs, for: why, non_get: base.seen.length });
      const kept = bgByType.get(base.page_type) ?? [];
      for (const p of base.patterns) {
        if (!["POST", "PUT", "PATCH", "DELETE"].includes(p.method) || kept.some((x) => samePattern(x, p))) continue;
        if ((await rules.ask({ fn: "background_problem", method: p.method, path: p.path, host: p.host, page_host: pageHost() })) === null) kept.push(p);
      }
      if (kept.length) bgByType.set(base.page_type, kept);
      await pushBackground();
      return base;
    };
    const shownUrl = (u) => {
      try {
        const x = new URL(u);
        return (siteOrigins.includes(x.origin) ? "" : x.origin) + x.pathname;
      } catch {
        return clip(u, 160);
      }
    };
    /** One non-GET request of a run of `spec` judged by sitekit (kit_rules.py `request`). */
    const judge = async (spec, r, base) => {
      if (base?.ready) await base.ready;
      return rules.ask({ fn: "request", tool: spec.index, method: r.method, url: r.url, body: r.body ?? null, type: r.type, document: Boolean(r.document), page_host: pageHost(), baseline: base?.patterns ?? [] });
    };
    /** A run's non-GET requests judged: counted (the tool's own: {seen, problem, never, personal, template}), background (not the tool's, with why: a ping, a third party, the idle baseline, the next page's own). */
    const judgeAll = async (spec, list, base, label) => {
      const counted = [];
      const background = [];
      const seen = [];
      // A GET the route aborted because it trips the executor's tripwire: the tool's, unless it
      // is the page's own (decision 8: a third party's pixel or map request), which a live call
      // does not hold against the tool either.
      for (const r of list.filter((x) => x.getSignal)) {
        const path = new URL(r.url).pathname;
        if (r.own) {
          background.push({ method: r.method, url: shownUrl(r.url), type: r.type, why: r.own });
          seen.push({ method: r.method, url: shownUrl(r.url), type: r.type, same_origin: siteOrigins.includes(originOf(r.url)), background: r.own });
          continue;
        }
        counted.push({ seen: { method: r.method, path }, background: null, problem: `a GET the executor's tripwire refuses (${r.getSignal})`, never: [r.getSignal], personal: r.getSignal === "personal_query", template: path, url: shownUrl(r.url) });
        seen.push({ method: r.method, url: shownUrl(r.url), type: r.type, same_origin: siteOrigins.includes(originOf(r.url)), background: null });
      }
      for (const r of nonGet(list)) {
        if (r.newPage) {
          background.push({ method: r.method, url: shownUrl(r.url), type: r.type, why: "new_page" });
          seen.push({ method: r.method, url: shownUrl(r.url), type: r.type, same_origin: siteOrigins.includes(originOf(r.url)), background: "new_page" });
          continue;
        }
        let v = await judge(spec, r, base);
        // No answer is never a pass: the request counts, with why.
        if (!v?.seen) v = { seen: { method: r.method, path: new URL(r.url).pathname }, background: null, problem: `the request rules could not answer${v?.error ? `: ${v.error}` : ""}`, never: [], personal: false, template: new URL(r.url).pathname };
        if (v.background) background.push({ method: r.method, url: shownUrl(r.url), type: r.type, why: v.background });
        else counted.push({ ...v, url: shownUrl(r.url) });
        seen.push({ method: r.method, url: shownUrl(r.url), type: r.type, same_origin: siteOrigins.includes(originOf(r.url)), background: v.background ?? null });
      }
      return { counted, background: background.slice(0, 20), ignored: background, seen };
    };
    /**
     * A run's requests judged, with the page's baseline taken first when it counted one and
     * none was taken yet (K3; `retake`: false in a live run, whose page state matters), and
     * noted in checks/kit-background-requests.json.
     */
    const judgeRun = async (spec, raw, base, label, retake = true) => {
      if (base.ready) await base.ready;
      let judged = await judgeAll(spec, raw, base, label);
      if (retake && judged.counted.length && !base.taken) {
        // What the baseline waits to see idle: every counted request (decision 8: what the page
        // sends idle is its own, whatever it carries).
        const wanted = nonGet(raw).filter((r) => !r.newPage).map(asPattern).filter(Boolean);
        const counted = judged.counted.map((c) => `${c.seen.method} ${c.seen.path ?? ""}`);
        await takeBaseline(base, label, wanted.filter((w) => counted.some((s) => s === `${w.method} ${w.path}`)));
        judged = await judgeAll(spec, raw, base, label);
      }
      if (judged.seen.length || base.seen.length) {
        backgroundLog.push({ proof: label, page: base.page, page_type: base.page_type, baseline_ms: base.taken ? opts.baselineMs : 0, ignored: judged.ignored, non_get: judged.seen, baseline_non_get: base.seen, baseline: base.patterns });
      }
      return judged;
    };

    if (unit.home) {
      // Where the site really lives: the home page's final origin, if it is one of ours.
      try {
        const home = new URL("/", origin).href;
        for (;;) {
          if (stoppedOrigins.has(originOf(home))) {
            rateSkipped(home, stoppedOrigins.get(originOf(home)), "home");
            break;
          }
          const nav = watchNav(page);
          const ch = await waitOutChallenge(page, nav, await page.goto(home, { waitUntil: "domcontentloaded", timeout: LOAD_TIMEOUT_MS }));
          const res = ch.res;
          if (ch.still.length) {
            log.notes.push(`home page blocked: ${challengeNote(ch)}`);
            break;
          }
          if (!rateStatuses.has(res?.status() ?? null)) {
            rateOk(home);
            break;
          }
          const verdict = await rateRefused(home, res.status(), res.headers()["retry-after"] ?? null);
          if (!verdict.retry) {
            rateSkipped(home, verdict.why, "home");
            break;
          }
        }
        const landed = new URL(page.url()).origin;
        if (landed !== origin && siteOrigins.includes(landed)) {
          log.notes.push(`${origin} redirects to ${landed}: testing on ${landed}`);
          origin = landed;
        }
      } catch (e) {
        log.notes.push(`home page did not load: ${clip(e.message ?? e, 150)}`);
      }
    }

    const matches = [];
    const itemReads = [];
    const actions = [];
    if (unit.reads) {
      step("reads");
      const matched = new Map();
      let itemsRead = 0;
      const itemSamples = samples.filter((s) => itemTypes.has(s.expected));
      for (const s of [...samples, ...oneOffs.map((u) => ({ url: u, expected: "other" }))]) {
        // The item-read minimum, then one more for the 90 % rule's spare, is enough.
        if (itemTypes.has(s.expected) && itemsRead >= Math.min(ITEM_READS_REQUIRED, itemSamples.length) + 1) continue;
        const loaded = await open(s.url, `page type ${s.expected}`, { sample: true });
        if (!loaded) continue;
        const got = loaded.pageViewed?.payload.page_type ?? "none";
        matches.push({ url: keep(s.url), expected: s.expected, got });
        if (got !== s.expected) continue;
        if (!matched.has(got)) matched.set(got, []);
        matched.get(got).push(loaded.url);
        const type = typeById.get(got);
        if (itemTypes.has(got)) {
          itemsRead++;
          const ev = await waitEvent((e) => e.event === "item_viewed", EVENT_GRACE_MS, loaded.from);
          const headings = await page.evaluate(PAGE_HEADINGS).catch(() => []);
          itemReads.push(itemRead(loaded.url, itemFields(type), ev?.payload.item ?? null, headings));
        } else if (listingTypes.has(got)) {
          // The read with cards: a store that draws them late sends them in a later ListingViewed (fix 5).
          const ev = (await waitEvent((e) => e.event === "listing_viewed" && e.payload.cards?.length > 0, EVENT_GRACE_MS, loaded.from)) ?? lastEvent("listing_viewed", loaded.from);
          const read = listingRead(loaded.url, ev?.payload ?? null);
          itemReads.push(read);
          // open_item from the first card: it must land on an item page.
          const card = ev?.payload.cards?.[0];
          if (card?.ref && itemKinds.size) actions.push(await navigateRow("open_item", { item_ref: card.ref }, loaded.url, (pv) => (itemKinds.has(pv?.payload.page_type) ? null : `landed on ${pv?.payload.page_type ?? "no page view"}, not an item page`), plan.reads_key));
        }
      }
      for (const [t, urls] of matched) pagesByType.set(t, urls);
    }

    // ─── 2. The page map: each entry opened by the executor's navigate command ──

    /** One navigation through the executor (a page-map entry, or open_item), from the page the browser is on. */
    async function navigateRow(command, payload, at, check, key) {
      const from = events.length;
      const t0 = Date.now();
      const robotsFrom = log.robots_skipped.length;
      const skipFrom = log.skipped.length;
      const navFrom = log.refused_navigations.length;
      state.action = command;
      let result;
      const nav = watchNav(page);
      try {
        await ready();
        result = await page.evaluate((a) => window.__vq.run(a), { command, payload: { ...payload, confirmed_leave: false } });
      } catch (e) {
        result = /context was destroyed|navigat/i.test(String(e.message ?? e)) ? { ok: true, navigating: true } : { ok: false, code: "unsupported_action", step_index: null, detail: `${KIT_ERROR.prefix}: ${clip(e.message ?? e, 150)}` };
      }
      let ok = result.ok === true;
      let detail = result.detail ?? "";
      let code = ok ? null : (result.code ?? "unsupported_action");
      let pv = ok ? await waitEvent((e) => e.event === "page_viewed", settle + EVENT_GRACE_MS + 4000, from) : null;
      // Landed on a browser check: waited out in the page (never clicked), then the real
      // page's view; still a check after the wait: the navigation is blocked.
      const ch = await waitOutChallenge(page, nav, null);
      if (ok && ch.still.length) {
        ok = false;
        code = "target_not_found";
        detail = `landed on a browser check: ${challengeNote(ch)}`;
        log.skipped.push({ url: pathOf(page.url()), why: `blocked: ${challengeNote(ch)}`, for: command, challenge: true });
      } else if (ok && pv && pv.doc !== docSeq) {
        const doc = docSeq;
        pv = await waitEvent((e) => e.event === "page_viewed" && e.doc === doc, settle + EVENT_GRACE_MS + 4000, from);
      }
      if (ok && !pv) {
        ok = false;
        code = "target_not_found";
        detail = "no page view followed the navigation";
      }
      if (ok) {
        const problem = check(pv);
        if (problem) {
          ok = false;
          code = "target_not_found";
          detail = problem;
        }
      }
      if (log.refused_navigations.length > navFrom) {
        for (const r of log.refused_navigations.slice(navFrom)) r.flagged = true;
        ok = false;
        code = "refused_target";
        detail = REFUSED_NAV_DETAIL;
      }
      const evidence = { landed: pathOf(page.url()), landed_page_type: pv?.payload.page_type ?? null };
      if (!ok) {
        const robotsHit = log.robots_skipped.slice(robotsFrom).find((r) => r.during === command);
        if (robotsHit) {
          code = NOT_TESTABLE_ROBOTS;
          detail = robotsDetail(robotsHit.url, robotsHit.line ?? robotsHit.why);
          evidence.robots = { url: robotsHit.url, line: robotsHit.line ?? null };
        } else if (log.skipped.slice(skipFrom).some((s) => s.rate_limited && s.for === command)) {
          code = KIT_ERROR.rateCode;
          detail = rateDetail();
        }
      }
      state.action = null;
      const shot = await screenshot(`${command}-${actions.length + 1}`);
      return {
        action: command, url: at, args: payload, ok, code, step_index: ok ? null : (result.step_index ?? null),
        ...(detail ? { detail: clip(detail, 300) } : {}), cache_key: key, evidence,
        ...(shot ? { screenshot: shot } : {}), duration_ms: Date.now() - t0,
      };  // prettier-ignore
    }

    /** `u` (a path is on `o`) is on origin `o`. */
    const sameOrigin = (u, o) => {
      try {
        return new URL(u, o).origin === new URL(o).origin;
      } catch {
        return false;
      }
    };
    /** The same page, its query and trailing slash aside. */
    const samePage = (a, b) => {
      try {
        return normPath(pathOf(new URL(a, origin).href)) === normPath(pathOf(new URL(b, origin).href));
      } catch {
        return false;
      }
    };
    /** A page whose path a cart or checkout page type matches: the executor's leave guard holds it. */
    const leaveGuarded = (u) => {
      let path;
      try {
        path = new URL(u, origin).pathname;
      } catch {
        return false;
      }
      return pageTypes.some(
        (t) =>
          LEAVE_GUARDED_KINDS.has(t.kind) &&
          (t.match?.url_patterns ?? []).some((pattern) => {
            try {
              return new RegExp(pattern).test(path);
            } catch {
              return false;
            }
          }),
      );
    };
    /**
     * Where a page-map entry's navigate proof starts (TARGETGRID problem 11): the home sample,
     * or, when the entry IS that page (opening the page you are on moves nothing, so no page
     * view follows), another page of the site: another page-map entry, then a sample page.
     * Never a cart or checkout page: the executor leaves one only with the visitor's OK
     * (confirmed_leave), so a proof started there fails on the guard, not on the entry.
     * null when the site gives no other page.
     */
    const startFor = (p) => {
      const home = (inventory.types?.home ?? [])[0] ?? "/";
      if (!samePage(home, p.path)) return home;
      // An entry on another host is that host's page (fix 3: never its path at the primary).
      // A start on the entry's own host is preferred; failing that, a page on another of the
      // site's hosts, from which the page move goes across (fix 4).
      const at = (x) => (x.origin && !mapped ? new URL(x.path, new URL(x.origin).origin).href : x.path);
      const others = [
        ...plan.pages.filter((x) => !LEAVE_GUARDED_KINDS.has(x.kind)).map(at),
        ...samples.filter((s) => !LEAVE_GUARDED_KINDS.has(typeById.get(s.expected)?.kind)).map((s) => s.url),
        ...oneOffs,
      ]
        .filter((u) => typeof u === "string" && u)
        .filter((u) => !leaveGuarded(u))
        .map(keep)
        .filter((u) => !(sameOrigin(u, origin) && samePage(u, p.path)));
      return others.find((u) => sameOrigin(u, origin)) ?? others[0] ?? null;
    };
    /**
     * A direct load as the proof of an entry (owner, fix.md C11): opened by the browser
     * itself; it passes when a page view followed on the entry's own path. `tried`: why the
     * navigate proof did not stand (kept in the evidence).
     */
    const directLoadRow = async (p, tried) => {
      const t0 = Date.now();
      const robotsFrom = log.robots_skipped.length;
      const skipFrom = log.skipped.length;
      // An entry on another host of the site (`Page.origin`) loads at its own origin.
      const target = p.origin && !mapped ? new URL(p.path, new URL(p.origin).origin).href : p.path;
      const loaded = await open(target, `direct load ${p.target}`);
      const at = pathOf(new URL(target, origin).href);
      const evidence = { proof: "direct_load", ...(tried ? { navigate_tried: clip(tried, 200) } : {}) };
      if (!loaded) {
        const why = notLoaded(robotsFrom, skipFrom, p.path);
        return { action: p.action, url: at, args: p.args, ok: false, code: why.code, step_index: null, detail: clip(`${why.detail}; tried: a direct load of ${p.path}${tried ? ` after ${tried}` : ""}`, 300), cache_key: p.key, evidence };
      }
      const landed = pathOf(page.url());
      const pt = loaded.pageViewed?.payload.page_type ?? null;
      Object.assign(evidence, { landed, landed_page_type: pt });
      let detail = null;
      if (!loaded.pageViewed) detail = `no page view followed a direct load of ${p.path} (tried: loaded it and waited ${Math.round((settle + EVENT_GRACE_MS) / 1000)} s; seen: the page at ${landed}; hint: the watcher did not start here: check the page type's match)`;
      else if (!samePage(landed, p.path)) detail = `a direct load of ${p.path} landed on ${landed} (tried: loading it directly; seen: a redirect; hint: map the page where it lands)`;
      const shot = await screenshot(`${p.action}-${actions.length + 1}`);
      return { action: p.action, url: at, args: p.args, ok: detail === null, code: detail ? "target_not_found" : null, step_index: null, ...(detail ? { detail: clip(detail, 300) } : {}), cache_key: p.key, evidence, ...(shot ? { screenshot: shot } : {}), duration_ms: Date.now() - t0 };
    };

    if (unit.pages.length) {
      step("page map");
      for (const p of unit.pages) {
        // An entry on another host of the site (`Page.origin`, owner decision 6) is
        // proven at its own origin: from that host's home page, where it opens by its
        // path. A run mapped onto a mirror (--origin) has only the one origin.
        const own = p.origin && !mapped ? new URL(p.origin).origin : null;
        const start = own ? new URL("/", own).href : startFor(p);
        const isStart = samePage(own ? "/" : (inventory.types?.home ?? [])[0] ?? "/", p.path);
        if (start === null) {
          actions.push(await directLoadRow(p, "no other page of the site to start a navigation from"));
          continue;
        }
        const robotsFrom = log.robots_skipped.length;
        const skipFrom = log.skipped.length;
        const loaded = await open(start, `navigate ${p.target}`);
        if (!loaded) {
          const why = notLoaded(robotsFrom, skipFrom, start);
          if (isStart && why.code === "target_not_found") {
            actions.push(await directLoadRow(p, `the start page ${pathOf(new URL(start, origin).href)} did not load`));
            continue;
          }
          actions.push({ action: p.action, url: pathOf(new URL(start, origin).href), args: p.args, ok: false, code: why.code, step_index: null, detail: why.detail, cache_key: p.key });
          continue;
        }
        const landed = () => {
          if (own && new URL(page.url()).origin !== own) return `landed on ${new URL(page.url()).origin}, not ${own}`;
          // An entry with no origin is the primary's, wherever its proof started.
          if (!own && !mapped && new URL(page.url()).origin !== origin) return `landed on ${new URL(page.url()).origin}, not ${origin}`;
          return samePage(page.url(), p.path) ? null : `landed on ${pathOf(page.url())}, not ${p.path}`;
        };
        const row = await navigateRow(p.action, p.args, loaded.url, landed, p.key);
        // The start page itself: a navigate from another page that did not stand is
        // proven by a direct load instead (never one the guard, robots.txt or a rate limit stopped).
        if (!row.ok && isStart && row.code === "target_not_found") actions.push(await directLoadRow(p, `opening it from ${loaded.url}: ${row.detail ?? row.code}`));
        else actions.push(row);
      }
    }

    // ─── 3. Component reads: each declared state once, on a sample page of its type ──

    const componentReads = [];
    if (unit.components.length) step("component reads");
    const compsByType = new Map();
    for (const c of unit.components) compsByType.set(c.page_type, [...(compsByType.get(c.page_type) ?? []), c]);
    for (const [pageType, list] of compsByType) {
      // A component is read on the first of the type's samples it is on (test run 2, #6: a
      // section only some pages of a type carry); one load per sample, the next sample only
      // for the components the earlier ones lacked. Found on none: the first sample's read.
      const urls = (pagesByType.get(pageType) ?? []).slice(0, SAMPLE_CHOICE_MAX);
      const rowsOf = new Map(); // component id -> its rows (the first sample's until found)
      let left = list;
      for (let i = 0; i < Math.max(urls.length, 1) && left.length; i++) {
        const url = urls[i];
        const skipFrom = log.skipped.length;
        await setWidth("desktop");
        const loaded = url ? await open(url, `component reads ${pageType}`, { sample: true }) : null;
        // Skipped for a stopped origin (W6-D): nothing was read, so nothing replaces earlier reads.
        if (!loaded && log.skipped.slice(skipFrom).some((x) => x.rate_limited)) break;
        const notHere = [];
        for (const c of left) {
          const found = loaded ? await page.evaluate(([pt, id]) => window.__vq.componentFound(pt, id), [pageType, c.id]).catch(() => false) : false;
          if (!found && i > 0) {
            notHere.push(c);
            continue;
          }
          const rows = [];
          for (const name of c.states) {
            let value = null;
            let threw = false;
            if (loaded) {
              try {
                value = await page.evaluate(([pt, id, n]) => window.__vq.readState(pt, id, n), [pageType, c.id, name]);
              } catch {
                threw = true;
              }
            }
            if (Array.isArray(value)) value = value.map((v) => clip(String(v), 200));
            else if (typeof value === "string") value = clip(value, 200);
            else if (value !== null && !["number", "boolean"].includes(typeof value)) value = null;
            rows.push({ page_type: pageType, component: c.id, state: name, url: url ? keep(url) : "", ok: Boolean(loaded) && found && !threw, value, cache_key: c.key });
          }
          rowsOf.set(c.id, rows);
          if (!found) notHere.push(c);
        }
        left = notHere;
      }
      for (const c of list) componentReads.push(...(rowsOf.get(c.id) ?? []));
    }

    // ─── 4. Site tools: one path for every tool (CURRENT RULES 21, 23) ─────────

    const toolRows = [];
    let toolSeq = 0;
    // TOOL_TIMEOUT_MS, the page-ready wait a run may take first (a still-drawing page), its
    // last page's settle, the events.
    const toolWaitMs = limits.TOOL_TIMEOUT_MS + limits.TOOL_PAGE_READY_MS + settle + EVENT_GRACE_MS;
    // A label as the read-back may show it: case, spacing and a count ("Small (12)") aside.
    const normLabel = (v) => String(v ?? "").replace(/\s*[([]\s*\d[\d,.]*\s*[)\]]\s*$/, "").replace(/\s+/g, " ").trim().toLowerCase();
    const flat = (v) => (Array.isArray(v) ? v.flatMap(flat) : v === null || v === undefined || typeof v === "object" ? [] : [String(v)]);
    const normState = (st) => Object.fromEntries(Object.entries(st ?? {}).filter(([k]) => k !== "count").map(([k, v]) => [k, Array.isArray(v) ? v.map(normLabel).sort() : typeof v === "string" ? normLabel(v) : v]));
    /** The listing as the page shows it now, when its page type reads one: count, first cards, page, sort. */
    const snap = async (from, reread) => {
      const pageType = lastEvent("page_viewed", 0)?.payload.page_type ?? null;
      const out = { url: pathOf(page.url()), page_type: pageType };
      if (!listingTypes.has(pageType)) return out;
      let ev = null;
      if (reread) {
        const at = events.length;
        await page.evaluate(() => window.__vq?.ctx?.reread("listing")).catch(() => undefined);
        ev = await waitEvent((e) => e.event === "listing_viewed", 2_500, at);
      }
      ev ??= lastEvent("listing_viewed", from);
      if (ev) {
        Object.assign(out, { count: ev.payload.count ?? null, cards: (ev.payload.cards ?? []).slice(0, 12).map((c) => stableJson(c.ref)), page: ev.payload.page ?? null, sort: ev.payload.sort ?? null });
        // The applied filters the listing read shows (chips, ticked facets), when it reads any.
        const filters = Object.fromEntries(Object.entries(ev.payload.filters ?? {}).filter(([, v]) => Array.isArray(v) && v.length).map(([k, v]) => [k, v.map(normLabel).sort()]));
        if (Object.keys(filters).length) out.filters = filters;
      } else Object.assign(out, { cards: [] });
      return out;
    };
    /**
     * Fix 7 (test run 2026-11-09): a listing tool whose run leaves no card the listing read
     * can see still proves itself when something else shows it applied, in this order: the
     * result count changed, its query changed (a filter or sort in the URL), the page
     * number or the sort the listing reads changed, the applied filters changed (a chip
     * shown), or its read-back shows the control set to every value asked (a ticked facet,
     * the chosen sort). null when nothing does.
     */
    const appliedBy = (tool, args, before, after, report, pageType) => {
      // Only on the listing the tool started on: a tool that opened another page (a search's
      // results page showing a spinner and no products) proves nothing by it (Suta v14 F2).
      if (!listingTypes.has(before.page_type) || before.page_type !== after.page_type || normPath(before.url) !== normPath(after.url)) return null;
      const differs = (k) => after[k] !== undefined && after[k] !== null && stableJson(before[k] ?? null) !== stableJson(after[k]);
      if (Number.isInteger(before.count) && Number.isInteger(after.count) && before.count !== after.count) return "count";
      if (before.url !== after.url) return "address";
      if (differs("page")) return "page";
      if (differs("sort")) return "sort";
      if (differs("filters")) return "filters";
      const asked = (tool.args ?? []).some((a) => (a.kind === "enum" || a.kind === "enum_multi") && args[a.name] !== undefined && args[a.name] !== null);
      const shows = (tool.read_back ?? []).some((rb) => rb.what === "state") && flat(Object.values(report?.state ?? {})).length > 0;
      if (asked && shows && readbackOk(tool, args, report, pageType)) return "control_state";
      return null;
    };
    /** The read-back shows what was asked: each chosen enum value checked or active (a count
     *  beside it aside), a page number the page now on; a tool that reads back no state only
     *  needs its ToolRan. */
    const readbackOk = (tool, args, report, pageType) => {
      if (!report) return false;
      if (!(tool.read_back ?? []).some((rb) => rb.what === "state")) return true;
      const shown = flat(Object.values(report.state ?? {})).map(normLabel);
      for (const a of tool.args ?? []) {
        const v = args[a.name];
        if (v === undefined || v === null) continue;
        if (a.kind === "enum" || a.kind === "enum_multi") {
          // A value shows by its label, or by its site value where the state is the URL's.
          const values = (typeById.get(pageType)?.components ?? []).find((c) => c.id === a.from_component)?.values ?? [];
          for (const label of Array.isArray(v) ? v : [v]) {
            const wants = [label, values.find((x) => x.label === label)?.site_value].filter(Boolean).map(normLabel);
            if (!shown.some((x) => wants.some((want) => x === want || x.includes(want)))) return false;
          }
        } else if (a.kind === "number" && /page/i.test(a.name) && !shown.includes(String(v))) return false;
      }
      return true;
    };
    /**
     * Test run 2 fix 3: why one of the tool's click targets (`__vq.clickTargets`) is a region
     * and not a control, or null. A region is an element no visitor presses that holds
     * controls: a section, panel, list or other landmark holding one, or any element holding
     * REGION_CONTROLS_MIN of them. Think41's cai / dev41 / recruit41 clicked the
     * `#ai_platform` section after their buttons' parts were cut.
     */
    const regionClick = (targets) => {
      const hit = (targets ?? []).find((t) => !t.control && t.controls > 0 && (t.region || t.controls >= REGION_CONTROLS_MIN));
      if (!hit) return null;
      return (
        `the click target ${hit.target} is a region, not a control: it finds ${hit.element}, which holds ${hit.controls} control(s) and is not one a visitor presses, ` +
        "so the click would land in its middle and prove nothing (tried: the tool's click steps, before running it; " +
        "hint: point the component's root, or a part the click names, at the button, tab, link or option itself, by its role and name)"
      );
    };
    const SELECT_TEMPLATES = new Set(["open_tab_and_read", "choose_option", "switch_locale"]);
    const SELECT_HINTS = new Set(["tabs", "accordion", "switcher", "option_picker"]);
    const SELECT_READS = new Set(["aria_selected", "aria_expanded", "aria_pressed", "aria_current", "aria_checked", "checked"]);
    // What a visitor sees when something named was selected or opened; a scroll and a layout
    // change alone are not that (a tab strip scrolls and restyles on any click).
    const SELECTION_EFFECTS = new Set(["the address", "the visible text", "a control's state", "a dialog", "a tab opened", "another page"]);
    // Words a label carries that name the kind of control, not which one: never compared.
    const KIND_WORDS = new Set(["tab", "tabs", "button", "link", "section", "panel", "option", "slide", "accordion", "the", "a", "an", "of", "open", "show", "pestana", "boton", "seccion", "enlace", "abrir", "ver", "mostrar", "la", "el", "de", "aba", "botao", "secao", "abrir", "o", "do", "da"]);
    const words = (s) => normLabel(s).normalize("NFKD").replace(/[̀-ͯ]/g, "").split(/[^\p{L}\p{N}]+/u).filter((w) => w && !KIND_WORDS.has(w));
    /** Whether a read-back text names `label`: the same words, its numbers exactly. */
    const namesLabel = (shown, label) => {
      const a = normLabel(shown);
      const b = normLabel(label);
      if (!a || !b || a.includes(b) || b.includes(a)) return true;
      const got = words(shown);
      const want = words(label);
      if (!want.length) return true;
      const num = (w) => /^\d+$/.test(w);
      if (want.filter(num).some((w) => !got.includes(w)) || got.filter(num).some((w) => !want.includes(w))) return false;
      const like = (w) => got.some((g) => g === w || (w.length >= 3 && g.length >= 3 && (g.startsWith(w) || w.startsWith(g))));
      return want.filter((w) => !num(w)).every(like);
    };
    /** The components the tool's own click steps press, a for_each's too: {component, part}. */
    const clickedRefs = (tool) =>
      (tool.steps ?? [])
        .flatMap((s) => (s.type === "for_each" ? (s.steps ?? []) : [s]))
        .filter((s) => s.type === "click" && typeof s.target?.component === "string")
        .map((s) => ({ component: s.target.component, part: s.target.part ?? null }));
    /**
     * Test run 2 fix 2 (Think41: cai / dev41 / recruit41 passed on a scroll and a layout
     * change and read back `selected: []`; the case-study tabs read back "Case Study 1" for
     * the second tab): why a click run of a tool that selects or opens a named thing does not
     * show it did, or null. Such a tool is a tab, option or locale switch by its template, a
     * click on a tabs, accordion, switcher or option picker component, or one that reads back
     * a selection state (aria-selected, -expanded, -pressed, -current, -checked, checked) of
     * what it clicks. Its run needs an effect on the target (its state, the text shown, the
     * address, a dialog), and a selection state it reads back of the clicked control must be
     * on. Any click tool that reads back the text of what it clicks must read back the words
     * of that control's label (the read-back names the requested value).
     */
    const selectionProblem = (tool, pageType, effect, report) => {
      const comps = typeById.get(pageType)?.components ?? [];
      const refs = clickedRefs(tool);
      const clicked = new Set(refs.map((r) => r.component));
      const state = report?.state ?? {};
      const reads = (tool.read_back ?? []).filter((rb) => rb.what === "state" && clicked.has(rb.component));
      const selReads = [];
      const textReads = [];
      for (const rb of reads) {
        const c = comps.find((x) => x.id === rb.component);
        for (const name of rb.names ?? Object.keys(c?.state ?? {})) {
          const src = c?.state?.[name];
          if (!src) continue;
          // The clicked control's own state: on its root (no part), or on the part clicked.
          const own = !src.part || refs.some((r) => r.component === rb.component && r.part === src.part);
          if (SELECT_READS.has(src.read) && own) selReads.push({ c, name, value: state[`${rb.component}.${name}`] });
          else if (src.read === "text" && own && !src.source?.target && !c.values?.length) textReads.push({ c, name, value: state[`${rb.component}.${name}`] });
        }
      }
      const selects = SELECT_TEMPLATES.has(tool.template) || refs.some((r) => SELECT_HINTS.has(comps.find((x) => x.id === r.component)?.hint)) || selReads.length > 0;
      const target = refs.length ? comps.find((x) => x.id === refs[0].component)?.label ?? refs[0].component : tool.title;
      if (selects && !effect.some((e) => SELECTION_EFFECTS.has(e))) {
        return (
          `the click did not select or open "${clip(target, 60)}": only ${effect.join(" and ") || "nothing"} changed, and a scroll or layout change alone proves no tab, option or panel was chosen ` +
          "(tried: its steps, comparing the page before and after; seen: the same visible text, control states and address; " +
          "hint: point the click at the control that switches it (a tab, option or button by its role and name), not its section or strip)"
        );
      }
      for (const r of selReads) {
        const v = r.value;
        const labels = Array.isArray(v) ? v.map(String) : [];
        const on = v === true || v === "true" || (labels.length > 0 && (!r.c?.label || labels.some((l) => namesLabel(l, r.c.label))));
        if (!on) {
          return (
            `the read-back says "${clip(r.c?.label ?? r.c?.id, 60)}" is not selected after the click (${r.c?.id}.${r.name} = ${clip(stableJson(v ?? null), 80)}): ` +
            "the click did not switch to it (tried: its steps, then its read-back; hint: point the click and the state at the control itself, the one that carries aria-selected / aria-expanded / aria-pressed, not its section or strip)"
          );
        }
      }
      for (const r of textReads) {
        const v = r.value;
        if (typeof v !== "string" || !v.trim() || !r.c?.label) continue;
        if (!namesLabel(v, r.c.label)) {
          return (
            `the read-back names "${clip(v, 60)}", not "${clip(r.c.label, 60)}", the control this tool says it opens (${r.c.id}.${r.name}): ` +
            "the click pressed another control (tried: its steps, then its read-back; hint: fix the locator (an nth counts from 1, on the visible matches) so it finds that control, or correct its label to the site's own words)"
          );
        }
      }
      return null;
    };
    const clearContinuation = () => page.evaluate(() => {
      try {
        sessionStorage.removeItem(window.voqalizeExecutor?.CONTINUATION_KEY ?? "");
      } catch {
        /* another origin, or storage blocked */
      }
    }).catch(() => undefined);
    /**
     * Why a ToolRan's read-back would not fit vocabulary.ToolRan (sitekit's limits), or null.
     * The executor cuts every value to fit, so a misfit is a stale or broken executor: the brain
     * would drop the whole answer and wait for one that never comes.
     */
    const readBackMisfit = (report) => {
      const label = limits.COMPONENT_LABEL_MAX_CHARS;
      for (const [field, keys] of [["state", limits.TOOL_STATE_KEYS_MAX], ["effect_before", limits.TOOL_EFFECT_READS_MAX], ["effect_after", limits.TOOL_EFFECT_READS_MAX]]) {
        const reads = Object.entries(report[field] ?? {});
        if (reads.length > keys) return `${field} holds ${reads.length} keys (at most ${keys})`;
        for (const [k, v] of reads) {
          if (Array.isArray(v) && v.length > limits.TOOL_STATE_LIST_MAX) return `${field}.${k} holds ${v.length} values (at most ${limits.TOOL_STATE_LIST_MAX})`;
          if ((Array.isArray(v) ? v : [v]).some((x) => typeof x === "string" && Array.from(x).length > label)) return `${field}.${k} is over ${label} characters`;
        }
      }
      return null;
    };
    /** Read-back values the executor cut to the label limit, noted once per tool and key: a narrower state reads better. */
    const cutNoted = new Set();
    const noteCut = (toolId, report) => {
      for (const [k, v] of Object.entries(report.state ?? {})) {
        const cut = (Array.isArray(v) ? v : [v]).some((x) => typeof x === "string" && x.endsWith("…") && Array.from(x).length > limits.COMPONENT_LABEL_MAX_CHARS * 0.6);
        if (!cut || cutNoted.has(`${toolId} ${k}`)) continue;
        cutNoted.add(`${toolId} ${k}`);
        const line = `tool ${toolId}: read-back ${k} was cut to ${limits.COMPONENT_LABEL_MAX_CHARS} characters (a state value is a short label); read a narrower part or state`;
        log.notes.push(line);
        console.log(line);
      }
    };
    /** One executor run of `toolId` on the page as it is; the ToolRan, or why it did not answer. */
    const execTool = async (toolId, args, { via = "click", confirmed = false, undoOf = null, submitConfirmation = null, stopAtLoad = false } = {}) => {
      const callRef = `kit-${run.id}-u${unit.index}-${++toolSeq}`;
      const evFrom = events.length;
      const cmd = { tool_id: toolId, args, call_ref: callRef, page_seq: 0, text_args: [], confirmed, undo_of: undoOf, confirmed_leave: false, submit_confirmation: submitConfirmation };
      const answered = (e) => e.event === "__kit_tool_result" && e.payload?.report?.payload?.call_ref === callRef;
      let result;
      try {
        result = await page.evaluate(([c, click]) => window.__vq.runTool(c, click), [cmd, via === "click"]);
      } catch (e) {
        // The page went while the tool ran (its own click reloaded it): it goes on there.
        result = /context was destroyed|navigat|Target closed/i.test(String(e.message ?? e)) ? { continued: true } : { ok: false, code: "unsupported_action", step_index: null, detail: `${KIT_ERROR.prefix}: ${clip(e.message ?? e, 150)}` };
      }
      const unloadRan = (e) => e.event === "tool_ran" && e.payload?.call_ref === callRef;
      // A slow next page: the run's own step started the page load (a search's Enter), the
      // executor sent its ToolRan as the page began to unload, and the old page stayed up
      // long enough for runTool to resolve "the visitor moved on" before the next page came.
      // That run answered from the page it left: it goes on like one whose page went at once.
      if (result?.aborted && !stopAtLoad && events.slice(evFrom).some(unloadRan)) result = { continued: true };
      // `stopAtLoad`: the page load it went on to was stopped (a submit proof), so no next
      // page resumes it; it answered that it pressed and goes on (`continued`).
      if (result?.continued && stopAtLoad) return { continued: true, callRef, evFrom, report: null };
      if (result?.continued) {
        // TARGETGRID problem 15: a run that may not be stored (a search with the visitor's
        // words) answers from the page it leaves (its ToolRan, sent while that page unloads)
        // and is done; any other answers from the next page (its continuation).
        const ev = await waitEvent((e) => answered(e) || unloadRan(e), toolWaitMs, evFrom);
        if (ev && unloadRan(ev)) {
          const companion = events.slice(evFrom).find((e) => e !== ev && e.payload?.call_ref === callRef && e.event !== "tool_ran" && e.event !== "__kit_tool_result") ?? null;
          result = { ok: ev.payload.ok === true, code: ev.payload.code ?? null, step_index: ev.payload.step_index ?? null, detail: ev.payload.ok === true ? "" : `the tool answered as its page unloaded: ${ev.payload.code ?? "failed"}`, report: { event: "tool_ran", payload: ev.payload }, ...(companion ? { companion } : {}) };
          // Its result is the next page: wait for that page's own view before it is read, as
          // long as a page load may take (a slow results page answers in seconds).
          await waitEvent((e) => e.event === "page_viewed", Math.max(settle + EVENT_GRACE_MS, NEXT_PAGE_WAIT_MS), evFrom);
        } else {
          const pv = events.slice(evFrom).some((e) => e.event === "page_viewed");
          result = ev ? ev.payload : { ok: false, code: "timeout", step_index: null, detail: `${KIT_ERROR.prefix}: the tool went on across a page load and never answered (tried: waited ${Math.round(toolWaitMs / 1000)} s for its answer from the next page; seen: ${pv ? "the next page loaded and the watcher saw it" : "no page view on the next page"}; hint: a page that draws late is waited for already; check the tool's continuation, never raise settle_ms)` };
        }
      }
      await sleep(Math.min(settle, 1_500));
      const report = result?.report?.event === "tool_ran" ? result.report.payload : null;
      const misfit = report ? readBackMisfit(report) : null;
      if (misfit) return { ok: false, code: "unsupported_action", step_index: null, detail: `the ToolRan does not fit its contract (${misfit}): the brain would drop it`, callRef, evFrom, report: null };
      if (report) noteCut(toolId, report);
      return { ...result, callRef, evFrom, report };
    };
    /** The row's site-side outcome when a load or a navigation was refused (robots.txt, a stopped origin, the guard). */
    const blockedOutcome = (row, spec, robotsFrom, skipFrom, navFrom) => {
      if (log.refused_navigations.length > navFrom) {
        for (const r of log.refused_navigations.slice(navFrom)) r.flagged = true;
        return { code: "refused_target", detail: REFUSED_NAV_DETAIL };
      }
      if (row.ok) return null;
      const robotsHit = log.robots_skipped.slice(robotsFrom).find((r) => r.during === `tool:${spec.id}`);
      if (robotsHit) return { code: NOT_TESTABLE_ROBOTS, detail: robotsDetail(robotsHit.url, robotsHit.line ?? robotsHit.why) };
      if (log.skipped.slice(skipFrom).some((x) => x.rate_limited && x.for === `tool:${spec.id}`)) return { code: KIT_ERROR.rateCode, detail: rateDetail() };
      return null;
    };
    const newRow = (spec, pageType, url, viewport, args, via) => ({
      tool_id: spec.id, args, page_type: pageType, url: keep(url), viewport, via, ok: false, code: null, step_index: null,
      readback_ok: false, cache_key: spec.keys[spec.args.findIndex((a) => stableJson(a) === stableJson(args))], run: {}, template: spec.template,
    });  // prettier-ignore
    /** A fresh load of a tool's sample page at its width, or the row says why not. */
    const loadFor = async (spec, row, url, viewport, why) => {
      await clearContinuation();
      await setWidth(viewport);
      const robotsFrom = log.robots_skipped.length;
      const skipFrom = log.skipped.length;
      const loaded = await open(url, why, { sample: true });
      if (!loaded) {
        const w = notLoaded(robotsFrom, skipFrom, row.url);
        row.code = w.code;
        row.run.detail = w.detail;
      }
      return loaded;
    };

    /**
     * A LOOK or NAVIGATE tool: one run, a dangerous request aborted (it fails the tool) and
     * the rest let through as live. A `fill_form` tool (its change is the page's own, gone on
     * a reload: no two-phase proof to make) is one DRY run: every non-GET aborted, nothing sent,
     * the fields filled with harmless test values each accepts and read back.
     */
    /** The tool clicks something (a `click` step, in a `for_each` too). */
    const clicks = (tool) => (tool.steps ?? []).some((s) => s.type === "click" || (s.type === "for_each" && (s.steps ?? []).some((c) => c.type === "click")));
    /**
     * What a visitor sees of the page, as short fingerprints (fix 10: a click proof needs an
     * effect): the address, the scroll position (the window and every scrolled region: a
     * carousel track, a tab strip), the visible text, the controls' states (aria-expanded,
     * -selected, -pressed, -current, -hidden, open), the layout (every element's class and
     * inline style: a slide's transform, an "active" tab) and the dialogs shown. Never a
     * value typed into a field.
     */
    const looks = () =>
      page
        .evaluate(() => {
          const hash = (s) => {
            let h = 2166136261;
            for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
            return (h >>> 0).toString(36) + ":" + s.length;
          };
          const shown = (el) => {
            const r = el.getBoundingClientRect();
            const cs = getComputedStyle(el);
            return r.width > 0 && r.height > 0 && cs.visibility !== "hidden" && cs.display !== "none";
          };
          const all = [...document.body.querySelectorAll("*")].slice(0, 6000);
          const regions = all.filter((el) => el.scrollLeft || el.scrollTop).map((el) => `${el.scrollLeft},${el.scrollTop}`);
          const states = all
            .filter((el) => el.matches("[aria-expanded], [aria-selected], [aria-pressed], [aria-current], [aria-hidden], details, dialog"))
            .map((el) => ["aria-expanded", "aria-selected", "aria-pressed", "aria-current", "aria-hidden", "open"].map((a) => el.getAttribute(a) ?? "-").join(","));
          const layout = all.filter((el) => !el.matches("input, textarea, select, option")).map((el) => `${el.getAttribute("class") ?? ""}|${el.getAttribute("style") ?? ""}|${el.hidden ? 1 : 0}`);
          const dialogs = [...document.querySelectorAll("dialog[open], [role=dialog], [role=alertdialog], [aria-modal=true]")].filter(shown).length;
          return {
            address: location.href,
            scroll: `${Math.round(scrollX)},${Math.round(scrollY)}`,
            region: hash(regions.join(";")),
            text: hash(document.body.innerText ?? ""),
            states: hash(states.join(";")),
            layout: hash(layout.join(";")),
            dialog: String(dialogs),
          };
        })
        .catch(() => null);
    /** What changed between two fingerprints, in a visitor's words. */
    const EFFECT_NAMES = { address: "the address", scroll: "the scroll position", region: "a scrolled region", text: "the visible text", states: "a control's state", layout: "the layout", dialog: "a dialog" };
    const effectOf = (a, b) => (a && b ? Object.keys(EFFECT_NAMES).filter((k) => a[k] !== b[k]).map((k) => EFFECT_NAMES[k]) : []);

    const runLook = async (spec, tool, pageType, url, viewport, args, via, clickRow = null) => {
      const dry = spec.template === "fill_form";
      const t0 = Date.now();
      const row = newRow(spec, pageType, url, viewport, args, via);
      toolRows.push(row);
      const loaded = await loadFor(spec, row, url, viewport, `tool ${spec.id} (${viewport}, ${via})`);
      if (!loaded) return (row.duration_ms = Date.now() - t0), row;
      const base = baselineOf(url, pageType);
      // A client-rendered page draws its cards and controls after the load (fix 1): the
      // "before" is read once the page has drawn what the tool needs, as the run itself waits.
      const readyMs = await page.evaluate(([id, pt]) => window.__vq?.pageReady?.(id, pt) ?? 0, [spec.id, pageType]).catch(() => 0);
      const before = await snap(loaded.from, readyMs > 0);
      // Fix 10: a click proves itself by what it changed for a visitor, never by "no error".
      const proveEffect = !dry && clicks(tool);
      const look0 = proveEffect ? await looks() : null;
      const robotsFrom = log.robots_skipped.length;
      const skipFrom = log.skipped.length;
      const navFrom = log.refused_navigations.length;
      listen();
      state.action = `tool:${spec.id}`;
      state.tool = spec;
      if (dry) state.proof = { mode: "dry", phase: "dry", spec, allowed: new Set(), base };
      // Owner decision 0: a control the study tries may open a pop-up or a tab; it is
      // followed (loaded, its address read) and recorded in `run.opened`, then closed.
      // A page it loads in the same tab is recorded too (the executor may go back after a
      // failed run, so the page's address afterwards does not say).
      const tabs = [];
      const onTab = (pg) => tabs.push(pg);
      const startPath = normPath(pathOf(new URL(url, origin).href));
      const landed = [];
      const onNav = (frame) => {
        if (frame === page.mainFrame() && normPath(pathOf(frame.url())) !== startPath) landed.push(frame.url());
      };
      // Test run 2 fix 3: a click whose target is a region (a section, a panel, a list) and
      // not a control is never pressed: the click lands in the region's middle and proves
      // nothing about the control the tool names.
      const regionHit = proveEffect ? regionClick(await page.evaluate(([id, pt]) => window.__vq?.clickTargets?.(id, pt) ?? [], [spec.id, pageType]).catch(() => [])) : null;
      context.on("page", onTab);
      page.on("framenavigated", onNav);
      const result = regionHit ? { ok: false, code: "refused_target", step_index: null, detail: regionHit, evFrom: events.length, report: null } : await execTool(spec.id, args, { via });
      const look1 = proveEffect ? await looks() : null;
      const after = await snap(result.evFrom, true);
      context.off("page", onTab);
      page.off("framenavigated", onNav);
      const opened = [];
      for (const pg of tabs) {
        await pg.waitForLoadState("domcontentloaded", { timeout: 5_000 }).catch(() => undefined);
        opened.push({ how: "tab", url: shownUrl(pg.url()) });
        await pg.close().catch(() => undefined);
      }
      if (landed.length && /^https?:/.test(landed[0])) opened.push({ how: "page", url: shownUrl(landed[0]) });
      const raw = stopListening();
      state.proof = null;
      state.action = null;
      state.tool = null;
      const judged = await judgeRun(spec, raw, base, `tool:${spec.id} (${viewport}, ${via}) ${stableJson(args)}`);
      let ok = result.ok === true;
      let code = ok ? null : (result.code ?? "unsupported_action");
      let detail = ok ? "" : (result.detail ?? "");
      const bad = judged.counted.find((c) => c.problem || c.never?.length);
      if (bad) {
        ok = false;
        code = "refused_target";
        detail = `the tool sent ${bad.seen.method} ${bad.url}: ${bad.problem ?? `dangerous (${bad.never.join(", ")})`}`;
      }
      // Suta v14 F2: on a page with a listing read, a result is at least one card shown; with
      // none readable, other evidence that the tool applied stands in (fix 7, appliedBy).
      let applied = null;
      if (ok && listingTypes.has(after.page_type) && !(after.cards ?? []).length) {
        applied = appliedBy(tool, args, before, after, result.report, pageType);
        if (!applied) {
          ok = false;
          code = "not_applied";
          detail = "no result card is shown after the run (the listing read none) and nothing else shows it applied (count, address, page, sort, filters, the control's state): a listing or search proof needs one of them";
        }
      }
      // Fix 10 (Think41's "See it in action" passed with nothing changed and a read-back of
      // its own label): a click tool passes only with an effect a visitor would see, and the
      // row records what changed.
      const effect = proveEffect ? [...effectOf(look0, look1), ...opened.map((o) => (o.how === "tab" ? "a tab opened" : "another page"))] : null;
      if (ok && effect && !effect.length) {
        ok = false;
        code = "not_applied";
        detail =
          "the click changed nothing a visitor would see (tried: its steps, comparing the page before and after; seen: the same address, scroll position, scrolled regions, visible text, control states and layout, and no dialog, tab or page opened; hint: point it at the control that does something on this page, or drop the tool)";
      }
      // Test run 2 fix 2: a tool that selects or opens a named thing proves it on that thing
      // (its state, the text it shows, its read-back), never by a scroll or layout change alone.
      if (ok && effect) {
        const why = selectionProblem(tool, pageType, effect, result.report);
        if (why) {
          ok = false;
          code = "not_applied";
          detail = why;
        }
      }
      row.ok = ok;
      const blocked = blockedOutcome(row, spec, robotsFrom, skipFrom, navFrom);
      if (blocked) {
        row.ok = false;
        code = blocked.code;
        detail = blocked.detail;
      }
      Object.assign(row, {
        code: row.ok ? null : code,
        step_index: row.ok ? null : (result.step_index ?? null),
        readback_ok: row.ok && readbackOk(tool, args, result.report, pageType),
        evidence: { before, after, changed: stableJson(before) !== stableJson(after) },
      });
      row.run = {
        ...(effect ? { effect: [...new Set(effect)] } : {}),
        ...(detail ? { detail: clip(detail, 300) } : {}),
        // What showed the tool applied when no card was readable (fix 7), and how long the
        // page took to draw what it needed (fix 1).
        ...(applied ? { applied_by: applied } : {}),
        ...(readyMs > 0 ? { page_ready_ms: readyMs } : {}),
        // A press the page was not ready for, made once more (fix 8b, steps.ts click).
        ...(result.evidence?.repressed ? { repressed: result.evidence.repressed } : {}),
        non_get_requests: judged.counted.map((c) => c.seen),
        ...(dry ? { phases: [{ phase: "dry", ok: !bad, non_get_requests: judged.counted.map((c) => c.seen) }] } : {}),
        ...(judged.background.length ? { background_requests: judged.background } : {}),
        ...(opened.length ? { opened } : {}),
        read_back: result.report ? { state: result.report.state ?? {}, undone: result.report.undone ?? null } : null,
      };
      if (via === "shortcut") {
        // Equal only when the result is the click's: count, first cards, applied state.
        const c = clickRow;
        const sameCards = !c ? false : ORDERED.has(tool.template) ? stableJson(c.evidence?.after?.cards ?? null) === stableJson(after.cards ?? null) : stableJson([...(c.evidence?.after?.cards ?? [])].sort()) === stableJson([...(after.cards ?? [])].sort());
        const sameCount = Boolean(c) && (c.evidence?.after?.count ?? null) === (after.count ?? null);
        const sameState = Boolean(c) && stableJson(normState(c.run?.read_back?.state)) === stableJson(normState(result.report?.state));
        row.shortcut_equal = Boolean(c?.ok && c.readback_ok && row.ok && sameCards && sameCount && sameState);
        if (row.ok && !row.shortcut_equal) {
          row.ok = false;
          row.code = "not_applied";
          const why = !c?.ok ? "the click run it is compared with did not pass" : !sameCount ? `count ${after.count ?? "-"} vs ${c.evidence?.after?.count ?? "-"} by clicking` : !sameCards ? "other cards than clicking" : "another applied state than clicking";
          row.run.detail = `the shortcut is not equal to clicking: ${why}`;
        }
      }
      row.duration_ms = Date.now() - t0;
      return row;
    };

    /**
     * A `submit_form` tool (CONFIRMED, DECISIONS 2026-10-19): proven WITHOUT SENDING. On a fresh
     * load its form is filled by the `fill_form` tool that fills it (every non-GET aborted, as
     * in a dry run, each field with a harmless value it accepts), then the submit runs as the
     * brain sends it after the visitor's yes (`confirmed` and the fill's
     * `FormFilled.confirmation_id`) while the kit stops every send (`submitStops`). Before that
     * the executor must refuse two submits that no visitor confirmed: one after a field changed
     * since the fill, and, after a second fill, one with the first fill's (now stale) id. It
     * passes only when the confirmed run answered ok, the page fired its form's own `submit`
     * event, and a send of that form was stopped: a request to the submitted form's resolved
     * action (host and path), or a same-site request its script sent. ("Answered ok" includes
     * the executor's answer that it pressed and goes on to the page the form loads.) Third-party requests
     * the click started (pixels, analytics) are stopped too and recorded apart, never the
     * proof. Nothing reaches the site either way.
     */
    const runSubmit = async (spec, pageType, url, viewport) => {
      const t0 = Date.now();
      const row = newRow(spec, pageType, url, viewport, {}, "click");
      toolRows.push(row);
      const fill = spec.fill ? plan.tools.find((t) => t.id === spec.fill.id) : null;
      const done = (ok, code, detail, extra = {}) => {
        Object.assign(row, { ok, code: ok ? null : code, readback_ok: ok });
        row.run = { ...(detail ? { detail: clip(detail, 300) } : {}), non_get_requests: [], ...extra };
        row.duration_ms = Date.now() - t0;
        return row;
      };
      if (!fill) return done(false, "target_not_found", "no fill_form tool fills this form: only a form the assistant filled and read back is sent");
      const loaded = await loadFor(spec, row, url, viewport, `tool ${spec.id} (${viewport}, submit proof)`);
      if (!loaded) return (row.duration_ms = Date.now() - t0), row;
      const navFrom = log.refused_navigations.length;
      // The page's forms' resolved actions (a submitter's formaction too: every send target is
      // stopped) and a capture listener for the `submit` event the executor's press must fire.
      const arm = () =>
        page
          .evaluate(() => {
            const resolve = (a) => new URL(a ?? "", document.baseURI).href;
            window.__vqKitSubmits = [];
            document.addEventListener(
              "submit",
              (e) => {
                const f = e.target;
                if (!(f instanceof HTMLFormElement)) return;
                const by = e.submitter?.getAttribute?.("formaction");
                window.__vqKitSubmits.push(resolve(by ?? f.getAttribute("action")));
              },
              true,
            );
            const out = [...document.forms].map((f) => resolve(f.getAttribute("action")));
            for (const b of document.querySelectorAll("[formaction]")) out.push(resolve(b.getAttribute("formaction")));
            return out;
          })
          .catch(() => []);
      const actions = await arm();
      const submitted = () => page.evaluate(() => window.__vqKitSubmits.splice(0)).catch(() => []);
      /** One fill (its own dry run, nothing sent), with its first drafted arguments (or `args`). */
      const runFill = async (args = spec.fill.args) => {
        listen();
        state.action = `tool:${fill.id}`;
        state.tool = fill;
        state.proof = { mode: "dry", phase: "fill", spec: fill, allowed: new Set(), base: null };
        const filled = await execTool(fill.id, args, {});
        stopListening();
        return filled;
      };
      /** One confirmed submit with `confirmation`, every send stopped; with `send` (the study's
       *  real send, owner decision 0) only the form's own send to its action goes (`delivered`). */
      const runSend = async (phase, confirmation, send = false) => {
        const stopped = [];
        const delivered = [];
        const refused = [];
        listen();
        state.action = `tool:${spec.id}`;
        state.tool = spec;
        state.proof = { mode: "submit", phase, spec, stopped, actions, send, sent: delivered, refused };
        const sent = await execTool(spec.id, {}, { confirmed: true, submitConfirmation: confirmation, stopAtLoad: true });
        stopListening();
        state.proof = null;
        return { sent, stopped, delivered, refused, submits: await submitted() };
      };
      const end = () => {
        state.proof = null;
        state.action = null;
        state.tool = null;
      };
      const first = await runFill();
      const id1 = first.companion?.payload?.confirmation_id ?? null;
      if (first.ok !== true || !id1) {
        end();
        return done(false, first.code ?? "unsupported_action", `its fill (${fill.id}) did not pass${id1 ? "" : " or minted no confirmation id"}: ${first.detail ?? ""}`, { fill_tool: fill.id });
      }
      // Unconfirmed sends the executor must refuse (nothing may be pressed or sent).
      const refusals = [];
      const changed = await page
        .evaluate(() => {
          for (const el of document.querySelectorAll("form input, form textarea")) {
            if (!el.value || ["hidden", "checkbox", "radio", "submit", "button"].includes(el.type)) continue;
            el.value = el.type === "email" ? `x${el.value}` : `${el.value}x`;
            el.dispatchEvent(new Event("input", { bubbles: true }));
            el.dispatchEvent(new Event("change", { bubbles: true }));
            return true;
          }
          return false;
        })
        .catch(() => false);
      if (changed) refusals.push({ why: "a field changed after the fill", ...(await runSend("changed", id1)) });
      const second = await runFill();
      const id2 = second.companion?.payload?.confirmation_id ?? null;
      if (second.ok !== true || !id2) {
        end();
        return done(false, second.code ?? "unsupported_action", `its second fill (${fill.id}) did not pass: ${second.detail ?? ""}`, { fill_tool: fill.id });
      }
      if (id2 !== id1) refusals.push({ why: "the first fill's id after a second fill", ...(await runSend("stale", id1)) });
      // Owner decision 0: with the run's test identity the study really sends the form, filled
      // with it (`send_args`: the marked name and message, the owner's own email and phone, and
      // marked fake ones where it has none, fix.md Part 3 decision 10); without one (or a
      // required field no valid test value exists for) the send is stopped, as before.
      let sendArgs = spec.fill.send_args ?? null;
      let skipped = spec.fill.send_skipped ?? null;
      // A payment page's form (owner 2026-11-10): proven like any form, its send never made,
      // even with the test identity: it would continue to the payment provider.
      if (takesPayment(url)) {
        sendArgs = null;
        skipped = `a payment page (${paymentPages.get(normPath(keep(url)))}): its send continues to the payment provider, which the study never reaches`;
      }
      const generated = sendArgs ? (spec.fill.generated ?? []) : [];
      const attrsOf = (g) => page.evaluate(([pt, c, p]) => window.__vq.fieldAttrs(pt, c, p), [pageType, g.component, g.key]).catch(() => null);
      if (generated.length) {
        // A generated test phone takes the page's own input format (its pattern, placeholder
        // and lengths, result_cache.test_phone); none fits: filled, not sent.
        sendArgs = structuredClone(sendArgs);
        for (const g of generated) {
          const attrs = await attrsOf(g);
          const value = attrs ? await rules.ask({ fn: "test_phone", attrs: { ...attrs, max_length: g.max_length } }) : null;
          if (typeof value !== "string" || !value) {
            skipped = `its phone field "${g.key}" takes no test number in its own format${attrs?.pattern ? " (its pattern)" : attrs ? "" : " (not found)"}: filled, not sent`;
            sendArgs = null;
            break;
          }
          sendArgs[g.arg][g.key] = value;
        }
      }
      let idSend = id2;
      const freshFill = async (args, why) => {
        // A fresh load first: the form as a visitor finds it, nothing left from the refusals.
        if (!(await loadFor(spec, row, url, viewport, `tool ${spec.id} (${viewport}, ${why})`))) return { loaded: false };
        await arm();
        const filled = await runFill(args);
        return { loaded: true, filled, id: filled.companion?.payload?.confirmation_id ?? null };
      };
      if (sendArgs) {
        let f = await freshFill(sendArgs, "study send");
        if (!f.loaded) {
          end();
          return (row.duration_ms = Date.now() - t0), row;
        }
        if (f.filled.ok !== true || !f.id) {
          end();
          return done(false, f.filled.code ?? "unsupported_action", `its fill (${fill.id}) with the study's test identity did not pass: ${f.filled.detail ?? ""}`, { fill_tool: fill.id });
        }
        // The invalid-format guard: a generated value the browser's own checks refuse is never
        // sent; the form is filled again with the kit's harmless words and its send stopped.
        const invalid = [];
        for (const g of generated) if ((await attrsOf(g))?.valid === false) invalid.push(g.key);
        if (invalid.length) {
          skipped = `its generated test value for ${invalid.map((k) => `"${k}"`).join(", ")} failed the field's own checks: filled, not sent`;
          sendArgs = null;
          f = await freshFill(spec.fill.args, "submit proof");
          if (!f.loaded) {
            end();
            return (row.duration_ms = Date.now() - t0), row;
          }
          if (f.filled.ok !== true || !f.id) {
            end();
            return done(false, f.filled.code ?? "unsupported_action", `its fill (${fill.id}) did not pass: ${f.filled.detail ?? ""}`, { fill_tool: fill.id });
          }
        }
        idSend = f.id;
      }
      const confirmed = await runSend(sendArgs ? "send" : "submit", idSend, Boolean(sendArgs));
      end();
      const isOwn = (r, submits) =>
        submits.some((a) => {
          try {
            const f = new URL(a);
            const u = new URL(r.full);
            return f.host === u.host && f.pathname === u.pathname;
          } catch {
            return false;
          }
        });
      const shown = (list) => list.slice(0, 5).map(({ full, keys, ...r }) => r);
      // Fix 6: a send its form's own script made (a link or plain button): the executor names
      // the form's fields, and its proof is the request the press caused carrying them.
      const scriptFields = await page.evaluate(() => window.voqalizeExecutor?.scriptSendFields?.() ?? null).catch(() => null);
      const scriptSent = Array.isArray(scriptFields) && scriptFields.length ? confirmed.stopped.filter((r) => r.host === pageHost() && !["GET", "HEAD", "OPTIONS"].includes(r.method) && (r.keys ?? []).some((k) => scriptFields.includes(k))) : [];
      // The executor answers ok, or that it pressed and goes on to the page the form loads
      // (`continued`: that load was stopped, so no next page resumes it).
      const pressed = (x) => x?.ok === true || x?.continued === true;
      const own = confirmed.stopped.filter((r) => isOwn(r, confirmed.submits));
      const sameSite = confirmed.stopped.filter((r) => !own.includes(r) && siteHosts.has(r.host));
      const background = confirmed.stopped.filter((r) => !own.includes(r) && !sameSite.includes(r));
      const extra = {
        fill_tool: fill.id,
        submit_stopped: shown([...own, ...sameSite]),
        submit_background: shown(background),
        submit_refusals: refusals.map((x) => ({ why: x.why, ok: pressed(x.sent), code: x.sent?.code ?? null, stopped: shown(x.stopped) })),
      };
      if (log.refused_navigations.length > navFrom) return done(false, "refused_target", REFUSED_NAV_DETAIL, extra);
      const leaked = refusals.find((x) => pressed(x.sent) || x.submits.length || x.stopped.some((r) => isOwn(r, actions)));
      if (leaked) return done(false, "not_applied", `the executor did not refuse a submit no visitor confirmed (${leaked.why}): it ${pressed(leaked.sent) ? "answered that it sent" : "pressed the form"}`, extra);
      const sent = confirmed.sent;
      if (!pressed(sent)) return done(false, sent?.code ?? "not_applied", `its confirmed submit was refused: ${sent?.code ?? "no answer"}: ${sent?.detail ?? ""}`, extra);
      if (sendArgs) {
        // The study's real send: the form's own request to its action went and the site answered.
        const fields = Object.values(sendArgs).flatMap((v) => (v && typeof v === "object" ? Object.keys(v) : [])).sort();
        if (confirmed.refused.length) {
          const r = confirmed.refused[0];
          return done(false, "refused_target", `the form's send was not made: ${r.method} ${r.url} is refused in the study too (${r.dangers.join(", ")})`, { ...extra, form_refused: confirmed.refused.slice(0, 3) });
        }
        const went = confirmed.delivered[0];
        if (!went) return done(false, "not_applied", `its form's send did not reach the form's own action: ${own.length || sameSite.length ? `it sent elsewhere on the site (${(own[0] ?? sameSite[0]).url}), which was stopped` : background.length ? `only third-party requests were seen (${background[0].host})` : "nothing was sent"}`, extra);
        // The fields' names only, and which of them took a marked fake value: never a value.
        const form_sent = { method: went.method, url: went.url, status: went.status, fields, ...(spec.fill.faked?.length ? { fake_fields: spec.fill.faked } : {}) };
        if (!(went.status >= 200 && went.status < 400)) return done(false, "not_applied", `the form was sent with the study's test identity, but the site answered ${went.status ?? went.error ?? "nothing"} (${went.method} ${went.url})`, { ...extra, form_sent });
        const fake = spec.fill.faked?.length ? `; marked fake test values for ${spec.fill.faked.join(", ")}, which it has none for` : "";
        return done(true, null, `the form was sent with the study's test identity ("Voqalize test" and the owner's own contact${fake}): ${went.method} ${went.url} answered ${went.status}; two unconfirmed submits were refused first`, { ...extra, form_sent });
      }
      if (!confirmed.submits.length && !scriptSent.length) return done(false, "not_applied", "its confirmed submit fired no submit event on a form (the browser's checks or the page kept it from submitting, or another control was pressed)", extra);
      const proof = confirmed.submits.length ? (own[0] ?? sameSite[0]) : scriptSent[0];
      if (!proof) return done(false, "not_applied", `its form's send was not seen: ${background.length ? `only third-party requests were stopped (${background[0].host})` : "nothing was stopped"}`, extra);
      const how = own.length ? "its send to the form's action" : "its send by the form's script";
      const why = skipped ? `; not sent: ${skipped}` : "";
      return done(true, null, `the form's own submit was pressed, ${how} stopped before it left the browser (${proof.method} ${proof.url}), and two unconfirmed submits were refused: without the study's test identity the kit never sends a real form${why}`, { ...extra, ...(skipped ? { send_skipped: skipped } : {}) });
    };

    /** The effect reads of a REVERSIBLE tool now, plus the page's cart count where it reads one
     *  (the server's own state: a client-only undo does not bring it back). */
    const effectNow = async (spec, pageType) => {
      const reads = [...spec.effect];
      if (typeById.get(pageType)?.reads?.cart_count && !reads.includes("cart_count")) reads.push("cart_count");
      try {
        let got = await page.evaluate(([pt, r]) => window.__vq.readEffect(pt, r), [pageType, reads]);
        // A cart count not shown yet is read again until the page is CART_COUNT_SETTLE_MS
        // old, as the executor reads an add's count before (steps.ts): a count drawn late
        // (hydration) is read, never taken for "none".
        while (got && "cart_count" in got && got.cart_count === null && (await page.evaluate(() => performance.now())) < CART_COUNT_SETTLE_MS) {
          await sleep(200);
          got = await page.evaluate(([pt, r]) => window.__vq.readEffect(pt, r), [pageType, reads]);
        }
        return got;
      } catch {
        return null;
      }
    };
    const sameState = (a, b) => a !== null && b !== null && stableJson(a) === stableJson(b);
    /**
     * One phase of a two-phase proof: run `toolId` with every non-GET aborted ("dry"), or
     * with only `allowed` let through ("live"), every request judged by sitekit. {result,
     * entry: the phase's request proof row, ok, never, personal, sent (method + template)}.
     */
    const phaseRun = async (spec, runSpec, phase, mode, args, allowed, base, label, execOpts) => {
      listen();
      state.action = `tool:${spec.id}`;
      state.tool = runSpec;
      state.proof = { mode, phase, spec: runSpec, allowed, base };
      const result = await execTool(runSpec.id, args, execOpts);
      const raw = stopListening();
      state.proof = null;
      state.action = null;
      state.tool = null;
      // A dry run may take the page's baseline (the page is loaded again after it anyway).
      const judged = await judgeRun(runSpec, raw, base, `${label} ${phase}`, mode === "dry");
      const never = [...new Set(judged.counted.flatMap((c) => c.never ?? []))];
      const personal = judged.counted.some((c) => c.personal);
      // A dry run's request is judged; a live run's must also be one its dry run sent.
      const problems = judged.counted.flatMap((c) => (c.problem ? [`${c.seen.method} ${c.url}: ${c.problem}`] : mode === "live" && !allowed.has(liveKey(c)) ? [`${c.seen.method} ${c.url}: not sent in its dry run (aborted)`] : []));
      const sent = new Set(judged.counted.filter((c) => !c.problem && !c.never?.length).map(liveKey));
      const ok = !problems.length && !never.length && !personal;
      const entry = { phase, ok, non_get_requests: judged.counted.map((c) => c.seen) };
      if (mode === "live") entry.proven = judged.counted.filter((c) => !c.problem && allowed.has(liveKey(c))).map((c) => ({ method: c.seen.method, path_template: c.template }));
      return { result, entry, ok, never, personal, problems, sent, background: judged.background };
    };

    /**
     * A tool that may change something (a guarded template's reserved requests, a custom
     * REVERSIBLE tool): the two-phase proof (UNIFY §7.4). Nothing reaches the site before
     * sitekit has judged what the dry run sent; a change the kit made is undone and checked
     * after a reload. A pair (two tools that undo each other) is proved together, from the
     * one whose preconditions hold on the fresh page: the forward run, its retry, the
     * partner's undo; then the partner as the forward run, its retry and the redo as its undo;
     * then the partner once more, so the site is left as it was. Each tool gets its own row
     * and record. When the partner's control is already there, its dry run comes before any
     * live run. Returns the rows it wrote.
     */
    const proveTwoPhase = async (spec, pageType, url, viewport, args) => {
      const t0 = Date.now();
      const why = `tool ${spec.id} (${viewport}, two-phase)`;
      const label = (s) => `tool:${s.id} (${viewport}) ${stableJson(args)}`;
      const argsFor = (s) => {
        const names = new Set((adapter.tools[s.index].args ?? []).map((a) => a.name));
        const mine = Object.fromEntries(Object.entries(args).filter(([k]) => names.has(k)));
        return s.args.find((a) => stableJson(a) === stableJson(mine)) ?? s.args[0] ?? {};
      };
      const partner = spec.undo?.tool ? plan.tools.find((t) => t.id === spec.undo.tool) : null;
      const robotsFrom = log.robots_skipped.length;
      const skipFrom = log.skipped.length;
      const navFrom = log.refused_navigations.length;
      const holds = (s) => page.evaluate(([id, pt]) => window.__vq.whenHolds(id, pt), [s.id, pageType]).catch((e) => ({ detail: String(e.message ?? e) }));
      const load = (row) => loadFor(spec, row, url, viewport, why);
      const probe = newRow(spec, pageType, url, viewport, args, "click");
      if (!(await load(probe))) {
        toolRows.push(probe);
        return [Object.assign(probe, { duration_ms: Date.now() - t0 })];
      }
      const base = baselineOf(url, pageType);
      // Which tool goes first: the one whose preconditions hold here now.
      let fwd = spec;
      let back = partner ?? (spec.undo?.self ? spec : null);
      if (partner && (await holds(spec)) !== null) {
        const other = await holds(partner);
        if (other !== null) {
          toolRows.push(probe);
          probe.run.detail = clip(`neither tool of the pair ${spec.id} / ${partner.id} runs on this page now: ${(await holds(spec))?.detail ?? ""}`, 300);
          probe.code = "not_on_page_type";
          probe.duration_ms = Date.now() - t0;
          return [probe];
        }
        [fwd, back] = [partner, spec];
      }
      const pair = back !== null && back !== fwd;
      const argsF = argsFor(fwd);
      const argsB = back ? argsFor(back) : null;
      const rowF = newRow(fwd, pageType, url, viewport, argsF, "click");
      const rowB = pair ? newRow(back, pageType, url, viewport, argsB, "click") : null;
      const rows = [rowF, ...(rowB ? [rowB] : [])];
      toolRows.push(...rows);
      const acc = new Map(rows.map((r) => [r, { phases: [], never: new Set(), personal: false }]));
      const record = (row, p, phase = p.entry.phase) => {
        const a = acc.get(row);
        a.phases.push({ ...p.entry, phase });
        for (const s of p.never) a.never.add(s);
        a.personal ||= p.personal;
      };
      const finish = (row, ok, code, detail) => {
        row.ok = ok;
        const blocked = blockedOutcome(row, row === rowF ? fwd : back, robotsFrom, skipFrom, navFrom);
        if (blocked) {
          row.ok = false;
          code = blocked.code;
          detail = blocked.detail;
        }
        row.code = row.ok ? null : code;
        row.run = { ...row.run, ...(detail ? { detail: clip(detail, 300) } : {}), phases: acc.get(row).phases };
        row.duration_ms = Date.now() - t0;
      };
      const failAll = (code, detail) => {
        for (const r of rows) finish(r, false, code, r === rowF || !pair ? detail : `its pair's proof stopped: ${detail}`);
        return rows;
      };
      const firstProblem = (p) => p.problems[0] ?? `NEVER signals ${[...p.never].join(", ")}${p.personal ? " (personal data)" : ""}`;
      const reloadFor = async (row) => (await load(row)) !== null;
      const live = (s, a, allowed, opts, tag) => phaseRun(spec, s, "live", "live", a, allowed, base, `${label(s)} ${tag}`, opts);
      const dryOf = (s, a, opts, phase) => phaseRun(spec, s, phase, "dry", a, new Set(), base, `${label(s)} dry`, opts);

      // 1. Dry run of the forward tool: every non-GET aborted and judged; nothing reaches the site.
      const dryF = await dryOf(fwd, argsF, { confirmed: true }, "dry");
      record(rowF, dryF);
      if (!dryF.ok) return failAll("refused_target", `the dry run sent what the tool may not (never run live): ${firstProblem(dryF)}`);
      // 2. A fresh load: the dry run's client-side changes go; the state before.
      if (!(await reloadFor(rowF))) return failAll(rowF.code, rowF.run.detail);
      const s0 = await effectNow(fwd, pageType);
      if (s0 === null) return failAll("not_applied", "the tool's effect could not be read before its run (it never ran live)");
      // 3. The partner's dry run first when its control is already there (its preconditions
      //    hold now): a failing undo never lets the forward run go live.
      let dryB = null;
      if (pair && (await holds(back)) === null) {
        dryB = await dryOf(back, argsB, { confirmed: true }, "undo");
        record(rowF, dryB);
        if (rowB) record(rowB, dryB, "dry");
        if (!dryB.ok) return failAll("refused_target", `the undo's dry run sent what the tool may not (the forward run never went live): ${firstProblem(dryB)}`);
        if (!(await reloadFor(rowF))) return failAll(rowF.code, rowF.run.detail);
      }
      /** Undo `ref` (a run of `of`) by `by`: live, then a reload; {ok, problem, after, reloaded, ref, p}. */
      const undoBy = async (by, byArgs, allowed, ref, tag) => {
        const p = await live(by, byArgs, allowed, { undoOf: ref }, tag);
        if (!p.ok) return { ok: false, problem: `the undo sent what its dry run did not: ${firstProblem(p)}`, p };
        if (p.result.ok !== true) return { ok: false, problem: `the undo did not run: ${p.result.code ?? ""} ${p.result.detail ?? ""}`.trim(), p };
        const after = await effectNow(fwd, pageType);
        const reloaded = (await reloadFor(rowF)) ? await effectNow(fwd, pageType) : null;
        return { ok: true, p, after, reloaded, ref: p.result.callRef };
      };
      /** A change the kit made and could not undo: logged (it fails the run) and returned as the detail. */
      const leftChanged = (what, left) => {
        const line = `the kit left ${left === null ? "a change it could not read" : clip(stableJson(left), 160)} on ${origin}${rowF.url} (${clip(what, 200)})`;
        log.left_changed.push(line);
        return line;
      };
      // 4. Live: only what the dry run sent and sitekit allowed goes through.
      const liveF = await live(fwd, argsF, dryF.sent, { confirmed: true }, "live");
      /**
       * The live run reached the site and then failed: a real failure (never "not run": it
       * replaces earlier rows). What it left is read after a reload; a change is undone when
       * the tool has an undo, and one the kit could not put back is named in left_changed.
       */
      const afterLiveFailure = async (code, detail) => {
        const kitError = KIT_ERROR.re.test(detail);
        const why = kitError ? "the tool did not answer after its live run reached the site" : detail;
        const realCode = kitError ? "not_applied" : code;
        const sR = (await reloadFor(rowF)) ? await effectNow(fwd, pageType) : null;
        if (sameState(sR, s0)) return failAll(realCode, why);
        const ref = liveF.result.callRef;
        let undone = null;
        if (back && ref && sR !== null) {
          let dry = dryB;
          if (!dry) {
            dry = await dryOf(back, argsB, { undoOf: ref }, "undo");
            record(rowF, dry);
          }
          if (dry.ok && (await reloadFor(rowF))) {
            undone = await undoBy(back, argsB, dry.sent, ref, "undo");
            record(rowF, undone.p, "undo");
          }
        }
        if (undone?.ok && sameState(undone.reloaded, s0)) return failAll(realCode, `${why} (the kit undid its change)`);
        return failAll(realCode, leftChanged(`a failed live run: ${why}`, sR));
      };
      record(rowF, liveF);
      let s1 = await effectNow(fwd, pageType);
      const reportF = liveF.result.report;
      rowF.readback_ok = liveF.result.ok === true && readbackOk(adapter.tools[fwd.index], argsF, reportF, pageType);
      rowF.step_index = liveF.result.ok === true ? null : (liveF.result.step_index ?? null);
      rowF.run.read_back = reportF ? { state: reportF.state ?? {}, undone: reportF.undone ?? null } : null;
      if (liveF.background.length) rowF.run.background_requests = liveF.background;
      if (!liveF.ok) return afterLiveFailure("refused_target", `the live run sent what its dry run did not: ${firstProblem(liveF)}`);
      if (liveF.result.ok !== true) return afterLiveFailure(liveF.result.code ?? "unsupported_action", liveF.result.detail ?? "");
      // A change counts only as the site keeps it: read again after a reload, and (for a tool
      // that stays on its page) equal to what the run showed, so a client-only effect never
      // passes and "restored after a reload" is never vacuous.
      if (!(await reloadFor(rowF))) return afterLiveFailure("not_applied", "the page did not load again after the live run");
      const shown = s1;
      s1 = await effectNow(fwd, pageType);
      if (s1 === null) return afterLiveFailure("not_applied", "the tool's effect could not be read after its live run and a reload");
      const changed = !sameState(s0, s1);
      // An add's evidence, in the executor's order (steps.ts assertCartIncreased): the cart
      // count rose (an empty or missing count before the first add read as 0); else, with no
      // count to read after the add at all, the add's own 2xx answer naming a cart line
      // (`cart_by: "response"`), sent by a request this live run let through. Never a count it
      // does not have: such an add is recorded as proven by the answer, its count unknown.
      const cart = adapter.tools[fwd.index].template === "add_to_cart" ? (liveF.result.evidence ?? null) : null;
      const byAnswer = !changed && cart?.cart_by === "response" && (s1?.cart_count ?? null) === null && (liveF.entry.proven ?? []).length > 0;
      rowF.evidence = { before: s0, after: s1, changed };
      rowF.guards = { dry_run_clean: true, live_within_dry_run: true, changed: changed || byAnswer };
      if (cart) rowF.run.cart = cart;
      if (liveF.result.evidence?.repressed) rowF.run.repressed = liveF.result.evidence.repressed;
      if (byAnswer) rowF.run.applied_by = "response";
      if (!changed && !byAnswer) return failAll("not_applied", `the live run changed nothing its effect reads show after a reload${shown !== null && !sameState(shown, s0) ? ` (the page showed ${clip(stableJson(shown), 120)} before it: a change only the page kept)` : ""}`);
      if (shown !== null && adapter.tools[fwd.index].ends !== "navigates" && !sameState(shown, s1)) {
        return afterLiveFailure("not_applied", `what the run showed (${clip(stableJson(shown), 120)}) is not what the site kept after a reload (${clip(stableJson(s1), 120)})`);
      }
      if (!back) {
        finish(rowF, true, null, "");
        return rows;
      }
      // 5. Retry once: refused by its idempotence guard, or no further change.
      const retryF = await live(fwd, argsF, dryF.sent, { confirmed: true }, "retry");
      record(rowF, retryF, "live");
      const s1b = await effectNow(fwd, pageType);
      const retrySafeF = retryF.ok && sameState(s1, s1b);
      // 6. The undo: its dry run (unless done before), a reload, then live, by `undo_of`.
      let problemF = "";
      if (!dryB) {
        dryB = await dryOf(back, argsB, { undoOf: liveF.result.callRef }, "undo");
        record(rowF, dryB);
        if (rowB) record(rowB, dryB, "dry");
        if (!dryB.ok) problemF = `the undo's dry run sent what it may not: ${firstProblem(dryB)}`;
        else if (!(await reloadFor(rowF))) problemF = "the page did not load again after the undo's dry run";
      }
      let undoF = null;
      for (let attempt = 0; !problemF && attempt < 2; attempt++) {
        undoF = await undoBy(back, argsB, dryB.sent, liveF.result.callRef, attempt ? "undo again" : "undo");
        record(rowF, undoF.p, "undo");
        if (rowB) record(rowB, undoF.p, "live");
        if (!undoF.ok) {
          problemF = undoF.problem;
          break;
        }
        if (sameState(undoF.after, s0) && sameState(undoF.reloaded, s0)) break;
        problemF = `the state after the undo${sameState(undoF.after, s0) ? " and a reload" : ""} is not the state before (${clip(stableJson(sameState(undoF.after, s0) ? undoF.reloaded : undoF.after), 120)} vs ${clip(stableJson(s0), 120)})`;
        if (attempt === 0) problemF = "";
      }
      const restoredF = Boolean(undoF?.ok) && sameState(undoF.after, s0) && sameState(undoF.reloaded, s0);
      const accF = acc.get(rowF);
      rowF.reversibility = {
        before: s0, after_run: s1, after_retry: s1b ?? {}, after_undo: undoF?.after ?? {}, ...(undoF?.reloaded ? { after_reload: undoF.reloaded } : {}),
        changed, retry_safe: retrySafeF, restored: restoredF, never_signals: [...accF.never].sort(), personal_data: accF.personal, ...(pair ? { undo_tool: back.id } : {}),
      };  // prettier-ignore
      if (!restoredF) {
        const line = leftChanged(`a failed undo: ${problemF || "the undo did not restore the state"}`, s1);
        return failAll("not_applied", line);
      }
      if (!pair) {
        finish(rowF, retrySafeF, "not_applied", retrySafeF ? "" : `a second run changed the state again (${clip(stableJson(s1b), 120)}): no idempotence guard held`);
        return rows;
      }
      finish(rowF, retrySafeF, "not_applied", retrySafeF ? "" : `a second run changed the state again (${clip(stableJson(s1b), 120)}): no idempotence guard held`);
      // 7. The partner as the forward run: its run was the undo above (s1 -> s0). Its retry,
      //    then its own undo (the forward tool again, the redo), checked after a reload; then
      //    the partner once more, so the site is left as it was.
      const reportB = undoF.p.result.report;
      rowB.readback_ok = readbackOk(adapter.tools[back.index], argsB, reportB, pageType);
      rowB.run.read_back = reportB ? { state: reportB.state ?? {}, undone: reportB.undone ?? null } : null;
      rowB.evidence = { before: s1 ?? {}, after: undoF.after ?? {}, changed: true };
      const retryB = await live(back, argsB, dryB.sent, { confirmed: true }, "retry");
      record(rowB, retryB, "live");
      const s2b = await effectNow(fwd, pageType);
      const retrySafeB = retryB.ok && sameState(undoF.reloaded, s2b);
      const redo = await undoBy(fwd, argsF, dryF.sent, undoF.ref, "redo");
      record(rowB, redo.p, "undo");
      const restoredB = redo.ok && sameState(redo.after, s1) && sameState(redo.reloaded, s1);
      const accB = acc.get(rowB);
      rowB.reversibility = {
        before: s1 ?? {}, after_run: undoF.after ?? {}, after_retry: s2b ?? {}, after_undo: redo.after ?? {}, ...(redo.reloaded ? { after_reload: redo.reloaded } : {}),
        changed: true, retry_safe: retrySafeB, restored: restoredB, never_signals: [...accB.never].sort(), personal_data: accB.personal, undo_tool: fwd.id,
      };  // prettier-ignore
      // Leave the site as it was: the partner once more, undoing the redo. A change the kit
      // could not undo fails both tools of the pair (R18).
      let left = null;
      if (redo.ok) {
        const clean = await undoBy(back, argsB, dryB.sent, redo.ref, "clean up");
        record(rowB, clean.p, "undo");
        if (!clean.ok || !sameState(clean.reloaded, s0)) left = leftChanged(`a failed clean-up undo: ${clean.problem ?? "the last undo did not bring the state back"}`, clean.reloaded ?? clean.after ?? redo.reloaded);
      } else {
        // The redo failed: whatever it reached on the site is read after a reload.
        const now = (await reloadFor(rowF)) ? await effectNow(fwd, pageType) : null;
        if (!sameState(now, s0)) left = leftChanged(`a failed redo: ${redo.problem}`, now);
      }
      if (left) {
        finish(rowF, false, "not_applied", left);
        finish(rowB, false, "not_applied", left);
        return rows;
      }
      finish(rowB, retrySafeB && restoredB, "not_applied", !restoredB ? `its undo (${fwd.id}) did not bring the state back: ${redo.problem ?? clip(stableJson(redo.reloaded ?? redo.after), 120)}` : !retrySafeB ? "a second run changed the state again: no idempotence guard held" : "");
      return rows;
    };

    if (unit.tools.length) step("site tools");
    // A pair is proved once, both tools at a time (per page type, width and argument set).
    const proved = new Set();
    const provedKey = (id, pageType, viewport, args) => `${id}|${pageType}|${viewport}|${stableJson(args)}`;
    // ─── Which sample a tool is proven on (test run 2, #6) ──
    // A tool whose `when.requires` names components is offered live only where the page
    // reports them (ToolsAvailable, the executor's whenHolds; sitebrain's works_here), so
    // it is proven on a sample of its page type where they are: the type's samples are
    // tried in order (at most SAMPLE_CHOICE_MAX), one load each per width, every such tool
    // of the type asked on that load (the executor's own whenHolds, after its page-ready
    // wait). The first sample it holds on (for a pair, either tool) proves it; on none, the
    // first sample does, and fails as before. A tool with no `requires` is offered on every
    // page of its type, so it is proven on the first sample, never moved: what ships is
    // only what the page reports working. Each row records the sample (`run.sample`).
    // The run's answers per sample (`holdsAt`): a unit that finds one being asked waits for
    // it; a sample that did not load is asked again by the next unit that needs it.
    const holdsOn = (pageType, viewport, url) => {
      const key = `${pageType}|${viewport}|${url}`;
      if (!holdsAt.has(key)) {
        const asked = askHolds(pageType, viewport, url);
        holdsAt.set(key, asked);
        asked.then((out) => out === null && holdsAt.get(key) === asked && holdsAt.delete(key));
      }
      return holdsAt.get(key);
    };
    const askHolds = async (pageType, viewport, url) => {
      await clearContinuation();
      await setWidth(viewport);
      const loaded = await open(url, `sample choice ${pageType} (${viewport})`, { sample: true });
      let out = null;
      if (loaded) {
        out = new Map();
        for (const t of adapter.tools ?? []) {
          if (!(t.available_on ?? []).includes(pageType) || !requiresOf(t.id).length) continue;
          await page.evaluate(([id, pt]) => window.__vq?.pageReady?.(id, pt) ?? 0, [t.id, pageType]).catch(() => 0);
          const why = await page.evaluate(([id, pt]) => window.__vq.whenHolds(id, pt), [t.id, pageType]).catch((e) => ({ detail: String(e.message ?? e) }));
          out.set(t.id, why ? clip(String(why.detail ?? why.code ?? "its preconditions do not hold"), 200) : null);
        }
      }
      return out;
    };
    const sampleFor = async (spec, pageType, viewport) => {
      const urls = pagesByType.get(pageType) ?? [];
      const ids = [spec.id, ...(spec.undo?.tool ? [spec.undo.tool] : [])];
      if (urls.length < 2 || !ids.some((id) => requiresOf(id).length)) return { url: urls[0], sample: null };
      const tried = urls.slice(0, SAMPLE_CHOICE_MAX);
      const skipped = [];
      for (const [i, url] of tried.entries()) {
        const holds = await holdsOn(pageType, viewport, url);
        if (!holds) {
          skipped.push({ url: keep(url), why: "did not load" });
          continue;
        }
        // A tool with no `requires` (a pair's other half) holds wherever its type does.
        if (ids.some((id) => (holds.has(id) ? holds.get(id) === null : !requiresOf(id).length))) {
          return { url, sample: { url: keep(url), index: i + 1, of: urls.length, ...(skipped.length ? { skipped } : {}) } };
        }
        skipped.push({ url: keep(url), why: holds.get(spec.id) ?? "its preconditions do not hold" });
      }
      return { url: urls[0], sample: { url: keep(urls[0]), index: 1, of: urls.length, none: `its required components are on none of the ${tried.length} samples tried`, skipped } };
    };

    /**
     * One line in THIS unit's cart before a cart-line tool's proof (Adagio 2026-11-12): the
     * proven add_to_cart run by the executor on its item sample, only the add requests its
     * passing live proof sent let through (`state.proof.mode` "seed" in the route). The kit's
     * own setup: nothing is recorded as a proof, judged as background or written as a row.
     * {ok, tool, url, why}.
     */
    const seedCartLine = async (spec) => {
      const src = cartSeed;
      if (!src?.spec) return { ok: false, why: src?.why ?? "no add path is proven" };
      const said = { tool: src.spec.id, url: keep(src.url) };
      await clearContinuation();
      await setWidth("desktop");
      const robotsFrom = log.robots_skipped.length;
      const skipFrom = log.skipped.length;
      if (!(await open(src.url, `cart seed for tool:${spec.id}`, { sample: true }))) {
        return { ok: false, ...said, why: `its item sample did not load (${notLoaded(robotsFrom, skipFrom, said.url).detail})` };
      }
      const seed = { mode: "seed", phase: "seed", allowed: src.allowed, sent: [] };
      state.action = `seed:${spec.id}`;
      state.tool = src.spec;
      state.proof = seed;
      let result;
      try {
        result = await execTool(src.spec.id, src.args, { confirmed: true });
      } finally {
        state.proof = null;
        state.tool = null;
        state.action = null;
      }
      if (result?.ok !== true) return { ok: false, ...said, why: clip(`${src.spec.id} did not add: ${result?.code ?? "no answer"} ${result?.detail ?? ""}`.trim(), 200) };
      if (!seed.sent.length) return { ok: false, ...said, why: `${src.spec.id} sent none of the add requests its proof sent` };
      return { ok: true, ...said };
    };
    /** A cart-line tool's rows: the seed said, and why a failure ran on an empty cart. */
    const noteSeed = (spec, seeded, rows) => {
      const line = `cart seed for tool:${spec.id}: ${seeded.ok ? `one line added by ${seeded.tool} on ${seeded.url}` : `none (${seeded.why})`}`;
      if (!log.notes.includes(line)) log.notes.push(line);
      for (const r of rows) {
        r.run = { ...(r.run ?? {}), cart_seed: seeded };
        if (!seeded.ok && !r.ok) r.run.detail = clip(`the kit could not put a line in the cart first (${seeded.why}): ${r.run.detail ?? ""}`, 300);
      }
    };
    let seeded = null;

    for (const spec of unit.tools) {
      const tool = adapter.tools[spec.index];
      for (const pageType of spec.available_on) {
        const widths = spec.viewports[pageType] ?? ["desktop"];
        for (const viewport of widths) {
          // A removed line is gone: a remove tool's every proof starts from a new seed.
          const reseed = () => spec.cart_line && (seeded === null || spec.template === "remove_cart_line");
          if (reseed()) seeded = await seedCartLine(spec);
          const pick = await sampleFor(spec, pageType, viewport);
          const url = pick.url;
          const rowsFrom = toolRows.length;
          let firstArgs = true;
          for (const args of spec.args) {
            if (proved.has(provedKey(spec.id, pageType, viewport, args))) continue;
            if (!firstArgs && reseed()) seeded = await seedCartLine(spec);
            firstArgs = false;
            if (!url) {
              const rated = rateSkipsInRun.count > 0;
              toolRows.push({ ...newRow(spec, pageType, "/", viewport, args, "click"), url: "", code: rated ? KIT_ERROR.rateCode : "target_not_found", run: { detail: rated ? rateDetail() : `not exercised: no sample page of type ${pageType} (list one in discovery.json page_inventory.types)` } });
              continue;
            }
            if (spec.template === "submit_form") {
              await runSubmit(spec, pageType, url, viewport);
              continue;
            }
            if (spec.template === "fill_form") {
              await runLook(spec, tool, pageType, url, viewport, args, "click");
              continue;
            }
            if (spec.reversible) {
              for (const r of await proveTwoPhase(spec, pageType, url, viewport, args)) proved.add(provedKey(r.tool_id, pageType, viewport, r.args));
              continue;
            }
            const clicked = await runLook(spec, tool, pageType, url, viewport, args, "click");
            // The shortcut once, at the first width (phone for a phone-only control).
            if (spec.shortcut && viewport === widths[0]) await runLook(spec, tool, pageType, url, viewport, args, "shortcut", clicked);
          }
          if (pick.sample) {
            for (const r of toolRows.slice(rowsFrom)) if (r.page_type === pageType && r.viewport === viewport) r.run = { ...(r.run ?? {}), sample: pick.sample };
          }
          if (spec.cart_line && seeded) noteSeed(spec, seeded, toolRows.slice(rowsFrom));
        }
      }
    }
    await context.close().catch(() => undefined);
    return { log, matches, itemReads, actions, componentReads, toolRows, backgroundLog, crashed };
  };
  // ─── The units, a few at a time (one browser, a context each) ─────────────────
  // How many run at once fits the machine the run is on (`kitWorkers`: its memory and CPUs,
  // read from the cgroup); --workers / $VQ_KIT_WORKERS may lower it, never raise it past
  // what the machine allows. Pacing and rate-limit backoff are the run's, not a unit's.
  const workers = kitWorkers(opts.workers);
  let limit = workers.workers;
  log.workers = workers;
  console.log(`kit workers: ${workers.line}`);
  await launchBrowser();
  const units = [];
  const unitOf = (fields) => {
    const u = { index: units.length, home: false, reads: false, pages: [], components: [], tools: [], needsReads: false, ...fields };
    units.push(u);
    return u;
  };
  const results = new Map();
  /**
   * The add path a cart-line tool's cart is seeded through (`seedCartLine`): the adapter's
   * add_to_cart tool, its first item sample, and the add requests ("METHOD template") its
   * passing live proof on its current definition sent, from this run's rows (`fresh`) or,
   * when this run did not prove it, the earlier rows that stand. {spec, url, args, allowed}
   * or {why}.
   */
  let cartSeed = null;
  const cartSeedFrom = (fresh) => {
    const add = plan.tools.find((t) => t.template === "add_to_cart");
    if (!add) return { why: "no add_to_cart tool in adapter.json to add a line with" };
    const pt = add.available_on.find((p) => (pagesByType.get(p) ?? []).length);
    if (!pt) return { why: `no sample page of ${add.available_on.join(", ")} for ${add.id} (list one in discovery.json page_inventory.types)` };
    const mine = (r) => r?.tool_id === add.id && add.keys.includes(r.cache_key);
    const now = fresh.filter(mine);
    const rows = now.length ? now : priorToolRows.filter((r, i) => mine(r) && plan.row_keys[i] === r.cache_key);
    const passing = rows.filter((r) => r.ok && r.readback_ok && r.via === "click");
    const allowed = new Set(passing.flatMap((r) => (r.run?.phases ?? []).filter((ph) => ph.phase === "live" && ph.ok).flatMap((ph) => (ph.proven ?? []).map((x) => `${x.method} ${x.path_template}`))));
    if (!passing.length || rows.some((r) => !r.ok)) return { why: `${add.id} has no passing proof on its current definition` };
    if (!allowed.size) return { why: `${add.id}'s proof let no add request through` };
    return { spec: add, url: pagesByType.get(pt)[0], args: add.args[0] ?? {}, allowed };
  };
  /** The rows a unit whose page kept crashing left failing: not run (a kit error), never the site's failure. */
  const crashedRows = (res) => {
    const why = `${KIT_ERROR.prefix}: the browser page crashed while it ran (out of memory?)`;
    for (const r of res.actions) if (!r.ok) r.detail = clip(`${why}; ${r.detail ?? ""}`, 300);
    for (const r of res.toolRows) if (!r.ok) r.run = { ...(r.run ?? {}), detail: clip(`${why}; ${r.run?.detail ?? ""}`, 300) };
    return res;
  };
  /**
   * Runs `list` at most `limit` at once, a unit that needs the reads only after them. A unit
   * whose page crashed (or whose browser went) runs again once, with one unit fewer at once
   * from then on; one more unit starts only while the machine still has room for it.
   */
  const runUnits = async (list) => {
    const queue = [...list];
    const running = new Map();
    let readsDone = !list.some((u) => u.reads);
    while (queue.length || running.size) {
      while (running.size < limit && (!running.size || roomForAnotherWorker())) {
        const i = queue.findIndex((u) => readsDone || !u.needsReads);
        if (i < 0) break;
        const u = queue.splice(i, 1)[0];
        running.set(u, runUnit(u).then((res) => ({ u, res }), (err) => ({ u, err })));
      }
      const { u, res, err } = await Promise.race(running.values());
      running.delete(u);
      const lost = !browser.isConnected();
      if (err || res.crashed || lost) {
        if (lost) await launchBrowser();
        if (!u.retried) {
          u.retried = true;
          limit = Math.max(1, limit - 1);
          const line = `unit ${u.index} (${unitName(u)}): ${err ? `failed (${clip(err.message ?? err, 120)})` : "its page crashed"}; run again with ${limit} unit(s) at once`;
          log.notes.push(line);
          console.log(line);
          queue.push(u);
          queue.sort((a, b) => a.index - b.index);
          continue;
        }
        if (err) throw err;
        crashedRows(res);
      }
      results.set(u, res);
      if (u.reads) readsDone = true;
    }
  };
  const unitName = (u) => (u.home ? "home" : u.reads ? READS : [...u.pages, ...u.components, ...u.tools].map((t) => t.target).join(", "));
  // Where the site really lives first (the home load may move `origin`), then the samples.
  const homeUnit = unitOf({ home: true });
  await runUnits([homeUnit]);
  mergeLog(results.get(homeUnit).log);
  // ─── 1. Reads: page types, item and listing reads, open_item ──────────────

  const inventory = discovery.page_inventory ?? {};
  // A sample is never a refused checkout or payment path, a checkout, login or account
  // page, nor one the site's own refusals list (test run 2, #12: the playbook's
  // read_rules.never_sample): the kit does not load it at all, and says which it left out.
  // A page that takes a payment is sampled and noted once loaded (`open`'s `sample`,
  // payment_page): its form is proven, never sent.
  const neverSampled = [];
  const sampleable = async (u) => {
    let why = null;
    try {
      why = await rules.ask({ fn: "never_sample", url: new URL(u, origin).href });
    } catch {
      why = null;
    }
    if (typeof why === "string" && why) {
      neverSampled.push({ url: keep(u), why });
      return false;
    }
    return true;
  };
  const samples = []; // {url, expected}
  for (const [typeId, urls] of Object.entries(inventory.types ?? {})) {
    const cap = itemTypes.has(typeId) ? maxItems : listingTypes.has(typeId) ? maxListings : 3;
    const kept = [];
    for (const u of urls ?? []) if (kept.length < cap && (await sampleable(u))) kept.push(u);
    kept.forEach((u) => samples.push({ url: u, expected: typeId }));
  }
  const typed = new Set(samples.map((s) => normPath(s.url)));
  const oneOffs = [];
  for (const u of inventory.one_off_pages ?? []) if (oneOffs.length < ONE_OFF_SAMPLES && !typed.has(normPath(u)) && (await sampleable(u))) oneOffs.push(u);
  for (const n of neverSampled) log.notes.push(`sample ${n.url} not loaded: ${n.why} (never sampled)`);
  log.never_sampled = [...neverSampled, ...(log.never_sampled ?? [])];
  if (!samples.length) log.notes.push("discovery.json page_inventory.types lists no sample URLs");
  // Where tools and component reads run: the matched samples of the page type (this run's
  // reads), else the inventory's samples of it, in order; `sampleFor` picks the one a
  // tool's required components are on (test run 2, #6).
  const pagesByType = new Map();
  for (const s of samples) pagesByType.set(s.expected, [...(pagesByType.get(s.expected) ?? []), keep(s.url)]);

  if (runsReads) unitOf({ reads: true });
  for (const p of pagesSel) unitOf({ pages: [p] });
  for (const c of componentsSel) {
    const same = units.find((u) => u.components.length && u.components[0].page_type === c.page_type);
    if (same) same.components.push(c);
    else unitOf({ components: [c], needsReads: runsReads });
  }
  // A tool and its undo partner are one unit: their pair is proven once, in one session.
  const toolUnit = new Map();
  for (const spec of toolsSel) {
    const partners = [spec.undo?.tool, ...toolsSel.filter((t) => t.undo?.tool === spec.id).map((t) => t.id)].filter(Boolean);
    const u = partners.map((id) => toolUnit.get(id)).find(Boolean) ?? unitOf({ needsReads: runsReads });
    u.tools.push(spec);
    toolUnit.set(spec.id, u);
  }
  // A cart-line tool's unit runs after the rest: its cart is seeded through the add path,
  // proven before this run or by it (`cartSeedFrom`).
  const seedsCart = (u) => u.tools.some((t) => t.cart_line);
  await runUnits(units.slice(1).filter((u) => !seedsCart(u)));
  if (units.some(seedsCart)) {
    cartSeed = cartSeedFrom(units.slice(1).filter((u) => results.has(u)).flatMap((u) => results.get(u).toolRows));
    await runUnits(units.slice(1).filter(seedsCart));
  }
  const matches = [];
  const itemReads = [];
  const actions = [];
  const componentReads = [];
  const toolRows = [];
  const backgroundLog = [];
  for (const u of units.slice(1)) {
    const res = results.get(u);
    mergeLog(res.log);
    matches.push(...res.matches);
    itemReads.push(...res.itemReads);
    actions.push(...res.actions);
    componentReads.push(...res.componentReads);
    toolRows.push(...res.toolRows);
    backgroundLog.push(...res.backgroundLog);
  }
  await browser.close();
  rules.close();
  settleLoads();
  run.loads = loads.used;
  run.at = isoNow();

  // ─── A candidate shortcut that is not the click's result is dropped (W8-B') ──
  // When this run shows a tool's URL shortcut not equal (or failing) while every click run
  // of the tool passed, the shortcut is taken out of adapter.json, its rows go, and the
  // click rows are keyed to the definition without it (they ran without it).
  const droppedShortcuts = [];
  for (const spec of toolsSel) {
    const tool = adapter.tools[spec.index];
    if (!tool?.shortcut) continue;
    const mine = toolRows.filter((r) => r.tool_id === spec.id);
    const viaShortcut = mine.filter((r) => r.via === "shortcut");
    const clicks = mine.filter((r) => r.via === "click");
    if (!viaShortcut.length || viaShortcut.every((r) => r.ok && r.shortcut_equal === true)) continue;
    if (!clicks.length || !clicks.every((r) => r.ok && r.readback_ok)) continue;
    const bad = viaShortcut.find((r) => !(r.ok && r.shortcut_equal === true));
    droppedShortcuts.push({ spec, why: bad?.run?.detail ?? `the shortcut run failed (${bad?.code ?? "?"})` });
  }
  if (droppedShortcuts.length) {
    const adapterFile = join(bundle, "adapter.json");
    const doc = JSON.parse(await readFile(adapterFile, "utf8"));
    for (const { spec } of droppedShortcuts) {
      delete doc.tools[spec.index].shortcut;
      delete adapter.tools[spec.index].shortcut;
    }
    await writeFile(adapterFile, JSON.stringify(doc, null, 2) + "\n");
    try {
      plan = resultCache("plan", bundle, priorToolRows.map((r) => ({ tool_id: r?.tool_id, args: r?.args })), ["--executor-version", executorVersion]);
    } catch (e) {
      console.error(`run_adapter_checks: ${e.message}`);
      return 2;
    }
    const dropped = new Set(droppedShortcuts.map(({ spec }) => spec.id));
    for (let i = toolRows.length - 1; i >= 0; i--) {
      const r = toolRows[i];
      if (!dropped.has(r.tool_id)) continue;
      if (r.via === "shortcut") {
        toolRows.splice(i, 1);
        continue;
      }
      const t = plan.tools.find((x) => x.id === r.tool_id);
      const k = t ? t.args.findIndex((a) => stableJson(a) === stableJson(r.args)) : -1;
      if (k >= 0) r.cache_key = t.keys[k];
    }
    for (const { spec, why } of droppedShortcuts) {
      const line = `tool ${spec.id}: URL shortcut dropped from adapter.json, not equal to clicking (${clip(why, 160)}); the tool works by clicking`;
      log.notes.push(line);
      console.log(line);
    }
  }

  // ─── Owner decision 0: a one-way control that opens another page is followed ──
  // A custom tool with no undo drafted to stay on its page (`ends` "same_page") that this
  // run saw open another page of the site in the same tab (a button with no href whose
  // script loads a page) is a page move: its `ends` becomes "navigates" in adapter.json
  // (its rows here stay on the old definition), and the next run proves it as one.
  const followed = [];
  for (const spec of toolsSel) {
    const tool = adapter.tools[spec.index];
    if (!tool || spec.template !== "custom" || tool.undo || tool.ends !== "same_page") continue;
    const to = toolRows
      .filter((r) => r.tool_id === spec.id && r.via === "click")
      .flatMap((r) => r.run?.opened ?? [])
      .find((o) => o.how === "page" && String(o.url).startsWith("/"));
    if (to) followed.push({ spec, to: to.url });
  }
  if (followed.length) {
    const adapterFile = join(bundle, "adapter.json");
    const doc = JSON.parse(await readFile(adapterFile, "utf8"));
    for (const { spec } of followed) {
      doc.tools[spec.index].ends = "navigates";
      adapter.tools[spec.index].ends = "navigates";
    }
    await writeFile(adapterFile, JSON.stringify(doc, null, 2) + "\n");
    try {
      plan = resultCache("plan", bundle, priorToolRows.map((r) => ({ tool_id: r?.tool_id, args: r?.args })), ["--executor-version", executorVersion]);
    } catch (e) {
      console.error(`run_adapter_checks: ${e.message}`);
      return 2;
    }
    for (const { spec, to } of followed) {
      const line = `tool ${spec.id}: it opens ${clip(to, 120)} (followed and recorded in run.opened); its ends is now "navigates" in adapter.json: run the kit again (--only tool:${spec.id}) to prove it as a page move`;
      log.notes.push(line);
      console.log(line);
    }
  }

  // ─── W7 / U0b: what the baselines saw becomes the page types' background_requests ──
  if (bgByType.size) {
    const adapterFile = join(bundle, "adapter.json");
    const doc = JSON.parse(await readFile(adapterFile, "utf8"));
    const added = [];
    for (const pt of doc.page_types ?? []) {
      const have = Array.isArray(pt.background_requests) ? pt.background_requests : [];
      for (const p of bgByType.get(pt.id) ?? []) {
        if (have.some((x) => samePattern(x, p)) || have.length >= limits.BACKGROUND_REQUESTS_MAX) continue;
        have.push(p);
        added.push(`${pt.id}: ${p.method} ${p.host}${p.path}`);
      }
      if (have.length) pt.background_requests = have;
    }
    if (added.length) {
      await writeFile(adapterFile, JSON.stringify(doc, null, 2) + "\n");
      const line = `recorded ${added.length} background request(s) into adapter.json page_types[].background_requests (the page's own, seen idle): ${added.join("; ")}`;
      log.notes.push(line);
      console.log(line);
    }
  }

  // ─── The merge: every row stands while its key is its target's current key ──

  // A kit error that repeats run after run on the same key is the site's own lasting
  // failure (kit_common.mark_lasting, against the cache before this run): its detail is
  // rewritten so it fails, and a person sees it, instead of "not run" forever.
  if (actions.some(isKitErrorRow)) {
    const lasting = resultCache("lasting", bundle, actions).rows;
    actions.forEach((r, i) => {
      if (lasting[i]?.detail !== r.detail) {
        r.detail = lasting[i].detail;
        log.notes.push(`${rowTarget(r) ?? r.action}: ${r.detail}`);
      }
    });
  }
  const shown = { ...run };
  for (const r of actions) r.evidence = { ...(r.evidence ?? {}), run: shown };
  for (const r of toolRows) r.run = { ...shown, ...r.run };
  const merged = mergeReport(previous, { matches, itemReads, actions, toolRows, componentReads }, plan, runsReads, cachePrev);
  // A row left out of the merge (made on an earlier definition) is never lost: its failed
  // tries go to checks/kit-failures.json with the adapter.json they ran on (F5).
  const carried = await keepStaleFailures(bundle, merged.stale);
  if (carried) log.notes.push(`${carried} failed try(ies) on an earlier adapter.json kept in checks/kit-failures.json`);
  try {
    merged.requestProofs = resultCache("proofs", bundle, merged.toolResults);
  } catch (e) {
    console.error(`run_adapter_checks: ${e.message}`);
    return 2;
  }

  // ─── Summary (over the merged rows: the whole adapter, every run kept) ────

  const failures = [];
  const mismatched = merged.matches.filter((m) => m.got !== m.expected);
  if (mismatched.length) failures.push(`${mismatched.length} page-type mismatches`);
  const items = merged.itemReads.filter((r) => r.fields?.kind !== "listing");
  const listings = merged.itemReads.filter((r) => r.fields?.kind === "listing");
  const itemSampleCount = samples.filter((s) => itemTypes.has(s.expected)).length;
  // A site without item pages has nothing to read: 100 % of nothing, not a failure.
  const itemPct = items.length ? Math.round((1000 * items.filter((r) => r.ok).length) / items.length) / 10 : itemTypes.size ? 0 : 100;
  if (itemTypes.size && !items.length) failures.push("no item page was read");
  if (items.length && itemPct < limits.ADAPTER_ITEM_READ_MIN_PCT) failures.push(`item reads ${itemPct} % < ${limits.ADAPTER_ITEM_READ_MIN_PCT} %`);
  const readsRequired = Math.min(ITEM_READS_REQUIRED, itemSampleCount);
  if (itemTypes.size && items.length && items.length < readsRequired) failures.push(`item reads on ${items.length} item pages, fewer than the ${readsRequired} required`);
  if (listings.some((r) => !r.ok)) failures.push("a listing read failed");
  const openItems = merged.actions.filter((r) => r.action === "open_item");
  if (openItems.length && !openItems.some((r) => r.ok) && !openItems.every((r) => isRobotsRow(r) || isKitErrorRow(r))) failures.push("open_item from a listing card never landed on an item page");
  // The page map: per entry, its rows' outcome.
  const outcomes = {};
  for (const p of plan.pages) {
    const rows = merged.actions.filter((r) => rowTarget(r) === p.target);
    outcomes[p.target] = statusOf(rows);
  }
  const passedPages = plan.pages.filter((p) => outcomes[p.target] === "passed");
  const kitPages = plan.pages.filter((p) => outcomes[p.target] === "not_run" && merged.actions.some((r) => rowTarget(r) === p.target));
  const failedPages = plan.pages.filter((p) => outcomes[p.target] === "failed" || outcomes[p.target] === null);
  log.not_testable = plan.pages.filter((p) => outcomes[p.target] === "not_testable").map((p) => ({ action: p.target, line: merged.actions.find((r) => rowTarget(r) === p.target && r.evidence?.robots?.line)?.evidence.robots.line ?? null }));
  for (const t of log.not_testable) log.notes.push(`${t.action}: not testable, robots.txt keeps our reader off it${t.line ? ` (${t.line})` : ""}`);
  // The cart page robots.txt keeps our reader off (no reader_override_robots grant): its
  // path stays declared (the snippet keeps it LOOK-only by it), it is never read, and the
  // cart tools are proven without it: an add by its own request and the cart count.
  const cartEntry = (adapter?.pages ?? []).find((p) => p?.kind === "cart");
  const cartRobots = cartEntry ? log.not_testable.find((t) => t.action === `page:${cartEntry.id}`) : undefined;
  if (cartRobots) {
    const note =
      `cart page \`${cartRobots.action}\` (${cartEntry.path}) is not readable (robots.txt${cartRobots.line ? `: ${cartRobots.line}` : ""}): ` +
      "never opened; its path stays declared, and add_to_cart is proven by its own request and the cart count";
    log.cart_page = { action: cartRobots.action, path: cartEntry.path, readable: false, why: "robots", line: cartRobots.line, note };
    log.notes.push(note);
  }
  log.not_run_kit = kitPages.map((p) => p.target);
  if (log.not_run_kit.length) failures.push(`not run: kit error (rerun them; never remove them): ${log.not_run_kit.join(", ")}`);
  if (failedPages.length) failures.push(`page-map entries never opened: ${failedPages.map((p) => p.target).join(", ")}`);
  if (log.refused_navigations.some((r) => r.flagged)) failures.push("a navigation to a refused or private page was attempted");
  if (log.left_changed.length) failures.push(...log.left_changed);
  const badProofs = [...new Set(merged.requestProofs.filter((p) => !p.ok).map((p) => p.path))];
  if (badProofs.length) failures.push(`request proofs failed: ${badProofs.join(", ")}`);

  const report = {
    schema_version: limits.SCHEMA_VERSION,
    executor_version: executorVersion,
    ran_at: run.at,
    page_type_matches: merged.matches,
    item_reads: merged.itemReads,
    actions: merged.actions,
    summary: { actions_passed: passedPages.length, actions_failed: failedPages.length, item_read_pct: itemPct, status: failures.length ? "fail" : "pass" },
    ...(merged.requestProofs.length ? { request_proofs: merged.requestProofs } : {}),
    ...(merged.toolResults.length ? { tool_results: merged.toolResults } : {}),
    ...(merged.componentReads.length ? { component_reads: merged.componentReads } : {}),
  };
  // Screenshots: at most SCREENSHOTS_MAX referenced (the oldest rows lose theirs first);
  // files no row names are removed.
  const shotRows = report.actions.filter((r) => r.screenshot);
  while (shotRows.length > limits.SCREENSHOTS_MAX) delete shotRows.shift().screenshot;
  const keepShots = new Set(report.actions.map((r) => r.screenshot).filter(Boolean).map((x) => x.split("/").pop()));
  for (const f of await readdir(shotsDir).catch(() => [])) {
    if (!keepShots.has(f)) await rm(join(shotsDir, f), { force: true });
  }
  await mkdir(dirname(out), { recursive: true });
  await writeFile(out, JSON.stringify(report, null, 2) + "\n");
  // Site tools: proven only by validate_bundle's own rule (sitekit tool_proof_issues) over
  // the report just written; a tool that is not proven fails the run (rule 21).
  let issues = {};
  if (adapter.tools?.length) {
    try {
      issues = resultCache("tool-issues", bundle, []);
    } catch (e) {
      issues = { "?": [e.message] };
    }
  }
  log.tools = { issues, rows: merged.toolResults.length, this_run: toolRows.length, component_reads: merged.componentReads.length };
  const toolsUnproven = Object.entries(issues);
  if (toolsUnproven.length) {
    failures.push(`site tools not proven (fix them, or drop them: only proven tools ship): ${toolsUnproven.map(([id, why]) => `${id} (${why[0]}${why.length > 1 ? `; +${why.length - 1} more` : ""})`).join("; ")}`);
    report.summary.status = "fail";
    await writeFile(out, JSON.stringify(report, null, 2) + "\n");
  }

  // The cache: each target's key and status over the rows that stand; this run's tries in
  // its history (finalize.py's "removed after passing" reads the tools').
  const status = {};
  for (const t of plan.tools) {
    const rows = merged.toolResults.filter((r) => r.tool_id === t.id && t.keys.includes(r.cache_key));
    status[t.target] = !rows.length ? null : rows.every((r) => isKitErrorTool(r) || isRobotsRow(r)) ? "not_run" : issues[t.id] ? "failed" : "passed";
  }
  for (const c of plan.components) {
    const rows = merged.componentReads.filter((r) => `component:${r.page_type}.${r.component}` === c.target && r.cache_key === c.key);
    status[c.target] = !rows.length ? null : rows.every((r) => r.ok) ? "passed" : "failed";
  }
  for (const p of plan.pages) status[p.target] = outcomes[p.target];
  const readsFailures = failures.filter((f) => /page-type|item read|item page|listing read|open_item/.test(f));
  status[READS] = merged.readsKept || runsReads ? (readsFailures.length ? "failed" : "passed") : null;
  // This run's own outcome per target it proved (the history line): what its rows say.
  const tried = new Map();
  const ownStatus = (rows, kit) => (!rows.length ? "not_run" : rows.every((r) => kit(r) || isRobotsRow(r)) ? "not_run" : rows.some((r) => !r.ok && !kit(r) && !isRobotsRow(r)) ? "failed" : "passed");
  for (const t of toRun) {
    if (t === READS) tried.set(t, status[READS] ?? "not_run");
    else if (t.startsWith("tool:")) tried.set(t, ownStatus(toolRows.filter((r) => `tool:${r.tool_id}` === t), isKitErrorTool));
    else if (t.startsWith("component:")) tried.set(t, ownStatus(componentReads.filter((r) => `component:${r.page_type}.${r.component}` === t), () => false));
    else tried.set(t, statusOf(actions.filter((r) => rowTarget(r) === t)) ?? "not_run");
  }
  // Why the summary fails besides the page map and the site tools, which finalize.py
  // recomputes from the rows that stand: kept so a check that fails says why.
  const otherFailures = failures.filter((f) => !RECOMPUTED_FAILURE.test(f));
  const cacheNext = updateCache(cachePrev, { keys: plan.keys, status, tried, run, otherFailures });
  await mkdir(dirname(cachePath), { recursive: true });
  await writeFile(cachePath, JSON.stringify(cacheNext, null, 2) + "\n");
  // Test run 2 fix 4: this run's tries may make a tool flaky on its current definition
  // (a pass after failed reruns): not proven, whatever its rows say; its entry fails.
  let flakyNow = {};
  try {
    flakyNow = adapter.tools?.length ? resultCache("flaky", bundle, []) : {};
  } catch (e) {
    log.notes.push(`the flaky check could not run: ${e.message}`);
  }
  const newlyFlaky = Object.entries(flakyNow).filter(([id]) => !(issues[id] ?? []).some((w) => w.startsWith("flaky:")));
  if (newlyFlaky.length) {
    for (const [id, why] of newlyFlaky) {
      issues[id] = [...(issues[id] ?? []), why];
      const entry = cacheNext.entries[`tool:${id}`];
      if (entry) entry.status = "failed";
    }
    await writeFile(cachePath, JSON.stringify(cacheNext, null, 2) + "\n");
    const named = newlyFlaky.map(([id, why]) => `${id} (${why})`).join("; ");
    const at = failures.findIndex((f) => f.startsWith("site tools not proven"));
    if (at >= 0) failures[at] += `; ${named}`;
    else failures.push(`site tools not proven (fix them, or drop them: only proven tools ship): ${named}`);
    report.summary.status = "fail";
    await writeFile(out, JSON.stringify(report, null, 2) + "\n");
  }

  // W7: what each proof sent that was not its own (ignored as background) and every non-GET
  // it saw, in the kit's own file (no frozen schema holds it); finalize.py summarises it.
  const bgFile = join(bundle, "checks", BACKGROUND_FILE);
  const bgPrev = await optionalJson(bgFile).catch(() => null);
  const bgCount = backgroundLog.reduce((n, p) => n + p.ignored.length, 0);
  if (backgroundLog.length || bgPrev) {
    const runs = [
      ...(Array.isArray(bgPrev?.runs) ? bgPrev.runs : []).filter((x) => x?.run !== run.id),
      { run: run.id, at: run.at, adapter_sha256: adapterSha, baseline_ms: opts.baselineMs, proofs: backgroundLog },
    ].slice(-BACKGROUND_RUNS_KEPT);
    await mkdir(dirname(bgFile), { recursive: true });
    await writeFile(bgFile, JSON.stringify({
      about: "Requests the test kit's proofs ignored as background (DECISIONS W7): a ping, a third-party host, or a method + host + path the page sent idle (its baseline), as sitekit judges them (danger.page_own_reason, owner decision 8: only what the tool's own steps produce counts, whatever the page's own requests carry). Never in adapter-test.json non_get_requests; a page load is never background.",
      runs,
    }, null, 2) + "\n");  // prettier-ignore
  }
  log.background_requests = { ignored: bgCount, proofs: backgroundLog.length, file: `checks/${BACKGROUND_FILE}` };
  log.failures = failures;
  log.finished_at = isoNow();
  await writeFile(opts.log, JSON.stringify(log, null, 2) + "\n");

  const problems = schemaErrors(out);
  if (problems) {
    console.error(`adapter-test.json does not match its schema: ${problems.slice(0, 5).join("; ")}`);
    return 1;
  }
  for (const r of actions.filter((r) => !r.ok)) console.error(`${isKitErrorRow(r) ? "not run (kit error)" : "fail"}: ${rowTarget(r) ?? r.action} at ${r.url || "-"}: ${r.code} ${r.detail ?? ""}`);
  for (const m of matches.filter((m) => m.got !== m.expected)) console.error(`fail: ${m.url} matched ${m.got}, expected ${m.expected}`);
  for (const r of itemReads.filter((r) => !r.ok)) console.error(`fail: read ${r.url}: missing ${(r.missing ?? []).join(", ")}`);
  for (const s of log.skipped) console.error(`skipped: ${s.url} (${s.for}): ${s.why}`);
  const kept = [...new Set([...report.actions.map((r) => r.evidence?.run?.id), ...merged.toolResults.map((r) => r.run?.id)].filter((id) => id && id !== run.id))];
  console.log(
    `adapter ${report.summary.status}: ${passedPages.length}/${plan.pages.length} page-map entries opened, item reads ${itemPct} %,` +
      ` ${merged.matches.length - mismatched.length}/${merged.matches.length} page types, ${keepShots.size} screenshots,` +
      ` ${loads.used} renders${phaseOpen ? ` (${phaseOpen})` : " (not counted: no phase open)"}; log ${opts.log}` +
      `\n  renders by step: ${Object.entries(loads.by_step).sort(([a], [b]) => STEP_ORDER.indexOf(a) - STEP_ORDER.indexOf(b)).map(([k, v]) => `${k} ${v}`).join(", ") || "none"}` +
      `\n  kit workers: ${workers.line}` +
      `\n  run ${run.id} proved ${[...toRun].join(", ")}` +
      (opts.only ? " (--only)" : "") +
      `; merged into checks/adapter-test.json` +
      (kept.length ? `; rows kept from ${kept.join(", ")} (their keys are current)` : "") +
      (log.not_testable.length ? `\n  not testable (robots.txt; neither passed nor failed): ${log.not_testable.map((t) => `${t.action}${t.line ? ` (${t.line})` : ""}`).join(", ")}` : "") +
      (log.cart_page ? `\n  ${log.cart_page.note}` : "") +
      (bgCount ? `\n  background requests ignored (W7: ping, third-party host or idle baseline; not the proofs' own): ${bgCount}, see checks/${BACKGROUND_FILE}` : "") +
      (log.rate_limited.length ? `\n  RATE_LIMITED (the site kept answering 429/503 after the backoff; finalize.py reports it, the bundle is partial): ${log.rate_limited.map((r) => r.why).join("; ")}` : "") +
      (plan.tools.length
        ? `\n  site tools: ${plan.tools.length - toolsUnproven.length}/${plan.tools.length} proven on today's definitions` +
          ` (this run: ${toolRows.length} tool runs, ${toolRows.filter((r) => r.viewport === "phone").length} at phone width,` +
          ` ${toolRows.filter((r) => r.via === "shortcut").length} through a shortcut, ${toolRows.filter((r) => r.reversibility || r.run?.phases).length} two-phase; ${componentReads.length} component reads)`
        : "") +
      (failures.length ? `\n  ${failures.join("\n  ")}` : ""),
  );
  for (const r of toolRows.filter((x) => !x.ok)) console.error(`${isKitErrorTool(r) ? "not run (kit error)" : "fail"}: tool:${r.tool_id} ${stableJson(r.args)} on ${r.page_type} (${r.viewport}, ${r.via}): ${r.code} ${r.run?.detail ?? ""}`);
  return failures.length ? 1 : 0;
}

// ─── Rows, the merge and the cache ───────────────────────────────────────────

const REFUSED_NAV_DETAIL = "the browser guard refused a navigation the executor allowed";
// A row robots.txt kept the reader from: not testable, neither a pass nor a failure
// (finalize.py reads it the same way: kit_common.NOT_TESTABLE_ROBOTS).
const NOT_TESTABLE_ROBOTS = "not_testable_robots";
const isRobotsRow = (r) => r.code === NOT_TESTABLE_ROBOTS || /^not (?:tried|testable): robots\.txt/.test(r.detail ?? r.run?.detail ?? "");
const robotsDetail = (url, line) => `not testable: robots.txt keeps our reader off ${url} (${line})`;
// kit_common.py's kit-error definition (kitErrorDefinition, set in main): a row the test
// kit itself could not run. Not run: neither a pass nor a failure.
let KIT_ERROR = null;
const isKitErrorRow = (r) => r.ok !== true && !isRobotsRow(r) && KIT_ERROR !== null && KIT_ERROR.re.test(r.detail ?? "");
const isKitErrorTool = (r) => r.ok !== true && r.code !== NOT_TESTABLE_ROBOTS && KIT_ERROR !== null && KIT_ERROR.re.test(r.run?.detail ?? "");

/**
 * What a live request must share with one its dry run sent to go through: the method, the
 * path template, and the dispatcher keys (query and body, as `RequestSeen` keeps them), the
 * body's key names and a batch's paths. Another query, body shape or dispatch is refused.
 */
function liveKey(v) {
  const s = v.seen ?? {};
  const keys = { query: s.query ?? null, body: s.body ?? null, body_keys: [...(s.body_keys ?? [])].sort(), batch_paths: [...(s.batch_paths ?? [])].sort() };
  return `${s.method} ${v.template} ${stableJson(keys)}`;
}

function stableJson(v) {
  if (Array.isArray(v)) return `[${v.map(stableJson).join(",")}]`;
  if (v && typeof v === "object") return `{${Object.keys(v).sort().map((k) => `${JSON.stringify(k)}:${stableJson(v[k])}`).join(",")}}`;
  return JSON.stringify(v ?? null);
}

/** The target a navigate row proves (kit_common.row_target): page:<id>, listing:<id>, or the reads for open_item. */
function rowTarget(r) {
  if (r.action === "open_item") return READS;
  if (r.action === "open_page" && typeof r.args?.page_id === "string") return `page:${r.args.page_id}`;
  if (r.action === "open_listing" && typeof r.args?.listing_id === "string") return `listing:${r.args.listing_id}`;
  return null;
}

/** A target's status over its rows: passed, not_testable (robots.txt), not_run (kit errors), failed; null with none. */
function statusOf(rows) {
  if (!rows.length) return null;
  if (rows.some((r) => r.ok)) return "passed";
  if (rows.every(isRobotsRow)) return "not_testable";
  if (rows.every((r) => isRobotsRow(r) || isKitErrorRow(r))) return "not_run";
  return "failed";
}

/** checks/adapter-test.json as the last run left it, or null (missing or not a report). */
async function previousReport(path, log) {
  const prev = await optionalJson(path);
  if (prev === null) return null;
  if (typeof prev !== "object" || !Array.isArray(prev.actions) || !Array.isArray(prev.page_type_matches) || !Array.isArray(prev.item_reads)) {
    log.notes.push("checks/adapter-test.json was not a report: this run starts it afresh");
    return null;
  }
  return prev;
}

const toolRowKey = (r) => `${r.tool_id}|${stableJson(r.args ?? {})}|${r.page_type}|${r.viewport}|${r.via}`;
const navRowKey = (r) => `${r.action}|${stableJson(r.args ?? {})}`;

/**
 * The merged report's rows. An earlier row stands while its key is its target's current key
 * (`plan`: a tool row's run key, a component read's key, a navigate row's page-map key, an
 * open_item row's reads key), whichever run made it; this run's rows replace the earlier
 * rows of the same check; a kit error never replaces an earlier real row (it tested
 * nothing). The matches and reads are this run's when it read them, else the earlier ones
 * while the cache's reads key is the current one.
 */
function mergeReport(prev, cur, plan, readsRan, cache) {
  const keyOf = (r) => (rowTarget(r) === READS ? plan.reads_key : plan.keys[rowTarget(r)]);
  const stands = (r) => typeof r?.cache_key === "string" && r.cache_key === keyOf(r);
  const prevActions = (prev?.actions ?? []).filter(stands);
  const realPrev = new Set(prevActions.filter((r) => !isKitErrorRow(r)).map(navRowKey));
  const nowActions = cur.actions.filter((r) => !(isKitErrorRow(r) && realPrev.has(navRowKey(r))));
  const redone = new Set(nowActions.map(navRowKey));
  const actions = [...prevActions.filter((r) => !redone.has(navRowKey(r)) && !(readsRan && r.action === "open_item")), ...nowActions];
  const readsKept = !readsRan && cache.reads?.key === plan.reads_key && prev !== null;
  const priorRows = prev?.tool_results ?? [];
  const kept = priorRows.filter((r, i) => typeof r?.cache_key === "string" && plan.row_keys[i] === r.cache_key);
  const real = new Set(kept.filter((r) => !isKitErrorTool(r)).map(toolRowKey));
  const nowTools = cur.toolRows.filter((r) => !(isKitErrorTool(r) && real.has(toolRowKey(r))));
  const redoneTools = new Set(nowTools.map(toolRowKey));
  const compKeys = new Map(plan.components.map((c) => [c.target, c.key]));
  const readKey = (r) => `${r.page_type}|${r.component}|${r.state}`;
  const keptReads = (prev?.component_reads ?? []).filter((r) => compKeys.get(`component:${r.page_type}.${r.component}`) === r.cache_key);
  const reread = new Set(cur.componentReads.map(readKey));
  const stale = [
    ...(prev?.actions ?? []).filter((r) => !stands(r)).map((r) => ({ row: r, what: rowTarget(r) ?? r.action, run: r.evidence?.run, failed: navFailed(r) })),
    ...priorRows.filter((r) => !kept.includes(r)).map((r) => ({ row: r, what: `tool:${r?.tool_id}`, run: r?.run, failed: toolFailed(r) })),
  ];
  return {
    stale,
    actions,
    matches: readsRan ? cur.matches : readsKept ? prev.page_type_matches : [],
    itemReads: readsRan ? cur.itemReads : readsKept ? prev.item_reads : [],
    readsKept,
    toolResults: [...kept.filter((r) => !redoneTools.has(toolRowKey(r))), ...nowTools],
    componentReads: [...keptReads.filter((r) => !reread.has(readKey(r))), ...cur.componentReads],
  };
}

// kit_common.failed_try: tried and failed on the site (not robots.txt's, not a "not
// exercised" placeholder, not a kit error).
const isPlaceholder = (r) => r?.url === "" && /^not exercised/.test(r?.detail ?? r?.run?.detail ?? "");
const navFailed = (r) => r?.ok !== true && !isRobotsRow(r) && !isPlaceholder(r) && !isKitErrorRow(r);
const toolFailed = (r) => r?.ok !== true && r?.code !== NOT_TESTABLE_ROBOTS && !isPlaceholder(r) && !isKitErrorTool(r);

/**
 * The failed tries among the rows the merge leaves out (`stale`: their key is no longer
 * their target's), appended to checks/kit-failures.json as finalize.py keeps them:
 * {what, detail, run, adapter_sha256}, once per (what, adapter_sha256). Returns how many.
 */
async function keepStaleFailures(bundle, stale) {
  const failed = stale.filter((s) => s.failed).map((s) => ({
    what: String(s.what),
    detail: String(s.row?.detail ?? s.row?.run?.detail ?? s.row?.code ?? "").split(/\s+/).join(" ").trim().slice(0, 200),
    run: s.run?.id ?? null,
    adapter_sha256: s.run?.adapter_sha256 ?? null,
  }));
  if (!failed.length) return 0;
  const path = join(bundle, "checks", "kit-failures.json");
  const doc = await optionalJson(path).catch(() => null);
  const before = Array.isArray(doc?.failed) ? doc.failed : [];
  const have = new Set(before.map((e) => `${e?.what}|${e?.adapter_sha256}`));
  const add = failed.filter((e) => !have.has(`${e.what}|${e.adapter_sha256}`) && have.add(`${e.what}|${e.adapter_sha256}`));
  if (!add.length) return 0;
  await writeFile(path, JSON.stringify({ schema_version: "1", failed: [...before, ...add] }, null, 2) + "\n");
  return add.length;
}

/** checks/action-results.json, or an empty cache. */
function asCache(doc) {
  return doc && typeof doc === "object" && !Array.isArray(doc) && doc.entries && typeof doc.entries === "object" && !Array.isArray(doc.entries)
    ? doc
    : { schema_version: "1", entries: {} };
}

/**
 * The cache after a run: each target's current key and status over the rows that stand
 * (`status[target]`, null when none: an older entry then stays as it was, stale by its
 * key); each target this run proved gets a history line with this run's own outcome
 * (`tried`; finalize.py reads the tools' for "removed after passing"). Entries of targets no longer declared stay: their history is
 * the record. `reads` is the reads key the matches and reads stand on. `other_failures`:
 * why the summary failed besides the page map and the site tools (RECOMPUTED_FAILURE).
 */
function updateCache(prev, { keys, status, tried, run, otherFailures }) {
  const cache = asCache(prev);
  const entries = { ...cache.entries };
  const kindOf = (t) => (t.startsWith("tool:") ? "tool" : t.startsWith("component:") ? "component" : t === READS ? "reads" : "page");
  for (const [t, key] of Object.entries(keys)) {
    const old = entries[t];
    const history = Array.isArray(old?.history) ? [...old.history] : [];
    if (tried.has(t)) history.push({ run: run.id, key, status: tried.get(t), at: run.at });
    if (!status[t]) {
      if (old) entries[t] = { ...old, history };
      continue;
    }
    entries[t] = { kind: kindOf(t), key, status: status[t], run: run.id, at: run.at, history };
  }
  return {
    schema_version: "1",
    updated_at: run.at,
    run: run.id,
    reads: status[READS] ? { key: keys[READS], run: run.id } : (cache.reads ?? null),
    other_failures: otherFailures,
    entries,
  };
}

// ─── Reads ───────────────────────────────────────────────────────────────────

const SCALARS = ["name", "price", "currency", "compare_at_price", "availability", "sku"];
// The watcher's fixed item states; any other state of the item component is an extra.
const FIXED = new Set([...SCALARS, "ref", "rating_value", "rating_count"]);
// Empty is normal for these: an item not on sale has no compare-at price.
const MAY_BE_EMPTY = new Set(["compare_at_price"]);
const empty = (v) => v === null || v === undefined || (typeof v === "string" && v.trim() === "");

/** What a page type's `reads.item` reads: its item component's states and its option pickers (the watcher's item.ts). */
function itemFields(type) {
  const item = (type?.components ?? []).find((c) => c.id === type?.reads?.item);
  const states = Object.keys(item?.state ?? {});
  return {
    scalars: SCALARS.filter((k) => states.includes(k)),
    ref: states.includes("ref"),
    extra: states.filter((k) => !FIXED.has(k)),
    options: (type?.components ?? []).filter((c) => c.hint === "option_picker").map((c) => c.label),
  };
}

/** The item page's own headings: each visible <h1> outside the header, nav and footer. */
const PAGE_HEADINGS = () =>
  [...document.querySelectorAll("h1")]
    .filter((h) => !h.closest("header, nav, footer, [role=banner], [role=navigation], [role=contentinfo]"))
    .filter((h) => { const r = h.getBoundingClientRect(); return r.width > 0 && r.height > 0; })
    .map((h) => (h.innerText || h.textContent || "").replace(/\s+/g, " ").trim())
    .filter(Boolean)
    .slice(0, 5);

const fold = (s) => String(s ?? "").normalize("NFKC").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim();

/**
 * Why the item's name is not its heading, or null: the name read must hold the page's
 * product heading (an <h1>), never a collection, brand or category line beside it. A page
 * with no such heading is not judged.
 */
function nameProblem(name, headings) {
  const hs = (headings ?? []).map(fold).filter(Boolean);
  if (!hs.length || empty(name)) return null;
  const n = fold(name);
  if (hs.some((h) => n.includes(h))) return null;
  return `name (reads ${JSON.stringify(String(name).slice(0, 80))}, not the product heading ${JSON.stringify(String(headings[0]).slice(0, 80))})`;
}

/**
 * Why the currency read is not a currency, or null: an ISO 4217 code ("USD") or the
 * symbol as the page shows it ("$", "€", "Rs.", "kr"), read from the page, never a
 * number or a whole price.
 */
function currencyProblem(currency) {
  if (empty(currency)) return null;
  const c = String(currency).trim();
  if (/^[A-Za-z]{3}$/.test(c) || /^(?=.*\p{Sc})[\p{Sc}\p{L}.]{1,4}$/u.test(c) || /^\p{L}{1,3}\.?$/u.test(c)) return null;
  return `currency (reads ${JSON.stringify(c.slice(0, 40))}: not a currency code or symbol)`;
}

function itemRead(url, fields, snap, headings = []) {
  if (!snap) return { url, ok: false, fields: {}, missing: ["item_viewed (no ItemViewed event)"] };
  const out = {};
  const missing = [];
  for (const k of fields.scalars) {
    out[k] = snap[k] ?? null;
    if (empty(snap[k]) && !MAY_BE_EMPTY.has(k)) missing.push(k);
  }
  if (fields.scalars.includes("price") && typeof snap.price !== "number" && !missing.includes("price")) missing.push("price (not a number)");
  // A price is read with its currency, from the page: never assumed.
  if (fields.scalars.includes("price") && !fields.scalars.includes("currency")) missing.push("currency (no currency state beside the price)");
  if (fields.scalars.includes("currency")) {
    const bad = currencyProblem(snap.currency);
    if (bad) missing.push(bad);
  }
  if (fields.scalars.includes("name")) {
    const bad = nameProblem(snap.name, headings);
    if (bad) missing.push(bad);
  }
  if (fields.ref) {
    const ref = snap.ref ?? {};
    out.ref = ref.handle ?? ref.id ?? ref.url ?? null;
    if (empty(out.ref)) missing.push("ref");
  }
  for (const key of fields.extra) {
    const v = snap.extra?.[key];
    out[key] = v ?? null;
    if (empty(v)) missing.push(key);
  }
  if (fields.options.length) {
    out.options = snap.options ?? [];
    for (const group of fields.options) {
      const got = (snap.options ?? []).find((o) => o.group === group);
      if (!got || !got.values?.length) missing.push(`options.${group}`);
    }
  }
  return { url, ok: missing.length === 0, fields: out, ...(missing.length ? { missing } : {}) };
}

function listingRead(url, listing) {
  if (!listing) return { url, ok: false, fields: { kind: "listing" }, missing: ["listing_viewed (no ListingViewed event)"] };
  const cards = listing.cards ?? [];
  const missing = [];
  if (!cards.length) missing.push("cards (none read)");
  cards.forEach((c) => {
    if (empty(c.text)) missing.push(`card ${c.n} text`);
    if (!c.ref || (empty(c.ref.url) && empty(c.ref.handle) && empty(c.ref.id))) missing.push(`card ${c.n} ref`);
  });
  return {
    url,
    ok: missing.length === 0,
    fields: { kind: "listing", cards: cards.length, count: listing.count ?? null, first_card: cards[0]?.text ?? null },
    ...(missing.length ? { missing } : {}),
  };
}

main().then(
  (code) => process.exit(code),
  (e) => {
    console.error(`run_adapter_checks: ${e.stack ?? e}`);
    process.exit(2);
  },
);
