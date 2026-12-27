"""P7 check 1: the bundle's files, shapes and sizes (spec §4.2.6, §5.1) -> checks/validate.json.

    python validate_bundle.py [BUNDLE]          # default /mnt/session/outputs

The rules are sitekit's (`sitekit.validate.validate_bundle`): every §5.1 file
present (fewer for a blocked bundle), each JSON document against its schema with
formats asserted (`validate_json`) and its model, each `facts.jsonl` line, the
size limits (bundle, L1, each L2 file, L2 topic count, screenshots), the L2 menu
against its files, `questions.json`'s targets, and L1's `<!-- conflict:<id> -->`
markers against `manifest.conflicts` (`check_conflict_markers`), the site tools'
proofs, and the knowledge safety rules the control plane re-checks (U0-5, moved here
from the kit): knowledge that speaks to the assistant (`instructions_in_knowledge`), a
fact whose only source is an item page (`fact_from_item_page`), and a link in knowledge
to a host that is not the site's, a warning (`foreign_link_in_knowledge`).

Knowledge depth (spec §1.6) is a warning, `knowledge_too_shallow`, when both
hold: more than DEPTH_MIN_PAGES (200) pages were inventoried and fewer than
DEPTH_MIN_L2_PCT (10 %) of the questions route to L2 (`answered_by:
["l2/<topic>"]` or `follow_up_in`), however many L2 topics exist (one trivial
topic does not make a large site deep). A site that large almost always has
topics whose questions go past one L1 line (sizing and fit, materials and care,
shipping and returns detail, warranty, ...); the knowledge writer's "Depth"
procedure says which. Pages inventoried is the largest of: every
`pages_inventoried` in `checks/phase-log.jsonl` (probe.py records its own
sitemap count on the P2 end line; P3's end line carries the agent's); with none
the rule is skipped.

More rules are the kit's:

- `study_file_missing` (error, rubric R1): no `brief.json` (the site brief) or no
  `stage.json` (the Stage Spec). Not for a blocked bundle; a targeted refresh needs only
  those the previous version had.
- `report_blocked_hosts` (error): report.md says no host was blocked while
  `manifest.network.blocked_hosts` lists some. finalize.py writes the report's blocked-hosts
  block from the manifest; a hand-written line must not contradict it.
- `adapter_test_side_file` (error): a second adapter report under `checks/`
  (`adapter-test-run2.json`, a copy); every adapter run merges into
  `checks/adapter-test.json`.
- `report_action_contradiction` (error): a hand-written report.md statement contradicts
  checks/adapter-test.json, from which finalize.py writes the `### Action results` and
  `### Site tools` blocks: an action called both failed and not tried, a
  not-testable (robots.txt) action called failed, a passing action with no failed row
  called failed, a tried action called not tried, an `actions_passed` / `actions_failed`
  number that is not the summary's, a summary with actions_failed 0 while an action failed
  on every row, or a `### Action results` section written by hand.
- `kit_failure_shipped` (error, J3): an action or a site tool whose test-kit try failed
  still ships (no passing try among the rows made on the shipped adapter.json). Fix it
  and rerun the kit until it passes, or remove it and name it under Known weaknesses
  (finalize.py writes them into a `### Failed kit tests` block). A row the test kit itself
  could not run (a kit error: kit_common.is_kit_error_row, e.g. "the test kit could not run
  it: ... browser has been closed") is "not run", never this error, and never a reason to
  remove anything; a site-side failure (target_not_found, refused_target, no page view, a
  wrong page) still is.
- `background_not_seen` (error, W7): a page type's `background_requests` entry (method,
  host, path) that no kit idle baseline of that page type saw (`baseline` in
  checks/kit-background-requests.json). The executor's tripwire ignores what the entry
  names, so only what the kit saw the page send on its own may be one: the kit writes them
  (run_adapter_checks.mjs), never a hand. Remove it, or rerun the kit so a baseline sees it.
- `settings_explorer_keys` (error, LIFECYCLE v2 Part 4): the optional `settings.json` (sitekit
  validates it against the existing SiteSettings) holds only the explorer's keys:
  sitekit's EXPLORER_SETTINGS_KEYS (assistant_name, colours, position and greeting);
  never avatar, assist, show_on, hours, human_contact or any voice key (the languages
  are the customer's, the voice the character's).
- `settings_contrast` (error): its colours read: text on the background at least 4.5:1, the
  accent against the background at least 3:1 (a colour left out is the widget's own).
- `focus_run_scope` (error, LIFECYCLE v2 Part 3): in a targeted refresh (`checks/focus.json`)
  the knowledge carried from the previous version (knowledge/, facts.jsonl, questions.json)
  ships byte for byte as carried; only the focused actions are re-checked.
- `page_map_item_page` (error or warning): a page-map entry on an item page (a path a page
  type of kind `item` matches, an item sample, or a path directly under a listing sample, a
  `listings` entry or a probe hub in `$VQ_WORK/probe/inventory.json` that no listing page
  type matches). A collection's entry opens the page that lists it, never one of its items:
  a `listings` entry there is an error, and so is a `pages` entry whose label names the
  collection (a label word is the parent path's, none the page's own); any other `pages`
  entry there is a warning (keep it only when its label names that one item). A study-time
  rule: sitekit's lint, which also judges published bundles, is unchanged.
- `read_live_without_read` (error, P1.6 d): a knowledge line (L1, an L2 topic) says a
  value is read live while nothing it names has a live read (`reads.item`, `reads.listing`
  with its grid, `reads.cart`): a page type named by its id or label words, or a `pages` /
  `listings` entry named by its label, through the page types matching its path. A line
  naming a page the adapter does not know fails; one naming no page at all passes while
  some page type reads live. A plain page gives the voice agent its title and path only:
  say where the value is shown without "read live", or add the read. Skipped before
  adapter.json.
- `promise_without_tool` (error, rubric R4 and R17): a knowledge line (L1, an L2 topic)
  says the assistant fills, sends, books, adds to the cart or applies a code ("the
  assistant can fill the form", "el asistente puede ayudar a llenar el formulario") while
  no proven tool of that template (`fill_form`, `submit_form`, `run_booking`,
  `add_to_cart`, `apply_coupon`; sitekit's `proven_tool_ids`) works on a page type of a
  page the line names (a page-map label, through the first page type matching its path,
  or a page type's id or label), or on any page when it names none. Add and prove the
  tool, or say what the visitor does there. Skipped before adapter.json.
- `next_step_form_unwired` (warning, rubric R21; decisions 2026-11-11 "The study wires every
  form behind a next step"): a form on a page a `brief.json` intent's next step lands on (its
  `page`, its goal's `page`, on the site's own host) has no proven `fill_form` tool that works
  on that page's page type and names that form's component (by id or root), or that page was
  never inspected for forms. The forms and the inspected pages are `checks/forms.json`, which
  the playbook's `components.py inventory` writes; with no such file, a study that rendered
  pages in P3 (`checks/pages.jsonl`) never inspected any next step's page, and a bundle made
  without the playbook's P3 (an older bundle, a fixture) is not judged. A form on one page of
  a shared page type is wired by a fill scoped with `when.requires` on its own component. A
  submit is not asked for (consent is the visitor's). Skipped for a blocked bundle and a
  targeted refresh. A warning, not an error: an error fails validate, and a failed validate
  makes the control plane store the version `invalid` (`compile_pack` refuses it), never
  served. Instead `finalize.py` makes the version `partial`, and the control plane lists it as
  one `forms_unwired` failure the reviewer must confirm to publish anyway, each form and page
  named by its message's first clause (before "; ").
- `guarded_wording_language` (error, rubric R20): a guarded tool's title and description are
  sitekit's pair in another language than the site's default (`manifest.site.languages`,
  else `brief.json` `languages`); a form tool's title may name its form
  (`tools.named_guarded_title`), so no form tool is ever dropped for its title.
- `duplicate_tool_title` (error): two shipped tools share a title.
- `listing_read_missing` (warning, P1.6 b): a page type that shows cards (kind `listing`
  or a `listing_grid` component) has no listing row read (`reads.listing` naming a grid
  with `rows`).
- `navigation_reloads` (warning): adapter.json's `navigation.router` is `full_load` while
  the routing probe (`pages.py routing`, checks/routing.json) found routing in the page
  (`in_app_routing`): every page move would reload the page, which drops a move's answer
  and the voice's place. Set the router the probe names, or say in report.md why not.
  `routing_not_probed` (warning): adapter.json has no routing probe behind it (no
  checks/routing.json).
- `calls_to_action_missing` (warning, P1.6 e): no fact has topic `call_to_action` (the
  site's calls to action: label, page, what happens next; finalize.py writes them into
  report.md's `### Calls to action`).
- `goal_not_recorded` (error, 6.5): an adapter.json goal whose label no `call_to_action`
  fact's statement or quote holds: goals come from the site, never from the study.
- `goals_missing` (warning, 6.5): facts record calls to action and adapter.json has no
  `goals`; `goal_without_page` (warning): a goal names no page-map `page`, unless its
  `next_step` says it is on every page (a site-wide control that opens something off the
  site has no page of its own). Lint judges the rest of a goal (`checks/lint.json`).
- `next_step_wording` (warning; an English-only heuristic, run only when the bundle's
  language is English: `manifest.site.languages` absent or English first): the voice agent
  says a goal's `next_step` and the knowledge's how-to bullets (`- Next steps:`,
  `- How do I ...:`) almost as written, so each says what exists: one that describes by
  contrast ("not through", "not via", "not a form on the site", "rather than", "instead
  of"; "not on the site" is fine) is warned, and so is a goal's `next_step` or a
  `Next steps` bullet that names no place on the page (the top bar or navbar, the footer,
  the main area, a section, the hero, a corner, every page). Knowledge written in another
  language is not checked.
- `l2_without_l1_summary` (warning): an L2 topic (`knowledge/l2/topics.json`) no L1 line
  sums up and points to (`Details: l2 <topic-id>.`). L1 carries the short answer, two or
  three key facts of each main offering, so a "tell me about it" question needs no read;
  L2 keeps the detail.
- `stage_move_tool_gone` (warning, P1.6 f): the stage.json moves whose tool no longer
  ships, every one by name and the tool it needs (sitekit's `stage_tool_missing` errors
  would store the version invalid: finalize.py moves each one verbatim to
  `checks/held-stage-moves.json`, never edited or dropped); `stage_move_held` (warning)
  names the moves held there, which report.md lists for the owner.
- `l2_word_count` (warning): each L2 file's BODY has 600-900 words (sitekit's
  L2_MIN_WORDS / L2_MAX_WORDS), counting neither the title line (`# ...`) nor the
  `Answers:` line; a word is a run of text with a letter or digit in it (Markdown marks such
  as `##` and `-` are not words). The counted numbers are in `notes` for every file
  (`L2 body words: <topic> <n>, ...`) and in the warning for a file outside the range.

Exit 0 when there are no errors, 1 otherwise (2 when sitekit is not installed).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Final
from urllib.parse import urlsplit

# The skill directory is uploaded as is: never leave __pycache__ in it.
sys.dont_write_bytecode = True

from kit_common import (  # noqa: E402
    FOCUS_FILE,
    FOCUS_FROZEN_FILES,
    FOCUS_FROZEN_PREFIXES,
    NOT_TESTABLE_ROBOTS,
    SETTINGS_FILE,
    action_outcomes,
    bundle_arg,
    focus_record,
    is_blocked,
    kit_failures,
    require_sitekit,
    settings_contrast_problems,
    settings_key_problems,
    write_text,
)

require_sitekit()

from sitekit import limits  # noqa: E402
from sitekit.checks import CheckIssue, ValidateCheck, render_check_report  # noqa: E402
from sitekit.validate import VALIDATE_RULES, validate_bundle, visible  # noqa: E402

DEPTH_RULE: Final = "knowledge_too_shallow"
#: The depth warning needs more than this many inventoried pages ...
DEPTH_MIN_PAGES: Final = 200
#: ... no L2 topic, and fewer than this share of questions routed to L2.
DEPTH_MIN_L2_PCT: Final = 10.0


def _load(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return None


def pages_inventoried(bundle: Path) -> int | None:
    """The largest of the phase log's `pages_inventoried` (probe.py's own count and the
    agent's); None when there is none."""
    counts: list[int] = []
    try:
        log = (bundle / "checks" / "phase-log.jsonl").read_text(encoding="utf-8")
    except OSError:
        log = ""
    for line in log.splitlines():
        try:
            row: Any = json.loads(line)
        except ValueError:
            continue
        value: Any = row.get("pages_inventoried") if isinstance(row, dict) else None  # pyright: ignore[reportUnknownMemberType]
        if isinstance(value, int) and not isinstance(value, bool):
            counts.append(value)
    return max(counts) if counts else None


