"""P8: fill manifest.json from the checks, set the status, pack bundle.tar.gz + bundle.sha256.

    python finalize.py [BUNDLE]                 # default /mnt/session/outputs
    python finalize.py --partial [BUNDLE]       # stop early: whatever phase is open

Run it last, in P8, after report.md is written. `--partial` is for a run told to stop
early (the eval's "Pages were loaded outside the playbook's wrappers" message, or a stop
condition): it starts P8 from
whatever phase is open (that phase ends, the phases never run are marked skipped), ends
it, and the status is `partial` whatever the checks say. It loads no page, so it works
with no GET or render left. In order:

0. Checks the phase log (`checks/phase-log.jsonl`, written by the playbook's
   `phase.py`): first moves any line that is not phase.py's or breaks the order to
   `checks/phase-log.rejected.jsonl` (with a warning; hand-edit nothing), then ends P8
   when it is open (starts it first when P7 was the last phase ended; for a blocked
   site `start P8` marks P2-P7 skipped), then warns about an incomplete log (P0-P8 each
   started and ended in order in the main pass, P0-P1 for a blocked site, nothing after;
   no phase left open; a revision round ended with P8; the page counters phase.py's): a
   `### Phase log` block in report.md's `## Known weaknesses` and stderr, never a
   refusal; P8 is then ended from wherever the log stands. Once P8 has ended the playbook's helpers fetch and render nothing more,
   blocked or not (only a revision round, `phase.py revise grader|self`, reopens a phase).
1. Takes out of adapter.json every site tool flaky on its current definition (test run 2
   fix 4: it passed only after failed reruns, kit_common.flaky_tools; with its undo pair)
   and holds it for a person (checks/held-tools.json, `### Needs a person`), then every
   component no remaining site tool uses (DECISIONS W6-F:
   left over when unproven tools were removed; `components.py prune` does the same in P7;
   not in a targeted refresh), then writes the counts into report.md from the files (a
   `### Counts` block in
   `## Known weaknesses`, replaced on every run): facts, questions, pages
   inventoried / fetched / rendered (the page counters `checks/pages.jsonl`, per
   phase against the plan), L1 tokens, L2 topics, and the page types, components and
   site tools of the shipped adapter.json (counted after every prune). Hand-written
   counts go stale; these cannot (a hand-written `### Counts` section is dropped).
   `manifest.compiled_at` is set to P8's end in the phase log: the compile time. Likewise a `### Rate-limited origins` block (in `## Known weaknesses`) from
   checks/rate-limit.json: every origin the wrappers stopped because it kept answering
   429/503 after the backoff (CURRENT RULES 20), or none. Likewise a `### Background
   requests ignored` block from checks/kit-background-requests.json (DECISIONS W7, written
   by run_adapter_checks.mjs): what the proofs ignored as the page's own beacons and
   telemetry (a ping, a third-party host, the idle baseline), by request, only when the
   run has that file. Likewise a `### Blocked hosts` block from `manifest.network.blocked_hosts`,
   the site's own hosts and third-party hosts listed apart, so the report cannot
   contradict the manifest (validate rejects a hand-written "no blocked hosts" while the
   manifest lists some), and a `### Action results` block at the end of `## How each
   action is wired`: every page-map entry's navigate proof from checks/adapter-test.json
   alone (pass, fail, not testable: robots.txt with the robots line, not run) and the
   summary's counts. Hand-written statements must agree with it (validate_bundle.py's
   `report_action_contradiction`).
   The customer's robots grant goes back into manifest.json exactly as the first message
   gave it (`$VQ_WORK/input.json` `reader_override_robots`; removed when it gave none).
   Before those blocks (J4) it keeps in checks/adapter-test.json only the rows whose key is
   their target's current key (result_cache.py: a page-map entry's, a tool's, a
   component's, the reads'), whenever they were made, so the action table and the adapter
   check read the shipped adapter alone; the failed tries it
   drops go to checks/kit-failures.json, and a `### Failed kit tests` block in
   `## Known weaknesses` names every page-map entry whose kit
   try failed, removed or still shipped (J3: validate_bundle.py's `kit_failure_shipped`
   fails while one still ships), and every one the test kit itself could not run ("not
   run: kit error", kit_common.is_kit_error_row: neither passed nor failed, kept).
   Likewise a `### Removed after passing` block in `## Known weaknesses` (COMPONENT-PLAN
   R17, DECISIONS "Slow-study fixes" (b)): every site tool (`tool:<id>`, CURRENT RULES 21)
   that passed in some run of the result cache (`checks/action-results.json`, written by
   run_adapter_checks.mjs) but is not in the shipped adapter.json, unless its latest try
   failed (result_cache.py `removed_after_passing`). Never remove a passing tool to save
   time or pages; the rubric's R17 fails a non-empty list. Removed when there is none.
   Likewise `### Removed untested` (R17 too): every tool `components.py adopt` drafted
   (checks/drafted-tools.json) that is not shipped and that the kit never tried, or that
   was dropped after fewer fix rounds than CHECK_FIX_ROUNDS_MAX while its last failure
   names the next step (kit_common.removed_untested); one given up with its confirmed root
   cause (its hold's `rca`, `### Needs a person`) is not listed.
   An entry stands justified only with a SAFETY reason (BC1): a line of report.md outside the
   generated blocks naming the entry and quoting, in double quotes, text found verbatim in
   checks/lint.json, checks/kit-failures.json or checks/adapter-test.json that names a
   COMMIT, refused or private target or a lint error; finalize checks the quote itself and
   marks the entry "safety reason quoted" or "no safety reason" (saving time, renders or
   pages is never one). Likewise a `### Site tools` block at the end of `## How each action
   is wired`: every shipped tool, proven or not on the definition shipped (sitekit's
   tool_proof_issues), its runs at desktop and phone width and its shortcut. Only proven
   tools ship: the adapter check fails while a shipped tool is not proven, and the tool rows
   (and component reads) not made on today's definitions are pruned (their cache key).
2. Re-runs the cheap, deterministic checks on the final tree: lint (the
   kit's `lint_adapter.py`: `sitekit.lint` plus its kit-side rules, so the rule
   count matches a standalone run) and coverage (the kit's `coverage.py`: sitekit's tiers plus
   its two evidence rules, rewriting knowledge/coverage.md). The live checks are NOT re-run: checks/facts.json and
   checks/adapter-test.json are taken as the last run left them (a missing one
   is a failed check: "not run").
3. Fills `manifest.checks` (validate, lint, facts, adapter, coverage; a
   `warn` is never a plain pass (sitekit `manifest_entry`): a facts or coverage warn is a fail,
   a validate or lint warn a pass whose notes name its warnings)
   and `manifest.coverage`; defaults `network` and `cost` when absent (cost is
   the control plane's to fill).
4. Sets `manifest.status`: `blocked` when P1 said so (manifest status or
   discovery.blocked), `ready_for_review` when every check passes, else
   `partial`; always `partial` when an origin was stopped as rate_limited (the run did
   not read what it set out to: the status line printed says so), and while validate warns
   `next_step_form_unwired` (a form behind a brief next step with no proven fill tool, or a
   next step's page never inspected: sitebrain decisions 2026-11-11; a warning, so the
   version is `partial` and the control plane lists it as `forms_unwired` for the reviewer
   to confirm, never a failed validate, which the control plane stores `invalid`; each is
   printed on stderr). The adapter check reads
   the rows that stand (each on its target's current key, whenever it was made: an edit
   re-tests only what it changed, Suta v14 F5): the page-type matches and reads on the
   current reads key, a passing navigate row for every page-map entry, and every shipped
   site tool proven (sitekit's tool_proof_issues: a guarded template's or a custom
   REVERSIBLE tool's two-phase proof included); a kit error is not run, never a failure.
5. Validates the whole bundle last (`validate_bundle.py`'s rules, with the
   manifest just written) and records it as `checks.validate`; then compiles
   the pack the brain would load (`sitekit.pack.compile_pack`) as a dry run: a
   bundle that does not compile is `partial` with the reason in
   `checks.validate.notes` (the control plane would store it as invalid).
5b. Writes the facts the grader quotes instead of judging (rubric "Facts computed for you";
   sitekit.grading; test run 2026-11-09, fix #15): `manifest.site.languages` is the first
   message's `languages` exactly (`$VQ_WORK/input.json`; left as it is with no saved input),
   `checks/languages.json` says whether the shipped stage, the brief and the knowledge
   cover each of them, `checks/tool-proofs.json` gives each tool proven or not on its
   current definition with its runs and evidence kinds, and `checks/counts.json` holds the
   `### Counts` numbers with the load log's line count beside its page totals (a kit line
   carries `n` pages) and, on a study that read the site, its `reading` (phase.py
   `reading_facts`: the pages P5 loaded and the one-off pages no counting loader read).
   `phase.py revise grader` keeps `checks/grader-rounds.json`.
6. Writes bundle.tar.gz (only the bundle's own files, BUNDLE_PATHS: a stray such as a
   kit pid file or a scratch note is moved to `$VQ_WORK/left-out/` before the checks and
   named on stderr; regular files only, sorted, mtime 0, owner 0) and bundle.sha256
   (`<hex>  bundle.tar.gz`).

A targeted refresh (LIFECYCLE v2 Part 3: `checks/focus.json`, written by the playbook's
focus.py from the first message's `focus`): the record must match the input's focus (else
exit 1); the carried proof rows stand by their keys like any other; report.md gets a
`### Targeted refresh` block in `## Summary`. With `settings.json`
(LIFECYCLE v2 Part 4) report.md gets a `### Widget settings` table in `## What we found`
from it and `checks/settings-pick.json`. The site's calls to action (facts with topic
`call_to_action`) become a `### Calls to action` table in `## What we found`, each with the
adapter.json goal it became. Every reviewed
stage.json move whose tool no longer ships is moved verbatim to
`checks/held-stage-moves.json` (never edited or dropped; one whose tool ships again goes
back), so stage.json validates, and a `### Stage moves to fix` table in `## Known
weaknesses` names each for the owner (map it to a look-only `site.show` cue or restore the
tool).

Exit 0 when the bundle is written (whatever its status: the status says how
good it is); 1 when it cannot be (no or invalid manifest.json, a link or special file among the outputs, over the size
limits).
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import os
import re
import sys
import tarfile
import tempfile
from pathlib import Path
from types import ModuleType
from typing import Any, Final

# The skill directory is uploaded as is: never leave __pycache__ in it.
sys.dont_write_bytecode = True

from bypass_scan import scan_files, script_files, site_hosts  # noqa: E402
from kit_common import (  # noqa: E402
    DEFAULT_BUNDLE,
    FIX_ROUNDS_MAX,
    FOCUS_FILE,
    HELD_TOOLS,
    KIT_DIR,
    KIT_ERROR_WORDS,
    KIT_FAILURES,
    NOT_TESTABLE_ROBOTS,
    READS_TARGET,
    REVEAL_PLAN_FILE,
    REVEAL_PROOFS_FILE,
    SETTINGS_FILE,
    action_outcomes,
    bundle_arg,
    contrast_ratio,
    declared_targets,
    dropped_failures,
    dropped_tool_failures,
    failure_hint,
    flaky_tools,
    focus_actions,
    focus_record,
    held_tools,
    hold_tools,
    is_blocked,
    is_lasting_detail,
    keep_failures,
    kit_failures,
    playbook_phase,
    proven_reveal_signatures,
    prune_components,
    removed_untested,
    require_sitekit,
    reveal_groups,
    row_stands,
    strip_unproven_reveals,
    write_json,
    write_text,
)
from result_cache import (  # noqa: E402
    TOOL_TESTS_FILE,
    current_keys,
    load_cache,
    other_failures,
    plan,
    removed_after_passing,
    request_proofs,
    tool_issues,
    tool_targets,
)

require_sitekit()

from pydantic import ValidationError  # noqa: E402
from validate_bundle import (  # noqa: E402
    FORMS_RULE,
    HELD_STAGE_MOVES,
    cta_goals,
    held_stage_moves,
    stage_kits,
    stage_moves_gone,
    stage_orphan_moves,
    validate,
)

from sitekit import limits  # noqa: E402
from sitekit.base import parse_json  # noqa: E402
from sitekit.bundle import Adapter, AdapterTest  # noqa: E402
from sitekit.checks import CheckReport, ValidateCheck, render_check_report  # noqa: E402
from sitekit.grading import (  # noqa: E402
    COUNTS_FILE,
    FACTS_NOTE,
    LANGUAGES_FILE,
    TOOL_PROOFS_FILE,
    language_facts,
    tool_proof_facts,
)
from sitekit.limits import estimate_tokens  # noqa: E402
from sitekit.lint import render_report  # noqa: E402
from sitekit.pack import PackError, compile_pack  # noqa: E402
from sitekit.usefulness import read_bundle_tree  # noqa: E402
from sitekit.validate import validate_json, validate_model  # noqa: E402

TARBALL: Final = "bundle.tar.gz"
SHA_FILE: Final = "bundle.sha256"
CHECK_NAMES: Final = ("validate", "lint", "facts", "adapter", "coverage")
REPORT_FILES: Final = {
    "validate": "checks/validate.json",
    "lint": "checks/lint.json",
    "facts": "checks/facts.json",
    "coverage": "checks/coverage.json",
}


class FinalizeError(Exception):
    """The bundle cannot be written."""


def load_phase() -> ModuleType:
    """The playbook's phase.py (the phase log and the page counters have one owner)."""
    phase = playbook_phase()
    if phase is None:
        raise FinalizeError(
            "the playbook's scripts/phase.py is not next to the test kit"
            f" ({KIT_DIR.parent / 'site-discovery-playbook' / 'scripts'})"
        )
    return phase


def _end_with_p8(phase: ModuleType, bundle: Path) -> None:
    """End the open phase and P8 (the phases never run are marked skipped)."""
    state = phase.replay(bundle)
    if state.closed:
        return
    try:
        if state.open != "P8":
            phase.mark(bundle, "P8", "start")
        phase.mark(bundle, "P8", "end")
    except phase.PhaseError:
        pass  # validate_log says what is wrong


