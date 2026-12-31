#!/usr/bin/env node
// P7: the reveal move proven on one sample per kind and structure -> checks/reveal-proofs.json.
//
//   python3 reveals.py plan [BUNDLE]          (first: checks/reveal-plan.json)
//   node prove_reveals.mjs [BUNDLE] [--workers N]
//   python3 reveals.py apply [BUNDLE] [--rca KIND=FILE ...]
//
// Each sample of the plan (a tab set, a carousel, a section, an info dialog: one per group,
// kit_common.reveal_groups) is opened by the snippet's own `performReveal`
// (lib/reveal.js, window.voqalizeReveal: the very code a call's `site.reveal` runs) on a
// fresh load of its page, at desktop width and at phone width (390x844, touch), each in
// its own browser context, a few at once. It may run beside run_adapter_checks.mjs: it
// shares no file with it. A sample passes when the move answered ok at both widths and
// the page did not go elsewhere, or answered ok at one width and, at the other, refused it
// as not drawn there ("not on this page now", `absent`: a layout that shows the component at
// one width only, which the call refuses just so); the first page of a sample that does not
// have the component gives way to the next. Every non-GET request is
// aborted and counted (a reveal is look-only: nothing reaches the site).
//
// Loads: every navigation is one render, paced MIN_LOAD_INTERVAL_S apart, logged after the
// run in the open phase (`phase.py load render`); after finalize it refuses to start.
// Exit 0 when every sample passed, 1 when one did not (reveals.py apply decides), 2 when it
// could not run.

import { execFileSync } from "node:child_process";
import { existsSync } from "node:fs";
import { readFile, writeFile, mkdir } from "node:fs/promises";
import { createRequire } from "node:module";
import { delimiter, dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const KIT = resolve(here, "..");
const LIB = join(KIT, "lib");
const PLAN_FILE = "checks/reveal-plan.json";
const PROOFS_FILE = "checks/reveal-proofs.json";
const WIDTHS = {
  desktop: { viewport: { width: 1280, height: 900 } },
  phone: { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true },
};
const LOAD_TIMEOUT_MS = 45_000;
const LOAD_WAIT_MS = 15_000;
const SETTLE_MS = 1_500;
const MOVE_TIMEOUT_MS = 30_000;
const WORKERS_DEFAULT = 3;
const NOT_HERE = /is not on this page now|is not shown on this page now|cannot be opened from this page now/;
/** A move that only pointed: what it opens was open already, so nothing was pressed. */
const POINTED = / (?:was already open|was already in view)$/;

const python = () => process.env.VQ_PYTHON || "python3";

/** The context init script for the navigator.platform a real visitor reports, from sitekit
 *  (limits.nav_platform_init_script, $VQ_NAV_PLATFORM; never restated here), or null to keep
 *  Chromium's own. One value at both widths: the phone context keeps its viewport and touch. */
function navPlatformScript() {
  const code = "import json, os; from sitekit import limits as l; print(json.dumps(l.nav_platform_init_script(os.environ)))";
  try {
    return JSON.parse(execFileSync(python(), ["-c", code], { encoding: "utf8" }));
  } catch (e) {
    throw new Error(`cannot read sitekit limits with ${python()} (run setup.sh): ${String(e.message ?? e).split("\n")[0]}`);
  }
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const isoNow = () => new Date().toISOString().replace(/\.\d{3}Z$/, "Z");

function parseArgs(argv) {
  const out = { bundle: process.env.VQ_BUNDLE || process.env.VQ_OUTPUTS || "/mnt/session/outputs", workers: WORKERS_DEFAULT };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === "--workers") out.workers = Math.max(1, Number(argv[++i]) || WORKERS_DEFAULT);
    else if (!argv[i].startsWith("--")) out.bundle = argv[i];
  }
  return out;
}

function phaseScript() {
  const places = [process.env.VQ_SKILLS && join(process.env.VQ_SKILLS, "site-discovery-playbook", "scripts"), join(KIT, "..", "site-discovery-playbook", "scripts")].filter(Boolean);
  return places.map((d) => join(d, "phase.py")).find((p) => existsSync(p)) ?? null;
}

