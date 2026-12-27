#!/usr/bin/env python3
"""Phase markers and the load wrapper for the discovery playbook (P0 ... P8).

    python3 phase.py start P3        # mark the start
    python3 phase.py end P3          # mark the end, print elapsed and the phase's loads
    python3 phase.py status          # every phase so far, minutes and loads
    python3 phase.py revise grader --feedback FILE
                                     # a grader verdict asked for a revision (FILE: its
                                     # message as it came; one round per verdict)
    python3 phase.py revise self     # your own fix after finalize (never uses a grader round)
    python3 phase.py ready           # before you end your turn: finalized, every changed
                                     # tool tested since, nothing edited after finalize
    python3 phase.py load render --url URL   # one page load (pages.py does this for you)
    python3 phase.py gate            # may pages load now? (no: exit 3, the reason)
    python3 phase.py rate-limit refused --url URL --status 429 [--retry-after V] [--chromium]
                                     # the backoff after a 429/503 (the test kit asks it)
    python3 phase.py rate-limit stopped [--chromium]   # the stopped origins (Chromium keys)
    python3 phase.py browser-mode    # the origins read through Chromium only (W6-B)

Two append-only files in `<outputs>/checks/`, both in the bundle:

`phase-log.jsonl`, one JSON object per mark, in the format eval/README.md defines (the eval
parses it): `{"phase": "P3", "event": "start"|"end", "at": "...Z"}`; every end line also
carries the phase's `pages_fetched` and `pages_rendered` from the page counters, and P3's
end line `pages_inventoried` when given (finalize.py's `### Counts` reads them):

    python3 phase.py end P3 --pages-inventoried 480

A revision round opens only before page_budget.REVISION_DEADLINE_MINUTES of run time (past
it the finalized bundle ships as it is). Inside a revision round each fix ends with P8 and
finalize.py, and the round goes on with the next phase it redoes (`start P7` after P8 has
ended in that round), so an interrupt at the time cap keeps the last finalized bundle.
A revision round adds `{"event": "revise", "round": N, "for": "grader"|"self", "at": "...Z"}`
(a line without `for` is a grader round); a grader round also carries `feedback_sha256`, the
sha256 of the grader's message it answers. A grader round opens only for a grader verdict
(`--feedback`, never empty, never one an earlier round already answered): a fix found before
the first verdict, or between verdicts, is `revise self`. Each grader round's verdict is
also appended to `checks/grader-rounds.json` (the outcome loop gives each grader the bundle
alone; the rubric has the next grader read it so a later round never reverses an earlier one). Grader rounds and self-fix rounds are counted
apart: at most MAX_REVISIONS of each, so a self-fix never uses up a round the grader asks for. Each mark is also
printed as one line `VQ_PHASE {...}` (the same object), so the attribution still works from
the session's event log when the bundle never arrives.

`pages.jsonl`, the append-only load log: one line per page the playbook's helpers fetched
(plain HTTP) or rendered (Chromium), `{"at", "round", "phase", "kind": "fetch"|"render",
"n", "by", "url"}`, for the cost per phase. The helpers (`probe.py`, `pages.py`,
`check_facts.py`) call `load` before every page: it paces the load (at least
page_budget.MIN_LOAD_INTERVAL_S after the previous one) and logs it in the OPEN phase. The
test kit (Node) asks `gate` before its run and logs what it loaded (`load --n N`) after.
There is no page count to stay under: the dollar budget and the time cap are the run's
limits. With no phase open nothing is fetched or rendered; after P8 has ended (finalize.py
ends it, for a blocked site too) only a revision round (`revise`, then the phase being
redone) may fetch or render again.

`rate-limit.json` (only when the site answered 429/503): the per-origin backoff state the
wrappers share (page_budget.RateLimiter: Retry-After honoured up to 120 s a wait, else an
exponential backoff with jitter; an origin still refusing after 5 backed-off retries in a
row, or past 600 s waited, is stopped for the run as `rate_limited`). finalize.py raises a
stopped origin in report.md and sets the bundle partial. Plain HTTP and Chromium have their
own keys per origin (`<origin>` and `<origin>#chromium`, page_budget.chromium_key): a plain
GET's stop never stops a Chromium load (DECISIONS W6-A); `rate-limit ... --chromium` asks
for an origin's Chromium key (the test kit's, whose stopped list is Chromium stops only).

`browser-mode.json` (DECISIONS W6-B): the origins whose plain HTTP is refused while Chromium
reads them (probe.py records it at P1: a 429/503, or a 401/403 block, to plain HTTP with
Chromium 200). Every later read of
such an origin (pages.py fetch, check_facts.py, P2's protocol and sitemap GETs) goes
through Chromium under its Chromium key, counted as before; no plain retries. Its
`chromium_blocked` section is the inverse ("browser blocked, plain HTTP reads"): Chromium got
a bot check at P1 that did not clear while a plain GET read the page. The site is not
blocked; the run reads it over plain HTTP, and `start P3`-`start P7` print a line asking for
`probe.py --chromium-retry` (one Chromium load of `/` per such origin, once per phase).

In a session (`$VQ_OUTPUTS` is set, or `/mnt/session/outputs` exists) the counters always
live in the session's outputs, whatever `--outputs` says, and a missing phase log refuses
every page instead of leaving it uncounted. Only a local test of one script outside a
session counts nothing.

Marks are validated as they are written: phases run in order (P0-P2 may be re-run until P3
starts), an end needs its start, `start P8` from an earlier phase stops early and marks the
phases in between as skipped (in a targeted refresh, whose first message carries `focus`,
`start P6` after P2 marks P3-P5 skipped: their work is the previous version's), and
starting the next phase closes the open one. finalize.py
checks the whole log with `validate_log` and refuses a malformed or incomplete one.
`end P5` (and `start P6`/`P7` while P5 is open) refuses, listing them, while a one-off page
(discovery.json `one_off_pages`, the home page's menu and footer links) has no line in the
load log: P5 reads each one (`leaving_p5_problems`).

Standard library only (it runs before setup.sh has installed anything). What a page is,
the pacing and the backoff are page_budget.py's (the module the eval's guard imports too).
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import sys
from collections.abc import Generator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final
from urllib.parse import unquote, urljoin, urlsplit

sys.dont_write_bytecode = True  # no __pycache__ in the skill dir (ant apply uploads it)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import page_budget  # noqa: E402  (sibling module, stdlib only)

PHASES: Final = ("P0", "P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8")
PHASE_NAMES: Final = {
    "P0": "Setup",
    "P1": "Reachability",
    "P2": "Protocols",
    "P3": "Inventory",
    "P4": "Questions",
    "P5": "Knowledge",
    "P6": "Adapter",
    "P7": "Checks",
    "P8": "Report",
}


# What a page is, the pacing, the rate-limit backoff and the counter lines live in
# page_budget.py next to this file: the one module the load wrapper and the eval's guard
# both import.
TOTAL_MINUTES_CAP: Final = page_budget.TOTAL_MINUTES_CAP
REVISION_DEADLINE_MINUTES: Final = page_budget.REVISION_DEADLINE_MINUTES
#: Paces the pages this process loads one at a time (`load --url`: probe.py, pages.py).
PACER: Final = page_budget.Pacer()
# Grader revision rounds: the eval's outcome max_iterations (run_eval.py), never more.
MAX_REVISIONS: Final = 3
# The explorer's own fix rounds after finalize (`revise self`), counted apart from the
# grader's: a self-fix never uses up a grader round.
SELF_FIX_MAX: Final = 3
#: Who opened a revision round: the grader's request, or the explorer's own fix.
REVISE_FOR: Final = ("grader", "self")
# A revision round redoes inventory-to-report work only; setup and the probe are done.
REVISION_PHASES: Final = ("P3", "P4", "P5", "P6", "P7", "P8")
KINDS: Final = {"fetch": "plain GETs", "render": "Chromium pages"}

LOG_NAME: Final = "checks/phase-log.jsonl"
LEDGER_NAME: Final = "checks/pages.jsonl"
#: The per-origin rate-limit state (written only when a site answered 429/503).
RATE_LIMIT_NAME: Final = "checks/rate-limit.json"
#: The origins every later read goes through Chromium for (DECISIONS W6-B: plain HTTP was
#: refused at P1 while Chromium read the site, or plain HTTP was stopped as rate_limited).
BROWSER_MODE_NAME: Final = "checks/browser-mode.json"
# finalize.py moves phase-log lines that break the order here (the log stays valid).
REJECTED_NAME: Final = "checks/phase-log.rejected.jsonl"
DEFAULT_OUTPUTS: Final = "/mnt/session/outputs"
# Set by the offline test suite only: outside a session, a script may run without a phase
# log and count nothing. In a session it changes nothing the agent could use.
LOCAL_TEST_ENV: Final = "VQ_LOCAL_TEST"
COUNT_KEYS: Final = ("pages_inventoried", "pages_fetched", "pages_rendered")


class PhaseError(ValueError):
    """A mark that would break the phase order (the message says what to do)."""


class LoadRefused(Exception):
    """A page with no phase open, or after the bundle is finalized (the message says why;
    `finalized` tells the two apart: the test kit runs outside a phase with a warning, never
    after finalize)."""

    def __init__(self, message: str, *, finalized: bool = False) -> None:
        super().__init__(message)
        self.finalized = finalized


#: The Chromium the sandbox image ships (setup.sh finds it under $PLAYWRIGHT_BROWSERS_PATH and
#: exports its path here): every script launches it by path, so the pinned Playwright never
#: downloads a browser of its own revision (the image may ship an older one).
CHROMIUM_ENV: Final = "VQ_CHROMIUM"


def chromium_executable() -> str | None:
    """Playwright `launch(executable_path=...)`: the image's Chromium when setup.sh found one
    ($VQ_CHROMIUM), else None (Playwright's own browser)."""
    path = os.environ.get(CHROMIUM_ENV, "")
    return path if path and Path(path).is_file() else None


def outputs_dir(value: str | None = None) -> Path:
    return Path(value or os.environ.get("VQ_OUTPUTS") or DEFAULT_OUTPUTS)


def session_outputs() -> Path | None:
    """The session's own outputs dir, where the page counters always live: $VQ_OUTPUTS
    when set (the sandbox's is /mnt/session/outputs; the study kit names its own, which
    wins even where a /mnt/session/outputs exists), else /mnt/session/outputs when it
    exists; None outside a session (a local test with VQ_LOCAL_TEST=1)."""
    value = os.environ.get("VQ_OUTPUTS")
    local = os.environ.get(LOCAL_TEST_ENV) == "1"
    if value and not local:
        return Path(value)
    if Path(DEFAULT_OUTPUTS).is_dir():
        return Path(DEFAULT_OUTPUTS)
    if local:
        return None
    return Path(value) if value else None


def revision_deadline_applies() -> bool:
    """Whether REVISION_DEADLINE_MINUTES holds: in a managed session. A self study (the
    study kit, `$VQ_KIT` set) has no time cap to protect, and a local test no session."""
    return session_outputs() is not None and not os.environ.get("VQ_KIT")


def counting_outputs(outputs: Path) -> Path:
    """Where `load` logs: the session's outputs in a session, whatever directory the caller
    names (a copied bundle or an empty dir has no log of its own)."""
    return session_outputs() or outputs


def now_iso(now: datetime | None = None) -> str:
    moment = (now or datetime.now(UTC)).astimezone(UTC)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse(ts: Any) -> datetime | None:
    if not isinstance(ts, str) or not ts:
        return None
    try:
        return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
    except ValueError:
        return None


def _rows(path: Path) -> list[tuple[int, Any]]:
    """(line number, parsed JSON or None) for every non-empty line."""
    if not path.is_file():
        return []
    out: list[tuple[int, Any]] = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            out.append((n, json.loads(line)))
        except json.JSONDecodeError:
            out.append((n, None))
    return out


def read_log(outputs: Path) -> list[dict[str, Any]]:
    """Every start/end mark so far, in file order (other lines are skipped)."""
    return [
        row
        for _, row in _rows(outputs / LOG_NAME)
        if isinstance(row, dict)
        and row.get("phase") in PHASES
        and row.get("event") in ("start", "end")  # pyright: ignore[reportUnknownMemberType]
    ]


# ─── The phase order, replayed from the log ───────────────────────────────────


@dataclass
class LogState:
    round: int = 0  # 0 = the main pass; N = revision round N (grader and self together)
    grader_rounds: int = 0  # revision rounds the grader asked for (MAX_REVISIONS)
    self_rounds: int = 0  # the explorer's own fix rounds (SELF_FIX_MAX)
    feedback: set[str] = field(default_factory=set[str])  # grader verdicts already answered
    open: str | None = None
    closed: bool = False  # P8 ended in this round: the bundle is (to be) finalized
    started: list[str] = field(default_factory=list[str])  # this round, in order
    done: dict[str, set[int]] = field(default_factory=dict[str, set[int]])  # phase -> rounds
    ran: dict[str, set[int]] = field(default_factory=dict[str, set[int]])  # not skipped
    bad_lines: list[int] = field(default_factory=list[int])  # strict: lines that broke it
    last_at: datetime | None = None
    problems: list[str] = field(default_factory=list[str])

    def completed(self, p: str, round_: int | None = None) -> bool:
        return (self.round if round_ is None else round_) in self.done.get(p, set())


def _idx(p: str) -> int:
    return PHASES.index(p)


#: A targeted refresh (the first message's `focus`) reuses the previous version's inventory,
#: questions and knowledge: from P2 it goes straight to P6 (`phase.py start P6` marks these
#: skipped), redoes the focused actions in P6-P7 and reports in P8.
FOCUS_SKIPPED: Final = ("P3", "P4", "P5")
FOCUS_RESUME: Final = "P6"


def check_start(state: LogState, p: str, *, focus: bool = False) -> list[str]:
    """Phases that must be marked skipped first (`start P8` skips; in a focus run `start P6`
    skips P3-P5 too); raises PhaseError when `start p` breaks the order."""
    if state.closed:
        if state.round > 0 and p in REVISION_PHASES:
            return []  # the revision round goes on after the finalize that saved its last fix
        raise PhaseError(
            "P8 has ended: the run is finalized and nothing more starts. Only for a grader "
            "revision (`phase.py revise grader`) or your own fix (`phase.py revise self`), then "
            "start the phase you redo (P3-P8)."
        )
    if state.open == p:
        raise PhaseError(f"{p} is already started")
    if state.open is not None and _idx(p) < _idx(state.open):
        raise PhaseError(f"{state.open} is open: phases run in order, {p} cannot start now")
    if state.round > 0:
        if p not in REVISION_PHASES:
            raise PhaseError(f"a revision round redoes P3-P8 only, not {p}")
        hi = max((_idx(s) for s in state.started), default=-1)
        if _idx(p) < hi:
            raise PhaseError(f"{PHASES[hi]} has run in this revision round: {p} cannot start again")
        return []
    if not state.started:
        return []
    hi = max(_idx(s) for s in state.started)
    if _idx(p) < hi and hi > _idx("P2"):
        raise PhaseError(
            f"{PHASES[hi]} has already run: phases run in order (only P0-P2 may be re-run, "
            "until P3 starts)"
        )
    lo = min(_idx(s) for s in state.started)
    missing = [q for q in PHASES[lo : _idx(p)] if not state.completed(q) and q != state.open]
    if focus and p == FOCUS_RESUME and missing and set(missing) <= set(FOCUS_SKIPPED):
        return missing  # a targeted refresh: the previous version's P3-P5 work is reused
    if missing and p != "P8":
        q = missing[0]
        raise PhaseError(
            f"{q} {PHASE_NAMES[q]} has not run: start {q} first (phases run in order; "
            "`phase.py start P8` stops early and marks the phases in between skipped)"
        )
    return missing


def _apply(state: LogState, row: dict[str, Any]) -> None:
    """Advance `state` by one valid line (raises PhaseError when the line breaks the order)."""
    event, p = row.get("event"), row.get("phase")
    if event == "revise":
        if state.open is not None or not state.closed:
            raise PhaseError("a revision round starts only after P8 has ended (after finalize)")
        if row.get("for", "grader") == "self":
            if state.self_rounds >= SELF_FIX_MAX:
                raise PhaseError(f"at most {SELF_FIX_MAX} self-fix rounds after finalize")
            state.self_rounds += 1
        else:
            if state.grader_rounds >= MAX_REVISIONS:
                raise PhaseError(
                    f"at most {MAX_REVISIONS} grader revision rounds (the grader's iterations)"
                )
            sha: Any = row.get("feedback_sha256")
            if isinstance(sha, str) and sha in state.feedback:
                raise PhaseError(
                    "that grader verdict already opened a revision round: one round per "
                    "verdict (a further fix of your own is `revise self`)"
                )
            if isinstance(sha, str):
                state.feedback.add(sha)
            state.grader_rounds += 1
        state.round += 1
        state.closed = False
        state.started = []
        return
    if event == "start":
        if state.open is not None and state.open != p:
            raise PhaseError(f"{p} started while {state.open} was open (no end line)")
        check_start(state, str(p))
        if state.closed:  # a revision round goes on after a finalize
            state.closed = False
            state.started = []
        state.open = str(p)
        state.started.append(str(p))
        if not row.get("skipped"):
            state.ran.setdefault(str(p), set()).add(state.round)
        return
    if state.open != p:
        raise PhaseError(
            f"{p} is not open (open: {state.open or 'none'}): start it before its work"
        )
    state.open = None
    state.done.setdefault(str(p), set()).add(state.round)
    state.closed = p == "P8"


def _row_problem(row: Any) -> str | None:
    if not isinstance(row, dict):
        return "not a JSON object"
    event = row.get("event")  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
    if event not in ("start", "end", "revise"):
        return f"unknown event {event!r} (start, end or revise; phase.py writes every line)"
    if event == "revise" and row.get("for", "grader") not in REVISE_FOR:  # pyright: ignore[reportUnknownMemberType]
        return "a revise line's `for` is grader or self"
    if event != "revise" and row.get("phase") not in PHASES:  # pyright: ignore[reportUnknownMemberType]
        return "needs a phase P0-P8"
    if _parse(row.get("at")) is None:  # pyright: ignore[reportUnknownMemberType]
        return "needs an ISO time (YYYY-MM-DDTHH:MM:SSZ)"
    return None


def replay(outputs: Path, *, strict: bool = False) -> LogState:
    """The log's state. Lenient (marks, load): lines that break the order are skipped.
    Strict (validate_log): every such line is a problem."""
    state = LogState()
    for n, row in _rows(outputs / LOG_NAME):
        problem = _row_problem(row)
        if problem is None:
            at = _parse(row.get("at"))
            if strict and at is not None and state.last_at is not None and at < state.last_at:
                problem = "time goes backwards"
            else:
                try:
                    _apply(state, row)
                    state.last_at = at
                except PhaseError as exc:
                    problem = str(exc)
        if problem is not None:
            state.problems.append(f"line {n}: {problem}")
            state.bad_lines.append(n)
    return state


def validate_log(outputs: Path, *, blocked: bool = False) -> list[str]:
    """What is wrong with the phase log for a finished run ([] when it is complete):
    every line written by phase.py, in order, times monotonic; P0-P8 each started and
    ended in the main pass (P0-P1 for a blocked site), no phase left open, and a revision
    round ended with P8. The page counters must parse too."""
    path = outputs / LOG_NAME
    if not path.is_file():
        return [f"{LOG_NAME} is missing: phase.py writes it from P0 (setup.sh) on"]
    state = replay(outputs, strict=True)
    problems = list(state.problems)
    needed = PHASES[:2] if blocked else PHASES
    missing = [p for p in needed if not state.completed(p, 0)]
    if blocked:  # P0-P1 really ran (a block is found in P1, never marked skipped)
        missing = [p for p in needed if p in missing or 0 not in state.ran.get(p, set())]
    if missing:
        problems.append(
            f"the main pass never completed {', '.join(missing)} (each phase needs a start and an end)"
        )
    if blocked:
        # A blocked site stops after P1: P2-P7 only as skipped marks, then P8 (finalize).
        worked = [p for p in PHASES[2:-1] if state.ran.get(p)]
        if worked:
            problems.append(
                f"a blocked site stops after P1, but {', '.join(worked)} ran (no work after"
                " the block)"
            )
    if state.open is not None:
        problems.append(f"{state.open} is still open: end it (`phase.py end {state.open}`)")
    elif state.round > 0 and not state.closed:
        problems.append(f"revision round {state.round} has not ended with P8")
    problems += ledger_problems(outputs)
    return problems


def ledger_problems(outputs: Path) -> list[str]:
    """What is wrong with checks/pages.jsonl: every line phase.py's (a phase, a kind, a
    positive count, the helper that loaded)."""
    problems: list[str] = []
    for n, row in _rows(outputs / LEDGER_NAME):
        if not (
            isinstance(row, dict)
            and row.get("kind") in KINDS  # pyright: ignore[reportUnknownMemberType]
            and row.get("phase") in PHASES  # pyright: ignore[reportUnknownMemberType]
            and isinstance(row.get("n"), int)  # pyright: ignore[reportUnknownMemberType]
            and not isinstance(row.get("n"), bool)  # pyright: ignore[reportUnknownMemberType]
            and row.get("n") > 0  # pyright: ignore[reportUnknownMemberType,reportOptionalOperand]
            and isinstance(row.get("by"), str)  # pyright: ignore[reportUnknownMemberType]
        ):
            problems.append(f"{LEDGER_NAME} line {n}: not a load written by phase.py")
    return problems


def quarantine(outputs: Path) -> list[str]:
    """Move the phase-log lines that break the order (or are not phase.py's) to
    REJECTED_NAME, so the rest is a log phase.py could have written; returns one message per
    moved line (finalize prints them). The page counters are never touched."""
    path = outputs / LOG_NAME
    if not path.is_file():
        return []
    state = replay(outputs, strict=True)
    if not state.bad_lines:
        return []
    bad = set(state.bad_lines)
    lines = path.read_text(encoding="utf-8").splitlines()
    keep: list[str] = []
    moved: list[str] = []
    for n, line in enumerate(lines, start=1):
        (moved if n in bad and line.strip() else keep).append(line)
    with (outputs / REJECTED_NAME).open("a", encoding="utf-8") as fh:
        fh.write("".join(m + "\n" for m in moved))
    path.write_text("".join(k + "\n" for k in keep), encoding="utf-8")
    return [f"{LOG_NAME} {p}: moved to {REJECTED_NAME}" for p in state.problems]


# ─── Marks ────────────────────────────────────────────────────────────────────


def _append(path: Path, record: dict[str, Any], *, echo: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:  # append-only: one line per mark
        fh.write(json.dumps(record, sort_keys=True) + "\n")
    if echo:
        print("VQ_PHASE " + json.dumps(record, sort_keys=True), flush=True)


def _end_record(outputs: Path, p: str, at: str, counts: dict[str, int] | None) -> dict[str, Any]:
    record: dict[str, Any] = {"phase": p, "event": "end", "at": at}
    for key, value in (counts or {}).items():
        if key not in COUNT_KEYS:
            raise ValueError(f"unknown count {key!r}; one of {', '.join(COUNT_KEYS)}")
        if value < 0:
            raise ValueError(f"{key} must be >= 0")
        record[key] = int(value)
    if (outputs / LEDGER_NAME).is_file():
        used = pages_used(outputs)
        record.setdefault("pages_fetched", used.get((p, "fetch"), 0))
        record.setdefault("pages_rendered", used.get((p, "render"), 0))
    return record


def mark(
    outputs: Path,
    phase: str,
    event: str,
    now: datetime | None = None,
    counts: dict[str, int] | None = None,
) -> dict[str, Any]:
    """Append `event` ("start" or "end") for `phase`, after checking it keeps the order;
    returns the line it wrote (raises PhaseError, a ValueError, when it would not).

    `start` closes the open earlier phase first, and `start P8` marks phases never run as
    skipped (a start and an end, `"skipped": true`); so does `start P6` in a targeted refresh
    for P3-P5 (FOCUS_SKIPPED)."""
    if phase not in PHASES:
        raise ValueError(f"unknown phase {phase!r}; one of {', '.join(PHASES)}")
    if event not in ("start", "end"):
        raise ValueError("event must be 'start' or 'end'")
    if counts and event != "end":
        raise ValueError("page counts go on an end mark")
    at = now_iso(now)
    path = outputs / LOG_NAME
    state = replay(outputs)
    if event == "end":
        if state.open != phase:
            raise PhaseError(
                f"{phase} is not open (open: {state.open or 'none'}): "
                f"`phase.py start {phase}` comes before the phase's work"
            )
        record = _end_record(outputs, phase, at, counts)
        _append(path, record, echo=True)
        return record
    if state.open is not None and state.open != phase and _idx(phase) > _idx(state.open):
        _append(path, _end_record(outputs, state.open, at, None) | {"auto": True}, echo=True)
        state.done.setdefault(state.open, set()).add(state.round)
        state.closed = state.open == "P8"
        state.open = None
    for q in check_start(state, phase, focus=focus_run() is not None):
        _append(path, {"phase": q, "event": "start", "at": at, "skipped": True}, echo=True)
        _append(path, {"phase": q, "event": "end", "at": at, "skipped": True}, echo=True)
    record = {"phase": phase, "event": "start", "at": at}
    _append(path, record, echo=True)
    return record


#: Shorter than this is not a grader's verdict (a verdict names what to fix).
FEEDBACK_MIN_CHARS: Final = 20
NO_VERDICT: Final = (
    "a grader round needs the grader's verdict: save its message as it came to a file and "
    "pass `--feedback <file>`. No verdict yet (before the first grade, or a fix you found "
    "yourself)? Use `phase.py revise self`: it never uses up a grader round"
)


def revise(
    outputs: Path,
    now: datetime | None = None,
    by: str = "grader",
    feedback: str | None = None,
) -> dict[str, Any]:
    """Open a revision round after P8 has ended: `by` "grader" (a grader verdict asked, its
    message in `feedback`; at most MAX_REVISIONS, one per verdict) or "self" (the explorer's
    own fix; at most SELF_FIX_MAX, never a grader round)."""
    if by not in REVISE_FOR:
        raise PhaseError(f"revise is for one of {', '.join(REVISE_FOR)}, not {by!r}")
    spent = total_minutes(outputs, now)
    if revision_deadline_applies() and spent >= REVISION_DEADLINE_MINUTES:
        raise PhaseError(
            f"the run is {spent:.0f} min in, past the {REVISION_DEADLINE_MINUTES}-minute"
            " revision deadline: no revision round starts now. The finalized bundle ships as"
            " it is; run `phase.py ready` and end your turn"
        )
    state = replay(outputs)
    record: dict[str, Any] = {
        "event": "revise", "round": state.round + 1, "for": by, "at": now_iso(now),
    }  # fmt: skip
    if by == "grader":
        text = " ".join((feedback or "").split())
        if len(text) < FEEDBACK_MIN_CHARS:
            raise PhaseError(NO_VERDICT)
        record["feedback_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    _apply(state, record)  # raises PhaseError when not allowed
    _append(outputs / LOG_NAME, record, echo=True)
    if by == "grader":
        record_grader_round(outputs, record, (feedback or "").strip(), state.grader_rounds)
    return record


#: Each grader verdict a revision round answered, in order (rubric "Facts computed for you":
#: the next grader reads what the earlier rounds asked, so it never asks to reverse one).
GRADER_ROUNDS_NAME: Final = "checks/grader-rounds.json"
#: A verdict kept longer than this is cut (the sha256 is of the whole verdict).
GRADER_VERDICT_MAX_CHARS: Final = 20_000


def read_grader_rounds(outputs: Path) -> list[dict[str, Any]]:
    """The verdicts `checks/grader-rounds.json` holds so far (none when it is missing or
    not phase.py's)."""
    try:
        data: Any = json.loads((outputs / GRADER_ROUNDS_NAME).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    rounds: Any = data.get("rounds") if isinstance(data, dict) else None  # pyright: ignore[reportUnknownMemberType]
    return [r for r in rounds if isinstance(r, dict)] if isinstance(rounds, list) else []  # pyright: ignore[reportUnknownVariableType]


def record_grader_round(
    outputs: Path, record: dict[str, Any], verdict: str, grader_round: int
) -> None:
    """Append the verdict a grader round answers to `checks/grader-rounds.json` (written
    only here, by `revise grader --feedback`): the Managed Agents outcome loop gives each
    grader the bundle alone, so this is how a later round knows what an earlier one asked
    (test run 2026-11-09: round 3 demanded what round 2 had removed)."""
    rounds = read_grader_rounds(outputs)
    rounds.append(
        {
            "grader_round": grader_round,
            "revision_round": record["round"],
            "at": record["at"],
            "feedback_sha256": record["feedback_sha256"],
            "verdict": verdict[:GRADER_VERDICT_MAX_CHARS],
        }
    )
    path = outputs / GRADER_ROUNDS_NAME
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = {
        "note": (
            "Written by phase.py revise grader: each grader verdict a revision round "
            "answered, in order. A later round never asks to reverse what an earlier round "
            "asked unless a fact in the bundle changed (rubric)."
        ),
        "rounds": rounds,
    }
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# ─── Ready to hand in (before the turn ends: the grader reads the bundle then) ─


#: Written by finalize.py last: every other bundle file is older unless edited after it.
BUNDLE_SHA_NAME: Final = "bundle.sha256"
BUNDLE_FILES: Final = frozenset({"bundle.tar.gz", BUNDLE_SHA_NAME})


def _kit_scripts() -> Path | None:
    """The test kit's scripts next to this playbook (`$VQ_SKILLS` first)."""
    places = [Path(__file__).resolve().parents[2] / "site-test-kit" / "scripts"]
    if skills := os.environ.get("VQ_SKILLS"):
        places.insert(0, Path(skills) / "site-test-kit" / "scripts")
    return next((p for p in places if (p / "result_cache.py").is_file()), None)


def untested_targets(outputs: Path) -> list[str] | None:
    """The test kit's targets (`tool:<id>`, `component:...`, `page:<id>`, `listing:<id>`,
    `reads`) of the adapter.json on disk that no kit run tried on their current definition:
    the kit's result cache has no entry for them on today's key. [] when every one was
    tried (pass or fail) or there is no adapter.json; None when it cannot tell (the kit's
    scripts or sitekit missing, an adapter.json that does not parse)."""
    if not (outputs / "adapter.json").is_file():
        return []
    scripts = _kit_scripts()
    if scripts is None:
        return None
    if str(scripts) not in sys.path:
        sys.path.insert(0, str(scripts))
    try:
        import result_cache  # pyright: ignore[reportMissingImports]

        keys: dict[str, str] = result_cache.current_keys(outputs)  # pyright: ignore[reportUnknownMemberType]
        entries: Any = result_cache.load_cache(outputs).get("entries") or {}  # pyright: ignore[reportUnknownMemberType]
    except ImportError:
        return None
    if not keys:
        return None
    return [
        t for t, key in sorted(keys.items())
        if not isinstance(entries.get(t), dict) or entries[t].get("key") != key
    ]  # fmt: skip


def edited_after_finalize(outputs: Path) -> list[str]:
    """Bundle files changed after finalize.py packed the bundle (newer than bundle.sha256)."""
    sha = outputs / BUNDLE_SHA_NAME
    if not sha.is_file():
        return []
    packed = sha.stat().st_mtime_ns
    return sorted(
        p.relative_to(outputs).as_posix()
        for p in outputs.rglob("*")
        if p.is_file() and p.name not in BUNDLE_FILES and p.stat().st_mtime_ns > packed
    )


def ready_problems(outputs: Path) -> list[str]:
    """What still stands between the bundle on disk and handing it in ([] = ready): the
    run is finalized (P8 ended, bundle packed), every tool and page-map entry changed since
    was tried by the test kit, and nothing was edited after finalize.py. Ending the turn
    hands the bundle to the grader: a stale bundle spends a grader round on nothing."""
    problems: list[str] = []
    state = replay(outputs)
    if state.open is not None or not state.closed:
        problems.append(
            "not finalized: finish the phase you are in, then run finalize.py"
            + (f" (open: {state.open})" if state.open else "")
        )
    elif not (outputs / BUNDLE_SHA_NAME).is_file():
        problems.append("no bundle.sha256: run finalize.py")
    untested = untested_targets(outputs)
    if untested:
        shown = ",".join(untested[:12]) + (
            f" (+{len(untested) - 12} more)" if len(untested) > 12 else ""
        )
        problems.append(
            f"adapter.json changed after the last test kit run: {len(untested)} target(s) "
            f"never tried on their current definition: {shown}. Open a round (`revise self`, "
            "or the grader round you are in), start P7, run the test kit (a plain run tries "
            "only these), then finalize.py"
        )
    if edited := edited_after_finalize(outputs):
        problems.append(
            "edited after finalize.py: "
            + ", ".join(edited[:8])
            + (" ..." if len(edited) > 8 else "")
            + ". Run finalize.py again"
        )
    return problems


#: Component hints a reveal cue opens (a tab set, a section, a dialog, a carousel).
_REVEAL_HINTS: Final = frozenset({"tabs", "section", "accordion", "popup", "carousel"})


def ready_notes(outputs: Path) -> list[str]:
    """What `ready` says without holding the bundle back (owner decision 2026-11-11): a
    site with tabs, sections, dialogs or carousels whose reveal steps never ran
    (`reveals.py plan`, `prove_reveals.mjs`): the voice agent cannot open them on screen.
    finalize.py names the same in report.md."""
    try:
        adapter = json.loads((outputs / "adapter.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    n = sum(
        1
        for pt in adapter.get("page_types") or []
        for c in pt.get("components") or []
        if isinstance(c, dict) and c.get("hint") in _REVEAL_HINTS
    )
    if not n:
        return []
    if not (outputs / "checks" / "reveal-plan.json").is_file():
        return [
            f"{n} tab, section, dialog or carousel component(s) and the reveal steps never ran"
            " (site-test-kit: reveals.py plan, prove_reveals.mjs, reveals.py apply): none of"
            " them is offered. Not required; run them in P7 when time allows."
        ]
    if not (outputs / "checks" / "reveal-proofs.json").is_file():
        return ["reveals planned but never proven (prove_reveals.mjs): none of them is offered."]
    return []


# ─── Page counters (checks/pages.jsonl) ───────────────────────────────────────


@contextlib.contextmanager
def _locked(path: Path) -> Generator[None]:
    """Serialise check-and-append across processes (the test kit runs beside the agent):
    an exclusive lock on the counter file itself (no lock file is left in the bundle)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as fh:
        try:
            import fcntl
        except ImportError:  # pragma: no cover - not POSIX
            yield
            return
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def run_used(outputs: Path, kind: str) -> int:
    """Pages of `kind` counted over the whole run (every phase, every round)."""
    return sum(v for (_, k), v in pages_used(outputs).items() if k == kind)


def run_input() -> Any:
    """The run's first message as the playbook saved it (`$VQ_WORK/input.json`; ~/vq-work in
    a session), or None when there is none (a local test)."""
    work = os.environ.get("VQ_WORK")
    path = Path(work) if work else Path.home() / "vq-work"
    try:
        return json.loads((path / "input.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def focus_run() -> dict[str, Any] | None:
    """The first message's `focus` ({actions, feedback}) when this run is a targeted refresh
    (LIFECYCLE v2 Part 3), else None."""
    return page_budget.focus_from_input(run_input())


def pages_used(outputs: Path) -> dict[tuple[str, str], int]:
    """(phase, kind) -> pages counted so far, over the main pass and every revision."""
    used: dict[tuple[str, str], int] = {}
    for _, row in _rows(outputs / LEDGER_NAME):
        if isinstance(row, dict) and isinstance(row.get("n"), int):  # pyright: ignore[reportUnknownMemberType]
            key = (str(row.get("phase")), str(row.get("kind")))  # pyright: ignore[reportUnknownMemberType,reportUnknownArgumentType]
            used[key] = used.get(key, 0) + int(row["n"])  # pyright: ignore[reportUnknownArgumentType]
    return used


@dataclass(frozen=True)
class Load:
    phase: str | None  # None: no phase log here (outside a playbook run), not logged
    in_phase: int = 0  # loads of this kind the phase has logged, this one included

    def as_json(self) -> dict[str, Any]:
        return {"phase": self.phase, "in_phase": self.in_phase}


def gate(outputs: Path) -> str | None:
    """The open phase, or None outside a playbook run (no phase log, not in a session);
    raises LoadRefused when nothing may load: no phase open, or the bundle is finalized
    (only a grader revision round loads again after P8)."""
    outputs = counting_outputs(outputs)
    if not (outputs / LOG_NAME).is_file():
        if session_outputs() is not None:
            raise LoadRefused(
                f"no phase log in {outputs} ({LOG_NAME}): setup.sh starts P0 and writes it;"
                " pages load only against the session's own outputs"
            )
        return None
    state = replay(outputs)
    if state.open is None:
        if state.closed:
            raise LoadRefused(
                "P8 has ended (the bundle is finalized): nothing more is fetched or "
                "rendered. Only for a revision round: `phase.py revise grader` (the grader "
                "asked) or `phase.py revise self` (your own fix), then start the phase you redo"
                " (inside a revision round, start the next phase it redoes).",
                finalized=True,
            )
        raise LoadRefused("no phase is open: `phase.py start PN` before fetching or rendering")
    return state.open


def load(
    outputs: Path,
    kind: str,
    *,
    by: str,
    url: str | None = None,
    n: int = 1,
    final: bool = False,
) -> Load:
    """The load wrapper's log step: pace the page `url` (at least MIN_LOAD_INTERVAL_S after
    the previous one), refuse it when nothing may load (`gate`), else append it to the
    load log in the open phase. `n` > 1 logs loads a helper already made and paced itself
    (the test kit, after its run). `final` marks the adapter's final verification run. In a
    session the session's own outputs are logged, whatever `outputs` says; outside one
    (a local test of one script) without a phase log nothing is logged."""
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {', '.join(KINDS)}")
    if n < 1:
        raise ValueError("n must be >= 1")
    if url:
        PACER.wait(url)
    outputs = counting_outputs(outputs)
    if gate(outputs) is None:
        return Load(None)  # outside a playbook run: nothing to log into
    ledger = outputs / LEDGER_NAME
    with _locked(ledger):
        p = gate(outputs)  # again under the lock: the phase may have closed meanwhile
        assert p is not None
        record: dict[str, Any] = {"at": now_iso(), "round": replay(outputs).round, "phase": p,
                                  "kind": kind, "n": n, "by": by}  # fmt: skip
        if final:
            record["final"] = True
        if url:
            record["url"] = url[:300]
        _append(ledger, record, echo=False)
        in_phase = pages_used(outputs).get((p, kind), 0)
    return Load(p, in_phase=in_phase)


def totals(outputs: Path) -> dict[str, int]:
    """Pages fetched and rendered over the whole run (what report.md states)."""
    used = pages_used(outputs)
    return {
        "pages_fetched": sum(v for (_, k), v in used.items() if k == "fetch"),
        "pages_rendered": sum(v for (_, k), v in used.items() if k == "render"),
    }


# ─── Knowledge reading (P5): every one-off page is read ───────────────────────
#
# Confuturo (2026-11-10): P5 loaded 0 pages in 0 s against a 40-minute plan, and the service
# and help pages of the main menu and footer were never read, so the knowledge said "not on
# the pages read" for what the site states. P5 reads every one-off page: the ones
# discovery.json lists and every page the home page's own navigation (header, menu, footer:
# the probe's inventory.json `navigation`) links to, except a hub and its items (those are
# sampled), the home page, and the pages never sampled or private. "Read" is a line of the
# load log (checks/pages.jsonl) for that page in any phase: the counting loaders are the only
# way a page is read. There is no page ceiling: the run's budget and time cap are its limits.

#: The probe's inventory (P2), under $VQ_WORK.
INVENTORY_REL: Final = "probe/inventory.json"
READING_HOW: Final = (
    "unread_one_off_pages: discovery.json one_off_pages and the home page's navigation"
    " (header, menu and footer links, inventory.json), less hubs and their items, that no"
    " line of checks/pages.jsonl loaded (pages.py, probe.py and check_facts.py log each page)."
)


def work_dir() -> Path:
    """The run's scratch dir ($VQ_WORK; ~/vq-work in a session)."""
    work = os.environ.get("VQ_WORK")
    return Path(work) if work else Path.home() / "vq-work"


def page_key(url: str) -> str:
    """One page whatever its spelling: the path (and query) with no trailing slash, so
    `/x/`, `/x` and `https://host/x` are one page."""
    parts = urlsplit(url.strip())
    segs = [s for s in unquote(parts.path or "/").split("/") if s]
    return "/" + "/".join(segs) + (f"?{parts.query}" if parts.query else "")


def _json_file(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _strs(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [v for v in value if isinstance(v, str)]  # pyright: ignore[reportUnknownVariableType]


def read_page_keys(outputs: Path) -> set[str]:
    """Every page the load log has a line for (any phase, fetched or rendered)."""
    keys: set[str] = set()
    for _, row in _rows(outputs / LEDGER_NAME):
        url: Any = row.get("url") if isinstance(row, dict) else None  # pyright: ignore[reportUnknownMemberType]
        if isinstance(url, str):
            keys.add(page_key(url))
    return keys


def one_off_pages(outputs: Path, work: Path | None = None) -> list[str]:
    """The one-off pages P5 reads, in order: discovery.json `one_off_pages`, then the home
    page's navigation (inventory.json), less the home page, hubs and their items, and the
    pages never sampled or private."""
    disc: Any = _json_file(outputs / "discovery.json")
    inv: Any = _json_file((work or work_dir()) / INVENTORY_REL)
    pi: Any = disc.get("page_inventory") if isinstance(disc, dict) else None  # pyright: ignore[reportUnknownMemberType]
    listed = _strs(pi.get("one_off_pages") if isinstance(pi, dict) else None)  # pyright: ignore[reportUnknownMemberType]
    if not isinstance(inv, dict):
        inv = {}
    hubs: set[str] = set()
    for h in inv.get("hubs") or []:  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
        path: Any = h.get("path") if isinstance(h, dict) else None  # pyright: ignore[reportUnknownMemberType]
        if isinstance(path, str):
            hubs.add(page_key(path))
    never: Any = inv.get("never_sampled")  # pyright: ignore[reportUnknownMemberType]
    skip = {page_key(str(p)) for p in (never if isinstance(never, dict) else {})}  # pyright: ignore[reportUnknownVariableType]
    skip |= {page_key(p) for p in _strs(inv.get("private_pages"))}  # pyright: ignore[reportUnknownMemberType]

    def sampled(key: str) -> bool:  # the home page, a hub or one of its items
        return key == "/" or key in hubs or any(key.startswith(h + "/") for h in hubs)

    nav = [u for u in _strs(inv.get("navigation")) if not sampled(page_key(u))]  # pyright: ignore[reportUnknownMemberType]
    out: dict[str, str] = {}
    for u in [*listed, *nav]:
        if (k := page_key(u)) not in skip:
            out.setdefault(k, u)
    return list(out.values())


def _never_read(outputs: Path, work: Path) -> Any:
    """pages.py's own rule for a page it never loads (a refused path, robots.txt, not a
    site origin), so a page no loader may read is never asked for; None without sitekit."""
    try:
        import pages  # pyright: ignore[reportMissingImports]  # sibling; needs sitekit
    except (ImportError, SystemExit):
        return None
    origins: Any = pages.site_origins(outputs)  # pyright: ignore[reportUnknownMemberType]
    if not origins:
        return None
    robots: Any = pages.RobotsRule(work, origins)  # pyright: ignore[reportUnknownMemberType]
    first = str(origins[0])  # pyright: ignore[reportUnknownArgumentType]

    def why_not(url: str) -> Any:
        return pages.never_read(urljoin(first, url), robots)  # pyright: ignore[reportUnknownMemberType]

    return why_not


def unread_one_off_pages(outputs: Path, work: Path | None = None) -> list[str]:
    """The one-off pages (`one_off_pages`) no load-log line reads; [] when an origin was
    stopped as rate-limited (no loader can read it now: the bundle is partial)."""
    work = work or work_dir()
    want = one_off_pages(outputs, work)
    if not want or rate_limited(outputs):
        return []
    seen = read_page_keys(outputs)
    unread = [u for u in want if page_key(u) not in seen]
    why_not = _never_read(outputs, work) if unread else None
    return [u for u in unread if why_not is None or why_not(u) is None]


def reading_facts(outputs: Path, work: Path | None = None) -> dict[str, Any]:
    """What P5 read, for checks/counts.json (finalize.py) and the P5 gate."""
    used = pages_used(outputs)
    return {
        "p5_pages_loaded": used.get(("P5", "fetch"), 0) + used.get(("P5", "render"), 0),
        "one_off_pages": len(one_off_pages(outputs, work)),
        "unread_one_off_pages": unread_one_off_pages(outputs, work),
        "how": READING_HOW,
    }


def leaving_p5_problems(outputs: Path, work: Path | None = None) -> list[str]:
    """Why P5 may not end yet ([] = it may): a one-off page no loader has read."""
    facts = reading_facts(outputs, work)
    unread: list[str] = facts["unread_one_off_pages"]
    if not unread:
        return []
    return [
        f"P5 cannot end: it read {facts['p5_pages_loaded']} page(s), and {len(unread)}"
        " one-off page(s) were never read (discovery.json one_off_pages and the home page's"
        " menu and footer links):",
        *(f"  {u}" for u in unread),
        "Read each one now (`pages.py render --text URL...`, up to 20 a call), put what it"
        " says into the knowledge, then end P5. There is no page ceiling.",
    ]


# ─── Rate limits (checks/rate-limit.json) ─────────────────────────────────────


class RateFile:
    """page_budget.RateStore in `<outputs>/checks/rate-limit.json` ({"origins": {origin:
    record}}), under the same kind of lock as the page counters, so every helper of the run
    (pages.py, check_facts.py, the test kit) shares one backoff per origin. The file is
    written only once a site answered 429/503."""

    def __init__(self, outputs: Path) -> None:
        self.path = outputs / RATE_LIMIT_NAME

    def _load(self) -> dict[str, dict[str, Any]]:
        try:
            doc = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        origins = doc.get("origins") if isinstance(doc, dict) else None  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
        if not isinstance(origins, dict):
            return {}
        return {str(k): dict(v) for k, v in origins.items() if isinstance(v, dict)}  # pyright: ignore[reportUnknownArgumentType,reportUnknownVariableType]

    def update(self, fn: Any) -> Any:
        if not self.path.is_file():
            # Nothing to share yet: decide on an empty state, write only when it changed.
            state: dict[str, dict[str, Any]] = {}
            out = fn(state)
            if state:
                with _locked(self.path):
                    merged = self._load()
                    out = fn(merged)
                    self._write(merged)
            return out
        with _locked(self.path):
            state = self._load()
            before = json.dumps(state, sort_keys=True)
            out = fn(state)
            if json.dumps(state, sort_keys=True) != before:
                self._write(state)
            return out

    def _write(self, state: dict[str, dict[str, Any]]) -> None:
        # Rewritten in place (the lock is held on this file): one JSON document.
        with self.path.open("r+", encoding="utf-8") as fh:
            fh.seek(0)
            fh.truncate()
            fh.write(json.dumps({"origins": state}, indent=2, sort_keys=True) + "\n")


def _rate_file(outputs: Path) -> bool:
    """Whether this run keeps shared state in files (a phase log, or a session)."""
    return (counting_outputs(outputs) / LOG_NAME).is_file() or session_outputs() is not None


def rate_store(outputs: Path) -> page_budget.RateStore:
    """Where this run's rate-limit state lives: the session's outputs in a session (as the
    page counters), the given bundle with a phase log, else memory (a local test)."""
    if _rate_file(outputs):
        return RateFile(counting_outputs(outputs))
    return page_budget.MemoryRateStore()


def announce_rate_limited(record: dict[str, Any]) -> None:
    """The line a stopped origin gets in the session's output (the eval and the event log
    read it), on stderr so no wrapper's own stdout format changes."""
    print(f"{page_budget.RATE_LIMITED_LINE} " + json.dumps(record, sort_keys=True),
          file=sys.stderr, flush=True)  # fmt: skip


def rate_limiter(outputs: Path, **kwargs: Any) -> page_budget.RateLimiter:
    """The run's shared page_budget.RateLimiter (keyword arguments go to it: sleep, now,
    rand, on_stop; on_stop defaults to announcing the stopped origin)."""
    kwargs.setdefault("on_stop", announce_rate_limited)
    return page_budget.RateLimiter(rate_store(outputs), **kwargs)


# ─── Browser mode (checks/browser-mode.json, DECISIONS W6-B) ──────────────────


def _mode_section(outputs: Path, key: str) -> dict[str, dict[str, Any]]:
    """One section of checks/browser-mode.json: {origin: record}."""
    path = counting_outputs(outputs) / BROWSER_MODE_NAME
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    origins = doc.get(key) if isinstance(doc, dict) else None  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
    if not isinstance(origins, dict):
        return {}
    return {str(k): dict(v) for k, v in origins.items() if isinstance(v, dict)}  # pyright: ignore[reportUnknownArgumentType,reportUnknownVariableType]


def _write_mode(outputs: Path, key: str, state: dict[str, dict[str, Any]]) -> None:
    """Replace one section of checks/browser-mode.json, keeping the others (call locked)."""
    path = counting_outputs(outputs) / BROWSER_MODE_NAME
    doc = {k: _mode_section(outputs, k) for k in ("origins", CHROMIUM_BLOCKED_KEY)}
    doc[key] = state
    doc = {k: v for k, v in doc.items() if v or k == "origins"}
    with path.open("r+", encoding="utf-8") as fh:
        fh.seek(0)
        fh.truncate()
        fh.write(json.dumps(doc, indent=2, sort_keys=True) + "\n")


def browser_mode(outputs: Path) -> dict[str, dict[str, Any]]:
    """{origin: record} of the origins read through Chromium only (no plain HTTP)."""
    return _mode_section(outputs, "origins")


def in_browser_mode(outputs: Path, url: str) -> dict[str, Any] | None:
    """The browser-mode record of `url`'s origin, or None (plain HTTP may read it)."""
    return browser_mode(outputs).get(page_budget.origin_of(url.removesuffix(
        page_budget.CHROMIUM_KEY_SUFFIX)))  # fmt: skip


def set_browser_mode(
    outputs: Path,
    origin: str,
    why: str,
    *,
    plain_status: Any = None,
    chromium_status: Any = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Put `origin` in browser mode (kept once: the first record and its reason stand)."""
    key = page_budget.origin_of(origin.removesuffix(page_budget.CHROMIUM_KEY_SUFFIX))
    path = counting_outputs(outputs) / BROWSER_MODE_NAME
    with _locked(path):
        state = browser_mode(outputs)
        if key not in state:
            state[key] = {
                "origin": key,
                "since": now_iso(now),
                "why": why[:300],
                "plain_status": plain_status,
                "chromium_status": chromium_status,
            }
            _write_mode(outputs, "origins", state)
            print(f"VQ_BROWSER_MODE {json.dumps(state[key], sort_keys=True)}", file=sys.stderr,
                  flush=True)  # fmt: skip
        return state[key]


# ─── Browser blocked, plain HTTP reads (checks/browser-mode.json `chromium_blocked`) ──
#
# The inverse of browser mode: Chromium got a bot check at P1 (still there after the
# in-page challenge wait) while a plain GET read the page. The site is NOT blocked (if any
# method reads the page, it is not): the run goes on over plain HTTP, and Chromium is
# retried once at each later phase start (`probe.py --chromium-retry`). A record whose
# Chromium read clears gets `cleared_at` and is no longer listed.

CHROMIUM_BLOCKED_KEY: Final = "chromium_blocked"
#: The phases whose start retries Chromium on a chromium_blocked origin.
CHROMIUM_RETRY_PHASES: Final = ("P3", "P4", "P5", "P6", "P7")


def chromium_blocked(outputs: Path) -> dict[str, dict[str, Any]]:
    """{origin: record} of the origins Chromium is blocked on while plain HTTP reads them."""
    return {
        k: v
        for k, v in _mode_section(outputs, CHROMIUM_BLOCKED_KEY).items()
        if v.get("cleared_at") is None
    }


def _update_chromium_blocked(outputs: Path, origin: str, fn: Any) -> dict[str, Any] | None:
    key = page_budget.origin_of(origin.removesuffix(page_budget.CHROMIUM_KEY_SUFFIX))
    path = counting_outputs(outputs) / BROWSER_MODE_NAME
    with _locked(path):
        state = _mode_section(outputs, CHROMIUM_BLOCKED_KEY)
        rec = fn(state.get(key), key)
        if rec is None:
            return None
        state[key] = rec
        _write_mode(outputs, CHROMIUM_BLOCKED_KEY, state)
        return rec


def set_chromium_blocked(
    outputs: Path,
    origin: str,
    why: str,
    *,
    plain_status: Any = None,
    chromium_status: Any = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Record `origin` as browser blocked, plain HTTP reads (a VQ_CHROMIUM_BLOCKED line)."""

    def fn(_old: dict[str, Any] | None, key: str) -> dict[str, Any]:
        return {
            "origin": key,
            "since": now_iso(now),
            "why": why[:300],
            "mode": "browser blocked, plain HTTP reads",
            "plain_status": plain_status,
            "chromium_status": chromium_status,
            "retries": [],
        }

    rec = _update_chromium_blocked(outputs, origin, fn)
    assert rec is not None
    print(f"VQ_CHROMIUM_BLOCKED {json.dumps(rec, sort_keys=True)}", file=sys.stderr, flush=True)
    return rec


def note_chromium_retry(
    outputs: Path, origin: str, phase: str, why: str, now: datetime | None = None
) -> dict[str, Any] | None:
    """A phase-start Chromium retry that was still blocked."""

    def fn(old: dict[str, Any] | None, _key: str) -> dict[str, Any] | None:
        if old is None:
            return None
        tries = [*old.get("retries", []), {"phase": phase, "at": now_iso(now), "why": why[:300]}]
        return old | {"retried_in": phase, "retries": tries}

    return _update_chromium_blocked(outputs, origin, fn)


def clear_chromium_blocked(
    outputs: Path, origin: str, *, chromium_status: Any = None, now: datetime | None = None
) -> dict[str, Any] | None:
    """Chromium read the origin again: the record is kept, marked cleared."""

    def fn(old: dict[str, Any] | None, _key: str) -> dict[str, Any] | None:
        if old is None:
            return None
        return old | {"cleared_at": now_iso(now), "cleared_status": chromium_status}

    return _update_chromium_blocked(outputs, origin, fn)


def chromium_retry_line(outputs: Path, phase: str) -> str | None:
    """What `phase.py start` prints when Chromium should be retried now, or None."""
    blocked = chromium_blocked(outputs)
    if phase not in CHROMIUM_RETRY_PHASES or not blocked:
        return None
    return (
        f"browser blocked, plain HTTP reads: {', '.join(sorted(blocked))}. Retry Chromium now:"
        ' python3 "$VQ_SKILLS/site-discovery-playbook/scripts/probe.py" --chromium-retry'
    )


def rate_limited(outputs: Path, *, chromium: bool | None = None) -> list[dict[str, Any]]:
    """The origins this run stopped as rate_limited (checks/rate-limit.json), in order;
    `chromium` True: only Chromium keys (`<origin>#chromium`), False: only plain ones."""
    state = RateFile(outputs)._load()  # pyright: ignore[reportPrivateUsage]
    return [
        rec
        for key, rec in sorted(state.items())
        if rec.get("status") == page_budget.RATE_LIMITED
        and (chromium is None or key.endswith(page_budget.CHROMIUM_KEY_SUFFIX) == chromium)
    ]


def rate_limit_command(outputs: Path, action: str, url: str | None, status: int | None,
                       retry_after: str | None, *, chromium: bool = False) -> dict[str, Any]:  # fmt: skip
    """`phase.py rate-limit ...` for the test kit (Node): `refused` decides without waiting
    (the caller waits `wait_s` itself), `ok` ends the origin's streak, `stopped` lists the
    stopped origins (or says whether --url's is). `chromium`: the Chromium key of --url's
    origin (a URL ending in `#chromium` is one already); `stopped` without --url then lists
    the Chromium stops only (W6-A: a plain stop never stops Chromium). Each listed record
    says `chromium` (a Chromium key or not) and `site_origin` (the origin without the key)."""
    limiter = rate_limiter(outputs, sleep=lambda _s: None)
    if url and chromium:
        url = page_budget.chromium_key(url)
    if action == "stopped":
        if url:
            rec = limiter.stopped(url)
            return {
                "stopped": rec is not None,
                "key": page_budget.origin_of(url),
                "why": page_budget.stopped_why(rec) if rec else None,
            }
        recs = rate_limited(counting_outputs(outputs), chromium=True if chromium else None)
        suffix = page_budget.CHROMIUM_KEY_SUFFIX
        return {"origins": [
            rec | {"chromium": str(rec.get("origin", "")).endswith(suffix),
                   "site_origin": str(rec.get("origin", "")).removesuffix(suffix)}
            for rec in recs
        ]}  # fmt: skip
    if not url:
        raise ValueError("rate-limit refused/ok needs --url")
    if action == "ok":
        limiter.ok(url)
        return {"ok": True}
    if status is None:
        raise ValueError("rate-limit refused needs --status")
    d = limiter.refused(url, status, retry_after)
    return {"retry": d.retry, "wait_s": d.waited, "origin": d.origin, "refusals": d.refusals,
            "why": d.why, "stopped": not d.retry,
            "chromium": d.origin.endswith(page_budget.CHROMIUM_KEY_SUFFIX)}  # fmt: skip


# ─── Status ───────────────────────────────────────────────────────────────────


def intervals(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Pair the marks into `{phase, started_at, ended_at | None}` runs. A restart closes
    the open run; an end without a start counts as a zero-length run."""
    runs: list[dict[str, Any]] = []
    open_runs: dict[str, dict[str, Any]] = {}
    for rec in records:
        phase, at = rec["phase"], rec.get("at")
        if rec.get("event") == "start":
            stale = open_runs.pop(phase, None)
            if stale is not None:
                stale["ended_at"] = at
            run: dict[str, Any] = {"phase": phase, "started_at": at, "ended_at": None}
            runs.append(run)
            open_runs[phase] = run
        elif rec.get("event") == "end":
            ended = open_runs.pop(phase, None)
            if ended is None:
                ended = {"phase": phase, "started_at": at}
                runs.append(ended)
            ended["ended_at"] = at
    return runs


def _minutes(rec: dict[str, Any], now: datetime) -> float:
    start = _parse(rec.get("started_at"))
    end = _parse(rec.get("ended_at")) or now
    return 0.0 if start is None else (end - start).total_seconds() / 60


def total_minutes(outputs: Path, now: datetime | None = None) -> float:
    """Minutes since the first phase started (wall clock, what the run cap counts)."""
    starts = [s for s in (_parse(r.get("at")) for r in read_log(outputs)) if s is not None]
    if not starts:
        return 0.0
    return ((now or datetime.now(UTC)) - min(starts)).total_seconds() / 60


def pages_line(outputs: Path, phase: str) -> str:
    used = pages_used(outputs)
    return page_budget.counter_line(
        phase, used.get((phase, "fetch"), 0), used.get((phase, "render"), 0)
    )


def status(outputs: Path, now: datetime | None = None) -> list[str]:
    moment = now or datetime.now(UTC)
    lines: list[str] = []
    for rec in intervals(read_log(outputs)):
        spent = _minutes(rec, moment)
        state = "running" if rec.get("ended_at") is None else "done"
        lines.append(f"{rec['phase']} {state} {spent:.1f} min")
    t = totals(outputs)
    lines.append(page_budget.run_total_line(t["pages_fetched"], t["pages_rendered"]))
    for rec in rate_limited(outputs):
        lines.append(page_budget.stopped_why(rec))
    for origin, rec in sorted(browser_mode(outputs).items()):
        lines.append(f"browser mode: {origin} is read through Chromium only ({rec.get('why')})")
    for origin, rec in sorted(chromium_blocked(outputs).items()):
        lines.append(
            f"browser blocked, plain HTTP reads: {origin} ({rec.get('why')}); Chromium is"
            " retried at each phase start (probe.py --chromium-retry)"
        )
    total = total_minutes(outputs, moment)
    lines.append(f"total {total:.1f}/{TOTAL_MINUTES_CAP} min")
    if total > TOTAL_MINUTES_CAP:
        lines.append("OVER THE TOTAL CAP: stop exploring, go to P8 and finish as partial")
    if total >= REVISION_DEADLINE_MINUTES:
        lines.append(
            f"PAST THE {REVISION_DEADLINE_MINUTES}-MINUTE REVISION DEADLINE: no revision round"
            " starts; the finalized bundle ships as it is"
        )
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="phase.py", description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument(
        "event",
        choices=(
            "start",
            "end",
            "status",
            "revise",
            "load",
            "gate",
            "validate",
            "rate-limit",
            "browser-mode",
            "ready",
        ),
    )
    parser.add_argument(
        "arg",
        nargs="?",
        help="start/end: the phase P0-P8; load: fetch|render; rate-limit: refused|ok|stopped;"
        " revise: grader|self",
    )
    parser.add_argument("--outputs", help=f"bundle dir (default $VQ_OUTPUTS or {DEFAULT_OUTPUTS})")
    parser.add_argument(
        "--pages-inventoried", type=int, help="P3 end: URLs listed from sitemaps and llms.txt"
    )
    parser.add_argument(
        "--n", type=int, default=1, help="load: pages already loaded and paced by the caller"
    )
    parser.add_argument("--by", default="agent", help="load: which helper loaded")
    parser.add_argument("--url", help="load: the page")
    parser.add_argument(
        "--final",
        action="store_true",
        help="load: the adapter's final verification run (marked in the log)",
    )
    parser.add_argument(
        "--feedback", help="revise grader: a file holding the grader's verdict as it came"
    )
    parser.add_argument("--blocked", action="store_true", help="validate: a blocked run")
    parser.add_argument("--status", type=int, help="rate-limit refused: the HTTP status")
    parser.add_argument("--retry-after", help="rate-limit refused: the Retry-After header")
    parser.add_argument(
        "--chromium",
        action="store_true",
        help="rate-limit: the origin's Chromium key (stopped: list the Chromium stops only)",
    )
    args = parser.parse_args(argv)
    outputs = outputs_dir(args.outputs)

    if args.event == "rate-limit":
        if args.arg not in ("refused", "ok", "stopped"):
            parser.error("rate-limit needs refused, ok or stopped")
        try:
            answer = rate_limit_command(outputs, args.arg, args.url, args.status,
                                        args.retry_after, chromium=args.chromium)  # fmt: skip
        except ValueError as exc:
            parser.error(str(exc))
        print(json.dumps(answer, sort_keys=True))
        return 0
    if args.event == "browser-mode":
        modes = browser_mode(outputs)
        if args.url:
            rec = in_browser_mode(outputs, args.url)
            print(json.dumps({"browser_mode": rec is not None, "record": rec}, sort_keys=True))
        else:
            print(json.dumps({"origins": modes}, sort_keys=True))
        return 0

    if args.event == "status":
        print("\n".join(status(outputs)))
        return 0
    if args.event == "validate":
        problems = validate_log(outputs, blocked=args.blocked)
        print("\n".join(problems) or "phase log ok")
        return 1 if problems else 0
    if args.event == "revise":
        if args.arg not in REVISE_FOR:
            parser.error(
                "revise needs who asked: `revise grader` (the grader asked for a revision) or "
                "`revise self` (your own fix after finalize; it never uses a grader round)"
            )
        feedback: str | None = None
        if args.feedback:
            try:
                feedback = Path(args.feedback).read_text(encoding="utf-8")
            except OSError as exc:
                print(f"phase.py: --feedback {args.feedback}: {exc.strerror}", file=sys.stderr)
                return 2
        try:
            revise(outputs, by=args.arg, feedback=feedback)
        except PhaseError as exc:
            print(f"phase.py: {exc}", file=sys.stderr)
            return 2
        print("Revision round open. Start the phase you redo; the page counts are the run's:")
        print("\n".join(pages_line(outputs, p) for p in REVISION_PHASES[:-1]))
        print(
            "When adapter.json changes, run the test kit again in P7 before finalize.py. After"
            " each fix: P8 and finalize.py at once (the round goes on with `start P7` for the"
            " next fix), so the time cap's interrupt keeps your best bundle; `phase.py ready`"
            " says what is left before you end your turn."
        )
        return 0
    if args.event == "ready":
        problems = ready_problems(outputs)
        if problems:
            print("NOT READY: do these before you end your turn:")
            print("\n".join(f"- {p}" for p in problems))
            return 1
        print("READY: finalized, every changed target tested, nothing edited after finalize.")
        for note in ready_notes(outputs):
            print(f"note: {note}")
        return 0
    if args.event in ("load", "gate"):
        try:
            if args.event == "gate":
                print(json.dumps({"phase": gate(outputs)}))
                return 0
            if args.arg not in KINDS:
                parser.error("load needs fetch or render")
            done = load(outputs, args.arg, by=args.by, url=args.url, n=args.n, final=args.final)
        except LoadRefused as exc:
            print(json.dumps({"phase": None, "refused": str(exc), "finalized": exc.finalized}))
            print(f"phase.py: refused: {exc}", file=sys.stderr)
            return 3
        print(json.dumps(done.as_json()))
        return 0

    if args.arg not in PHASES:
        parser.error("start/end need a phase (P0-P8)")
    if args.pages_inventoried is not None and args.event != "end":
        parser.error("page counts go on an end mark")
    counts = {} if args.pages_inventoried is None else {"pages_inventoried": args.pages_inventoried}
    try:
        state = replay(outputs)
        if args.event == "start" and state.open == args.arg:
            print(f"{args.arg} is already started")
            return 0
        leaving_p5 = state.open == "P5" and (
            (args.event == "end" and args.arg == "P5")
            or (args.event == "start" and args.arg in ("P6", "P7"))
        )
        if leaving_p5 and (problems := leaving_p5_problems(outputs)):
            print("phase.py: " + "\n".join(problems), file=sys.stderr)
            return 2
        mark(outputs, args.arg, args.event, counts=counts)
    except PhaseError as exc:
        print(f"phase.py: {exc}", file=sys.stderr)
        return 2
    if args.event == "start":
        print(f"{args.arg} {PHASE_NAMES[args.arg]} started")
        if (line := chromium_retry_line(outputs, args.arg)) is not None:
            print(line)
    else:
        print(pages_line(outputs, args.arg))
        print("\n".join(status(outputs)[-2:]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