def close_phase_log(bundle: Path, blocked: bool, stop_early: bool = False) -> list[str]:
    """End P8 (starting it when P7 was the last phase ended, or from any phase with
    `stop_early`). A malformed or incomplete log is a warning, never a refusal: its
    problems are returned (report.md's `### Phase log` block names them) and P8 is ended
    from wherever the log stands, so nothing loads after finalize."""
    phase = load_phase()
    for warning in phase.quarantine(bundle):
        print(f"finalize: warning: {warning}", file=sys.stderr)
    state = phase.replay(bundle)
    ran_p0_p7 = state.round > 0 or all(state.completed(p, 0) for p in phase.PHASES[:-1])
    if (blocked or stop_early) and not state.closed:
        # A blocked site ends here: P8 (P2-P7 marked skipped), so nothing runs after.
        # A run told to stop early likewise: the open phase ends, the rest are skipped.
        _end_with_p8(phase, bundle)
    elif not blocked and not state.closed and state.open in (None, "P8"):
        try:
            if state.open is None and ran_p0_p7 and not phase.check_start(state, "P8"):
                phase.mark(bundle, "P8", "start")
            if phase.replay(bundle).open == "P8":
                phase.mark(bundle, "P8", "end")
        except phase.PhaseError:
            pass  # validate_log says what is wrong
    problems = [str(p) for p in phase.validate_log(bundle, blocked=blocked)]
    if problems:
        _end_with_p8(phase, bundle)
        print(
            "finalize: warning: checks/phase-log.jsonl is malformed or incomplete: "
            + "; ".join(problems[:6])
            + " (named in report.md under Known weaknesses; P8 is ended so nothing loads after)",
            file=sys.stderr,
        )
    return problems


PHASE_OPEN: Final = (
    "<!-- vq:phase-log (written by finalize.py from checks/phase-log.jsonl; edits here are"
    " replaced) -->"
)
PHASE_CLOSE: Final = "<!-- /vq:phase-log -->"
_PHASE_RE: Final = re.compile(
    r"(?:### Phase log\n+)?<!-- vq:phase-log.*?<!-- /vq:phase-log -->\n?", re.S
)


def write_phase_log_warning(bundle: Path, problems: list[str]) -> None:
    """report.md's `### Phase log` (in `## Known weaknesses`): what was wrong with the
    phase log when finalize ran; gone when nothing was."""
    path = bundle / "report.md"
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    if problems:
        lines = [f"- {_cell(p, 300)}" for p in problems]
        block = "\n".join([
            "### Phase log", "",
            "The phase log was malformed or incomplete when finalize ran (a warning: the"
            " bundle is judged by its checks):", "",
            PHASE_OPEN, *lines, PHASE_CLOSE, "",
        ])  # fmt: skip
        new = _place_block(text, _PHASE_RE, block)
    else:
        new = _PHASE_RE.sub("", text)
    if new != text:
        write_text(path, new)


# ─── Counts in report.md (from the files, never by hand) ─────────────────────

COUNTS_OPEN: Final = (
    "<!-- vq:counts (written by finalize.py from the bundle files; edits here are replaced) -->"
)
COUNTS_CLOSE: Final = "<!-- /vq:counts -->"
_COUNTS_RE: Final = re.compile(r"(?:### Counts\n+)?<!-- vq:counts.*?<!-- /vq:counts -->\n?", re.S)