function phaseCall(script, args) {
  try {
    const out = execFileSync(python(), [script, ...args], { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] });
    return { code: 0, answer: JSON.parse(out.trim().split("\n").pop() || "{}") };
  } catch (e) {
    let answer = {};
    try {
      answer = JSON.parse(String(e.stdout ?? "").trim().split("\n").pop() || "{}");
    } catch {
      answer = { refused: String(e.stderr ?? e.message ?? e).split("\n")[0] };
    }
    return { code: e.status ?? 2, answer };
  }
}

function minLoadIntervalMs(script) {
  if (!script) return 1000;
  try {
    const code = `import sys; sys.path.insert(0, sys.argv[1]); import phase; print(getattr(phase, "MIN_LOAD_INTERVAL_S", None) or phase.page_budget.MIN_LOAD_INTERVAL_S)`;
    return 1000 * Number(execFileSync(python(), ["-c", code, dirname(script)], { encoding: "utf8" }).trim());
  } catch {
    return 1000;
  }
}

async function loadPlaywright() {
  const bases = [process.cwd(), process.env.VQ_NODE_MODULES, ...(process.env.NODE_PATH || "").split(delimiter), here].filter(Boolean);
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
        continue;
      }
      const mod = await import(pathToFileURL(path).href);
      const chromium = mod.chromium ?? mod.default?.chromium;
      if (chromium) return chromium;
    }
  }
  throw new Error("Node playwright not found (setup.sh installs it; or set VQ_NODE_MODULES to its node_modules)");
}

/** One sample at one width: the sample, then its alternates (kit_common.reveal_plan), each on
 *  its pages in order, until one opens something by a press or fails; a target drawn on no
 *  page tried (`absent`) or open already (`pointed_only`) gives way to the next. */