def depth_issues(bundle: Path, l2_topics: int) -> list[CheckIssue]:
    """A large site whose knowledge is L1 only (spec §1.6: L2 where questions go deeper)."""
    pages = pages_inventoried(bundle)
    if pages is None or pages <= DEPTH_MIN_PAGES:
        return []
    data: Any = _load(bundle / "questions.json")
    questions: Any = data.get("questions") if isinstance(data, dict) else None  # pyright: ignore[reportUnknownMemberType]
    if not isinstance(questions, list) or not questions:
        return []
    routed = 0
    for q in questions:  # pyright: ignore[reportUnknownVariableType]
        if not isinstance(q, dict):
            continue
        targets: Any = q.get("answered_by")  # pyright: ignore[reportUnknownMemberType]
        to_l2 = isinstance(targets, list) and any(
            isinstance(t, str) and t.startswith("l2/")
            for t in targets  # pyright: ignore[reportUnknownVariableType]
        )
        if to_l2 or q.get("follow_up_in"):  # pyright: ignore[reportUnknownMemberType]
            routed += 1
    pct = 100 * routed / len(questions)  # pyright: ignore[reportUnknownArgumentType]
    if pct >= DEPTH_MIN_L2_PCT:
        return []
    return [
        CheckIssue(
            code=DEPTH_RULE,
            severity="warning",
            path="knowledge/l2/topics.json",
            message=(
                f"{pages} pages inventoried, {l2_topics} L2 topics and {pct:.1f} % of questions"
                f" routed to L2 (below {DEPTH_MIN_L2_PCT:g} %): a site this size needs L2 topics"
                " where questions go deeper (sizing and fit, materials and care, shipping and"
                " returns detail, warranty, ...). Follow the knowledge writer's Depth procedure"
            ),
        )
    ]


# ─── F3: the report never contradicts manifest.network.blocked_hosts ──────────

REPORT_HOSTS_RULE: Final = "report_blocked_hosts"
#: finalize.py's own block (from the manifest) is not read for this rule.
_VQ_BLOCKS: Final = re.compile(r"<!-- vq:[a-z-]+ .*?<!-- /vq:[a-z-]+ -->", re.S)
NO_BLOCKED_CLAIM: Final = re.compile(
    r"\bno\s+(?:third[- ]party\s+|site\s+)?(?:blocked\s+hosts?|hosts?\s+(?:were\s+|was\s+|are\s+)?blocked)"
    r"|\bblocked\s+hosts?\s*[:=]\s*(?:none|0)\b"
    r"|\bnothing\s+(?:was\s+)?blocked\b"
    r"|\bnone\s+of\s+the\s+hosts\b"
    r"|\ball\s+(?:the\s+)?hosts?\s+(?:were\s+|was\s+|are\s+)?reach(?:able|ed)\b"
    r"|\bno\s+hosts?\s+(?:were\s+|was\s+)?(?:blocked|unreachable)\b",
    re.IGNORECASE,
)
#: A `### Blocked hosts` heading of the agent's own (finalize's is followed by its block).
_HAND_HOSTS_HEADING: Final = re.compile(
    r"^### Blocked hosts[ \t]*$(?!\n+<!-- vq:blocked-hosts)", re.M
)


def manifest_blocked_hosts(bundle: Path) -> list[str]:
    data: Any = _load(bundle / "manifest.json")
    network: Any = data.get("network") if isinstance(data, dict) else None  # pyright: ignore[reportUnknownMemberType]
    hosts: Any = network.get("blocked_hosts") if isinstance(network, dict) else None  # pyright: ignore[reportUnknownMemberType]
    return [str(h) for h in hosts] if isinstance(hosts, list) else []  # pyright: ignore[reportUnknownVariableType,reportUnknownArgumentType]


def report_hosts_issues(bundle: Path) -> list[CheckIssue]:
    blocked = manifest_blocked_hosts(bundle)
    path = bundle / "report.md"
    if not blocked or not path.is_file():
        return []
    raw = path.read_text(encoding="utf-8")
    issues: list[CheckIssue] = []
    for m in _HAND_HOSTS_HEADING.finditer(raw):
        issues.append(
            CheckIssue(
                code=REPORT_HOSTS_RULE,
                severity="error",
                path=f"report.md:{raw.count(chr(10), 0, m.start()) + 1}",
                message=(
                    "a `### Blocked hosts` section written by hand: delete it; finalize.py"
                    " writes that section from manifest.network.blocked_hosts"
                    f" ({len(blocked)} listed)"
                ),
            )
        )
    text = _VQ_BLOCKS.sub(" ", raw)
    for n, line in enumerate(text.splitlines(), start=1):
        if m := NO_BLOCKED_CLAIM.search(line):
            issues.append(
                CheckIssue(
                    code=REPORT_HOSTS_RULE,
                    severity="error",
                    path=f"report.md:{n}",
                    message=(
                        f"{m.group(0)!r} contradicts manifest.network.blocked_hosts"
                        f" ({len(blocked)}: {', '.join(blocked[:4])}{', ...' if len(blocked) > 4 else ''})."
                        " Delete the line: finalize.py writes the blocked hosts into"
                        " `## Known weaknesses` from the manifest"
                    )[:500],
                )
            )
    return issues


# ─── F5: L2 length counts the body ────────────────────────────────────────────

L2_WORDS_RULE: Final = "l2_word_count"
_WORD: Final = re.compile(r"\S*[^\W_]\S*")  # a run of text with a letter or digit in it


def l2_body_words(text: str) -> int:
    """Words in an L2 file's body: neither the `Answers:` line nor the title (`# ...`)."""
    body: list[str] = []
    answers_seen = title_seen = False
    for line in text.splitlines():
        stripped = line.strip()
        if not answers_seen and stripped.startswith("Answers:"):
            answers_seen = True
            continue
        if not title_seen and stripped.startswith("# "):
            title_seen = True
            continue
        body.append(line)
    return len(_WORD.findall(visible("\n".join(body))))


def l2_word_counts(bundle: Path) -> dict[str, int]:
    return {
        p.stem: l2_body_words(p.read_text(encoding="utf-8"))
        for p in sorted((bundle / "knowledge" / "l2").glob("*.md"))
        if p.is_file()
    }


def l2_word_issues(counts: dict[str, int]) -> list[CheckIssue]:
    lo, hi = limits.L2_MIN_WORDS, limits.L2_MAX_WORDS
    return [
        CheckIssue(
            code=L2_WORDS_RULE,
            severity="warning",
            path=f"knowledge/l2/{topic}.md",
            message=(
                f"{n} words in the body (the title and the Answers line not counted);"
                f" an L2 topic has {lo}-{hi}"
            ),
        )
        for topic, n in counts.items()
        if not lo <= n <= hi
    ]


# ─── F1: one adapter report, never a side file ───────────────────────────────

SIDE_FILE_RULE: Final = "adapter_test_side_file"


def side_file_issues(bundle: Path) -> list[CheckIssue]:
    """A second adapter report (`checks/adapter-test-run2.json`, a copy): the test kit merges
    every run into `checks/adapter-test.json`, the one file the grader reads."""
    return [
        CheckIssue(
            code=SIDE_FILE_RULE,
            severity="error",
            path=p.relative_to(bundle).as_posix(),
            message=(
                "a second adapter report: every run_adapter_checks.mjs run merges into"
                " checks/adapter-test.json (rows keep their run). Delete this file"
            ),
        )
        for p in sorted((bundle / "checks").glob("adapter-test*"))
        if p.name != "adapter-test.json"
    ]


# ─── H3: report.md's action statements against checks/adapter-test.json ───────

REPORT_ACTIONS_RULE: Final = "report_action_contradiction"
_FAIL_CLAIM: Final = re.compile(r"\bfail(?:s|ed|ing)?\b", re.I)
_NEGATED_FAIL: Final = re.compile(r"\b(?:not|never|nor|no)\s+(?:a\s+)?fail", re.I)
_UNTRIED_CLAIM: Final = re.compile(
    r"\bnot\s+(?:tried|testable|tested|exercised|run)\b|\buntested\b|\buntestable\b", re.I
)
_COUNT_CLAIM: Final = re.compile(r"\bactions_(passed|failed)\b\W{0,6}(\d+)")
_HAND_ACTIONS_HEADING: Final = re.compile(r"^### Action results[ \t]*$(?!\n+<!-- vq:actions)", re.M)


def _statements(text: str) -> list[tuple[int, str]]:
    """report.md as statements: a paragraph, a list item or a table row each, with its first
    line number (a wrapped list item is one statement)."""
    out: list[tuple[int, str]] = []
    cur: list[str] = []
    start = 0
    for n, line in enumerate(text.splitlines(), start=1):
        new = not line.strip() or re.match(r"\s*(?:[-*+]\s|\d+[.)]\s|\||#)", line)
        if new and cur:
            out.append((start, " ".join(cur)))
            cur = []
        if line.strip():
            if not cur:
                start = n
            cur.append(line.strip())
            if line.lstrip().startswith(("|", "#")):
                out.append((start, " ".join(cur)))
                cur = []
    if cur:
        out.append((start, " ".join(cur)))
    return out