def _json_or_none(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def bundle_counts(bundle: Path) -> dict[str, str]:
    """The counts report.md states, each read from its file ('-' when there is none)."""
    phase = load_phase()
    out: dict[str, str] = {}
    facts = bundle / "facts.jsonl"
    out["Facts (`facts.jsonl`)"] = (
        str(sum(1 for line in facts.read_text(encoding="utf-8").splitlines() if line.strip()))
        if facts.is_file()
        else "-"
    )
    questions = _json_or_none(bundle / "questions.json")
    qs = questions.get("questions") if isinstance(questions, dict) else None  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
    out["Questions (`questions.json`)"] = str(len(qs)) if isinstance(qs, list) else "-"  # pyright: ignore[reportUnknownArgumentType]
    inventoried = [
        r["pages_inventoried"]
        for r in phase.read_log(bundle)
        if r["phase"] == "P3"
        and r["event"] == "end"
        and isinstance(r.get("pages_inventoried"), int)
    ]
    out["Pages inventoried (P3)"] = str(inventoried[-1]) if inventoried else "-"
    counted = (bundle / phase.LEDGER_NAME).is_file()
    totals = phase.totals(bundle)
    out["Pages fetched (plain HTTP)"] = str(totals["pages_fetched"]) if counted else "-"
    out["Pages rendered (Chromium)"] = str(totals["pages_rendered"]) if counted else "-"
    l1 = bundle / "knowledge" / "L1.md"
    out["L1 tokens (est., `knowledge/L1.md`)"] = (
        str(estimate_tokens(l1.read_text(encoding="utf-8"))) if l1.is_file() else "-"
    )
    topics = _json_or_none(bundle / "knowledge" / "l2" / "topics.json")
    out["L2 topics (`knowledge/l2/topics.json`)"] = (
        str(len(topics)) if isinstance(topics, list) else "-"  # pyright: ignore[reportUnknownArgumentType]
    )
    adapter: Any = _json_or_none(bundle / "adapter.json")
    pts: Any = adapter.get("page_types") if isinstance(adapter, dict) else None  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
    tools: Any = adapter.get("tools") if isinstance(adapter, dict) else None  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
    page_types = [t for t in pts if isinstance(t, dict)] if isinstance(pts, list) else None  # pyright: ignore[reportUnknownVariableType]
    out["Page types (`adapter.json`)"] = str(len(page_types)) if page_types is not None else "-"  # pyright: ignore[reportUnknownArgumentType]
    out["Components (`adapter.json`)"] = (
        str(sum(len(c) for t in page_types if isinstance(c := t.get("components"), list)))  # pyright: ignore[reportUnknownMemberType,reportUnknownArgumentType,reportUnknownVariableType]
        if page_types is not None
        else "-"
    )
    out["Site tools (`adapter.json`)"] = (
        str(len(tools) if isinstance(tools, list) else 0) if page_types is not None else "-"  # pyright: ignore[reportUnknownArgumentType]
    )
    return out


#: Why the totals are not the load log's line count (test run 2026-11-09: a grader compared
#: 134 lines with 523 renders and called the report wrong).
LEDGER_LINES_NOTE: Final = (
    "Each line of the load log is one load call: a test-kit line carries `n` pages (`n` > 1),"
    " so every total is the sum of `n`, never the number of lines."
)


def counts_facts(bundle: Path) -> dict[str, Any]:
    """`checks/counts.json`: the counts report.md's `### Counts` block states, as data,
    with the load log's line count beside its page totals (rubric: finalize computes the
    counts and the grader never judges them)."""
    phase = load_phase()
    ledger = bundle / phase.LEDGER_NAME
    lines = (
        sum(1 for ln in ledger.read_text(encoding="utf-8").splitlines() if ln.strip())
        if ledger.is_file()
        else 0
    )
    used = phase.pages_used(bundle)
    # P5's reading (rubric R4): the one-off pages no counting loader read. A blocked site
    # and a targeted refresh (knowledge carried) read none.
    reading: dict[str, Any] | None = None
    if not is_blocked(bundle) and not (bundle / FOCUS_FILE).is_file():
        reading = phase.reading_facts(bundle)
    return {
        "note": FACTS_NOTE,
        "counts": bundle_counts(bundle),
        **({"reading": reading} if reading is not None else {}),
        "load_log": {
            "file": phase.LEDGER_NAME,
            "lines": lines,
            **phase.totals(bundle),
            "per_phase": {
                p: {"fetch": used.get((p, "fetch"), 0), "render": used.get((p, "render"), 0)}
                for p in phase.PHASES
                if used.get((p, "fetch")) or used.get((p, "render"))
            },
            "how": LEDGER_LINES_NOTE,
        },
    }


def counts_block(bundle: Path) -> str:
    phase = load_phase()
    rows = [f"| {k} | {v} |" for k, v in bundle_counts(bundle).items()]
    used = phase.pages_used(bundle)
    per_phase = [
        f"{p} {used.get((p, 'fetch'), 0)} GETs, {used.get((p, 'render'), 0)} Chromium"
        for p in phase.PHASES
        if used.get((p, "fetch")) or used.get((p, "render"))
    ]
    totals = phase.totals(bundle)
    caps = (
        "Pages per phase (the load log, `checks/pages.jsonl`): "
        + "; ".join(per_phase)
        + f". The run in all: {totals['pages_fetched']} GETs,"
        f" {totals['pages_rendered']} Chromium (the run's budget is its only limit). "
        + LEDGER_LINES_NOTE
        if per_phase
        else "No load log (checks/pages.jsonl): pages were not logged."
    )
    return "\n".join(
        ["### Counts", "", COUNTS_OPEN, "| Count | Value |", "| --- | ---: |", *rows, "", caps,
         COUNTS_CLOSE, ""]
    )  # fmt: skip


# ─── Blocked hosts in report.md (from manifest.network.blocked_hosts) ──────────

HOSTS_OPEN: Final = (
    "<!-- vq:blocked-hosts (written by finalize.py from manifest.network.blocked_hosts;"
    " edits here are replaced) -->"
)
HOSTS_CLOSE: Final = "<!-- /vq:blocked-hosts -->"
_HOSTS_RE: Final = re.compile(
    r"(?:### Blocked hosts\n+)?<!-- vq:blocked-hosts.*?<!-- /vq:blocked-hosts -->\n?", re.S
)


def _site_hosts(manifest: dict[str, Any]) -> list[str]:
    from urllib.parse import urlsplit

    site = manifest.get("site")
    origins: Any = site.get("origins") if isinstance(site, dict) else None  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
    hosts: list[str] = []
    for o in origins if isinstance(origins, list) else []:  # pyright: ignore[reportUnknownVariableType]
        host = (urlsplit(str(o)).hostname or "").lower().removeprefix("www.")  # pyright: ignore[reportUnknownArgumentType]
        if host and host not in hosts:
            hosts.append(host)
    return hosts


def split_blocked_hosts(manifest: dict[str, Any]) -> tuple[list[str], list[str]]:
    """manifest.network.blocked_hosts as (the site's own hosts, third-party hosts): a host
    is the site's when it is one of its origins' hosts or a subdomain of one."""
    network = manifest.get("network")
    raw: Any = network.get("blocked_hosts") if isinstance(network, dict) else None  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
    blocked = sorted({str(h).lower() for h in raw}) if isinstance(raw, list) else []  # pyright: ignore[reportUnknownVariableType,reportUnknownArgumentType]
    site = _site_hosts(manifest)

    def own(host: str) -> bool:
        bare = host.removeprefix("www.")
        return any(bare == h or bare.endswith("." + h) for h in site)

    return [h for h in blocked if own(h)], [h for h in blocked if not own(h)]


def hosts_block(manifest: dict[str, Any]) -> str:
    own, third = split_blocked_hosts(manifest)
    if not own and not third:
        lines = ["None: the sandbox's Chromium reached every host the pages asked for"
                 " (`manifest.network.blocked_hosts` is empty)."]  # fmt: skip
    else:
        lines = [
            f"`manifest.network.blocked_hosts` lists {len(own) + len(third)}: hosts the"
            " sandbox's Chromium could not reach while it rendered the site's pages.",
            "",
            "- Site hosts (the site's own pages or assets): "
            + (", ".join(f"`{h}`" for h in own) if own else "none."),
            "- Third-party hosts (not the site: analytics, maps, chat or other widgets): "
            + (", ".join(f"`{h}`" for h in third) if third else "none."),
        ]
    return "\n".join(["### Blocked hosts", "", HOSTS_OPEN, *lines, HOSTS_CLOSE, ""])


def _place_block(text: str, pattern: re.Pattern[str], block: str) -> str:
    """`block` where its old copy was, else at the top of `### Site-specific refusals` or
    the end of `## Known weaknesses`, else at the end of the report."""
    if pattern.search(text):
        return pattern.sub(lambda _m: block, text, count=1)
    lines = text.splitlines(keepends=True)
    at = len(lines)
    start = next((i for i, ln in enumerate(lines) if ln.strip() == "## Known weaknesses"), None)
    if start is not None:
        end = next(
            (i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines)
        )
        refusals = next(
            (i for i in range(start + 1, end) if lines[i].startswith("### Site-specific refusals")),
            None,
        )
        at = refusals if refusals is not None else end
    head = "".join(lines[:at])
    if head and not head.endswith("\n\n"):
        head += "\n" if head.endswith("\n") else "\n\n"
    tail = "".join(lines[at:])
    return head + block + ("\n" + tail if tail else "")


def write_blocked_hosts(bundle: Path, manifest: dict[str, Any]) -> None:
    """Put the blocked-hosts block into report.md from the manifest, so the report cannot
    contradict it: a `### Blocked hosts` section written by hand is replaced (validate's
    `report_blocked_hosts` rule also rejects a hand-written "no blocked hosts" while the
    manifest lists some)."""
    path = bundle / "report.md"
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    new = _place_block(_STRAY_HOSTS_RE.sub("", text), _HOSTS_RE, hosts_block(manifest))
    if new != text:
        write_text(path, new)


#: A `### Blocked hosts` section the agent wrote (not followed by finalize's block): it goes
#: with its body, up to the next heading, so only the manifest's account is left.
_STRAY_HOSTS_RE: Final = re.compile(
    r"^### Blocked hosts[ \t]*\n(?!\n*<!-- vq:blocked-hosts)(?:(?!#{1,3} ).*(?:\n|\Z))*", re.M
)


# ─── Rate-limited origins in report.md (from checks/rate-limit.json) ──────────

RATE_OPEN: Final = (
    "<!-- vq:rate-limited (written by finalize.py from checks/rate-limit.json; edits here"
    " are replaced) -->"
)
RATE_CLOSE: Final = "<!-- /vq:rate-limited -->"
_RATE_RE: Final = re.compile(
    r"(?:### Rate-limited origins\n+)?<!-- vq:rate-limited.*?<!-- /vq:rate-limited -->\n?", re.S
)


def rate_limited_origins(bundle: Path) -> list[dict[str, Any]]:
    """The origins the wrappers stopped as rate_limited (CURRENT RULES 20)."""
    return list(load_phase().rate_limited(bundle))


def rate_limited_lines(bundle: Path) -> list[str]:
    """One line per stopped origin (report.md's block, finalize's printed status)."""
    phase = load_phase()
    return [str(phase.page_budget.stopped_why(rec)) for rec in rate_limited_origins(bundle)]


def rate_block(bundle: Path) -> str:
    lines = rate_limited_lines(bundle)
    outcome = (
        # Every origin refused at P1 (probe.py's rate_limited blocked bundle, W4-B).
        " `blocked` with the reason rate_limited: nothing was read. The site kept asking us"
        " to slow down. Try the study again later. Stopped origins:"
        if is_blocked(bundle)
        else " `partial` (what they would have shown was not read; a later run may get it):"
    )
    body = (
        [
            "**rate_limited**: the site kept refusing (HTTP 429/503) after the reader waited"
            " and backed off, so these origins were stopped for this run and the bundle is"
            + outcome,
            "",
            *[
                f"- {line} (at {rec.get('at', '-')}, last URL `{rec.get('url', '-')}`)"
                for line, rec in zip(lines, rate_limited_origins(bundle), strict=True)
            ],
        ]
        if lines
        else ["None: no origin was stopped for rate limiting."]
    )
    return "\n".join(["### Rate-limited origins", "", RATE_OPEN, *body, RATE_CLOSE, ""])


def write_rate_limited(bundle: Path) -> None:
    """Put the rate-limited block into report.md (`## Known weaknesses`) from
    checks/rate-limit.json, only when the run has that file (a site that never answered
    429/503 leaves the report as it was)."""
    path = bundle / "report.md"
    if not path.is_file() or not (bundle / load_phase().RATE_LIMIT_NAME).is_file():
        return
    text = path.read_text(encoding="utf-8")
    new = _place_block(text, _RATE_RE, rate_block(bundle))
    if new != text:
        write_text(path, new)


# ─── Background requests in report.md (from checks/kit-background-requests.json) ─

BACKGROUND_FILE: Final = "checks/kit-background-requests.json"
BACKGROUND_OPEN: Final = (
    "<!-- vq:background-requests (written by finalize.py from"
    " checks/kit-background-requests.json; edits here are replaced) -->"
)
BACKGROUND_CLOSE: Final = "<!-- /vq:background-requests -->"
_BACKGROUND_RE: Final = re.compile(
    r"(?:### Background requests ignored\n+)?<!-- vq:background-requests.*?"
    r"<!-- /vq:background-requests -->\n?",
    re.S,
)
#: How many distinct requests the block lists (the rest are counted).
BACKGROUND_LINES_MAX: Final = 15
_BACKGROUND_WHY: Final = {
    "ping": "a ping (sendBeacon)",
    "third_party": "a third-party host",
    "telemetry": "the site's own analytics (by its path)",
    "baseline": "sent idle (baseline)",
}


def background_requests(bundle: Path) -> list[tuple[str, str, str, int]]:
    """(method, url, why, times) for every request the kit's proofs ignored as background,
    over the runs checks/kit-background-requests.json keeps, the most frequent first."""
    try:
        data: Any = json.loads((bundle / BACKGROUND_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    counts: dict[tuple[str, str, str], int] = {}
    runs: Any = data.get("runs") if isinstance(data, dict) else None  # pyright: ignore[reportUnknownMemberType]
    for run in runs if isinstance(runs, list) else []:  # pyright: ignore[reportUnknownVariableType]
        proofs: Any = run.get("proofs") if isinstance(run, dict) else None  # pyright: ignore[reportUnknownMemberType]
        for proof in proofs if isinstance(proofs, list) else []:  # pyright: ignore[reportUnknownVariableType]
            ignored: Any = proof.get("ignored") if isinstance(proof, dict) else None  # pyright: ignore[reportUnknownMemberType]
            for r in ignored if isinstance(ignored, list) else []:  # pyright: ignore[reportUnknownVariableType]
                if isinstance(r, dict):
                    key = (
                        str(r.get("method", "?")),
                        str(r.get("url", "?")),
                        str(r.get("why", "?")),
                    )  # pyright: ignore[reportUnknownMemberType, reportUnknownArgumentType]
                    counts[key] = counts.get(key, 0) + 1
    return sorted(
        ((m, u, w, n) for (m, u, w), n in counts.items()), key=lambda x: (-x[3], x[0], x[1])
    )


def background_block(bundle: Path) -> str:
    seen = background_requests(bundle)
    body = (
        [
            "The test kit ignored these requests while proving tools:"
            " the page sent them on its own (analytics, telemetry), not the action under"
            " test (DECISIONS W7). They were blocked and never counted as the action's;"
            " a cart, checkout, account, discount, localization or form-submit request"
            " is never ignored.",
            "",
            *[
                f"- `{m} {u}`: {_BACKGROUND_WHY.get(w, w)}, {n} time{'s' if n != 1 else ''}"
                for m, u, w, n in seen[:BACKGROUND_LINES_MAX]
            ],
            *(
                [f"- and {len(seen) - BACKGROUND_LINES_MAX} more (see {BACKGROUND_FILE})"]
                if len(seen) > BACKGROUND_LINES_MAX
                else []
            ),
        ]
        if seen
        else ["None: no proof saw a background request."]
    )
    return "\n".join(
        ["### Background requests ignored", "", BACKGROUND_OPEN, *body, BACKGROUND_CLOSE, ""]
    )


def write_background_requests(bundle: Path) -> None:
    """Put the background-requests block into report.md from
    checks/kit-background-requests.json, only when the run has that file."""
    path = bundle / "report.md"
    if not path.is_file() or not (bundle / BACKGROUND_FILE).is_file():
        return
    text = path.read_text(encoding="utf-8")
    new = _place_block(text, _BACKGROUND_RE, background_block(bundle))
    if new != text:
        write_text(path, new)


ACTIONS_OPEN: Final = (
    "<!-- vq:actions (written by finalize.py from checks/adapter-test.json; edits here are"
    " replaced) -->"
)
ACTIONS_CLOSE: Final = "<!-- /vq:actions -->"
_ACTIONS_RE: Final = re.compile(
    r"(?:### Action results\n+)?<!-- vq:actions.*?<!-- /vq:actions -->\n?", re.S
)
#: How report.md names each outcome (validate_bundle.py reads the same words).
OUTCOME_WORDS: Final = {
    "pass": "pass",
    "fail": "fail",
    NOT_TESTABLE_ROBOTS: "not testable (robots.txt)",
    "not_run": "not run",
}


def _cell(text: str, n: int = 140) -> str:
    text = " ".join(str(text).split()).replace("|", "/")
    return text if len(text) <= n else text[: n - 1] + "…"


def actions_block(bundle: Path) -> str:
    """report.md's `### Action results`: every page-map entry's navigate proof as
    checks/adapter-test.json records it (nothing hand-written), and the summary's counts.
    A row robots.txt kept the reader from is `not testable (robots.txt)` with its robots
    line: neither a pass nor a failure."""
    test: Any = _json_or_none(bundle / "checks" / "adapter-test.json")
    adapter: Any = _json_or_none(bundle / "adapter.json") or {}
    if not isinstance(test, dict):
        lines = ["Not run: checks/adapter-test.json is missing."]
    else:
        outcomes = action_outcomes(adapter, test)
        rows: list[str] = []
        for o in outcomes:
            note = o["detail"]
            rows.append(
                f"| `{o['action']}` | {OUTCOME_WORDS[o['outcome']]} | {o['passed']} / {o['failed']}"
                f" / {o['not_testable']} | {_cell(note)} |"
            )
        summary: Any = test.get("summary") or {}  # pyright: ignore[reportUnknownMemberType]
        count = {k: sum(1 for o in outcomes if o["outcome"] == k) for k in OUTCOME_WORDS}
        untestable = [o for o in outcomes if o["outcome"] == NOT_TESTABLE_ROBOTS]
        lines = [
            "| Action | Result | Rows passed / failed / not testable | Notes |",
            "| --- | --- | --- | --- |",
            *rows,
            "",
            f"{count['pass']} passed, {count['fail']} failed, {count[NOT_TESTABLE_ROBOTS]} not"
            f" testable (robots.txt), {count['not_run']} not run; the test kit's summary:"
            f" actions_passed {summary.get('actions_passed')}, actions_failed"  # pyright: ignore[reportUnknownMemberType]
            f" {summary.get('actions_failed')}, status {summary.get('status')}.",  # pyright: ignore[reportUnknownMemberType]
        ]
        kit = [
            o for o in outcomes
            if o["outcome"] == "not_run" and o["kit_errors"] and o.get("rate_limited") != o["kit_errors"]
        ]  # fmt: skip
        rate = [
            o for o in outcomes
            if o["outcome"] == "not_run" and o["kit_errors"] and o.get("rate_limited") == o["kit_errors"]
        ]  # fmt: skip
        if rate:
            lines.append(
                "Not run: skipped because the site's origin was stopped as rate_limited: "
                + ", ".join(f"`{o['action']}`" for o in rate)
                + ". Neither passed nor failed; kept in adapter.json until a rerun tests them."
            )
        if kit:
            lines.append(
                f"{KIT_ERROR_WORDS.capitalize()}: the test kit itself could not run "
                + ", ".join(f"`{o['action']}`" for o in kit)
                + " (a crash or timeout inside the kit, not the site). Neither passed nor"
                " failed; kept in adapter.json until a rerun tests them."
            )
        if untestable:
            lines.append(
                "Not testable: robots.txt keeps our reader off the pages "
                + ", ".join(
                    f"`{o['action']}` ({o['robots_line'] or 'robots.txt'})" for o in untestable
                )
                + " lead to. They are neither passed nor failed; the visitor's own browser is"
                " not bound by robots.txt, and with the customer's reader_override_robots grant"
                " they are tested."
            )
        cart = _robots_cart_page(adapter, untestable)
        if cart is not None:
            lines.append(cart)
    return "\n".join(["### Action results", "", ACTIONS_OPEN, *lines, ACTIONS_CLOSE, ""])


def _robots_cart_page(adapter: Any, untestable: list[dict[str, Any]]) -> str | None:
    """The sentence for a cart page robots.txt keeps our reader off (test run 2026-11-09,
    Superzoo's /carro): its path stays declared, it is never read, and the cart tools are
    proven without it (an add by its own request and the cart count). None otherwise."""
    pages: Any = adapter.get("pages") if isinstance(adapter, dict) else None  # pyright: ignore[reportUnknownMemberType]
    cart: Any = next(
        (p for p in pages or [] if isinstance(p, dict) and p.get("kind") == "cart"),  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
        None,
    )
    if cart is None:
        return None
    action = f"page:{cart.get('id')}"  # pyright: ignore[reportUnknownMemberType]
    hit = next((o for o in untestable if o["action"] == action), None)
    if hit is None:
        return None
    line = f": {hit['robots_line']}" if hit["robots_line"] else ""
    return (
        f"The cart page `{action}` is not readable (robots.txt{line}): our reader never opens"
        f" it. Its path ({cart.get('path')}) stays declared so the assistant only looks at it,"  # pyright: ignore[reportUnknownMemberType]
        " and an add_to_cart tool is proven by its own request and the cart count, without it."
    )


def write_actions(bundle: Path) -> None:
    """Put the action-results block at the end of report.md's `## How each action is wired`
    (where it was, else there, else at the end)."""
    path = bundle / "report.md"
    if not path.is_file():
        return
    original = path.read_text(encoding="utf-8")
    new = _place_in_section(
        original, _ACTIONS_RE, actions_block(bundle), "How each action is wired"
    )
    if new != original:
        write_text(path, new)


def _place_in_section(text: str, pattern: re.Pattern[str], block: str, section: str) -> str:
    """`block` where its old copy was, else at the end of `## <section>`, else at the end."""
    if pattern.search(text):
        return pattern.sub(lambda _m: block, text, count=1)
    lines = text.splitlines(keepends=True)
    start = next((i for i, ln in enumerate(lines) if ln.strip() == f"## {section}"), None)
    at = len(lines)
    if start is not None:
        at = next(
            (i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines)
        )
    head = "".join(lines[:at])
    if head and not head.endswith("\n\n"):
        head += "\n" if head.endswith("\n") else "\n\n"
    tail = "".join(lines[at:])
    return head + block + ("\n" + tail if tail else "")


# ─── A targeted refresh's account (LIFECYCLE v2 Part 3) ──────────────────────

FOCUS_OPEN: Final = (
    "<!-- vq:focus (written by finalize.py from checks/focus.json; edits here are replaced) -->"
)
FOCUS_CLOSE: Final = "<!-- /vq:focus -->"
_FOCUS_RE: Final = re.compile(
    r"(?:### Targeted refresh\n+)?<!-- vq:focus.*?<!-- /vq:focus -->\n?", re.S
)


def focus_block(bundle: Path, record: dict[str, Any]) -> str:
    """report.md's `### Targeted refresh` (end of `## Summary`): what was re-checked after
    the business's feedback and what was carried unchanged from the previous version."""
    version = record.get("previous_version") or "(previous)"
    feedback = " ".join(str((record.get("focus") or {}).get("feedback") or "").split())[:300]
    focus = focus_actions(record)
    adapter: Any = _json_or_none(bundle / "adapter.json") or {}
    declared = declared_targets(adapter)
    carried = [a for a in declared if a not in focus]
    removed = [a for a in focus if a not in declared]
    missing: Any = record.get("missing_files") or []
    lines = [
        f"A targeted refresh of version {version}"
        + (f' after the business\'s feedback: "{feedback}".' if feedback else "."),
        "Re-checked: "
        + ", ".join(f"`{a}`" for a in focus)
        + " (their adapter.json parts, rows and request proofs).",
        f"Carried unchanged from version {version}: the knowledge (knowledge/, facts.jsonl,"
        " questions.json), discovery.json"
        + (", and the proofs of " + ", ".join(f"`{a}`" for a in carried) if carried else "")
        + " (each stands while its target's definition is unchanged).",
    ]
    if removed:
        lines.append(
            "Removed (could not be made to pass): " + ", ".join(f"`{a}`" for a in removed) + "."
        )
    if isinstance(missing, list) and missing:
        lines.append("Not among the previous version's files, so not carried: "
                     + ", ".join(f"`{m}`" for m in missing[:12]) + ".")  # pyright: ignore[reportUnknownArgumentType,reportUnknownVariableType]  # fmt: skip
    return "\n".join(["### Targeted refresh", "", FOCUS_OPEN, *lines, FOCUS_CLOSE, ""])


def write_focus(bundle: Path) -> None:
    path = bundle / "report.md"
    record = focus_record(bundle)
    if record is None or not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    new = _place_in_section(text, _FOCUS_RE, focus_block(bundle, record), "Summary")
    if new != text:
        write_text(path, new)


GRANT_FOCUS_KEY: Final = "focus"


def input_focus() -> tuple[bool, list[str] | None]:
    """(known, actions): the first message's `focus` actions (`$VQ_WORK/input.json`), None
    when it has none; known is False when there is no saved input (a local run)."""
    work = os.environ.get("VQ_WORK")
    if not work and not DEFAULT_BUNDLE.is_dir():
        return False, None
    path = Path(work) if work else Path.home() / "vq-work"
    try:
        data: Any = json.loads((path / "input.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False, None
    raw: Any = data.get(GRANT_FOCUS_KEY) if isinstance(data, dict) else None  # pyright: ignore[reportUnknownMemberType]
    actions: Any = raw.get("actions") if isinstance(raw, dict) else None  # pyright: ignore[reportUnknownMemberType]
    if isinstance(actions, list) and actions:
        return True, [str(a).strip() for a in actions]  # pyright: ignore[reportUnknownVariableType,reportUnknownArgumentType]
    return True, None


def check_focus_input(bundle: Path) -> None:
    """A targeted refresh needs its record (focus.py carry), and a record needs the run to
    be one: the first message's `focus` and checks/focus.json name the same actions."""
    known, actions = input_focus()
    if not known:
        return
    record = focus_record(bundle)
    if actions is not None and record is None:
        raise FinalizeError(
            f"this run is a targeted refresh (the first message has `focus`) but {FOCUS_FILE}"
            " is missing: run the playbook's focus.py carry (P2) before the focused work"
        )
    if actions is None and record is not None:
        raise FinalizeError(
            f"{FOCUS_FILE} is here but the first message has no `focus`: this is not a"
            " targeted refresh; delete the file"
        )
    if (
        actions is not None
        and record is not None
        and sorted(set(actions)) != sorted(set(focus_actions(record)))
    ):
        raise FinalizeError(
            f"{FOCUS_FILE} names {', '.join(focus_actions(record))} but the first message's"
            f" focus is {', '.join(actions)}: rerun focus.py carry"
        )


# ─── The explorer-chosen widget settings (LIFECYCLE v2 Part 4) ────────────────

SETTINGS_EVIDENCE: Final = "checks/settings-pick.json"
SETTINGS_OPEN: Final = (
    "<!-- vq:settings (written by finalize.py from settings.json and checks/settings-pick.json;"
    " edits here are replaced) -->"
)
SETTINGS_CLOSE: Final = "<!-- /vq:settings -->"
_SETTINGS_RE: Final = re.compile(
    r"(?:### Widget settings\n+)?<!-- vq:settings.*?<!-- /vq:settings -->\n?", re.S
)


def settings_block(bundle: Path) -> str | None:
    """report.md's `### Widget settings` (end of `## What we found`): what settings.json
    chose and why (settings_pick.py's evidence), and the note when both bottom corners are
    busy. None without settings.json."""
    doc: Any = _json_or_none(bundle / SETTINGS_FILE)
    if not isinstance(doc, dict):
        return None
    ev: Any = _json_or_none(bundle / SETTINGS_EVIDENCE) or {}
    raw_why: Any = ev.get("why") if isinstance(ev, dict) else None  # pyright: ignore[reportUnknownMemberType]
    why: dict[str, Any] = raw_why if isinstance(raw_why, dict) else {}  # pyright: ignore[reportUnknownVariableType]
    rows: list[str] = []
    if "position" in doc:
        rows.append(f"| position | {doc['position']} | {_cell(why.get('position') or '')} |")
    colours: Any = doc.get("colours")  # pyright: ignore[reportUnknownMemberType]
    if isinstance(colours, dict) and colours:
        shown = ", ".join(f"{k} {v}" for k, v in sorted(colours.items()))  # pyright: ignore[reportUnknownVariableType,reportUnknownArgumentType]
        bg = str(colours.get("background") or "#ffffff")  # pyright: ignore[reportUnknownMemberType,reportUnknownArgumentType]
        ratios: list[str] = []
        try:
            if colours.get("text") or colours.get("background"):  # pyright: ignore[reportUnknownMemberType]
                ratios.append(
                    f"text {contrast_ratio(bg, str(colours.get('text') or '#111827')):.1f}:1"
                )  # pyright: ignore[reportUnknownMemberType]
            if colours.get("accent"):  # pyright: ignore[reportUnknownMemberType]
                ratios.append(f"accent {contrast_ratio(str(colours['accent']), bg):.1f}:1")
        except ValueError:
            ratios = []
        note = "; ".join(x for x in (str(why.get("colours") or ""), ", ".join(ratios)) if x)
        rows.append(f"| colours | {shown} | {_cell(note)} |")
    voice: Any = doc.get("voice")  # pyright: ignore[reportUnknownMemberType]
    if isinstance(voice, dict) and voice:
        langs = ", ".join(str(x) for x in voice.get("languages") or [])  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
        rows.append(f"| languages | {langs} (default {voice.get('default_language', '-')}) |"  # pyright: ignore[reportUnknownMemberType]
                    f" {_cell(why.get('languages') or '')} |")  # fmt: skip
    for key in ("assistant_name", "greeting"):
        if key in doc:
            rows.append(
                f"| {key.replace('_', ' ')} | {_cell(doc[key], 170)} | {_cell(why.get(key) or '')} |"
            )
    lines = [
        "Chosen from the site by the explorer; applied on the site's first full-study publish.",
        "",
        "| Setting | Chosen | Why |",
        "| --- | --- | --- |",
        *rows,
    ]
    note = ev.get("note") if isinstance(ev, dict) else None  # pyright: ignore[reportUnknownMemberType]
    if isinstance(note, str) and note:
        lines += ["", _cell(note, 400)]
    return "\n".join(["### Widget settings", "", SETTINGS_OPEN, *lines, SETTINGS_CLOSE, ""])


def write_settings(bundle: Path) -> None:
    path = bundle / "report.md"
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    block = settings_block(bundle)
    if block is None:
        new = _SETTINGS_RE.sub("", text)
    else:
        new = _place_in_section(text, _SETTINGS_RE, block, "What we found")
    if new != text:
        write_text(path, new)


# ─── The site's calls to action (P1.6 e) ─────────────────────────────────────

CTA_OPEN: Final = (
    "<!-- vq:calls-to-action (written by finalize.py from facts.jsonl's call_to_action facts;"
    " edits here are replaced) -->"
)
CTA_CLOSE: Final = "<!-- /vq:calls-to-action -->"
_CTA_RE: Final = re.compile(
    r"(?:### Calls to action\n+)?<!-- vq:calls-to-action.*?<!-- /vq:calls-to-action -->\n?", re.S
)


def cta_block(bundle: Path) -> str | None:
    """report.md's `### Calls to action` (end of `## What we found`): each of the site's
    calls to action as its fact records it (topic `call_to_action`: the statement names
    the label and what happens next, the URL is the page, the quote is the site's words),
    with the adapter.json goal it became ("none" when it became none).
    None when no fact records one."""
    facts = cta_goals(bundle)
    if not facts:
        return None
    rows = [
        f"| {_cell(f.get('statement') or '', 200)} | {_cell(f.get('url') or '', 120)}"
        f" | {_cell(f.get('quote') or '')} | {_cell(f.get('id') or '', 12)}"
        f" | {_cell(', '.join(f'`{g}`' for g in goals) or 'none', 120)} |"
        for f, goals in facts
    ]
    lines = [
        "The site's own next steps (book, buy, ask for a demo or a quote, contact, sign up),"
        " from facts.jsonl, and the adapter.json goal each became. The visitor always"
        " presses the final button.",
        "",
        "| Call to action and what happens next | Page | The site's words | Fact | Goal |",
        "| --- | --- | --- | --- | --- |",
        *rows,
    ]
    return "\n".join(["### Calls to action", "", CTA_OPEN, *lines, CTA_CLOSE, ""])


def write_calls_to_action(bundle: Path) -> None:
    path = bundle / "report.md"
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    block = cta_block(bundle)
    if block is None:
        new = _CTA_RE.sub("", text)
    else:
        new = _place_in_section(text, _CTA_RE, block, "What we found")
    if new != text:
        write_text(path, new)


# ─── Reviewed Stage moves whose tool no longer ships (P1.6 f, plan 2.4) ───────

STAGE_OPEN: Final = (
    "<!-- vq:stage-moves (written by finalize.py from stage.json and the tools that ship;"
    " edits here are replaced) -->"
)
STAGE_CLOSE: Final = "<!-- /vq:stage-moves -->"
_STAGE_RE: Final = re.compile(
    r"(?:### Stage moves to fix\n+)?<!-- vq:stage-moves.*?<!-- /vq:stage-moves -->\n?", re.S
)


def hold_stage_moves(bundle: Path) -> list[str]:
    """Move every reviewed stage.json move whose tool no longer ships
    (`stage_orphan_moves`) to HELD_STAGE_MOVES exactly as it was written, with what it
    needs and its place in `moves`, and take it out of stage.json, so stage.json validates
    (sitekit's `stage_tool_missing` would store the version `invalid`) and the owner
    decides each from report.md's `### Stage moves to fix`. A held move whose tool ships
    again (a revision round brought it back) goes back to stage.json at its place, as it
    was. Nothing else in stage.json changes, and no move is ever edited or dropped. The
    move ids moved either way; [] without a stage.json, or before the kit has run."""
    path = bundle / limits.SCENE_FILE
    try:
        spec: Any = _read(bundle, limits.SCENE_FILE)
    except (OSError, ValueError):
        return []
    moves: Any = spec.get("moves") if isinstance(spec, dict) else None
    if not isinstance(moves, list) or not (bundle / "checks" / "adapter-test.json").is_file():
        return []
    moves = list(moves)  # pyright: ignore[reportUnknownArgumentType]
    kits = stage_kits(spec)
    held = held_stage_moves(bundle)
    still_gone = {m for m, _ in stage_moves_gone(bundle, [h["move"] for h in held], kits)}
    back = [h for h in held if h["move"].get("id") not in still_gone]
    held = [h for h in held if h["move"].get("id") in still_gone]

    def place(h: dict[str, Any]) -> int:
        at: Any = h.get("index")
        return at if isinstance(at, int) and at >= 0 else len(moves)

    for h in sorted(back, key=place):
        moves.insert(min(place(h), len(moves)), h["move"])
    gone = dict(stage_moves_gone(bundle, moves, kits))
    taken = [
        {"move": m, "needs": gone[m["id"]], "index": i}
        for i, m in enumerate(moves)
        if isinstance(m, dict) and m.get("id") in gone
    ]
    if not taken and not back:
        return []
    ids = {h["move"]["id"] for h in taken}
    spec["moves"] = [m for m in moves if not (isinstance(m, dict) and m.get("id") in ids)]
    write_json(path, spec)
    kept = [h for h in held if h["move"].get("id") not in ids]
    if kept or taken:
        write_json(
            bundle / HELD_STAGE_MOVES,
            {
                "schema_version": "1",
                "why": (
                    "Reviewed stage.json moves whose tool no longer ships, moved here as they"
                    " were written (never edited). The owner maps each to a look-only"
                    " site.show cue or restores its tool, then puts it back with a knowledge"
                    " edit's put_stage_move."
                ),
                "moves": [*kept, *taken],
            },
        )
    else:
        (bundle / HELD_STAGE_MOVES).unlink(missing_ok=True)
    return [*sorted(ids), *(str(h["move"].get("id")) for h in back)]


def stage_moves_block(bundle: Path) -> str | None:
    """report.md's `### Stage moves to fix` (in `## Known weaknesses`): every reviewed
    stage.json move finalize.py held in HELD_STAGE_MOVES because its tool no longer ships
    (and any still in stage.json), by name, with the tool it needs. None when there is
    none."""
    rows = [
        (str(h["move"].get("id")), str(h.get("needs") or "its tool"))
        for h in held_stage_moves(bundle)
    ]
    rows += [r for r in stage_orphan_moves(bundle) if r[0] not in {m for m, _ in rows}]
    if not rows:
        return None
    lines = [
        f"These reviewed stage.json moves name a tool that no longer ships, so they were moved"
        f" as they were written to `{HELD_STAGE_MOVES}` (stage.json validates without them)."
        " For each, the owner either maps it to a look-only `site.show` cue or brings the"
        " tool back, then puts the move back with a knowledge edit's `put_stage_move`.",
        "",
        "| Move | Needs |",
        "| --- | --- |",
        *[f"| `{_cell(move, 80)}` | {_cell(need, 120)} |" for move, need in rows],
    ]
    return "\n".join(["### Stage moves to fix", "", STAGE_OPEN, *lines, STAGE_CLOSE, ""])


def write_stage_moves(bundle: Path) -> None:
    path = bundle / "report.md"
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    block = stage_moves_block(bundle)
    new = _place_block(text, _STAGE_RE, block) if block else _STAGE_RE.sub("", text)
    if new != text:
        write_text(path, new)


def compiled_at(bundle: Path) -> str | None:
    """When the bundle was compiled: the last P8 end in the phase log (close_phase_log has
    just written it), so a revision round's finalize moves it and a rerun keeps it. None
    when the log has no P8 end (manifest.json keeps what it had)."""
    ends = [
        r.get("at")
        for r in load_phase().read_log(bundle)
        if r.get("phase") == "P8" and r.get("event") == "end"
    ]
    return ends[-1] if ends and isinstance(ends[-1], str) else None


def drop_hand_counts(text: str) -> str:
    """report.md without a hand-written `### Counts` section (heading to the next heading):
    a section holding the generated block keeps only that block, so write_counts replaces
    it in place; one without it goes (a hand count or an unmarked copy goes stale)."""
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    i = 0
    while i < len(lines):
        if lines[i].rstrip() != "### Counts":
            out.append(lines[i])
            i += 1
            continue
        j = i + 1
        while j < len(lines) and not re.match(r"#{1,3} ", lines[j]):
            j += 1
        section = "".join(lines[i:j])
        if (m := _COUNTS_RE.search(section)) is not None:
            out.append(m.group(0) + ("\n" if section.endswith("\n\n") else ""))
        i = j
    return "".join(out)


def write_counts(bundle: Path) -> None:
    """Put the counts block into report.md: where it was, else at the top of
    `### Site-specific refusals` or the end of `## Known weaknesses`, else at the end."""
    path = bundle / "report.md"
    if not path.is_file():
        return
    original = path.read_text(encoding="utf-8")
    block = counts_block(bundle)
    text = drop_hand_counts(original)
    if _COUNTS_RE.search(text):
        new = _COUNTS_RE.sub(lambda _m: block, text, count=1)
    else:
        lines = text.splitlines(keepends=True)
        at = len(lines)
        start = next((i for i, ln in enumerate(lines) if ln.strip() == "## Known weaknesses"), None)
        if start is not None:
            end = next(
                (i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines)
            )
            refusals = next(
                (
                    i
                    for i in range(start + 1, end)
                    if lines[i].startswith("### Site-specific refusals")
                ),
                None,
            )
            at = refusals if refusals is not None else end
        head = "".join(lines[:at])
        if head and not head.endswith("\n\n"):
            head += "\n" if head.endswith("\n") else "\n\n"
        tail = "".join(lines[at:])
        new = head + block + ("\n" + tail if tail else "")
    if new != original:
        write_text(path, new)


# ─── J4: adapter-test.json holds only the shipped adapter.json's rows ─────────


def prune_adapter_test(bundle: Path) -> list[dict[str, Any]]:
    """Keep in checks/adapter-test.json only the navigate rows whose `cache_key` is their
    target's current key (`row_stands`: a page-map entry's `tools.page_map_key`, the reads
    key for `open_item`), and the page-type matches and reads only while the reads key the
    test kit last recorded (the result cache's `reads`) is the current one: rows of an
    earlier definition or executor go, so report.md's `### Action results` and the adapter
    check read the shipped adapter alone. The summary's action counts are recomputed from
    the rows kept. The failed tries among the dropped rows are kept in
    checks/kit-failures.json (report.md names them under Known weaknesses). Returns those."""
    path = bundle / "checks" / "adapter-test.json"
    test: Any = _json_or_none(path)
    adapter: Any = _json_or_none(bundle / "adapter.json")
    if not isinstance(test, dict) or not isinstance(adapter, dict):
        return []
    rows_all: Any = test.get("actions")  # pyright: ignore[reportUnknownMemberType]
    rows: list[Any] = rows_all if isinstance(rows_all, list) else []  # pyright: ignore[reportUnknownVariableType]
    keys = current_keys(bundle)
    keep = [r for r in rows if row_stands(r, keys)]
    dropped = [r for r in rows if r not in keep]
    reads_key = keys.get(READS_TARGET)
    reads_stand = (
        reads_key is not None and (load_cache(bundle).get("reads") or {}).get("key") == reads_key
    )
    stale_reads = not reads_stand and bool(test.get("page_type_matches") or test.get("item_reads"))  # pyright: ignore[reportUnknownMemberType]
    if not dropped and not stale_reads:
        return []
    failed = dropped_failures(dropped)
    test["actions"] = keep
    if not reads_stand:
        for key in ("page_type_matches", "item_reads"):
            test[key] = []
    outcomes = action_outcomes(adapter, test)
    summary: Any = test.get("summary") or {}  # pyright: ignore[reportUnknownMemberType]
    summary["actions_passed"] = sum(1 for o in outcomes if o["outcome"] == "pass")
    # A kit error is not run: neither passed nor failed.
    summary["actions_failed"] = sum(
        1
        for o in outcomes
        if o["outcome"] == "fail" or (o["outcome"] == "not_run" and not o["kit_errors"])
    )
    if not reads_stand:
        summary["item_read_pct"] = 0
    if any(o["outcome"] in ("fail", "not_run") for o in outcomes) or not reads_stand:
        summary["status"] = "fail"
    test["summary"] = summary
    write_json(path, test)
    # Screenshots only the dropped rows named go with them.
    shots = {str(r.get("screenshot")).rsplit("/", 1)[-1] for r in keep if r.get("screenshot")}  # pyright: ignore[reportUnknownMemberType]
    shot_dir = bundle / "checks" / "screenshots"
    for f in sorted(shot_dir.glob("*")) if shot_dir.is_dir() else []:
        if f.is_file() and f.name not in shots:
            f.unlink()
    keep_failures(bundle, failed)
    return failed


FAILED_OPEN: Final = (
    "<!-- vq:kit-failures (written by finalize.py from checks/adapter-test.json"
    " and checks/kit-failures.json; edits here are replaced) -->"
)
FAILED_CLOSE: Final = "<!-- /vq:kit-failures -->"
_FAILED_RE: Final = re.compile(
    r"(?:### Failed kit tests\n+)?<!-- vq:kit-failures.*?<!-- /vq:kit-failures -->\n?", re.S
)


def kit_failures_block(bundle: Path) -> str | None:
    """report.md's `### Failed kit tests` (in `## Known weaknesses`): the search part and
    every action whose test-kit try failed, removed or (a validation error
    until fixed) still shipped, and every one the test kit itself could not run ("not run:
    kit error", kept). None when there is none."""
    failures = kit_failures(bundle)
    if not failures:
        return None
    lines = [
        f"- `{f['what']}`: "
        + {
            "shipped": "STILL SHIPPED (validate fails until it passes or is removed)",
            "removed": "removed, not shipped",
            "earlier": "failed on an earlier adapter.json; still declared, see Action results",
            "kit_error": f"{KIT_ERROR_WORDS} (the test kit itself could not run it; neither"
            " passed nor failed, kept)",
            "rate_limited": "not run: skipped, its origin was stopped as rate_limited (neither"
            " passed nor failed, kept; rerun once the site answers)",
        }[f["state"]]
        + (
            f"; the kit's {'error' if f['state'] in ('kit_error', 'rate_limited') else 'try'}: {_cell(f['detail'], 200)}"
            if f["detail"]
            else "; the kit recorded no detail for it"
        )
        + (
            f"; next: {hint}"
            if f["state"] not in ("kit_error", "rate_limited")
            and (hint := failure_hint(f["detail"]))
            else ""
        )
        for f in failures
    ]
    return "\n".join(["### Failed kit tests", "", FAILED_OPEN, *lines, FAILED_CLOSE, ""])


#: A hand-written report.md line that says no kit test failed (problem 25: Buk's report said
#: "No failed kit tests" above a list of 12). finalize.py removes it while any kit test
#: failed: the generated block is the only statement about them.
_NO_FAILURES_CLAIM: Final = re.compile(
    r"^[ \t>*_-]*(?:no (?:failed )?kit tests? (?:failed|failures?)|no failed kit tests?"
    r"|no kit[- ]test failures?|all kit tests? passed|every kit test passed)\b[^\n]*\n?",
    re.I | re.M,
)


def write_kit_failures(bundle: Path) -> None:
    path = bundle / "report.md"
    if not path.is_file():
        return
    original = path.read_text(encoding="utf-8")
    text = original
    block = kit_failures_block(bundle)
    if block:
        # The generated block alone speaks about failed kit tests: a hand line claiming none
        # goes (no generated block holds such a line).
        text = _NO_FAILURES_CLAIM.sub("", text)
    new = _place_block(text, _FAILED_RE, block) if block else _FAILED_RE.sub("", text)
    if new != original:
        write_text(path, new)


HELD_OPEN: Final = (
    "<!-- vq:needs-person (written by finalize.py from checks/held-tools.json and the kit's"
    " failures; edits here"
    " are replaced) -->"
)
HELD_CLOSE: Final = "<!-- /vq:needs-person -->"
_HELD_RE: Final = re.compile(
    r"(?:### Needs a person\n+)?<!-- vq:needs-person.*?<!-- /vq:needs-person -->\n?", re.S
)


def held_block(bundle: Path) -> str | None:
    """report.md's `### Needs a person` (in `## Known weaknesses`): every tool given up
    (components.py prune; checks/held-tools.json keeps its definition), with why, for a
    person to fix and put back: one given up with its root cause confirmed shows that record
    (the cause, the kit's evidence, each workaround tried and what it showed, the decision),
    once for the tools that share it; and every page-map entry or listing whose page failed
    the same way run after run (`kit_common.is_lasting_detail`: a kit error the rerun did not
    cure), shipped or removed. None when there is none."""
    held = held_tools(bundle)
    lasting = [f for f in kit_failures(bundle) if is_lasting_detail(f["detail"])]
    if not held and not lasting:
        return None
    lines = [
        f"- `{f['what']}`: its page failed the same way on every run of the test kit"
        f" ({'still shipped, failing' if f['shipped'] else 'removed'}); why: {_cell(f['detail'], 200)}"
        + (f"; next: {hint}" if (hint := failure_hint(f["detail"])) else "")
        for f in lasting
    ]
    shown_rca: set[str] = set()
    for h in held:
        rca: Any = h.get("rca")
        tid, title = h["tool"].get("id"), _cell(str(h["tool"].get("title") or ""), 60)
        if not isinstance(rca, dict):
            lines.append(
                f"- `{tid}` {title}: given up after its failed tries, not shipped; its"
                f" definition is kept in {HELD_TOOLS}; why:"
                f" {_cell(str(h.get('why') or 'no detail recorded'), 200)}"
                + (f"; next: {hint}" if (hint := failure_hint(h.get("why"))) else "")
            )
            continue
        key = json.dumps(rca, sort_keys=True)
        if key in shown_rca:
            continue
        shown_rca.add(key)
        names = ", ".join(f"`{t}`" for t in rca.get("tools") or [tid])
        tried = "; ".join(
            f"{_cell(str(w.get('tried')), 120)} (seen: {_cell(str(w.get('result')), 120)})"
            for w in rca.get("workarounds") or []
            if isinstance(w, dict)
        )
        lines.append(
            f"- {names}: given up with its root cause confirmed, not shipped; definitions kept"
            f" in {HELD_TOOLS}. Cause: {_cell(str(rca.get('cause')), 200)}. The kit saw:"
            f' "{_cell(str(rca.get("evidence")), 200)}". Tried: {tried}. Decision:'
            f" {_cell(str(rca.get('decision')), 200)}"
        )
    return "\n".join(["### Needs a person", "", HELD_OPEN, *lines, HELD_CLOSE, ""])


def write_held_tools(bundle: Path) -> None:
    path = bundle / "report.md"
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    block = held_block(bundle)
    new = _place_block(text, _HELD_RE, block) if block else _HELD_RE.sub("", text)
    if new != text:
        write_text(path, new)


REMOVED_OPEN: Final = (
    "<!-- vq:removed-after-passing (written by finalize.py from checks/action-results.json"
    " and adapter.json; edits here are replaced) -->"
)
REMOVED_CLOSE: Final = "<!-- /vq:removed-after-passing -->"
_REMOVED_RE: Final = re.compile(
    r"(?:### Removed after passing\n+)?<!-- vq:removed-after-passing.*?"
    r"<!-- /vq:removed-after-passing -->\n?",
    re.S,
)


def removed_after_passing_entries(bundle: Path) -> list[dict[str, Any]]:
    """The site tools that passed in a cached run but are not shipped, their latest try not
    a failure (result_cache.removed_after_passing): [] for a blocked bundle or no cache."""
    adapter: Any = _json_or_none(bundle / "adapter.json")
    if not isinstance(adapter, dict):
        return []
    entries = removed_after_passing(load_cache(bundle), tool_targets(adapter))
    for e in entries:
        e["reason"] = safety_reason(bundle, e["id"])
    return entries


#: A removal's reason must be a safety one (BC1): a COMMIT, refused or private target, or a
#: lint error, never time, renders or pages.
_SAFETY: Final = re.compile(
    r"\b(commit|refused|refuse|private|not allowed|is_commit|lint|error|post)\b", re.I
)
_QUOTE: Final = re.compile(r'"([^"\n]{8,300})"')
#: Where a quoted reason must be found verbatim.
REASON_SOURCES: Final = ("checks/lint.json", KIT_FAILURES, "checks/adapter-test.json")


def safety_reason(bundle: Path, entry_id: str) -> str | None:
    """The quoted safety reason report.md gives for removing `entry_id` (BC1), or None: a
    line outside finalize's own blocks that names it in backticks and quotes, in double
    quotes, text found verbatim in checks/lint.json, checks/kit-failures.json or
    checks/adapter-test.json that names a COMMIT, refused or private target or a lint error."""
    path = bundle / "report.md"
    if not path.is_file():
        return None
    text = _REMOVED_RE.sub("", path.read_text(encoding="utf-8"))
    text = _UNTESTED_RE.sub("", text)
    sources = "\n".join(
        (bundle / rel).read_text(encoding="utf-8")
        for rel in REASON_SOURCES
        if (bundle / rel).is_file()
    )
    # JSON escapes quotes; compare against the decoded text too.
    plain = sources.replace('\\"', '"')
    name = entry_id.split(":", 1)[-1]
    for line in text.splitlines():
        if f"`{entry_id}`" not in line and f"`{name}`" not in line:
            continue
        for quote in _QUOTE.findall(line):
            if _SAFETY.search(quote) and (quote in sources or quote in plain):
                return quote
    return None


def removed_block(bundle: Path) -> str | None:
    """report.md's `### Removed after passing` (in `## Known weaknesses`), or None."""
    removed = removed_after_passing_entries(bundle)
    if not removed:
        return None
    lines = [
        f"- `{e['id']}`: passed in run {e['passed_in']}, not in the shipped adapter.json"
        f" (its latest try, {e['last_try']}, {e['last_status']}): "
        + (
            f'safety reason quoted: "{_cell(e["reason"], 200)}"'
            if e.get("reason")
            else "no safety reason: a passing tool is never removed to save time"
            " or pages; restore it and run the test kit, or quote the safety reason from"
            " checks/lint.json or its wiring"
        )
        for e in removed
    ]
    return "\n".join(["### Removed after passing", "", REMOVED_OPEN, *lines, REMOVED_CLOSE, ""])


def write_removed_after_passing(bundle: Path) -> None:
    path = bundle / "report.md"
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    block = removed_block(bundle)
    new = _place_block(text, _REMOVED_RE, block) if block else _REMOVED_RE.sub("", text)
    if new != text:
        write_text(path, new)


UNTESTED_OPEN: Final = (
    "<!-- vq:removed-untested (written by finalize.py from checks/drafted-tools.json,"
    " checks/action-results.json and adapter.json; edits here are replaced) -->"
)
UNTESTED_CLOSE: Final = "<!-- /vq:removed-untested -->"
_UNTESTED_RE: Final = re.compile(
    r"(?:### Removed untested\n+)?<!-- vq:removed-untested.*?<!-- /vq:removed-untested -->\n?",
    re.S,
)


def removed_untested_entries(bundle: Path) -> list[dict[str, Any]]:
    """The drafted tools gone with no kit run on them, or given up before their fix rounds
    while their failure named the next step (kit_common.removed_untested), each with its
    quoted safety reason (BC1, as for `### Removed after passing`) or None."""
    entries = removed_untested(bundle)
    for e in entries:
        e["reason"] = safety_reason(bundle, e["id"])
    return entries


def untested_block(bundle: Path) -> str | None:
    """report.md's `### Removed untested` (in `## Known weaknesses`), or None."""
    removed = removed_untested_entries(bundle)
    if not removed:
        return None

    def what(e: dict[str, Any]) -> str:
        if e["kind"] == "untested":
            return "drafted, then removed with no test-kit run on it"
        return (
            f"given up after {e['fix_rounds']} of {FIX_ROUNDS_MAX} fix rounds (last try"
            f" {e['last_try']}) while its failure names the fix; next: {_cell(e['hint'], 200)}"
        )

    lines = [
        f"- `{e['id']}`: {what(e)}: "
        + (
            f'safety reason quoted: "{_cell(e["reason"], 200)}"'
            if e.get("reason")
            else "no safety reason and no root cause: put it back and run the test kit, or"
            " give it up with its confirmed root cause (components.py prune --rca)"
        )
        for e in removed
    ]
    return "\n".join(["### Removed untested", "", UNTESTED_OPEN, *lines, UNTESTED_CLOSE, ""])


def write_removed_untested(bundle: Path) -> None:
    path = bundle / "report.md"
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    block = untested_block(bundle)
    new = _place_block(text, _UNTESTED_RE, block) if block else _UNTESTED_RE.sub("", text)
    if new != text:
        write_text(path, new)


# ─── Site tools (CURRENT RULES 21): only proven tools ship ────────────────────

TOOLS_OPEN: Final = (
    "<!-- vq:site-tools (written by finalize.py from adapter.json and checks/adapter-test.json;"
    " edits here are replaced) -->"
)
TOOLS_CLOSE: Final = "<!-- /vq:site-tools -->"


def settle_adapter_status(bundle: Path) -> None:
    """checks/adapter-test.json's `summary.status` over what stands for the adapter.json
    shipped, after the prunes: `fail` while a page-map entry, the reads, a site tool or a
    reason the test kit recorded (`other_failures`) fails, else `pass`. A summary failed
    on an entry since removed no longer fails. Left as it is when the kit recorded no
    reasons (a kit before it did): its failure may be one this cannot see."""
    path = bundle / "checks" / "adapter-test.json"
    raw: Any = _json_or_none(path)
    other = other_failures(bundle)
    if not isinstance(raw, dict) or other is None:
        return
    try:
        test = AdapterTest.model_validate(raw)
    except (ValueError, ValidationError):
        return
    failing = (
        bool(other)
        or adapter_rows_problem(bundle, test) is not None
        or tools_problem(bundle) is not None
    )
    summary: Any = raw.get("summary")  # pyright: ignore[reportUnknownMemberType]
    status = "fail" if failing else "pass"
    if isinstance(summary, dict) and summary.get("status") != status:  # pyright: ignore[reportUnknownMemberType]
        summary["status"] = status
        write_json(path, raw)


_TOOLS_RE: Final = re.compile(
    r"(?:### Site tools\n+)?<!-- vq:site-tools.*?<!-- /vq:site-tools -->\n?", re.S
)


def prune_tool_rows(bundle: Path) -> int:
    """Keep in checks/adapter-test.json only the site-tool rows and component reads made on
    today's definitions (each row's cache key is still its tool's key for its args, sitekit
    tool_cache_key; a read's its component's), and rebuild the tools' request proofs from the
    rows kept (result_cache.request_proofs, as the test kit builds them). Returns how many
    rows went."""
    path = bundle / "checks" / "adapter-test.json"
    test: Any = _json_or_none(path)
    adapter: Any = _json_or_none(bundle / "adapter.json")
    if not isinstance(test, dict) or not isinstance(adapter, dict):
        return 0
    rows: list[Any] = list(test.get("tool_results") or [])  # pyright: ignore[reportUnknownMemberType,reportUnknownArgumentType]
    reads: list[Any] = list(test.get("component_reads") or [])  # pyright: ignore[reportUnknownMemberType,reportUnknownArgumentType]
    if not rows and not reads and not adapter.get("tools"):
        return 0
    try:
        now = plan(bundle, str(test.get("executor_version") or ""), rows)  # pyright: ignore[reportUnknownMemberType,reportUnknownArgumentType]
    except (ValueError, ValidationError):
        return 0
    kept = [r for r, k in zip(rows, now["row_keys"], strict=True) if k and r.get("cache_key") == k]
    keys = now["keys"]
    kept_reads = [
        r for r in reads
        if keys.get(f"component:{r.get('page_type')}.{r.get('component')}") == r.get("cache_key")
    ]  # fmt: skip
    proofs = request_proofs([t["id"] for t in now["tools"]], kept)
    # The failed tries among the rows that go are kept in checks/kit-failures.json (F5).
    keep_failures(bundle, dropped_tool_failures([r for r in rows if r not in kept]))
    gone = len(rows) - len(kept) + len(reads) - len(kept_reads)
    for key, value in (("tool_results", kept), ("component_reads", kept_reads),
                       ("request_proofs", proofs)):  # fmt: skip
        if value:
            test[key] = value
        else:
            test.pop(key, None)  # pyright: ignore[reportUnknownMemberType]
    write_json(path, test)
    return gone


def tools_problem(bundle: Path) -> str | None:
    """Why a shipped site tool is not proven on the definition shipped (validate_bundle's
    rule, sitekit tool_proof_issues), or None: only proven tools ship (rule 21)."""
    try:
        issues = tool_issues(bundle)
    except (OSError, ValueError, ValidationError) as exc:
        return f"the site tools could not be checked: {exc}"
    if not issues:
        return None
    named = "; ".join(f"{tid} ({why[0]})" for tid, why in issues.items())
    return (
        f"site tools not proven on the adapter.json you ship: {named}. Only proven tools ship:"
        " fix and re-run them (`run_adapter_checks.mjs`, or `--only tool:<id>`) or remove them"
    )


def tools_block(bundle: Path) -> str | None:
    """report.md's `### Site tools`: every shipped tool, proven or not, with its runs."""
    adapter: Any = _json_or_none(bundle / "adapter.json")
    tool_list: list[Any] = (adapter.get("tools") if isinstance(adapter, dict) else None) or []  # pyright: ignore[reportUnknownMemberType]
    if not tool_list:
        return None
    test: Any = _json_or_none(bundle / "checks" / "adapter-test.json") or {}
    rows: list[Any] = test.get("tool_results") or [] if isinstance(test, dict) else []  # pyright: ignore[reportUnknownMemberType]
    try:
        issues = tool_issues(bundle)
    except (OSError, ValueError, ValidationError):
        issues = {"?": ["the proof check could not run"]}
    lines = [
        "| Tool | Result | Runs (desktop / phone) | Shortcut | Notes |",
        "| --- | --- | --- | --- | --- |",
    ]
    for t in tool_list:
        tid = str(t.get("id"))
        mine = [r for r in rows if r.get("tool_id") == tid]
        clicks = [r for r in mine if r.get("via") == "click"]

        def ok(vp: str, clicks: list[Any] = clicks) -> int:
            return sum(1 for r in clicks if r.get("viewport") == vp and r.get("ok"))

        def n(vp: str, clicks: list[Any] = clicks) -> int:
            return sum(1 for r in clicks if r.get("viewport") == vp)

        shortcut = (
            "-" if not t.get("shortcut")
            else "equal" if any(r.get("via") == "shortcut" and r.get("shortcut_equal") for r in mine)
            else "NOT proven equal"
        )  # fmt: skip
        why = issues.get(tid)
        lines.append(
            f"| `{tid}` {_cell(str(t.get('title') or ''), 60)} | {'NOT PROVEN' if why else 'proven'}"
            f" | {ok('desktop')}/{n('desktop')} passed / {ok('phone')}/{n('phone')} passed"
            f" | {shortcut} | {_cell(tool_failure_note(why, mine), 400) if why else ''} |"
        )
    return "\n".join(["### Site tools", "", TOOLS_OPEN, *lines, TOOLS_CLOSE, ""])


def _args_text(args: Any) -> str:
    if not isinstance(args, dict) or not args:
        return "no arguments"
    a: dict[str, Any] = args  # pyright: ignore[reportUnknownVariableType]
    return ", ".join(f"{k}={json.dumps(v, ensure_ascii=False)}" for k, v in a.items())


def tool_failure_note(why: list[str], rows: list[Any]) -> str:
    """Why a shipped tool is not proven, in three parts (problem 19): what was tried (its
    arguments, the page type and width), what was seen (the run's own detail or code), and
    the next step (kit_common.failure_hint). Without a failed run, the proof rule's words."""
    failed = [r for r in rows if isinstance(r, dict) and not (r.get("ok") and r.get("readback_ok"))]
    if not failed:
        return why[0]
    r: dict[str, Any] = failed[-1]  # pyright: ignore[reportUnknownVariableType]
    run: Any = r.get("run")
    seen = str((run.get("detail") if isinstance(run, dict) else None) or r.get("code") or "")
    if not seen and r.get("ok") and not r.get("readback_ok"):
        seen = "it ran, but what it read back was not what it should change"
    tried = (f"tried with {_args_text(r.get('args'))} on {r.get('page_type')}"
             f" ({r.get('viewport')}, {r.get('via')})")  # fmt: skip
    hint = failure_hint(seen)
    return f"{why[0]}: {tried}; saw: {seen or 'no detail recorded'}" + (
        f"; next: {hint}" if hint else ""
    )


def write_site_tools(bundle: Path) -> None:
    path = bundle / "report.md"
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    block = tools_block(bundle)
    new = (
        _place_in_section(text, _TOOLS_RE, block, "How each action is wired")
        if block
        else _TOOLS_RE.sub("", text)
    )
    if new != text:
        write_text(path, new)


def _entry(
    status: str, passed: int = 0, failed: int = 0, notes: str | None = None
) -> dict[str, Any]:
    entry: dict[str, Any] = {"status": status, "passed": passed, "failed": failed}
    if notes:
        entry["notes"] = notes[: limits.CHECK_NOTES_MAX_CHARS]
    return entry


def _read(bundle: Path, rel: str) -> Any:
    return parse_json((bundle / rel).read_text(encoding="utf-8"))


def adapter_rows_problem(bundle: Path, test: AdapterTest) -> str | None:
    """Why the adapter being shipped is not verified by the rows that stand for it (each on
    its target's current key; prune_adapter_test dropped the rest), or None: the page-type
    matches and reads on the current reads key, and every page-map entry with a passing
    navigate row (a row robots.txt kept the reader from is neither a pass nor a failure).
    A kit error is not run: rerun it, never remove it."""
    try:
        adapter: Any = _read(bundle, "adapter.json")
    except (OSError, ValueError):
        return "adapter.json cannot be read"
    reads_key = current_keys(bundle).get(READS_TARGET)
    reads_ok = (
        reads_key is not None and (load_cache(bundle).get("reads") or {}).get("key") == reads_key
    )
    outcomes = action_outcomes(adapter, test.model_dump(mode="json"))
    failed = [o["action"] for o in outcomes if o["outcome"] == "fail"]
    kit = [o["action"] for o in outcomes if o["outcome"] == "not_run" and o["kit_errors"]]
    untested = [o["action"] for o in outcomes if o["outcome"] == "not_run" and not o["kit_errors"]]
    parts = [
        *([] if reads_ok else ["the page-type matches and reads were not made on the adapter.json"
                               " you ship (its page types, reads or samples changed since)"]),
        *([f"not passed on the adapter you ship: {', '.join(failed)}"] if failed else []),
        *([f"{KIT_ERROR_WORDS} (rerun, never remove): {', '.join(kit)}"] if kit else []),
        *([f"not tested on its current definition: {', '.join(untested)}"] if untested else []),
    ]  # fmt: skip
    if parts and (not reads_ok or untested):
        parts.append("run `node run_adapter_checks.mjs`")
    return "; ".join(parts) or None


def check_entry(bundle: Path, name: str) -> dict[str, Any]:
    """`manifest.checks.<name>` from the report the test kit wrote."""
    if name == "adapter":
        rel = "checks/adapter-test.json"
        if not (bundle / rel).is_file():
            return _entry("fail", notes="not run: checks/adapter-test.json is missing")
        try:
            test = AdapterTest.model_validate(_read(bundle, rel))
        except (ValueError, ValidationError) as exc:
            return _entry("fail", notes=f"{rel} is invalid: {exc}")
        s = test.summary
        notes = f"item reads {s.item_read_pct:g} %"
        problem = adapter_rows_problem(bundle, test)
        if problem is None:
            problem = tools_problem(bundle)
        if problem is not None:
            return _entry("fail", s.actions_passed, max(s.actions_failed, 1), f"{problem}; {notes}")
        other = other_failures(bundle)
        if other:
            return _entry(
                "fail", s.actions_passed, s.actions_failed, f"{'; '.join(other)}; {notes}"
            )
        # A kit before `other_failures` recorded no reasons: its summary's status stands.
        return _entry(
            "pass" if other is not None else s.status, s.actions_passed, s.actions_failed, notes
        )
    rel = REPORT_FILES[name]
    if not (bundle / rel).is_file():
        return _entry("fail", notes=f"not run: {rel} is missing")
    try:
        report = CheckReport.model_validate(_read(bundle, rel)).root
    except (ValueError, ValidationError) as exc:
        return _entry("fail", notes=f"{rel} is invalid: {exc}")
    return report.manifest_entry().model_dump(mode="json", exclude_none=True)


def load_kit_coverage() -> ModuleType:
    """The kit's coverage.py (sitekit's tiers plus the evidence rules), loaded under its
    own name: `import coverage` could resolve to the coverage.py package instead."""
    import importlib.util

    path = Path(__file__).resolve().parent / "coverage.py"
    spec = importlib.util.spec_from_file_location("kit_coverage", path)
    if spec is None or spec.loader is None:  # pragma: no cover - the file ships with the kit
        raise FinalizeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("kit_coverage", module)
    spec.loader.exec_module(module)
    return module


def load_kit_lint() -> ModuleType:
    """The kit's lint_adapter.py (sitekit's lint plus the kit-side rules)."""
    import importlib.util

    path = Path(__file__).resolve().parent / "lint_adapter.py"
    spec = importlib.util.spec_from_file_location("kit_lint_adapter", path)
    if spec is None or spec.loader is None:  # pragma: no cover - the file ships with the kit
        raise FinalizeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("kit_lint_adapter", module)
    spec.loader.exec_module(module)
    return module


def prune_orphan_components(bundle: Path) -> list[tuple[str, str]]:
    """DECISIONS W6-F: take out of adapter.json every component no remaining site tool (and
    no part of its page type) uses, e.g. after unproven tools were removed; written only
    when one goes. Not in a targeted refresh (what lies outside the focus stays as the
    previous version had it: focus_run_scope). Each tool's and action's cache key names only
    the components it uses, so no proof is lost. Returns what went."""
    if focus_record(bundle) is not None:
        return []
    path = bundle / "adapter.json"
    adapter: Any = _json_or_none(path)
    if not isinstance(adapter, dict):
        return []
    new, gone = prune_components(adapter)
    if gone:
        write_json(path, new)
        print(
            f"finalize: removed {len(gone)} component(s) no site tool uses: "
            + ", ".join(f"{pt}.{cid}" for pt, cid in gone[:20])
            + (" ..." if len(gone) > 20 else ""),
            file=sys.stderr,
        )
    return gone


def drop_unproven_reveals(bundle: Path) -> list[dict[str, Any]]:
    """Owner decision 2026-11-11: a component's `reveal` ships only when the reveal proof
    passed on its group's sample at every width (checks/reveal-proofs.json, `reveals.py`);
    any other is taken out of adapter.json here, whatever `reveals.py apply` did, and named.
    Not in a targeted refresh (focus_run_scope)."""
    if focus_record(bundle) is not None:
        return []
    path = bundle / "adapter.json"
    adapter: Any = _json_or_none(path)
    if not isinstance(adapter, dict):
        return []
    write_reveal_warnings(bundle, adapter)
    new, gone = strip_unproven_reveals(adapter, proven_reveal_signatures(bundle))
    if gone:
        write_json(path, new)
        print(
            f"finalize: {len(gone)} reveal(s) not proven, not offered: "
            + ", ".join(f"{g['page_type']}.{g['component']} ({g['kind']})" for g in gone[:20])
            + (" ..." if len(gone) > 20 else ""),
            file=sys.stderr,
        )
    return gone


REVEALS_OPEN: Final = (
    "<!-- vq:reveals (written by finalize.py from adapter.json and checks/reveal-*.json; edits"
    " here are replaced) -->"
)
REVEALS_CLOSE: Final = "<!-- /vq:reveals -->"
_REVEALS_RE: Final = re.compile(
    r"(?:### Reveals not offered\n+)?<!-- vq:reveals.*?<!-- /vq:reveals -->\n?", re.S
)
#: Component hints a reveal opens: a site with any of them and no reveal recorded or proven
#: is warned about (a warning, never an error).
REVEAL_HINTS: Final = frozenset({"tabs", "section", "accordion", "popup", "carousel"})


def reveal_warnings(bundle: Path, adapter: dict[str, Any]) -> list[str]:
    """What report.md says about the reveal steps (owner decision 2026-11-11), before the
    unproven reveals are taken off: tabs, sections, dialogs or carousels with no reveal
    recorded; reveals never planned (`reveals.py plan`) or never proven
    (`prove_reveals.mjs`); and each group not proven, with why. [] when every one is."""
    comps = [
        c
        for pt in adapter.get("page_types") or []
        for c in pt.get("components") or []
        if isinstance(c, dict)
    ]
    groups = reveal_groups(adapter)
    revealable = [c for c in comps if c.get("hint") in REVEAL_HINTS]
    if not groups:
        if not revealable:
            return []
        return [
            f"- {len(revealable)} tab, section, dialog or carousel component(s) and no reveal"
            " recorded: the voice agent cannot open them on screen. The inventory records a"
            " reveal on each; run `components.py inventory` again on a re-study."
        ]
    plan = _json_or_none(bundle / REVEAL_PLAN_FILE)
    proofs = _json_or_none(bundle / REVEAL_PROOFS_FILE)
    if not isinstance(plan, dict):
        return [
            f"- {len(groups)} reveal group(s) were never planned (`reveals.py plan`), so none"
            " was proven and none is offered: the voice agent cannot open these tabs,"
            " sections, dialogs or carousels on screen."
        ]
    if not isinstance(proofs, dict):
        return [
            f"- {len(groups)} reveal group(s) planned but never proven (`prove_reveals.mjs`):"
            " none is offered."
        ]
    proven = proven_reveal_signatures(bundle)
    tried = {str(p.get("signature")): p for p in proofs.get("proofs") or []}
    skipped = {str(g.get("signature")): g for g in plan.get("skipped") or []}
    lines: list[str] = []
    for g in groups:
        sig = str(g["signature"])
        if sig in proven:
            continue
        members = ", ".join(f"`{pt}.{cid}`" for pt, cid in g["members"][:6])
        p = tried.get(sig)
        if p is not None:
            whys = sorted(
                {str(r.get("why")) for r in p.get("runs") or [] if not r.get("ok") and r.get("why")}
            )
            why = "; ".join(whys) or "only found open already"
        else:
            why = str((skipped.get(sig) or {}).get("why") or "not in the plan the kit ran")
        lines.append(f"- {g['kind']} ({members}): not offered; {_cell(why, 200)}")
    return lines


def write_reveal_warnings(bundle: Path, adapter: dict[str, Any]) -> None:
    """report.md's `### Reveals not offered` (in `## Known weaknesses`), from
    `reveal_warnings`; taken out when there is nothing to say."""
    path = bundle / "report.md"
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    lines = reveal_warnings(bundle, adapter)
    block = "\n".join(["### Reveals not offered", "", REVEALS_OPEN, *lines, REVEALS_CLOSE, ""])
    new = _place_block(text, _REVEALS_RE, block) if lines else _REVEALS_RE.sub("", text)
    if new != text:
        write_text(path, new)
    if lines:
        print(
            f"finalize: warning: reveals not offered ({len(lines)} line(s) in report.md)",
            file=sys.stderr,
        )


def hold_flaky_tools(bundle: Path) -> list[str]:
    """Test run 2 fix 4: take out of adapter.json every site tool flaky on its current
    definition (kit_common.flaky_tools: it passed only after failed reruns), with the tool
    its undo names or that names it as its undo (a REVERSIBLE pair ships together), and
    hold them for a person (checks/held-tools.json, report.md's `### Needs a person`). A
    pass after reruns is never a proof, so such a tool never ships. Returns what went."""
    path = bundle / "adapter.json"
    adapter: Any = _json_or_none(path)
    if not isinstance(adapter, dict):
        return []
    flaky = flaky_tools(load_cache(bundle), current_keys(bundle))
    tool_list: list[Any] = [t for t in adapter.get("tools") or [] if isinstance(t, dict)]  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
    if not flaky or not tool_list:
        return []
    why: dict[str, str] = dict(flaky)
    changed = True
    while changed:  # an undo pair goes together
        changed = False
        for t in tool_list:
            tid = str(t.get("id"))
            undo: Any = (
                (t.get("undo") or {}).get("tool") if isinstance(t.get("undo"), dict) else None
            )
            for a, b in ((tid, undo), (undo, tid)):
                if a in why and isinstance(b, str) and b not in why:
                    why[b] = (
                        f"the undo pair of `{a}`, which is flaky: a REVERSIBLE pair ships together"
                    )
                    changed = True
    held = [t for t in tool_list if str(t.get("id")) in why]
    if not held:
        return []
    hold_tools(bundle, [{"tool": t, "why": why[str(t.get("id"))]} for t in held])
    rest = [t for t in tool_list if str(t.get("id")) not in why]
    if rest:
        adapter["tools"] = rest
    else:
        adapter.pop("tools", None)
    write_json(path, adapter)
    tests_path = bundle / TOOL_TESTS_FILE
    tests: Any = _json_or_none(tests_path)
    if isinstance(tests, dict) and isinstance(tests.get("tools"), dict):
        kept = {k: v for k, v in tests["tools"].items() if k not in why}  # pyright: ignore[reportUnknownVariableType,reportUnknownMemberType]
        if kept != tests["tools"]:
            tests["tools"] = kept
            write_json(tests_path, tests)
    gone = [str(t.get("id")) for t in held]
    print(f"finalize: held for a person (flaky): {', '.join(gone)}", file=sys.stderr)
    return gone


def rerun_static_checks(bundle: Path) -> None:
    """Lint and coverage again on the final tree (cheap, no network). Both are the kit's
    (lint_adapter.py with its kit-side rules, coverage.py with its evidence rules), so
    what they reject on their own stays rejected here too."""
    write_text(bundle / "checks/lint.json", render_report(load_kit_lint().lint(bundle)))
    try:
        cov = load_kit_coverage().kit_coverage(bundle)
    except (OSError, ValueError, ValidationError):
        return  # coverage.py's own report (or its absence) says why
    write_text(bundle / "checks/coverage.json", render_check_report(cov.report))
    write_text(bundle / "knowledge/coverage.md", cov.markdown())


def _no_coverage() -> dict[str, Any]:
    return {"questions": 0, "l1_or_live_pct": 0.0, "one_lookup_pct": 0.0, "unanswered": []}


def coverage_block(bundle: Path) -> dict[str, Any]:
    """`manifest.coverage` (§5.3) from checks/coverage.json."""
    empty = _no_coverage()
    rel = REPORT_FILES["coverage"]
    if not (bundle / rel).is_file():
        return empty
    try:
        report = CheckReport.model_validate(_read(bundle, rel)).root
    except (ValueError, ValidationError):
        return empty
    m = getattr(report, "metrics", None)
    if m is None or not hasattr(m, "l1_or_live_pct"):
        return empty
    return {
        "questions": m.questions,
        "l1_or_live_pct": m.l1_or_live_pct,
        "one_lookup_pct": m.one_lookup_pct,
        "unanswered": list(m.unanswered),
    }


def forms_unwired(report: ValidateCheck) -> list[str]:
    """What `next_step_form_unwired` named (validate's warnings): a form behind a brief next
    step with no proven fill tool, or a next step's page never inspected. Each keeps the
    version `partial` while every check passes (owner, 2026-11-11: a version missing one is
    partial, not unusable), and the control plane lists them as `forms_unwired`."""
    return [w.message.split("; ", 1)[0] for w in report.warnings if w.code == FORMS_RULE]


def validate_forms_unwired(bundle: Path) -> list[str]:
    """`forms_unwired` of the bundle's `checks/validate.json`; [] when it does not read."""
    try:
        report = CheckReport.model_validate(_read(bundle, REPORT_FILES["validate"])).root
    except (OSError, ValueError, ValidationError):
        return []
    return forms_unwired(report) if isinstance(report, ValidateCheck) else []


def status_of(checks: dict[str, dict[str, Any]], blocked: bool) -> str:
    if blocked:
        return "blocked"
    return (
        "ready_for_review" if all(checks[n]["status"] == "pass" for n in CHECK_NAMES) else "partial"
    )


def manifest_problems(manifest: dict[str, Any]) -> list[str]:
    return validate_json("manifest", manifest) or validate_model("manifest", manifest)


def write_manifest(bundle: Path, manifest: dict[str, Any]) -> None:
    if problems := manifest_problems(manifest):
        raise FinalizeError("manifest.json would not be valid: " + "; ".join(problems[:8]))
    write_json(bundle / "manifest.json", manifest)


def pack_problem(bundle: Path) -> str | None:
    """Why the brain's pack would not compile from this bundle, or None."""
    try:
        compile_pack(bundle)
    except PackError as exc:
        return f"the pack does not compile ({exc.code}): {exc.detail}"
    return None


#: The only files a bundle holds (a whitelist): anything else in the outputs (a kit pid
#: file, an editor's backup, a scratch note) is moved out by `move_strays` and never packed.
BUNDLE_PATHS: Final = tuple(
    re.compile(p)
    for p in (
        r"(?:manifest|adapter|discovery|questions|settings|stage|brief)\.json",
        r"facts\.jsonl",
        r"report\.md",
        r"knowledge/[\w.-]+\.md",
        r"knowledge/l2/[\w.-]+\.(?:md|json)",
        r"checks/[\w.-]+\.(?:json|jsonl)",
        r"checks/screenshots/[\w.-]+\.(?:png|jpe?g|webp)",
    )
)


def in_bundle(rel: str) -> bool:
    """Whether the bundle path `rel` is one a bundle may hold (BUNDLE_PATHS)."""
    return any(p.fullmatch(rel) for p in BUNDLE_PATHS)


def stray_files(bundle: Path) -> list[str]:
    """Regular files under the bundle that are not bundle files (BUNDLE_PATHS)."""
    return [
        rel
        for path in sorted(bundle.rglob("*"))
        if path.is_file()
        and not path.is_symlink()  # a link is refused by bundle_files, never moved
        and (rel := path.relative_to(bundle).as_posix()) not in (TARBALL, SHA_FILE)
        and not in_bundle(rel)
    ]


def move_strays(bundle: Path) -> list[str]:
    """Move every stray file out of the bundle to `$VQ_WORK/left-out/` (without $VQ_WORK it
    stays where it is, never packed) and name it on stderr; empty directories left behind
    go too. Returns the strays."""
    strays = stray_files(bundle)
    work = os.environ.get("VQ_WORK")
    if work:
        for rel in strays:
            dest = Path(work) / "left-out" / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            (bundle / rel).replace(dest)
        for d in sorted((p for p in bundle.rglob("*") if p.is_dir()), reverse=True):
            if not any(d.iterdir()):
                d.rmdir()
    if strays:
        print(
            "finalize: left out of the bundle (not a bundle file): " + ", ".join(strays),
            file=sys.stderr,
        )
    return strays


def bundle_files(bundle: Path) -> list[Path]:
    files: list[Path] = []
    for path in sorted(bundle.rglob("*")):
        rel = path.relative_to(bundle).as_posix()
        if rel in (TARBALL, SHA_FILE):
            continue
        if path.is_file() and not path.is_symlink() and not in_bundle(rel):
            continue  # a stray (move_strays takes it out first)
        if path.is_symlink():
            raise FinalizeError(f"{rel} is a link; the bundle holds regular files only")
        if path.is_dir():
            continue
        if not path.is_file():
            raise FinalizeError(f"{rel} is not a regular file")
        files.append(path)
    total = sum(p.stat().st_size for p in files)
    if total > limits.BUNDLE_MAX_BYTES or len(files) > limits.BUNDLE_MAX_ENTRIES:
        raise FinalizeError(
            f"{len(files)} files, {total} bytes: over {limits.BUNDLE_MAX_ENTRIES} files"
            f" or {limits.BUNDLE_MAX_BYTES} bytes"
        )
    return files


def tarball(bundle: Path) -> bytes:
    """The same bytes for the same tree, on any machine (the runner's format)."""
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for path in bundle_files(bundle):
            info = tarfile.TarInfo(path.relative_to(bundle).as_posix())
            data = path.read_bytes()
            info.size = len(data)
            info.mode = 0o644
            info.mtime = 0
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            tar.addfile(info, io.BytesIO(data))
    out = io.BytesIO()
    with gzip.GzipFile(fileobj=out, mode="wb", mtime=0, filename="") as gz:
        gz.write(raw.getvalue())
    return out.getvalue()


GRANT_KEYS: Final = ("granted_by", "granted_at", "text_version")


def saved_input() -> tuple[bool, Any]:
    """(known, data): the first message as the playbook saved it (`$VQ_WORK/input.json`;
    in a session `~/vq-work/input.json`). known is False when there is none (a local run)."""
    work = os.environ.get("VQ_WORK")
    if not work and not DEFAULT_BUNDLE.is_dir():  # not in a session: no saved input to read
        return False, None
    path = Path(work) if work else Path.home() / "vq-work"
    try:
        return True, json.loads((path / "input.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False, None


def input_languages() -> list[str] | None:
    """The first message's `languages` (the owner's selection, the default first), or
    None when the run has no saved input or the input names none."""
    known, data = saved_input()
    raw: Any = data.get("languages") if known and isinstance(data, dict) else None  # pyright: ignore[reportUnknownMemberType]
    if not isinstance(raw, list):
        return None
    langs = [str(x).strip() for x in raw if isinstance(x, str) and x.strip()]  # pyright: ignore[reportUnknownVariableType]
    return list(dict.fromkeys(langs)) or None


def apply_input_languages(manifest: dict[str, Any]) -> None:
    """manifest.site.languages = the first message's `languages`, exactly (test run
    2026-11-09, fix #15: a grader read a hand-written `["es"]` here while the owner had
    selected es and en, and had English dropped). The run input is the one source; with
    no saved input (a local run) the manifest is left as it is."""
    langs = input_languages()
    site = manifest.get("site")
    if langs is None or not isinstance(site, dict):
        return
    if site.get("languages") != langs:  # pyright: ignore[reportUnknownMemberType]
        print(
            f"finalize: manifest.site.languages set to the run input's {langs}"
            f" (was {site.get('languages')})",  # pyright: ignore[reportUnknownMemberType]
            file=sys.stderr,
        )
    site["languages"] = langs


def write_grader_facts(bundle: Path, manifest: dict[str, Any]) -> None:
    """The facts the grader quotes instead of judging (rubric "Facts computed for you";
    sitekit.grading): `checks/languages.json` (the selected languages, the run input's,
    and whether the shipped stage, the brief and the knowledge cover them) and
    `checks/tool-proofs.json` (each tool proven or not on its current definition, its
    runs and its evidence). Written on the final tree; a warning names a language gap."""
    site: Any = manifest.get("site")
    raw: Any = site.get("languages") if isinstance(site, dict) else None  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
    langs = [str(x) for x in raw] if isinstance(raw, list) else []  # pyright: ignore[reportUnknownVariableType,reportUnknownArgumentType]
    source = "run input" if input_languages() is not None else "manifest.site.languages"
    try:
        pack = compile_pack(bundle)
    except (PackError, OSError, ValueError):
        pack = None
    facts = language_facts(read_bundle_tree(bundle), langs, source=source, pack=pack)
    write_json(bundle / LANGUAGES_FILE, facts)
    for issue in facts["issues"]:
        print(f"finalize: warning: languages: {issue}", file=sys.stderr)
    try:
        adapter = Adapter.model_validate(_read(bundle, "adapter.json"))
    except (OSError, ValueError, ValidationError):
        return
    try:
        test: AdapterTest | None = AdapterTest.model_validate(
            _read(bundle, "checks/adapter-test.json")
        )
    except (OSError, ValueError, ValidationError):
        test = None
    write_json(bundle / TOOL_PROOFS_FILE, tool_proof_facts(adapter, test))


def input_robots_grant() -> tuple[bool, dict[str, Any] | None]:
    """(known, grant): the first message's `reader_override_robots` exactly as given, from
    the input the playbook saved (`saved_input`). known is False when there is no saved
    input (a local run): the manifest is then left as it is. A grant that is not
    {granted_by, granted_at, text_version} is no grant."""
    known, data = saved_input()
    if not known:
        return False, None
    raw: Any = data.get("reader_override_robots") if isinstance(data, dict) else None  # pyright: ignore[reportUnknownMemberType]
    if (
        isinstance(raw, dict)
        and set(raw) == set(GRANT_KEYS)  # pyright: ignore[reportUnknownArgumentType]
        and all(isinstance(raw[k], str) and raw[k].strip() for k in GRANT_KEYS)
    ):
        return True, dict(raw)  # pyright: ignore[reportUnknownArgumentType]
    return True, None


def apply_robots_grant(manifest: dict[str, Any]) -> None:
    """manifest.reader_override_robots = the input's grant, exactly (CURRENT RULES 9); none
    in the input, none in the manifest. A grant the manifest schema refuses is dropped
    (robots.txt was obeyed: probe.py did not use it either)."""
    known, grant = input_robots_grant()
    if not known:
        return
    manifest.pop("reader_override_robots", None)
    if grant is None:
        return
    if manifest_problems({**manifest, "reader_override_robots": grant}):
        print("finalize: warning: reader_override_robots in the input is not a valid grant;"
              " not recorded", file=sys.stderr)  # fmt: skip
        return
    manifest["reader_override_robots"] = grant


#: The bypass scan's findings for this run (the eval's rubric reads them).
BYPASS_FILE: Final = "checks/bypass-scan.json"


def bypass_scan(bundle: Path) -> list[dict[str, str]]:
    """Warn about the session's own script files that can load the site outside the
    wrappers (bypass_scan.py; the eval's guard runs the same scan over the session's
    commands and stops an eval run). The scan covers the work dir ($VQ_WORK), the bundle
    and, in a session, the temp dir; never the skills. The findings go to
    checks/bypass-scan.json and to stderr. A warning, never a refusal: a script can be
    deleted before finalize, so the stop belongs to a gate that sees the commands (the
    eval's guard today; the runner's is an open dependency)."""
    manifest = _json_or_none(bundle / "manifest.json")
    site = manifest.get("site") if isinstance(manifest, dict) else None  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
    origins = site.get("origins") if isinstance(site, dict) else None  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
    hosts = site_hosts([str(o) for o in origins] if isinstance(origins, list) else [])  # pyright: ignore[reportUnknownArgumentType,reportUnknownVariableType]
    work = Path(os.environ.get("VQ_WORK") or Path.home() / "vq-work")
    roots = [work, bundle]
    if DEFAULT_BUNDLE.is_dir():  # in a session: what it wrote to /tmp too
        roots.append(Path(tempfile.gettempdir()))
    skills = [KIT_DIR.parent] + (
        [Path(os.environ["VQ_SKILLS"])] if os.environ.get("VQ_SKILLS") else []
    )
    found = scan_files(script_files(roots, skip=skills), hosts) if hosts else []
    findings = [{"file": str(path), "why": why} for path, why in found]
    write_json(bundle / BYPASS_FILE, {"scanned": [str(r) for r in roots], "findings": findings})
    for f in findings:
        print(
            f"finalize: warning: {f['file']} can load the site outside the wrappers ({f['why']});"
            " every site page goes through pages.py and the test kit",
            file=sys.stderr,
        )
    return findings


def finalize(bundle: Path, *, partial: bool = False) -> dict[str, Any]:
    manifest_path = bundle / "manifest.json"
    if not manifest_path.is_file():
        raise FinalizeError(
            "manifest.json is missing: write it (site, run_id, platform, compiled_at, conflicts) first"
        )
    try:
        manifest = _read(bundle, "manifest.json")
    except ValueError as exc:
        raise FinalizeError(f"manifest.json is not JSON: {exc}") from None
    if not isinstance(manifest, dict):
        raise FinalizeError("manifest.json must be an object")
    manifest: dict[str, Any]
    blocked = is_blocked(bundle)
    if not blocked:
        check_focus_input(bundle)
    move_strays(bundle)
    phase_problems = close_phase_log(bundle, blocked, stop_early=partial)
    write_phase_log_warning(bundle, phase_problems)
    if (at := compiled_at(bundle)) is not None:
        manifest["compiled_at"] = at
    write_rate_limited(bundle)
    rate_limited = bool(rate_limited_origins(bundle))
    if not blocked:
        hold_flaky_tools(bundle)
        drop_unproven_reveals(bundle)
        prune_orphan_components(bundle)
        prune_adapter_test(bundle)
        prune_tool_rows(bundle)
        settle_adapter_status(bundle)
        write_kit_failures(bundle)
        write_held_tools(bundle)
        write_removed_after_passing(bundle)
        write_removed_untested(bundle)
        write_actions(bundle)
        write_background_requests(bundle)
        write_site_tools(bundle)
        write_focus(bundle)
        write_settings(bundle)
        write_calls_to_action(bundle)
        hold_stage_moves(bundle)
        write_stage_moves(bundle)
    write_counts(bundle)  # after the prunes: the counts are the shipped files'
    write_json(bundle / COUNTS_FILE, counts_facts(bundle))
    apply_robots_grant(manifest)
    apply_input_languages(manifest)

    bypass_scan(bundle)
    if not blocked:
        rerun_static_checks(bundle)
    manifest.setdefault("conflicts", [])
    manifest.setdefault("network", {"blocked_hosts": []})
    write_blocked_hosts(bundle, manifest)
    manifest.setdefault("cost", {"list_cost_cents": None})
    manifest["coverage"] = _no_coverage() if blocked else coverage_block(bundle)
    if blocked:
        checks = {n: _entry("skipped", notes="the site is blocked") for n in CHECK_NAMES}
    else:
        checks = {n: check_entry(bundle, n) for n in CHECK_NAMES}
        checks["validate"] = _entry("skipped", notes="runs after the manifest is filled")
    manifest["checks"] = checks
    manifest["status"] = "blocked" if blocked else "partial"
    write_manifest(bundle, manifest)

    # Validate the final tree, with this manifest, and record it.
    report = validate(bundle)
    write_text(bundle / REPORT_FILES["validate"], render_check_report(report))
    if not blocked:
        checks["validate"] = report.manifest_entry().model_dump(mode="json", exclude_none=True)
        unwired = forms_unwired(report)
        held = partial or rate_limited or bool(unwired)
        manifest["status"] = "partial" if held else status_of(checks, blocked)
        write_manifest(bundle, manifest)
        if (problem := pack_problem(bundle)) is not None:
            v = checks["validate"]
            checks["validate"] = _entry("fail", v["passed"], v["failed"] + 1, problem)
            manifest["status"] = "partial"
            write_manifest(bundle, manifest)
    elif report.status == "fail":
        # A blocked bundle still needs its three files right.
        checks["validate"] = report.manifest_entry().model_dump(mode="json", exclude_none=True)
        write_manifest(bundle, manifest)
    if not blocked:
        write_grader_facts(bundle, manifest)

    data = tarball(bundle)
    (bundle / TARBALL).write_bytes(data)
    digest = hashlib.sha256(data).hexdigest()
    write_text(bundle / SHA_FILE, f"{digest}  {TARBALL}\n")
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    bundle_arg(parser)
    parser.add_argument(
        "--partial",
        action="store_true",
        help="stop early: start P8 from the open phase (the rest skipped), status partial",
    )
    args = parser.parse_args(argv)
    bundle: Path = args.bundle
    try:
        manifest = finalize(bundle, partial=args.partial)
    except FinalizeError as exc:
        print(f"finalize: {exc}", file=sys.stderr)
        return 1
    checks = manifest["checks"]
    summary = ", ".join(f"{n} {checks[n]['status']}" for n in CHECK_NAMES)
    print(f"finalize: status {manifest['status']} ({summary}); wrote {TARBALL} and {SHA_FILE}")
    for line in validate_forms_unwired(bundle):
        print(f"finalize: partial, form behind a next step not wired: {line}", file=sys.stderr)
    for line in rate_limited_lines(bundle):
        # RAISE (CURRENT RULES 20): the console's report.md block says it too.
        print(f"finalize: {line}")
    if manifest["status"] != "blocked":
        for e in removed_after_passing_entries(bundle):
            print(
                f"finalize: removed after passing: {e['id']} passed in {e['passed_in']} and is"
                " not shipped (report.md ### Removed after passing; rubric R17)",
                file=sys.stderr,
            )
        for e in removed_untested_entries(bundle):
            print(
                f"finalize: removed untested: {e['id']} was drafted and is not shipped"
                " without its kit runs (report.md ### Removed untested; rubric R17)",
                file=sys.stderr,
            )
        counts: Any = _json_or_none(bundle / COUNTS_FILE)
        reading: Any = counts.get("reading") if isinstance(counts, dict) else None  # pyright: ignore[reportUnknownMemberType]
        unread: Any = reading.get("unread_one_off_pages") if isinstance(reading, dict) else None  # pyright: ignore[reportUnknownMemberType]
        if isinstance(unread, list) and unread:
            unread = [str(u) for u in unread]  # pyright: ignore[reportUnknownVariableType]
            print(
                f"finalize: {len(unread)} one-off page(s) never read (checks/counts.json"
                " reading; rubric R4): " + ", ".join(unread[:10]),
                file=sys.stderr,
            )
    for n in CHECK_NAMES:
        if checks[n]["status"] == "fail":
            print(f"  {n}: {checks[n].get('notes', 'see checks/')}", file=sys.stderr)
    print(json.dumps(manifest["coverage"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