async function proveOne(browser, ctx, proof, width) {
  let last = { width, ok: false, why: "no page to try it on" };
  let pointed = null;
  const targets = [proof, ...(proof.alternates ?? [])];
  for (const target of targets) {
    for (const url of target.urls ?? []) {
      const context = await browser.newContext(WIDTHS[width]);
      if (ctx.navPlatformScript) await context.addInitScript({ content: ctx.navPlatformScript });
      let blocked = 0;
      await context.route("**/*", (route) => (route.request().method() === "GET" ? route.continue() : (blocked++, route.abort())));
      const page = await context.newPage();
      try {
        await ctx.pace();
        // Parsed is enough to start; the load event is waited for a while, never failed on (a
        // slow third party holds it on many sites).
        const resp = await page.goto(url, { waitUntil: "domcontentloaded", timeout: LOAD_TIMEOUT_MS });
        await page.waitForLoadState("load", { timeout: LOAD_WAIT_MS }).catch(() => {});
        ctx.loads++;
        const status = resp?.status() ?? 0;
        if (status >= 400) {
          last = { width, url, ok: false, absent: true, why: `the page answered ${status}` };
          continue;
        }
        await sleep(SETTLE_MS);
        await page.addScriptTag({ content: ctx.revealJs });
        const before = new URL(page.url());
        const out = await Promise.race([
          page.evaluate(
            async ({ adapter, pt, comp, option }) => {
              const o = await window.voqalizeReveal.performReveal(adapter, pt, comp, option);
              return o.ok ? { ok: true, detail: o.detail } : { ok: false, refused: o.refused, why: o.why };
            },
            { adapter: ctx.adapter, pt: target.page_type, comp: target.component, option: target.option ?? "" },
          ),
          sleep(MOVE_TIMEOUT_MS).then(() => ({ ok: false, why: "the move did not answer in time" })),
        ]);
        const after = new URL(page.url());
        const run = { width, url, page_type: target.page_type, component: target.component, ...out, blocked_requests: blocked };
        if (out.ok && (after.origin !== before.origin || after.pathname !== before.pathname || after.search !== before.search)) {
          return { ...run, ok: false, why: "the page went elsewhere" };
        }
        if (out.ok && POINTED.test(out.detail ?? "")) {
          pointed ??= { ...run, pointed_only: true };
          break;
        }
        if (!out.ok && out.refused && NOT_HERE.test(out.why ?? "")) {
          last = { ...run, absent: true };
          continue;
        }
        return run;
      } catch (e) {
        last = { width, url, ok: false, why: `kit error: ${String(e.message ?? e).split("\n")[0].slice(0, 200)}` };
      } finally {
        await context.close().catch(() => {});
      }
    }
  }
  return pointed ?? last;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const bundle = resolve(args.bundle);
  const planPath = join(bundle, PLAN_FILE);
  if (!existsSync(planPath)) {
    console.error(`prove_reveals: no ${PLAN_FILE}; run reveals.py plan first`);
    return 2;
  }
  const plan = JSON.parse(await readFile(planPath, "utf8"));
  const adapter = JSON.parse(await readFile(join(bundle, "adapter.json"), "utf8"));
  const revealPath = join(LIB, "reveal.js");
  if (!existsSync(revealPath)) {
    console.error("prove_reveals: lib/reveal.js is missing (the kit's build.sh writes it)");
    return 2;
  }
  const phasePy = phaseScript();
  let phaseOpen = null;
  if (phasePy) {
    const { code, answer } = phaseCall(phasePy, ["gate", "--outputs", bundle]);
    if (code !== 0 && answer.finalized) {
      console.error(`prove_reveals: refused: ${answer.refused}`);
      return 2;
    }
    phaseOpen = code === 0 ? (answer.phase ?? null) : null;
  }
  const proofs = plan.proofs ?? [];
  if (!proofs.length) {
    await mkdir(join(bundle, "checks"), { recursive: true });
    await writeFile(join(bundle, PROOFS_FILE), JSON.stringify({ run_at: isoNow(), proofs: [] }, null, 2) + "\n");
    console.log("prove_reveals: nothing to prove");
    return 0;
  }
  const interval = minLoadIntervalMs(phasePy);
  let nextLoad = 0;
  const ctx = {
    adapter,
    revealJs: await readFile(revealPath, "utf8"),
    navPlatformScript: navPlatformScript(),
    loads: 0,
    async pace() {
      const now = Date.now();
      const at = Math.max(now, nextLoad);
      nextLoad = at + interval;
      if (at > now) await sleep(at - now);
    },
  };
  const chromium = await loadPlaywright();
  const browser = await chromium.launch();
  const jobs = proofs.flatMap((p, i) => Object.keys(WIDTHS).map((w) => ({ i, w })));
  const runs = proofs.map(() => []);
  try {
    let next = 0;
    const worker = async () => {
      while (next < jobs.length) {
        const { i, w } = jobs[next++];
        runs[i].push(await proveOne(browser, ctx, proofs[i], w));
      }
    };
    await Promise.all(Array.from({ length: Math.min(args.workers, jobs.length) }, worker));
  } finally {
    await browser.close().catch(() => {});
  }
  const out = proofs.map((p, i) => ({ ...p, runs: runs[i].sort((a, b) => a.width.localeCompare(b.width)) }));
  await mkdir(join(bundle, "checks"), { recursive: true });
  await writeFile(join(bundle, PROOFS_FILE), JSON.stringify({ run_at: isoNow(), loads: ctx.loads, proofs: out }, null, 2) + "\n");
  if (phasePy && phaseOpen && ctx.loads > 0) phaseCall(phasePy, ["load", "render", "--n", String(ctx.loads), "--by", "prove_reveals.mjs", "--outputs", bundle]);
  const passed = out.filter((p) => p.runs.some((r) => r.ok && !r.pointed_only) && p.runs.every((r) => r.ok || r.absent));
  for (const p of out) {
    const bad = passed.includes(p) ? [] : p.runs.filter((r) => !r.ok);
    console.log(`${bad.length ? "FAIL" : "ok  "} ${p.kind} ${p.page_type}.${p.component}${bad.length ? `: ${bad.map((r) => `${r.width}: ${r.why}`).join("; ")}` : ""}`);
  }
  console.log(`prove_reveals: ${passed.length}/${out.length} sample(s) passed, ${ctx.loads} load(s) -> ${PROOFS_FILE}`);
  return passed.length === out.length ? 0 : 1;
}

process.exitCode = await main().catch((e) => {
  console.error(`prove_reveals: ${e.message ?? e}`);
  return 2;
});