def report_action_issues(bundle: Path) -> list[CheckIssue]:
    """Hand-written report.md statements that contradict checks/adapter-test.json (finalize
    writes the `### Action results` and `### Site tools` blocks from it; a shop
    eval run's report (2026-10-14) called `open_cart` both "fail" and "not tried", next to actions_failed 0).
    Errors: a statement naming one declared action (in backticks) that calls it both failed and
    not tried; one that calls a not-testable (robots.txt) action failed, or a passing action
    with no failed row failed; one that calls an action that was tried and has no robots row
    not tried; an `actions_passed N` / `actions_failed N` that is not the summary's; a summary
    that counts no failure while an action failed; a `### Action results` section by hand."""
    path = bundle / "report.md"
    test: Any = _load(bundle / "checks" / "adapter-test.json")
    adapter: Any = _load(bundle / "adapter.json")
    if not path.is_file() or not isinstance(test, dict) or not isinstance(adapter, dict):
        return []
    outcomes = {o["action"]: o for o in action_outcomes(adapter, test)}
    summary: Any = test.get("summary") or {}  # pyright: ignore[reportUnknownMemberType]
    raw = path.read_text(encoding="utf-8")
    issues: list[CheckIssue] = []

    def issue(where: str, message: str) -> None:
        issues.append(
            CheckIssue(
                code=REPORT_ACTIONS_RULE, severity="error", path=where, message=message[:500]
            )
        )

    failed = [a for a, o in outcomes.items() if o["outcome"] == "fail"]
    if isinstance(summary, dict) and summary.get("actions_failed") == 0 and failed:  # pyright: ignore[reportUnknownMemberType]
        issue("checks/adapter-test.json", f"summary.actions_failed is 0 while {', '.join(failed)}"
              " failed on every row tried: rerun run_adapter_checks.mjs, never edit its report")  # fmt: skip
    for m in _HAND_ACTIONS_HEADING.finditer(raw):
        issue(f"report.md:{raw.count(chr(10), 0, m.start()) + 1}",
              "a `### Action results` section written by hand: delete it; finalize.py writes it"
              " from checks/adapter-test.json")  # fmt: skip
    # Line numbers stay those of report.md: each generated block becomes as many empty lines.
    text = _VQ_BLOCKS.sub(lambda m: "\n" * m.group(0).count("\n"), raw)
    for n, stmt in _statements(text):
        where = f"report.md:{n}"
        for m in _COUNT_CLAIM.finditer(stmt):
            key, value = f"actions_{m.group(1)}", int(m.group(2))
            if isinstance(summary, dict) and summary.get(key) != value:  # pyright: ignore[reportUnknownMemberType]
                issue(where, f"says {key} {value}; checks/adapter-test.json's summary has"
                      f" {summary.get(key)}")  # fmt: skip  # pyright: ignore[reportUnknownMemberType]
        named = [a for a in outcomes if f"`{a}`" in stmt]
        if len(named) != 1:
            continue  # several actions in one statement: which claim is whose is unclear
        o = outcomes[named[0]]
        says_fail = bool(_FAIL_CLAIM.search(stmt)) and not _NEGATED_FAIL.search(stmt)
        says_untried = bool(_UNTRIED_CLAIM.search(stmt))
        truth = "not testable (robots.txt)" if o["outcome"] == NOT_TESTABLE_ROBOTS else o["outcome"]
        why = None
        if says_fail and says_untried:
            why = "calls it both failed and not tried"
        elif says_fail and o["outcome"] == NOT_TESTABLE_ROBOTS:
            why = "calls it failed"
        elif says_fail and o["outcome"] == "pass" and o["failed"] == 0:
            why = "calls it failed though no row of it failed"
        elif says_untried and o["outcome"] in ("pass", "fail") and o["not_testable"] == 0:
            why = "calls it not tried though it was tried"
        if why:
            issue(where, f"`{named[0]}`: {why}; checks/adapter-test.json has it {truth}"
                  f" ({o['passed']} passed, {o['failed']} failed, {o['not_testable']} not testable"
                  " rows). Fix or delete the statement: finalize.py writes the action results")  # fmt: skip
    return issues


# The error rules this script adds to sitekit's (each counts once in passed / failed).
# ─── J3: what the test kit showed failing does not ship ───────────────────────

KIT_FAILURE_RULE: Final = "kit_failure_shipped"


def kit_failure_issues(bundle: Path) -> list[CheckIssue]:
    """An action or a site tool whose test-kit try failed and that the bundle still ships
    (kit_common.kit_failures; a kit error is not run, never shipped as a failure): fix it
    and rerun the kit until it passes, or remove it from adapter.json and name it under `## Known weaknesses` (finalize.py writes the `### Failed kit tests` block)."""
    if is_blocked(bundle):
        return []
    return [
        CheckIssue(
            code=KIT_FAILURE_RULE,
            severity="error",
            path="adapter.json",
            message=(
                f"{f['what']}: the test kit's try failed ({f['detail'] or 'no detail'}) and it"
                " still ships: fix it and rerun run_adapter_checks.mjs until it passes, or remove"
                " it from adapter.json and name it under Known weaknesses (only proven tools"
                " ship)"
            )[:500],
        )
        for f in kit_failures(bundle)
        if f["shipped"]
    ]


# ─── LIFECYCLE v2 Part 4: settings.json holds the explorer's keys only ─────────

SETTINGS_KEYS_RULE: Final = "settings_explorer_keys"
SETTINGS_CONTRAST_RULE: Final = "settings_contrast"


def settings_issues(bundle: Path) -> list[CheckIssue]:
    """settings.json (optional; sitekit validates it against SiteSettings when present):
    only the explorer's keys (`settings_explorer_keys`: sitekit's EXPLORER_SETTINGS_KEYS;
    never avatar, assist, show_on, hours, human_contact or a voice key), and colours that read (`settings_contrast`: text
    on the background at least 4.5:1, the accent against it at least 3:1)."""
    path = bundle / SETTINGS_FILE
    if not path.is_file():
        return []
    doc = _load(path)
    if doc is None:
        return []  # not JSON: sitekit's schema check reports it
    return [
        *(CheckIssue(code=SETTINGS_KEYS_RULE, severity="error", path=SETTINGS_FILE,
                     message=m[:500]) for m in settings_key_problems(doc)),
        *(CheckIssue(code=SETTINGS_CONTRAST_RULE, severity="error", path=SETTINGS_FILE,
                     message=m[:500]) for m in settings_contrast_problems(doc)),
    ]  # fmt: skip


# ─── LIFECYCLE v2 Part 3: a targeted refresh reuses the knowledge as it was ────

FOCUS_SCOPE_RULE: Final = "focus_run_scope"


def focus_scope_issues(bundle: Path) -> list[CheckIssue]:
    """In a targeted refresh (checks/focus.json, written by the playbook's focus.py) the
    knowledge carried from the previous version (knowledge/, facts.jsonl, questions.json)
    ships exactly as it was carried: the run re-checks only the focused actions."""
    record = focus_record(bundle)
    if record is None:
        return []
    carried: Any = record.get("carried_files") or {}
    if not isinstance(carried, dict):
        return []
    import hashlib

    issues: list[CheckIssue] = []
    for rel, digest in sorted(carried.items()):  # pyright: ignore[reportUnknownVariableType,reportUnknownArgumentType]
        rel = str(rel)  # pyright: ignore[reportUnknownArgumentType]
        if not (rel in FOCUS_FROZEN_FILES or rel.startswith(FOCUS_FROZEN_PREFIXES)):
            continue
        f = bundle / rel
        now = hashlib.sha256(f.read_bytes()).hexdigest() if f.is_file() else None
        if now != digest:
            issues.append(
                CheckIssue(
                    code=FOCUS_SCOPE_RULE,
                    severity="error",
                    path=rel,
                    message=(
                        f"{rel} was {'removed' if now is None else 'changed'} in a targeted"
                        f" refresh ({FOCUS_FILE}): it re-checks only the focused actions and"
                        " ships the previous version's knowledge as it was carried. Restore"
                        " it (focus.py carry copied it from the previous version)"
                    ),
                )
            )
    return issues


STUDY_FILES_RULE: Final = "study_file_missing"
#: The files every study writes beside sitekit's (rubric R1): the site brief and the Stage
#: Spec. sitekit's own list leaves them out, as a published bundle may predate them.
STUDY_FILES: Final = (limits.BRIEF_FILE, limits.SCENE_FILE)


def study_file_issues(bundle: Path) -> list[CheckIssue]:
    """Rubric R1: `brief.json` and `stage.json` exist. Not for a blocked bundle; in a
    targeted refresh (checks/focus.json) only those the previous version had (its
    `carried_files`)."""
    if is_blocked(bundle):
        return []
    record = focus_record(bundle)
    carried: Any = record.get("carried_files") if record is not None else None
    wanted = (
        [f for f in STUDY_FILES if isinstance(carried, dict) and f in carried]
        if record is not None
        else list(STUDY_FILES)
    )
    return [
        CheckIssue(
            code=STUDY_FILES_RULE,
            severity="error",
            path=name,
            message=(
                f"{name} is missing: every study writes "
                + (
                    "the site brief (what the site is for, who visits, each intent and its"
                    " next step, the persona, where prices are shown)"
                    if name == limits.BRIEF_FILE
                    else "the Stage Spec, with claims in every site language"
                )
                + " (rubric R1)"
            ),
        )
        for name in wanted
        if not (bundle / name).is_file()
    ]


BACKGROUND_RULE: Final = "background_not_seen"
#: The test kit's W7 log (run_adapter_checks.mjs BACKGROUND_FILE, under checks/).
BACKGROUND_LOG: Final = "checks/kit-background-requests.json"


def _pattern_key(p: Any) -> tuple[str, str, str] | None:
    if not isinstance(p, dict) or not {"method", "host", "path"} <= p.keys():  # pyright: ignore[reportUnknownMemberType]
        return None
    return (str(p["method"]).upper(), str(p["host"]).lower(), str(p["path"]))  # pyright: ignore[reportUnknownArgumentType]


def background_issues(bundle: Path) -> list[CheckIssue]:
    """Every page type's `background_requests` entry was seen by a kit idle baseline of
    that page type (checks/kit-background-requests.json, the runs it keeps)."""
    adapter = _load(bundle / "adapter.json")
    if not isinstance(adapter, dict):
        return []
    log = _load(bundle / BACKGROUND_LOG)
    seen: set[tuple[str, str, str, str]] = set()
    for run in (log.get("runs") if isinstance(log, dict) else None) or []:  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
        for proof in (run.get("proofs") if isinstance(run, dict) else None) or []:  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
            if not isinstance(proof, dict):
                continue
            for p in proof.get("baseline") or []:  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
                if (k := _pattern_key(p)) is not None:
                    seen.add((str(proof.get("page_type")), *k))  # pyright: ignore[reportUnknownMemberType, reportUnknownArgumentType]
    issues: list[CheckIssue] = []
    for i, pt in enumerate(adapter.get("page_types") or []):  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType, reportUnknownArgumentType]
        if not isinstance(pt, dict):
            continue
        for j, p in enumerate(pt.get("background_requests") or []):  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType, reportUnknownArgumentType]
            k = _pattern_key(p)
            if k is None or (str(pt.get("id")), *k) in seen:  # pyright: ignore[reportUnknownMemberType, reportUnknownArgumentType]
                continue
            issues.append(
                CheckIssue(
                    code=BACKGROUND_RULE,
                    severity="error",
                    path=f"$.page_types[{i}].background_requests[{j}]",
                    message=(
                        f"{k[0]} {k[1]}{k[2]} on page type {pt.get('id')}: no kit idle baseline"  # pyright: ignore[reportUnknownMemberType]
                        f" saw the page send it ({BACKGROUND_LOG}). Only what the kit saw the"
                        " page send on its own is background (the tripwire ignores it): remove"
                        " it, or rerun run_adapter_checks.mjs so a baseline sees it"
                    ),
                )
            )
    return issues


# ─── The page map follows the site's structure: no collection on an item page ──

PAGE_MAP_RULE: Final = "page_map_item_page"
#: Where probe.py leaves its hub pages (`hubs`): the pages that list one pattern's items.
PROBE_INVENTORY: Final = "probe/inventory.json"


def _path_of(url: str) -> str:
    """A URL's or path's pathname, no trailing slash ("/" for the root)."""
    parts = [s for s in (urlsplit(url).path or "/").split("/") if s]
    return "/" + "/".join(parts)


def _parent_of(path: str) -> str | None:
    return None if path == "/" else (path.rsplit("/", 1)[0] or "/")


def _words(text: str) -> set[str]:
    """The text's words of three letters or more, lower case, accents dropped."""
    plain = "".join(
        c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c)
    )
    return set(re.findall(r"[^\W\d_]{3,}", plain))


def _same_word(a: str, b: str) -> bool:
    """One word, or one is the other plus an ending (a plural, in most languages)."""
    short, long = sorted((a, b), key=len)
    return a == b or (len(short) >= 4 and long.startswith(short))


def _shares(label: set[str], words: set[str]) -> bool:
    return any(_same_word(a, b) for a in label for b in words)


def _page_type_patterns(pt: dict[str, Any]) -> list[re.Pattern[str]]:
    out: list[re.Pattern[str]] = []
    match: Any = pt.get("match") or {}
    for pattern in (match.get("url_patterns") if isinstance(match, dict) else None) or []:  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
        try:
            out.append(re.compile(str(pattern)))  # pyright: ignore[reportUnknownArgumentType]
        except re.error:
            continue  # a JS-only construct: the samples still count
    return out


def _patterns(adapter: dict[str, Any], kinds: set[str]) -> list[re.Pattern[str]]:
    out: list[re.Pattern[str]] = []
    for pt in adapter.get("page_types") or []:  # pyright: ignore[reportUnknownVariableType]
        if isinstance(pt, dict) and pt.get("kind") in kinds:  # pyright: ignore[reportUnknownMemberType]
            out += _page_type_patterns(pt)  # pyright: ignore[reportUnknownArgumentType]
    return out


def _probe_hubs() -> set[str]:
    """probe.py's hub pages (`$VQ_WORK/probe/inventory.json` `hubs`); none without it."""
    work = Path(os.environ.get("VQ_WORK") or Path.home() / "vq-work")
    inv = _load(work / PROBE_INVENTORY)
    hubs: Any = inv.get("hubs") if isinstance(inv, dict) else None  # pyright: ignore[reportUnknownMemberType]
    return {
        _path_of(str(h["path"]))  # pyright: ignore[reportUnknownArgumentType]
        for h in hubs or []  # pyright: ignore[reportUnknownVariableType]
        if isinstance(h, dict) and isinstance(h.get("path"), str)  # pyright: ignore[reportUnknownMemberType]
    }


def page_map_issues(bundle: Path) -> list[CheckIssue]:
    """A page-map entry on an item page (`page_map_item_page`). An item page is a path a
    page type of kind `item` matches, one of discovery's item samples, or a path directly
    under a listing (a listing sample, a `listings` entry or a probe hub) that no listing
    page type matches. A collection's entry opens the page that lists it, never one item:

    - a `listings` entry on an item page is an error;
    - a `pages` entry on an item page is an error when its label names the collection (a
      word of the label is the parent path's, none is the page's own), else a warning
      (keep it only when the label names that one item).
    The cart page is never judged."""
    if is_blocked(bundle):
        return []
    adapter = _load(bundle / "adapter.json")
    discovery = _load(bundle / "discovery.json")
    if not isinstance(adapter, dict):
        return []
    kinds: dict[str, str] = {
        str(pt.get("id")): str(pt.get("kind"))  # pyright: ignore[reportUnknownMemberType, reportUnknownArgumentType]
        for pt in adapter.get("page_types") or []  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
        if isinstance(pt, dict)
    }
    inventory: Any = discovery.get("page_inventory") if isinstance(discovery, dict) else None  # pyright: ignore[reportUnknownMemberType]
    types: Any = (inventory.get("types") if isinstance(inventory, dict) else None) or {}  # pyright: ignore[reportUnknownMemberType]
    item_samples: set[str] = set()
    listing_paths: set[str] = set()
    for tid, urls in types.items() if isinstance(types, dict) else ():  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
        into = {"item": item_samples, "listing": listing_paths}.get(kinds.get(str(tid), ""))  # pyright: ignore[reportUnknownArgumentType]
        if into is not None and isinstance(urls, list):
            into |= {_path_of(str(u)) for u in urls}  # pyright: ignore[reportUnknownVariableType, reportUnknownArgumentType]
    entries: list[tuple[str, int, dict[str, Any]]] = [
        (section, i, e)  # pyright: ignore[reportUnknownArgumentType]
        for section in ("pages", "listings")
        for i, e in enumerate(adapter.get(section) or [])  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType, reportUnknownArgumentType]
        if isinstance(e, dict) and isinstance(e.get("path"), str) and e.get("kind") != "cart"  # pyright: ignore[reportUnknownMemberType]
    ]
    listing_paths |= _probe_hubs()
    listing_paths -= item_samples
    # A `listings` entry is a listing too, but only as a parent: it never clears itself.
    parents = listing_paths | {
        _path_of(e["path"]) for section, _, e in entries if section == "listings"
    }
    item_res = _patterns(adapter, {"item"})
    listing_res = _patterns(adapter, {"listing"})
    issues: list[CheckIssue] = []
    for section, i, entry in entries:
        path = _path_of(entry["path"])
        pathname = urlsplit(entry["path"]).path or "/"
        if path in listing_paths:
            continue
        parent = _parent_of(path)
        listed = any(r.search(pathname) for r in listing_res)
        under = parent in parents and not listed
        if not (under or path in item_samples or any(r.search(pathname) for r in item_res)):
            continue
        label = _words(str(entry.get("label") or ""))
        own = _words(path.rsplit("/", 1)[-1].replace("-", " ").replace("_", " "))
        up = _words((parent or "").rsplit("/", 1)[-1].replace("-", " ").replace("_", " "))
        names_collection = _shares(label, up) and not _shares(label, own - up)
        error = section == "listings" or names_collection
        where = f"$.{section}[{i}]"
        lister = f" ({parent} lists them)" if under and parent else ""
        issues.append(
            CheckIssue(
                code=PAGE_MAP_RULE,
                severity="error" if error else "warning",
                path=where,
                message=(
                    f"{entry.get('id')} ({entry['path']}) is an item page{lister}: a"
                    " collection's entry opens the page that lists it (the home page's own"
                    " menu or see-all target, or a hub), never one of its items; point it there,"
                    " or label it after that one item, or remove it"
                    if error
                    else f"{entry.get('id')} ({entry['path']}) is an item page: keep it only"
                    " if its label names that one item; a collection's entry opens the page"
                    " that lists it"
                )[:500],
            )
        )
    return issues


# ─── P1.6 (b): a page with cards has its listing row read ─────────────────────

LISTING_READ_RULE: Final = "listing_read_missing"


def _page_types(adapter: Any) -> list[dict[str, Any]]:
    pts: Any = adapter.get("page_types") if isinstance(adapter, dict) else None  # pyright: ignore[reportUnknownMemberType]
    return [pt for pt in pts if isinstance(pt, dict)] if isinstance(pts, list) else []  # pyright: ignore[reportUnknownVariableType]


def _listing_grid(pt: dict[str, Any]) -> str | None:
    """The component `reads.listing.grid` names, when it is declared with its rows."""
    reads: Any = pt.get("reads")
    listing: Any = reads.get("listing") if isinstance(reads, dict) else None  # pyright: ignore[reportUnknownMemberType]
    grid: Any = listing.get("grid") if isinstance(listing, dict) else None  # pyright: ignore[reportUnknownMemberType]
    comps: Any = pt.get("components")
    for c in comps if isinstance(comps, list) else []:  # pyright: ignore[reportUnknownVariableType]
        if isinstance(c, dict) and c.get("id") == grid and isinstance(c.get("rows"), dict):  # pyright: ignore[reportUnknownMemberType]
            return str(grid)  # pyright: ignore[reportUnknownArgumentType]
    return None


def listing_read_issues(bundle: Path) -> list[CheckIssue]:
    """A page type whose pages show cards (kind `listing`, or a `listing_grid` component)
    with no listing row read (`reads.listing` naming a grid with `rows`): the voice agent
    then gets no cards to talk through or point at. Author the grid with generic locators
    (a hook on the grid or its cards, else the main landmark and `<list tag> > <card tag>`;
    never a class) and name it in `reads.listing`. A warning: some listings truly have none."""
    if is_blocked(bundle):
        return []
    issues: list[CheckIssue] = []
    for pt in _page_types(_load(bundle / "adapter.json")):
        comps: Any = pt.get("components")
        has_grid = any(
            isinstance(c, dict) and c.get("hint") == "listing_grid"  # pyright: ignore[reportUnknownMemberType]
            for c in (comps if isinstance(comps, list) else [])  # pyright: ignore[reportUnknownVariableType]
        )
        if (pt.get("kind") != "listing" and not has_grid) or _listing_grid(pt) is not None:
            continue
        issues.append(
            CheckIssue(
                code=LISTING_READ_RULE,
                severity="warning",
                path="adapter.json",
                message=(
                    f"page type {pt.get('id')!r} shows cards but has no listing row read"
                    " (reads.listing naming a grid component with rows): the voice agent cannot"
                    " talk through or point at its cards. Author the grid with generic locators"
                    " (a hook on the grid or its cards, else the main landmark and"
                    " `<list tag> > <card tag>`, never a class), or say in report.md why none"
                    " holds"
                )[:500],
            )
        )
    return issues


# ─── Navigation: the router the routing probe found ───────────────────────────

NAVIGATION_RELOADS_RULE: Final = "navigation_reloads"
ROUTING_NOT_PROBED_RULE: Final = "routing_not_probed"
ROUTING_FILE: Final = "checks/routing.json"


def navigation_issues(bundle: Path) -> list[CheckIssue]:
    """`full_load` where the routing probe found routing in the page, or no probe at all.
    Warnings: the probe samples two or three pages, and full_load still works (slowly)."""
    if is_blocked(bundle) or not (bundle / "adapter.json").is_file():
        return []
    adapter: Any = _load(bundle / "adapter.json")
    nav: Any = adapter.get("navigation") if isinstance(adapter, dict) else None  # pyright: ignore[reportUnknownMemberType]
    router: Any = nav.get("router") if isinstance(nav, dict) else None  # pyright: ignore[reportUnknownMemberType]
    probe: Any = _load(bundle / ROUTING_FILE) if (bundle / ROUTING_FILE).is_file() else None
    if not isinstance(probe, dict):
        return [
            CheckIssue(
                code=ROUTING_NOT_PROBED_RULE,
                severity="warning",
                path="adapter.json",
                message=(
                    "navigation.router has no routing probe behind it: run `pages.py routing"
                    " <home page> <two or three page-map paths>` and set the router"
                    f" {ROUTING_FILE} names"
                ),
            )
        ]
    if router != "full_load" or probe.get("in_app_routing") is not True:  # pyright: ignore[reportUnknownMemberType]
        return []
    found: Any = probe.get("router")  # pyright: ignore[reportUnknownMemberType]
    return [
        CheckIssue(
            code=NAVIGATION_RELOADS_RULE,
            severity="warning",
            path="adapter.json",
            message=(
                f"navigation.router is full_load but the routing probe found routing in the page"
                f" ({ROUTING_FILE}: router {found!r}): every page move would reload the page."
                " Set the router it names (with its router_global), or say in report.md why not"
            ),
        )
    ]


# ─── P1.6 (d): "read live" in the knowledge has a live read behind it ─────────

LIVE_READ_RULE: Final = "read_live_without_read"
_READ_LIVE: Final = re.compile(
    r"\b(?:is\s+|are\s+)?reads?\s+(?:it\s+|them\s+)?live\b|\blive\s+read\b", re.I
)
#: Words a page type's id or label shares with every line about pages: never a name.
_PAGE_WORDS: Final = frozenset({"page", "pages", "type", "types", "site", "the", "and"})


def _live_read(pt: dict[str, Any]) -> bool:
    """The page type has a read the brain is given live: its item, its listing's cards or
    its cart (`reads.item`, `reads.listing` with a grid, `reads.cart`)."""
    reads: Any = pt.get("reads")
    if not isinstance(reads, dict):
        return False
    return bool(reads.get("item") or reads.get("cart")) or _listing_grid(pt) is not None  # pyright: ignore[reportUnknownMemberType]


def _page_type_words(pt: dict[str, Any]) -> set[str]:
    named = f"{pt.get('id') or ''} {pt.get('label') or ''}".replace("_", " ").replace("-", " ")
    return _words(named) - _PAGE_WORDS


def _page_map(adapter: dict[str, Any]) -> list[dict[str, Any]]:
    """The adapter's `pages` and `listings` entries (a label and a path each)."""
    out: list[dict[str, Any]] = []
    for key in ("pages", "listings"):
        entries: Any = adapter.get(key)
        for e in entries if isinstance(entries, list) else []:  # pyright: ignore[reportUnknownVariableType]
            if isinstance(e, dict) and isinstance(e.get("path"), str):  # pyright: ignore[reportUnknownMemberType]
                out.append(e)  # pyright: ignore[reportUnknownArgumentType]
    return out


def _covering(page_types: list[dict[str, Any]], path: str) -> list[dict[str, Any]]:
    """The page types whose url_patterns match a page-map entry's path."""
    return [pt for pt in page_types if any(p.search(path) for p in _page_type_patterns(pt))]


def live_read_issues(bundle: Path) -> list[CheckIssue]:
    """A knowledge line (L1, an L2 topic) that says a value is read live while nothing it
    names has a live read (`_live_read`): a page type named by its id or label words, or a
    `pages` / `listings` entry named by its label, which reads live only through a page
    type matching its path. A line that names no page type, no entry and no page at all
    ("Stock: read live.") passes while some page type reads live; one that names a page
    the adapter does not know ("on the fees page") does not. The brain would promise a read
    that never comes (a plain page gives it the title and path only). Add the read in
    adapter.json, or say where the value is shown ("on the fees page") without "read
    live". Skipped before adapter.json exists (P5's self-check)."""
    adapter = _load(bundle / "adapter.json")
    if is_blocked(bundle) or not isinstance(adapter, dict):
        return []
    page_types = _page_types(adapter)
    entries = _page_map(adapter)  # pyright: ignore[reportUnknownArgumentType]
    live = [pt for pt in page_types if _live_read(pt)]
    files = [bundle / "knowledge" / "L1.md", *sorted((bundle / "knowledge" / "l2").glob("*.md"))]
    issues: list[CheckIssue] = []
    for f in files:
        if not f.is_file():
            continue
        rel = f.relative_to(bundle).as_posix()
        for n, line in enumerate(visible(f.read_text(encoding="utf-8")).splitlines(), start=1):
            if not _READ_LIVE.search(line):
                continue
            said = _words(line)
            named = [pt for pt in page_types if _shares(_page_type_words(pt), said)]
            pages = [
                e for e in entries if _shares(_words(str(e.get("label") or "")) - _PAGE_WORDS, said)
            ]
            behind = [pt for e in pages for pt in _covering(page_types, str(e["path"]))]
            if any(_live_read(pt) for pt in (*named, *behind)):
                continue
            if not named and not pages and live and not said & {"page", "pages"}:
                continue
            where = [
                *(f"page type {pt.get('id')!r}" for pt in named),
                *(f"page {e.get('label')!r} ({e['path']})" for e in pages),
            ]
            what = (
                ", ".join(where) + " has"
                if where
                else "the page it names is not in adapter.json and"
                if said & {"page", "pages"}
                else "no page type has"
            )
            issues.append(
                CheckIssue(
                    code=LIVE_READ_RULE,
                    severity="error",
                    path=f"{rel}:{n}",
                    message=(
                        f"says a value is read live, but {what} no live read (reads.item,"
                        " reads.listing with its grid, reads.cart): the voice agent would promise"
                        " a read that never comes. Add that read to adapter.json, or say where"
                        ' the value is shown without "read live"'
                    )[:500],
                )
            )
    return issues


# ─── Knowledge promises only what a proven tool does ─────────────────────────

PROMISE_RULE: Final = "promise_without_tool"
#: The assistant as knowledge names it (folded: lower case, no accents).
_ASSISTANT: Final = re.compile(
    r"\b(?:the\s+)?(?:assistant|voice\s+agent|asistente|assistente|assistent|agente\s+de\s+voz)\b"
)
#: Where a sentence about the assistant ends: a stop, or a clause about someone else.
_CLAUSE_END: Final = re.compile(r"[.;!?]|\b(?:but|pero|mais|aber|while|whereas)\b")
#: A negation before the act ("the assistant never books", "el asistente no puede").
_NEGATION: Final = re.compile(
    r"\b(?:not|never|no|nunca|jamas|nao|ne|pas|nicht|nie|non|cannot)\b|n['\u2019]t\b"
)
#: The words that offer an act: "can", "helps", "puede ayudar a", "peut", "kann" ...
_ABILITY: Final = (
    r"(?:can|could|will|may|helps?|able\s+to|offers?\s+to|puede|podra|pueden|ayuda|ayudar"
    r"|pode|podera|ajuda|ajudar|peut|pourra|aide|aider|kann|hilft|se\s+encarga\s+de)"
)
_FORM_WORD: Final = r"(?:forms?|formularios?|formulaire|formular)"
#: An act a guarded template performs: the words for it, within three words after an
#: ability word (folded text).
_ACT_WORDS: Final = (
    (
        "fill_form",
        r"(?:fill(?:s|ing)?|llenar(?:lo|la)?|rellenar(?:lo|la)?|preencher|remplir|ausfullen"
        rf"|ausfuellen|(?:complete|completar(?:lo|la)?)(?=.*\b{_FORM_WORD}\b))",
    ),
    (
        "submit_form",
        r"(?:send|submit|enviar(?:lo|la|los|las)?|mandar(?:lo|la)?|submeter|envoyer|soumettre"
        r"|absenden|senden)(?!\s+(?:you|them|him|her|the\s+visitor|visitors)\b)",
    ),
    ("run_booking", r"(?:book|reserve|reservar|agendar|marcar|reserver|buchen)"),
    (
        "add_to_cart",
        r"(?:add|agregar|anadir|adicionar|ajouter|hinzufugen|legen)(?=.*\b(?:cart|basket|bag"
        r"|carro|carrito|bolsa|cesta|carrinho|sacola|panier|warenkorb)\b)",
    ),
    (
        "apply_coupon",
        r"(?:apply|aplicar|appliquer|anwenden)(?=.*\b(?:code|coupon|discount|voucher|promo"
        r"|cupon|codigo|descuento|cupom|desconto|gutschein|rabatt)\b)",
    ),
)
#: An ability word, then the first act word within three words ("can fill in the Book a
#: table form" is a fill, not a booking).
PROMISED_ACT: Final = re.compile(
    rf"\b{_ABILITY}\b(?:\s+[\w']+){{0,3}}?\s+"
    + "(?:" + "|".join(f"(?P<{template}>{act})" for template, act in _ACT_WORDS) + r")\b"
)  # fmt: skip


def _folded(text: str) -> str:
    plain = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in plain if not unicodedata.combining(c))


def promised_acts(line: str) -> list[tuple[str, str]]:
    """(template, the words) of each act `line` says the assistant offers: a clause that
    names the assistant, then an ability word ("can", "puede ayudar a") and within three
    words the act's word, with no negation before it."""
    text = _folded(line)
    out: list[tuple[str, str]] = []
    for m in _ASSISTANT.finditer(text):
        rest = text[m.end() :]
        end = _CLAUSE_END.search(rest)
        clause = rest[: end.start()] if end else rest
        for act in PROMISED_ACT.finditer(clause):
            template = act.lastgroup or ""
            if _NEGATION.search(clause[: act.start(template)]):
                continue
            if template not in {t for t, _ in out}:
                out.append((template, f"{m.group(0)}{clause[: act.end()]}".strip()))
    return out


#: Words a page or page type name shares with any sentence: never what names it.
_GENERIC_NAME_WORDS: Final = frozenset(
    """
    page pages pagina paginas pagine seite seiten site sitio type types other otra otro
    autre outra about sobre para with from your nuestra nuestro nuestros nuestras home
    inicio accueil startseite
    """.split()  # noqa: SIM905  (a word list reads better as words)
)


def _name_words(text: str) -> set[str]:
    """The words that name a page or page type: 4+ letters, generic words left out."""
    plain = text.replace("_", " ").replace("-", " ")
    return {w for w in _words(plain) if len(w) >= 4} - _GENERIC_NAME_WORDS


def _first_page_type(page_types: list[dict[str, Any]], path: str) -> str | None:
    """The page type the snippet picks for `path`: the first whose url_patterns match."""
    for pt in page_types:
        if any(p.search(path) for p in _page_type_patterns(pt)):
            return str(pt.get("id"))
    return None


def _proven_tools(bundle: Path, adapter: dict[str, Any]) -> list[dict[str, Any]]:
    """The shipped tools with a passing proof on their current definition (sitekit's
    `proven_tool_ids`); none when the adapter or its test report does not load."""
    from sitekit.bundle import Adapter, AdapterTest
    from sitekit.tools import proven_tool_ids

    test = _load(bundle / "checks" / "adapter-test.json")
    try:
        proven = proven_tool_ids(
            Adapter.model_validate(adapter),
            AdapterTest.model_validate(test) if isinstance(test, dict) else None,
        )
    except ValueError:
        return []
    tools: Any = adapter.get("tools")
    return [
        t
        for t in (tools if isinstance(tools, list) else [])  # pyright: ignore[reportUnknownVariableType]
        if isinstance(t, dict) and t.get("id") in proven  # pyright: ignore[reportUnknownMemberType]
    ]


def promise_issues(bundle: Path) -> list[CheckIssue]:
    """A knowledge line (L1, an L2 topic) that says the assistant fills, sends, books, adds
    to the cart or applies a code (`promised_acts`) while no proven tool of that template
    works where the line says: on a page type of a page it names (a page-map entry by its
    label, through the first page type matching its path, or a page type by its id or
    label words), or anywhere when it names none (Confuturo 2026-11-10: "El asistente
    puede ayudar a llenar el formulario" on Rentas Vitalicias, whose page type had no
    fill_form). The voice agent would offer what it cannot do. Skipped before
    adapter.json exists (P5's self-check)."""
    adapter = _load(bundle / "adapter.json")
    if is_blocked(bundle) or not isinstance(adapter, dict):
        return []
    page_types = _page_types(adapter)
    entries = _page_map(adapter)  # pyright: ignore[reportUnknownArgumentType]
    proven = _proven_tools(bundle, adapter)  # pyright: ignore[reportUnknownArgumentType]
    files = [bundle / "knowledge" / "L1.md", *sorted((bundle / "knowledge" / "l2").glob("*.md"))]
    issues: list[CheckIssue] = []
    for f in files:
        if not f.is_file():
            continue
        rel = f.relative_to(bundle).as_posix()
        for n, line in enumerate(visible(f.read_text(encoding="utf-8")).splitlines(), start=1):
            acts = promised_acts(line)
            if not acts:
                continue
            said = _words(line)
            named = {
                str(pt.get("id"))
                for pt in page_types
                if _shares(_name_words(f"{pt.get('id') or ''} {pt.get('label') or ''}"), said)
            }
            pages = [e for e in entries if _shares(_name_words(str(e.get("label") or "")), said)]
            named |= {t for e in pages if (t := _first_page_type(page_types, str(e["path"])))}
            for template, words in acts:
                kind = [t for t in proven if t.get("template") == template]
                if named:
                    kind = [t for t in kind if named & set(t.get("available_on") or [])]
                if kind:
                    continue
                where = (
                    "on " + ", ".join(f"page type {t!r}" for t in sorted(named))
                    if named
                    else "on any page"
                )
                issues.append(
                    CheckIssue(
                        code=PROMISE_RULE,
                        severity="error",
                        path=f"{rel}:{n}",
                        message=(
                            f"says the assistant does what a {template} tool does ({words!r}),"
                            f" but no proven {template} tool works {where}: the voice agent"
                            " would promise an action it cannot do. Add and prove that tool,"
                            " or say what the visitor does there"
                        )[:500],
                    )
                )
    return issues


# ─── P1.6 (e): the site's calls to action, recorded as facts ─────────────────

CTA_RULE: Final = "calls_to_action_missing"
#: A fact's `topic` for one of the site's calls to action (finalize.py's report block).
CTA_TOPIC: Final = "call_to_action"


def cta_facts(bundle: Path) -> list[dict[str, Any]]:
    """The facts whose topic is CTA_TOPIC, in facts.jsonl order."""
    try:
        lines = (bundle / "facts.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out: list[dict[str, Any]] = []
    for line in lines:
        try:
            fact: Any = json.loads(line)
        except ValueError:
            continue
        if isinstance(fact, dict) and fact.get("topic") == CTA_TOPIC:  # pyright: ignore[reportUnknownMemberType]
            out.append(fact)  # pyright: ignore[reportUnknownArgumentType]
    return out


def cta_issues(bundle: Path) -> list[CheckIssue]:
    """No fact records one of the site's calls to action (book, buy, request a demo, get a
    quote, contact, sign up): the voice agent then cannot lead a visitor to the site's own
    next step. A warning: a site may have none, and report.md then says so."""
    if is_blocked(bundle) or not (bundle / "facts.jsonl").is_file() or cta_facts(bundle):
        return []
    return [
        CheckIssue(
            code=CTA_RULE,
            severity="warning",
            path="facts.jsonl",
            message=(
                f"no fact has topic {CTA_TOPIC!r}: record each of the site's calls to action"
                " (its label as written, the page it is on, what happens next) as a fact used"
                " in L1. A site with none keeps this warning: say so in report.md"
            ),
        )
    ]


# ─── 6.5: the site's calls to action become adapter.json's goals ──────────────

GOALS_MISSING_RULE: Final = "goals_missing"
GOAL_FACT_RULE: Final = "goal_not_recorded"
GOAL_PAGE_RULE: Final = "goal_without_page"
_QUOTE_MARKS: Final = str.maketrans(dict.fromkeys("\"'\u2018\u2019\u201c\u201d\u00ab\u00bb", " "))


def _plain(text: str) -> str:
    """Text as compared for a goal's label: NFKC, casefolded, quote marks dropped,
    whitespace collapsed."""
    return " ".join(unicodedata.normalize("NFKC", text).casefold().translate(_QUOTE_MARKS).split())


def _goals(bundle: Path) -> list[dict[str, Any]] | None:
    """adapter.json's goals (dicts only); None before adapter.json."""
    doc = _load(bundle / "adapter.json")
    if not isinstance(doc, dict):
        return None
    goals: Any = doc.get("goals")  # pyright: ignore[reportUnknownMemberType]
    return [g for g in goals if isinstance(g, dict)] if isinstance(goals, list) else []  # pyright: ignore[reportUnknownVariableType]


def _recorded(fact: dict[str, Any]) -> str:
    return _plain(f"{fact.get('statement') or ''} {fact.get('quote') or ''}")


def _label(goal: dict[str, Any]) -> str:
    label: Any = goal.get("label")
    return _plain(label) if isinstance(label, str) else ""


def cta_goals(bundle: Path) -> list[tuple[dict[str, Any], list[str]]]:
    """Each `call_to_action` fact with the ids of the adapter.json goals it records (a
    goal's label in its statement or quote), in facts.jsonl order."""
    goals = _goals(bundle) or []
    out: list[tuple[dict[str, Any], list[str]]] = []
    for fact in cta_facts(bundle):
        recorded = _recorded(fact)
        ids = [
            str(g.get("id"))  # pyright: ignore[reportUnknownMemberType, reportUnknownArgumentType]
            for g in goals
            if (label := _label(g)) and label in recorded
        ]
        out.append((fact, ids))
    return out


def goal_issues(bundle: Path) -> list[CheckIssue]:
    """The study's calls to action (`call_to_action` facts) and adapter.json's `goals`
    agree. Error `goal_not_recorded`: a goal whose label no such fact's statement or
    quote holds (a goal, its offer and its next step come from the site, never from the
    study). Warning `goals_missing`: facts record calls to action and adapter.json has
    no goals, so the voice agent has nothing to lead to. Warning `goal_without_page`: a
    goal names no page-map `page`, so the voice agent cannot open it. Lint judges the
    rest (`checks/lint.json`: the page is a page-map entry, unique ids, generic locators,
    no tool clicks a goal on the NEVER list). Skipped before adapter.json."""
    goals = _goals(bundle)
    if is_blocked(bundle) or goals is None:
        return []
    facts = cta_facts(bundle)
    if not goals:
        if not facts:
            return []
        return [
            CheckIssue(
                code=GOALS_MISSING_RULE,
                severity="warning",
                path="adapter.json",
                message=(
                    f"{len(facts)} call_to_action fact(s) and no goals: write each as one of"
                    " adapter.json's goals (its label, kind, page-map page, locator and what"
                    " happens next, as the fact records them)"
                ),
            )
        ]
    recorded = [_recorded(f) for f in facts]
    issues: list[CheckIssue] = []
    for i, goal in enumerate(goals):
        label: Any = goal.get("label")  # pyright: ignore[reportUnknownMemberType]
        plain = _label(goal)
        if plain and not any(plain in r for r in recorded):
            issues.append(
                CheckIssue(
                    code=GOAL_FACT_RULE,
                    severity="error",
                    path=f"adapter.json:$.goals[{i}]",
                    message=(
                        f"goal {label!r} is not a call to action any call_to_action fact"
                        " records: record it as a fact (the label as written, the page, what"
                        " happens next) or remove the goal; never invent one"
                    )[:500],
                )
            )
        step: Any = goal.get("next_step")  # pyright: ignore[reportUnknownMemberType]
        site_wide = isinstance(step, str) and _EVERY_PAGE.search(step) is not None
        if not goal.get("page") and not site_wide:  # pyright: ignore[reportUnknownMemberType]
            issues.append(
                CheckIssue(
                    code=GOAL_PAGE_RULE,
                    severity="warning",
                    path=f"adapter.json:$.goals[{i}]",
                    message=(
                        f"goal {label!r} names no page: set `page` to the page-map entry"
                        " (pages or listings id) it is on, so the voice agent can open it;"
                        " for a control on every page, the page it opens on the site, and"
                        ' say "every page" in its next_step when it opens something off'
                        " the site"
                    )[:500],
                )
            )
    return issues


# ─── A goal's next step and the knowledge's how-to lines, said as they are ────

WORDING_RULE: Final = "next_step_wording"
#: Describing by contrast: says what the site is not, which gives a visitor nothing to do.
#: Only the explicit forms: "not a perfect fit" is an ordinary fact, and "not on the site"
#: is the honest answer to a question the site does not answer.
_CONTRAST: Final = re.compile(
    r"\b(?:not (?:through|via|using|by|from)|not an? \w+ (?:on|of) (?:the|this) (?:site|website)"
    r"|rather than|instead of)\b",
    re.IGNORECASE,
)
#: A control on every page (the top bar, the footer): it has no one page of its own.
_EVERY_PAGE: Final = re.compile(r"\b(?:every|each) page\b|\ball pages\b", re.IGNORECASE)
#: A place on the page a visitor can find a control by.
_PLACE: Final = re.compile(
    r"\b(?:top bar|nav ?bar|navigation|menu|header|footer|main area|main content|sections?"
    r"|side ?bar|banner|toolbar|panel|hero|corner|(?:page )?body"
    r"|(?:every|each) page|all pages|(?:top|bottom) of (?:the|every|each) page"
    r"|(?:top|bottom)[- ](?:left|right))\b",
    re.IGNORECASE,
)
#: The languages whose how-to wording the checks above can read (they are English).
_ENGLISH: Final = frozenset({"english", "en"})
#: A knowledge bullet that tells the visitor how to do something: `- Next steps: ...`, or
#: one whose label asks or says how (`- How do I book?: ...`, `- How to return: ...`).
_HOW_TO: Final = re.compile(r"^\s*[-*+]\s+(?:(next steps?)|how (?:do|can|to)\b)[^:]*:", re.I)


def _wording_problem(text: str, *, needs_place: bool) -> str | None:
    """What is wrong with a line the voice agent says as it is, or None."""
    contrast = _CONTRAST.search(text)
    if contrast:
        return (
            f"describes by contrast ({contrast.group(0)!r}): say what exists, the control to"
            " press, where it is and what happens next"
        )
    if needs_place and not _PLACE.search(text):
        return (
            "names no place on the page: say where the control is (the top bar or navbar,"
            " the footer, the main area, a named section; every page when it is on every"
            " page) and what happens next"
        )
    return None


def written_in_english(bundle: Path) -> bool:
    """Whether the bundle's knowledge is in English: `manifest.site.languages` absent (or
    no manifest yet), or its first entry English (`english`, `en`, `en-GB`, ...)."""
    manifest = _load(bundle / "manifest.json")
    site: Any = manifest.get("site") if isinstance(manifest, dict) else None  # pyright: ignore[reportUnknownMemberType]
    languages: Any = site.get("languages") if isinstance(site, dict) else None  # pyright: ignore[reportUnknownMemberType]
    if not isinstance(languages, list) or not languages:
        return True
    first: Any = languages[0]
    if not isinstance(first, str):
        return True
    code = first.strip().casefold().replace("_", "-")
    return code in _ENGLISH or code.startswith("en-")


def wording_issues(bundle: Path) -> list[CheckIssue]:
    """Warning `next_step_wording`: the voice agent says a goal's `next_step` and the
    knowledge's how-to lines to a visitor almost as written, so each says what exists:
    what to press, where it is, what happens next. A goal's `next_step` or a how-to bullet
    (L1, an L2 topic: `- Next steps:`, `- How do I ...:`) that describes by contrast ("not
    through a form", "not a form on the site", "rather than", "instead of") is warned, and
    so is a goal's `next_step` or a `Next steps` bullet that names no place on the page
    (the top bar, the footer, the main area, a section, the hero, every page). One bullet
    may carry several calls to action; a place named once is enough for this check.

    An English-only heuristic: the knowledge is written in the site's language, so the
    check runs only when that is English (`written_in_english`); a how-to bullet or a
    next_step in another language is not checked."""
    if is_blocked(bundle) or not written_in_english(bundle):
        return []
    issues: list[CheckIssue] = []
    for i, goal in enumerate(_goals(bundle) or []):
        step: Any = goal.get("next_step")  # pyright: ignore[reportUnknownMemberType]
        if not isinstance(step, str) or not (problem := _wording_problem(step, needs_place=True)):
            continue
        label: Any = goal.get("label")  # pyright: ignore[reportUnknownMemberType]
        issues.append(
            CheckIssue(
                code=WORDING_RULE,
                severity="warning",
                path=f"adapter.json:$.goals[{i}].next_step",
                message=f"goal {label!r}: its next step {problem}"[:500],
            )
        )
    files = [bundle / "knowledge" / "L1.md", *sorted((bundle / "knowledge" / "l2").glob("*.md"))]
    for f in files:
        if not f.is_file():
            continue
        rel = f.relative_to(bundle).as_posix()
        for n, line in enumerate(visible(f.read_text(encoding="utf-8")).splitlines(), start=1):
            how = _HOW_TO.match(line)
            if how is None:
                continue
            problem = _wording_problem(line, needs_place=how.group(1) is not None)
            if problem:
                issues.append(
                    CheckIssue(
                        code=WORDING_RULE,
                        severity="warning",
                        path=f"{rel}:{n}",
                        message=f"this how-to line {problem}"[:500],
                    )
                )
    return issues


# ─── Every L2 topic summed up in L1 ───────────────────────────────────────────

L1_SUMMARY_RULE: Final = "l2_without_l1_summary"
_TOPIC_ID: Final = r"[^\W_][\w-]*"
#: An L1 pointer: `l2 <id>`, or a list after one `l2` (`l2 <a>, <b> and <c>`), any case.
_L2_POINTER: Final = re.compile(
    rf"\bl2\s+({_TOPIC_ID}(?:(?:\s*,\s*(?:and\s+)?|\s+and\s+){_TOPIC_ID})*)", re.I
)
_POINTER_SEP: Final = re.compile(r"\s*,\s*(?:and\s+)?|\s+and\s+", re.I)


def l1_summary_issues(bundle: Path) -> list[CheckIssue]:
    """Warning `l2_without_l1_summary`: an L2 topic no L1 line points to (`l2 <topic-id>`,
    as in `Details: l2 <topic-id>.`, any case; one `l2` may lead a comma- or "and"-separated
    list, `l2 <a>, <b> and <c>`). Each topic's short answer, for a main offering two or
    three key facts, sits in L1 next to that pointer, so the common question is answered
    without a read and the detail stays in L2. Skipped without an L1 or a topic menu."""
    if is_blocked(bundle):
        return []
    l1_path = bundle / "knowledge" / "L1.md"
    menu = _load(bundle / "knowledge" / "l2" / "topics.json")
    if not l1_path.is_file() or not isinstance(menu, list):
        return []
    # A pointer inside an HTML comment is no line the brain reads as a summary.
    l1 = re.sub(r"<!--.*?-->", "", visible(l1_path.read_text(encoding="utf-8")), flags=re.S)
    pointed = {
        tid.casefold()
        for m in _L2_POINTER.finditer(l1)
        for tid in _POINTER_SEP.split(m.group(1))
        if tid
    }
    issues: list[CheckIssue] = []
    for i, topic in enumerate(menu):  # pyright: ignore[reportUnknownVariableType]
        tid: Any = topic.get("id") if isinstance(topic, dict) else None  # pyright: ignore[reportUnknownMemberType]
        if not isinstance(tid, str) or not tid:
            continue
        if tid.casefold() in pointed:
            continue
        issues.append(
            CheckIssue(
                code=L1_SUMMARY_RULE,
                severity="warning",
                path=f"knowledge/l2/topics.json:$[{i}]",
                message=(
                    f"L2 topic {tid!r} has no L1 line that sums it up: add its short answer"
                    " to L1 (for a main offering, two or three key facts in ## Offerings)"
                    f" ending `Details: l2 {tid}.`"
                )[:500],
            )
        )
    return issues


# ─── P1.6 (f): a stage.json move whose tool no longer ships (plan 2.4) ────────

STAGE_ORPHANS_RULE: Final = "stage_move_tool_gone"
STAGE_HELD_RULE: Final = "stage_move_held"
#: The reviewed stage.json moves whose tool no longer ships, each moved there verbatim by
#: finalize.py (`hold_stage_moves`), so stage.json validates and the version stays
#: reviewable; report.md's `### Stage moves to fix` lists them for the owner (Adagio
#: 2026-11-12; Confuturo and Superzoo kept them in stage.json and stored `invalid`).
HELD_STAGE_MOVES: Final = "checks/held-stage-moves.json"


def stage_moves_gone(bundle: Path, moves: list[Any], kits: set[Any]) -> list[tuple[str, str]]:
    """(move id, what it needs) for each of `moves` whose tool would not ship with the
    bundle's adapter.json and checks/adapter-test.json (see `stage_orphan_moves`)."""
    adapter_doc = _load(bundle / "adapter.json")
    test_doc = _load(bundle / "checks" / "adapter-test.json")
    if not isinstance(adapter_doc, dict) or not isinstance(test_doc, dict):
        return []
    from pydantic import ValidationError

    from sitekit.bundle import Adapter, AdapterTest
    from sitekit.scene import KIT_MOVE_TEMPLATES
    from sitekit.tools import servable_adapter

    try:
        adapter = Adapter.model_validate(adapter_doc)
        test = AdapterTest.model_validate(test_doc)
    except ValidationError:
        return []  # sitekit's schema check reports it
    shipped = servable_adapter(adapter, test).tools or []
    ids = {t.id for t in shipped}
    templates = {t.template for t in shipped}
    fixed = {limits.STAGE_PAGE_MOVE, limits.STAGE_SHOW_MOVE}
    out: list[tuple[str, str]] = []
    for move in moves:
        mid: Any = move.get("id") if isinstance(move, dict) else None  # pyright: ignore[reportUnknownMemberType]
        if not isinstance(mid, str) or mid in fixed:
            continue
        if mid.startswith(limits.STAGE_TOOL_MOVE_PREFIX):
            tool = mid.removeprefix(limits.STAGE_TOOL_MOVE_PREFIX)
            if tool not in ids:
                out.append((mid, f"site tool {tool}"))
        elif (
            mid.split(".", 1)[0] in kits
            and (need := KIT_MOVE_TEMPLATES.get(mid)) is not None
            and not need & templates
        ):
            out.append((mid, f"a proven {' or '.join(sorted(need))} tool"))
    return out


def stage_kits(spec: Any) -> set[Any]:
    """The kit ids a stage.json takes (`kits`)."""
    kits_doc: Any = spec.get("kits") if isinstance(spec, dict) else None  # pyright: ignore[reportUnknownMemberType]
    return {
        k.get("id")  # pyright: ignore[reportUnknownMemberType]
        for k in (kits_doc if isinstance(kits_doc, list) else [])  # pyright: ignore[reportUnknownVariableType]
        if isinstance(k, dict)
    }


def stage_orphan_moves(bundle: Path) -> list[tuple[str, str]]:
    """(move id, what it needs) for each authored stage.json move whose tool no longer
    ships: a `site.<tool id>` move whose tool is not among the proven tools that would be
    served, or a move of a kit stage.json takes (`kits`) none of whose templates ships
    (sitekit's scene check, which judges any other move). sitekit's `stage_tool_missing`
    would store the version `invalid`, so finalize.py moves each one verbatim to
    HELD_STAGE_MOVES (`hold_stage_moves`); never drop or edit one by hand. [] without a
    stage.json, and before the kit has run (no checks/adapter-test.json): no tool is
    proven yet, so none can have gone."""
    spec = _load(bundle / limits.SCENE_FILE)
    moves: Any = spec.get("moves") if isinstance(spec, dict) else None  # pyright: ignore[reportUnknownMemberType]
    if not isinstance(moves, list):
        return []
    return stage_moves_gone(bundle, moves, stage_kits(spec))  # pyright: ignore[reportUnknownArgumentType]


def held_stage_moves(bundle: Path) -> list[dict[str, Any]]:
    """HELD_STAGE_MOVES' entries ({move, needs, index}): each reviewed move exactly as
    stage.json had it, what it needs and where it stood in `moves`. [] without the file."""
    doc = _load(bundle / HELD_STAGE_MOVES)
    held: Any = doc.get("moves") if isinstance(doc, dict) else None  # pyright: ignore[reportUnknownMemberType]
    return [
        h  # pyright: ignore[reportUnknownArgumentType]
        for h in (held if isinstance(held, list) else [])  # pyright: ignore[reportUnknownVariableType]
        if isinstance(h, dict) and isinstance(h.get("move"), dict)  # pyright: ignore[reportUnknownMemberType]
    ]


def stage_orphan_issues(bundle: Path) -> list[CheckIssue]:
    """Warnings, every move by name: `stage_move_tool_gone` while stage.json still has a
    move whose tool no longer ships (sitekit's `stage_tool_missing` errors are the ones
    that block; finalize.py holds them), and `stage_move_held` for the moves finalize.py
    held in HELD_STAGE_MOVES, which report.md lists for the owner."""
    if is_blocked(bundle):
        return []
    issues: list[CheckIssue] = []
    if gone := stage_orphan_moves(bundle):
        named = "; ".join(f"{move} (needs {need})" for move, need in gone)
        issues.append(
            CheckIssue(
                code=STAGE_ORPHANS_RULE,
                severity="warning",
                path=limits.SCENE_FILE,
                message=(
                    f"{len(gone)} reviewed Stage move(s) whose tool no longer ships: {named}."
                    f" Never drop or edit a reviewed move by hand: finalize.py moves each one"
                    f" verbatim to {HELD_STAGE_MOVES} and lists it under Known weaknesses"
                )[:500],
            )
        )
    if held := held_stage_moves(bundle):
        named = "; ".join(
            f"{h['move'].get('id')} (needs {h.get('needs') or 'its tool'})" for h in held
        )
        issues.append(
            CheckIssue(
                code=STAGE_HELD_RULE,
                severity="warning",
                path=HELD_STAGE_MOVES,
                message=(
                    f"{len(held)} reviewed Stage move(s) held out of stage.json because their"
                    f" tool no longer ships: {named}. The owner maps each to a look-only"
                    " site.show cue or restores its tool (report.md's Stage moves to fix)"
                )[:500],
            )
        )
    return issues


# ─── Every form behind a next step has a proven fill tool (decisions 2026-11-11) ──

FORMS_RULE: Final = "next_step_form_unwired"
#: Every form each page type's inventory found (components.py inventory writes it).
FORMS_FILE: Final = "checks/forms.json"


def _url_key(url: str, origin: str) -> tuple[str, str]:
    """(host, path without a trailing slash) of a URL, or of a path on `origin`."""
    parts = urlsplit(url if "//" in url else origin.rstrip("/") + "/" + url.lstrip("/"))
    return parts.netloc.lower(), parts.path.rstrip("/") or "/"


def next_step_pages(
    adapter: dict[str, Any], brief: dict[str, Any]
) -> list[tuple[str, dict[str, Any]]]:
    """(intent id, page-map entry) for each brief intent's next step on the site's own
    host: its `page` and its goal's `page`, each once per intent."""
    entries = {str(e.get("id")): e for e in _page_map(adapter)}
    goals: Any = adapter.get("goals")
    goal_pages = {
        str(g.get("id")): str(g.get("page"))
        for g in (goals if isinstance(goals, list) else [])  # pyright: ignore[reportUnknownVariableType]
        if isinstance(g, dict) and g.get("page")  # pyright: ignore[reportUnknownMemberType]
    }
    out: list[tuple[str, dict[str, Any]]] = []
    intents: Any = brief.get("intents")
    for intent in intents if isinstance(intents, list) else []:  # pyright: ignore[reportUnknownVariableType]
        if not isinstance(intent, dict):
            continue
        step: Any = intent.get("next_step") or {}  # pyright: ignore[reportUnknownMemberType]
        ids = [step.get("page"), goal_pages.get(str(step.get("goal")))]
        for page_id in dict.fromkeys(i for i in ids if i):
            entry = entries.get(str(page_id))
            if entry is not None and not entry.get("origin"):
                out.append((str(intent.get("id")), entry))  # pyright: ignore[reportUnknownMemberType, reportUnknownArgumentType]
    return out


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


def _wired(tool: dict[str, Any], form: dict[str, Any], page_type: dict[str, Any]) -> bool:
    """Whether a fill tool fills `form` on `page_type`: a component it names there is the
    inventory's form, by id or by its root."""
    named = set(re.findall(r'"component": "([^"]+)"', _canonical(tool)))
    comps: Any = page_type.get("components")
    for c in comps if isinstance(comps, list) else []:  # pyright: ignore[reportUnknownVariableType]
        if not isinstance(c, dict) or c.get("id") not in named:  # pyright: ignore[reportUnknownMemberType]
            continue
        if c.get("id") == form.get("component") or _canonical(c.get("root")) == _canonical(  # pyright: ignore[reportUnknownMemberType]
            form.get("root")
        ):
            return True
    return False


def _rendered_in_p3(bundle: Path) -> bool:
    """Whether the study rendered a page in P3 (`checks/pages.jsonl`, the load log the
    playbook's helpers write): the inventory's inspector renders there, so a study made with
    the playbook did."""
    try:
        lines = (bundle / "checks" / "pages.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError:
        return False
    for line in lines:
        try:
            row: Any = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("phase") == "P3" and row.get("kind") == "render":  # pyright: ignore[reportUnknownMemberType]
            return True
    return False


def next_step_form_issues(bundle: Path) -> list[CheckIssue]:
    """Every form on a brief next step's page has a proven `fill_form` tool there (owner,
    2026-11-11: the study wires every form behind a main next step; Confuturo's APV,
    PGU, Equipo Senior, referral and current-account forms had none and the report called
    them "open work"). A next step's page is an intent's `page` or its goal's, on the site's
    own host; its forms are the ones `checks/forms.json` (components.py inventory) saw on
    it. Each needs a fill tool that is proven, works on the page's page type and names that
    form's component (by id or root): on a page type other pages share, `when.requires` on
    the form's own component keeps it to its page. A next step's page no inventory
    inspected is named too: its forms are unknown. With no `checks/forms.json` at all, a
    study that rendered pages in P3 inspected none of them; a bundle made without the
    playbook's P3 (an older bundle, a fixture) is not judged. A submit is not asked for
    (consent is the visitor's). Skipped for a blocked bundle, a targeted refresh, and
    before adapter.json and brief.json exist.

    Warnings, each form or page once: the version is `partial` (`finalize.py`), never
    `invalid`. Each message's first clause, before "; ", is what the reviewer reads (the
    control plane's `forms_unwired` failure); the rest tells the study what to do."""
    adapter = _load(bundle / "adapter.json")
    brief = _load(bundle / "brief.json")
    if (
        is_blocked(bundle)
        or focus_record(bundle) is not None
        or not isinstance(adapter, dict)
        or not isinstance(brief, dict)
    ):
        return []
    steps = next_step_pages(adapter, brief)  # pyright: ignore[reportUnknownArgumentType]
    if not steps:
        return []
    record = _load(bundle / FORMS_FILE)
    if record is None and not _rendered_in_p3(bundle):
        return []
    site: Any = adapter.get("site") or {}  # pyright: ignore[reportUnknownMemberType]
    origins: Any = site.get("origins") if isinstance(site, dict) else None  # pyright: ignore[reportUnknownMemberType]
    origin = str(origins[0]) if isinstance(origins, list) and origins else ""
    recorded: Any = record.get("page_types") if isinstance(record, dict) else None  # pyright: ignore[reportUnknownMemberType]
    recorded = recorded if isinstance(recorded, dict) else {}
    inspected: set[tuple[str, str]] = set()
    forms: list[dict[str, Any]] = []
    for entry in recorded.values():  # pyright: ignore[reportUnknownVariableType]
        if not isinstance(entry, dict):
            continue
        inspected |= {_url_key(str(u), origin) for u in entry.get("pages") or []}  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
        forms += [f for f in entry.get("forms") or [] if isinstance(f, dict)]  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
    page_types = {str(pt.get("id")): pt for pt in _page_types(adapter)}
    fills = [t for t in _proven_tools(bundle, adapter) if t.get("template") == "fill_form"]  # pyright: ignore[reportUnknownArgumentType]
    issues: list[CheckIssue] = []
    named: set[str] = set()

    def name(what: str, intent: str, fix: str) -> None:
        if what in named:
            return
        named.add(what)
        issues.append(
            CheckIssue(
                code=FORMS_RULE,
                severity="warning",
                path=f"brief.json intent {intent}",
                message=f"{what}; {fix}"[:500],
            )
        )

    for intent, page in steps:
        key = _url_key(str(page["path"]), origin)
        where = f"{page.get('label')} ({page['path']})"
        if key not in inspected:
            name(
                f"the next step's page {where} was never inspected for forms",
                intent,
                "render it with inspect-components.js and add it to its page type's inventory"
                f" (components.py inventory writes {FORMS_FILE}), so every form on it gets a"
                " proven fill tool; until then the version is partial",
            )
            continue
        type_id = _first_page_type(list(page_types.values()), key[1])
        pt = page_types.get(type_id or "")
        for form in forms:
            if key not in {_url_key(str(u), origin) for u in form.get("seen_on") or []}:
                continue
            if pt is not None and any(
                type_id in (t.get("available_on") or []) and _wired(t, form, pt) for t in fills
            ):
                continue
            name(
                f"the form {form.get('label')!r} on {where} has no proven fill tool",
                intent,
                f"draft fill_form on page type {type_id!r} and prove it there (on a page type"
                " other pages share, scope it with when.requires on the form's own component,"
                " and list the page among the type's samples); until then the version is"
                " partial, and report.md names the kit failure that stopped it",
            )
    return issues


# ─── A shipped tool's title: the site's language, and its own ───────────────

TOOL_LANGUAGE_RULE: Final = "guarded_wording_language"
DUPLICATE_TITLE_RULE: Final = "duplicate_tool_title"


def site_language(bundle: Path) -> str | None:
    """The site's default language: the first of `manifest.site.languages`, else of
    `brief.json` `languages`; None when neither says."""
    for doc, path in (
        (_load(bundle / "manifest.json"), ("site", "languages")),
        (_load(bundle / "brief.json"), ("languages",)),
    ):
        node: Any = doc
        for key in path:
            node = node.get(key) if isinstance(node, dict) else None  # pyright: ignore[reportUnknownMemberType]
        if isinstance(node, list) and node and isinstance(node[0], str):
            return node[0]
    return None


def tool_title_issues(bundle: Path) -> list[CheckIssue]:
    """Rubric R20's titles: a guarded tool's wording is sitekit's pair in the site's
    default language (`tools.guarded_wording`; a form tool's title may name its form,
    `tools.named_guarded_title`), and no two shipped tools share a title (the console
    lists tools by title). A form needs no other tool dropped for a title: each names its
    own form."""
    from sitekit.bundle import Adapter
    from sitekit.tools import guarded_wording, guarded_wording_languages, wording_language

    adapter = _load(bundle / "adapter.json")
    if is_blocked(bundle) or not isinstance(adapter, dict):
        return []
    try:
        model = Adapter.model_validate(adapter)
    except ValueError:
        return []  # sitekit's schema check names it
    language = site_language(bundle)
    want = wording_language(language)
    issues: list[CheckIssue] = []
    first: dict[str, str] = {}
    for i, tool in enumerate(model.tools or ()):
        have = guarded_wording_languages(tool)
        if language is not None and have and want not in have:
            issues.append(
                CheckIssue(
                    code=TOOL_LANGUAGE_RULE,
                    severity="error",
                    path=f"adapter.json $.tools[{i}].title",
                    message=(
                        f"{tool.id}'s wording is sitekit's {tool.template} pair in"
                        f" {'/'.join(have)}, not the site's language ({language}): use"
                        f" {guarded_wording(tool.template, language)[0]!r} (a form tool may"
                        " add its form's name: components.py wording --name)"
                    )[:500],
                )
            )
        key = " ".join(tool.title.casefold().split())
        if key in first:
            issues.append(
                CheckIssue(
                    code=DUPLICATE_TITLE_RULE,
                    severity="error",
                    path=f"adapter.json $.tools[{i}].title",
                    message=(
                        f"{tool.id}'s title {tool.title!r} is already {first[key]}'s: no two"
                        " tools share a title; a form tool names its own form"
                        " (components.py wording fill_form --name '<the form's name>')"
                    )[:500],
                )
            )
        else:
            first[key] = tool.id
    return issues


KIT_ERROR_RULES: Final = (
    STUDY_FILES_RULE,
    BACKGROUND_RULE,
    REPORT_HOSTS_RULE,
    SIDE_FILE_RULE,
    REPORT_ACTIONS_RULE,
    KIT_FAILURE_RULE,
    SETTINGS_KEYS_RULE,
    SETTINGS_CONTRAST_RULE,
    FOCUS_SCOPE_RULE,
    PAGE_MAP_RULE,
    LIVE_READ_RULE,
    GOAL_FACT_RULE,
    PROMISE_RULE,
    TOOL_LANGUAGE_RULE,
    DUPLICATE_TITLE_RULE,
)


def validate(bundle: Path) -> ValidateCheck:
    """sitekit's `validate_bundle`, plus the kit's error rules (`KIT_ERROR_RULES`) and
    warnings (knowledge depth, L2 body length)."""
    report = validate_bundle(bundle)
    extra = [
        *study_file_issues(bundle),
        *report_hosts_issues(bundle),
        *side_file_issues(bundle),
        *report_action_issues(bundle),
        *kit_failure_issues(bundle),
        *settings_issues(bundle),
        *focus_scope_issues(bundle),
        *background_issues(bundle),
        *live_read_issues(bundle),
        *promise_issues(bundle),
        *tool_title_issues(bundle),
    ]
    goals = goal_issues(bundle)
    extra += [i for i in goals if i.severity == "error"]
    page_map = page_map_issues(bundle)
    extra += [i for i in page_map if i.severity == "error"]
    words = l2_word_counts(bundle) if not is_blocked(bundle) else {}
    warnings = [
        *depth_issues(bundle, report.metrics.l2_topics),
        *l2_word_issues(words),
        *[i for i in page_map if i.severity == "warning"],
        *listing_read_issues(bundle),
        *navigation_issues(bundle),
        *cta_issues(bundle),
        *[i for i in goals if i.severity == "warning"],
        *wording_issues(bundle),
        *l1_summary_issues(bundle),
        *stage_orphan_issues(bundle),
        *next_step_form_issues(bundle),
    ]
    if warnings:
        report = report.model_copy(
            update={
                "warnings": [*report.warnings, *warnings],
                "status": "warn" if report.status == "pass" else report.status,
            }
        )
    if words:
        counted = "L2 body words: " + ", ".join(f"{t} {n}" for t, n in words.items())
        notes = f"{report.notes}; {counted}" if report.notes else counted
        report = report.model_copy(update={"notes": notes[: limits.CHECK_NOTES_MAX_CHARS]})
    if not extra:
        # Same counts as sitekit's, plus the rules this script adds.
        return report.model_copy(update={"passed": report.passed + len(KIT_ERROR_RULES)})
    errors = [*report.errors, *extra]
    failed = len({i.code for i in errors})
    return report.model_copy(
        update={
            "status": "fail",
            "errors": errors,
            "failed": failed,
            "passed": len(VALIDATE_RULES) + len(KIT_ERROR_RULES) - failed,
        }
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    bundle_arg(parser)
    args = parser.parse_args(argv)
    bundle: Path = args.bundle
    if not bundle.is_dir():
        print(f"validate: {bundle} is not a directory", file=sys.stderr)
        return 1
    report = validate(bundle)
    write_text(bundle / "checks" / "validate.json", render_check_report(report))
    for issue in [*report.errors, *report.warnings]:
        print(f"{issue.severity}: {issue.code} at {issue.path}: {issue.message}", file=sys.stderr)
    m = report.metrics
    print(
        f"validate {report.status}: {len(report.errors)} errors; {m.documents} documents,"
        f" L1 ~{m.l1_tokens} tokens, {m.l2_topics} L2 topics, {m.screenshots} screenshots"
        + (f"; {report.notes}" if report.notes else "")
    )
    return 1 if report.errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
