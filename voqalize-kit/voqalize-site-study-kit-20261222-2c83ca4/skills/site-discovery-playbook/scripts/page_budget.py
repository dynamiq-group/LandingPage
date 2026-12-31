"""What one page load is, the pacing and the rate-limit backoff: the load wrapper's rules.

The one module the playbook's load wrapper (`phase.py load`, which `pages.py`, `probe.py`,
`check_facts.py` and the test kit's `run_adapter_checks.mjs` call) and the eval's run-side
bypass guard (`eval/eval_analysis.py`) both import, so a "page" is the same thing on both
sides.

A **page** is one top-level load of a site URL:

- a **fetch** (plain GET) is one HTTP request a wrapper makes for a site URL; the redirects
  it follows are part of it;
- a **render** (Chromium page) is one main-frame navigation request to a site URL
  (`http(s):`), whoever starts it: a wrapper's `goto`, or an action of the test kit that
  navigates. Redirects Chromium follows inside it, a same-document route change (SPA
  `pushState`), sub-resources (scripts, images, XHR, `/cart.js`), screenshots and
  re-reading a page already loaded are not pages. A navigation refused before it is sent
  (a refused, private or robots-disallowed URL, or a rate-limited origin) is not one either.
  A retry after a rate-limit backoff is a page of its own.

What is enforced (the dollar budget and the time cap are the run's only limits; there is
no page count to stay under):

- every load goes through the wrapper: robots.txt, the private and refused checks, the
  pacing, the load log (`checks/pages.jsonl`, the cost per phase), and no load after the
  bundle is finalized (except in a grader revision round); the eval stops a run only for
  loads outside it;
- a site page is never loaded sooner than MIN_LOAD_INTERVAL_S after the previous one by
  the same helper (`Pacer`; loopback test sites are not paced);
- the site's own slow-down signals are obeyed (`RateLimiter`): on HTTP 429 or 503 the
  wrapper waits what `Retry-After` asks (at most RETRY_AFTER_MAX_S per wait), else an
  exponential backoff with jitter, and tries again; an origin that still refuses after
  BACKOFF_RETRIES backed-off retries in a row (or whose waits would pass
  ORIGIN_WAIT_MAX_S) is stopped for the run and recorded as `rate_limited`
  (`checks/rate-limit.json`, a `VQ_RATE_LIMITED` line; finalize.py raises it in report.md
  and the bundle is partial), never pushed through.

Standard library only: `phase.py` runs before setup.sh has installed anything.
"""

from __future__ import annotations

import email.utils
import random
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Final, Protocol, TypeVar
from urllib.parse import urlsplit

KINDS: Final = ("fetch", "render")


#: The run's time cap: past it, stop exploring and finish in P8, so the first finalize
#: lands well before REVISION_DEADLINE_MINUTES (the control plane interrupts at
#: RUN_MAX_MINUTES).
TOTAL_MINUTES_CAP: Final = 120
#: A grader round, and the revision round it asks for, starts only before this many
#: minutes of run time (sitekit limits.OUTCOME_START_DEADLINE_MINUTES; the control plane
#: sends the grader nothing later): past it the finalized bundle ships as it is.
REVISION_DEADLINE_MINUTES: Final = 140
#: The least time between two site page loads of one helper (seconds).
MIN_LOAD_INTERVAL_S: Final = 1.0

# ─── A targeted refresh (LIFECYCLE v2 Part 3, J3.5 A) ─────────────────────────
#: The first-message key of a targeted refresh: {"actions": [...], "feedback": "..."}. Such a
#: run re-checks only the named actions and reuses everything else from the previous
#: version; its session budget is lower (the control plane's), its pages are not limited.
FOCUS_KEY: Final = "focus"


def focus_from_input(data: object) -> dict[str, object] | None:
    """The first message's `focus` ({actions: [names], feedback: text}) when it is one: at
    least one action name, every one a non-empty string; None otherwise (not a focus run)."""
    raw = data.get(FOCUS_KEY) if isinstance(data, dict) else None  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
    if not isinstance(raw, dict):
        return None
    actions = raw.get("actions")  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
    feedback = raw.get("feedback", "")  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
    if not isinstance(actions, list) or not actions or not isinstance(feedback, str):
        return None
    names: list[str] = []
    for a in actions:  # pyright: ignore[reportUnknownVariableType]
        if not isinstance(a, str) or not a.strip():
            return None
        if a.strip() not in names:
            names.append(a.strip())
    return {"actions": names, "feedback": feedback}


# ─── Pacing ──────────────────────────────────────────────────────────────────


def is_loopback(url: str) -> bool:
    """A local test site (localhost, 127.0.0.1, ::1): never paced."""
    try:
        host = urlsplit(url if "//" in url else "//" + url).hostname or ""
    except ValueError:
        return False
    return host in ("localhost", "127.0.0.1", "::1")


class Pacer:
    """Keeps one helper's site loads at least MIN_LOAD_INTERVAL_S apart: `wait(url)` before
    each load sleeps for what is left of the interval since the previous one. Loopback
    URLs (local test sites) are not paced. `clock` and `sleep` are injectable for tests."""

    def __init__(
        self,
        interval: float = MIN_LOAD_INTERVAL_S,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.interval = interval
        self.clock = clock
        self.sleep = sleep
        self.last: float | None = None

    def wait(self, url: str) -> float:
        """Sleep until the next load may start; returns the seconds slept."""
        if is_loopback(url):
            return 0.0
        slept = 0.0
        if self.last is not None:
            gap = self.interval - (self.clock() - self.last)
            if gap > 0:
                self.sleep(gap)
                slept = gap
        self.last = self.clock()
        return slept


# ─── Rate limits: the site's own slow-down signals (CURRENT RULES 20) ─────────

#: The answers that mean "slow down": 429 Too Many Requests and 503 Service Unavailable
#: (the only explicit slow-down signals the wrappers read; a 401/403 or a challenge page
#: is a BLOCK, probe.py's and reference/blocked.md's, never a rate limit).
RATE_LIMIT_STATUSES: Final = frozenset({429, 503})
#: The longest single wait (seconds) a Retry-After is honoured for: a longer ask is cut to it.
RETRY_AFTER_MAX_S: Final = 120.0
#: Without a Retry-After: an exponential backoff, BACKOFF_BASE_S after the first refusal in
#: a row, doubled after each next one, at most BACKOFF_MAX_S, with jitter (each wait is
#: somewhere in [d/2, d] of its step d, so helpers that were refused together do not all
#: come back at once).
BACKOFF_BASE_S: Final = 4.0
BACKOFF_MAX_S: Final = 120.0
#: Backed-off retries in a row an origin gets: still refused after the last one, the
#: origin is stopped for the run (`rate_limited`).
BACKOFF_RETRIES: Final = 5
#: The most one origin is waited for over the whole run (seconds): a wait that would pass
#: it stops the origin instead.
ORIGIN_WAIT_MAX_S: Final = 600.0
#: How a stopped origin is recorded (checks/rate-limit.json, the report, the status line).
RATE_LIMITED: Final = "rate_limited"
#: The line a wrapper prints when it stops an origin, with the record as JSON (the eval and
#: the session's event log read it; finalize.py raises it in report.md).
RATE_LIMITED_LINE: Final = "VQ_RATE_LIMITED"
#: The suffix of a Chromium load's own backoff key (`chromium_key`): probe.py's P1 Chromium
#: load is kept apart from the plain GETs of the same origin, so the plain GET's backoff or
#: stop never skips it (DECISIONS W4-A).
CHROMIUM_KEY_SUFFIX: Final = "#chromium"
#: The most of a refused answer's body kept as evidence (W4-D), after scrubbing.
EVIDENCE_BODY_MAX_CHARS: Final = 300
# Anything that looks like a secret in a refused answer's body: a name=value pair whose name
# says token, cookie, session, key, auth or csrf, and any token-like run (16+ characters
# mixing letters and digits: hex, base64, JWT, a cookie value); each is replaced by
# "[scrubbed]" before the body is kept.
_SECRET_PAIR: Final = re.compile(
    r"""(?i)\b([\w.-]*(?:token|cookie|session|sess|sid|key|auth|csrf|xsrf|secret|password|pass)[\w.-]*)"""
    r"""(\s*["']?\s*[:=]\s*["']?)[^\s"'&;,<>]+"""
)
_SECRET_RUN: Final = re.compile(
    r"(?=[A-Za-z0-9_+/=.-]*\d)(?=[A-Za-z0-9_+/=.-]*[A-Za-z])[A-Za-z0-9_+/=.-]{16,}"
)


def chromium_key(url: str) -> str:
    """The backoff key of a Chromium load of `url`: its origin plus CHROMIUM_KEY_SUFFIX."""
    return origin_of(url.removesuffix(CHROMIUM_KEY_SUFFIX)) + CHROMIUM_KEY_SUFFIX


def scrub(text: str) -> str:
    """`text` with anything that looks like a token or a cookie replaced (W4-D)."""
    text = _SECRET_PAIR.sub(lambda m: f"{m.group(1)}{m.group(2)}[scrubbed]", text)
    return _SECRET_RUN.sub("[scrubbed]", text)


def rate_evidence(status: int, headers: dict[str, str], body: str) -> dict[str, Any]:
    """What a 429/503 answer showed, kept in checks/rate-limit.json and the VQ_RATE_LIMITED
    line (W4-D): the status, Retry-After, the Server header, whether a cf-ray header was
    present (never its value) and at most EVIDENCE_BODY_MAX_CHARS of the body, scrubbed."""
    low = {k.lower(): v for k, v in headers.items()}
    retry_after = low.get("retry-after")
    server = low.get("server")
    return {
        "status": int(status),
        "retry_after": retry_after.strip()[:40] if retry_after is not None else None,
        "server": scrub(server.strip())[:80] if server is not None else None,
        "cf_ray": "cf-ray" in low,
        "body": scrub(" ".join(body.split()))[:EVIDENCE_BODY_MAX_CHARS],
    }


def origin_of(url: str) -> str:
    """scheme://host[:port] of `url`, lowercased (what the backoff is kept per); a
    `chromium_key` keeps its CHROMIUM_KEY_SUFFIX (a key of its own)."""
    if url.endswith(CHROMIUM_KEY_SUFFIX):
        return origin_of(url.removesuffix(CHROMIUM_KEY_SUFFIX)) + CHROMIUM_KEY_SUFFIX
    try:
        parts = urlsplit(url)
    except ValueError:
        return url
    if not parts.netloc:
        return url
    return f"{parts.scheme.lower()}://{parts.netloc.lower()}"


def parse_retry_after(value: str | None, now: datetime | None = None) -> float | None:
    """A Retry-After header as seconds to wait (>= 0): delta-seconds ("120") or an
    HTTP-date ("Wed, 21 Oct 2026 07:28:00 GMT", relative to `now`); None when absent or
    unreadable (then the backoff decides)."""
    if value is None:
        return None
    text = value.strip()
    if not text:
        return None
    if re.fullmatch(r"\d+(?:\.\d+)?", text):
        return float(text)
    try:
        when = email.utils.parsedate_to_datetime(text)
    except (TypeError, ValueError, IndexError):
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=UTC)
    return max((when - (now or datetime.now(UTC))).total_seconds(), 0.0)


def backoff_s(refusals: int, rand: Callable[[], float] = random.random) -> float:
    """The wait after the `refusals`-th refusal in a row without a Retry-After: its step
    d = BACKOFF_BASE_S * 2^(refusals-1), at most BACKOFF_MAX_S, jittered into [d/2, d]."""
    step = min(BACKOFF_BASE_S * 2 ** (max(refusals, 1) - 1), BACKOFF_MAX_S)
    return step / 2 + (step / 2) * min(max(rand(), 0.0), 1.0)


def rate_limit_wait(
    refusals: int,
    retry_after: str | None,
    *,
    now: datetime | None = None,
    rand: Callable[[], float] = random.random,
) -> float:
    """How long to wait before the next try: what Retry-After asks (at most
    RETRY_AFTER_MAX_S), else the jittered backoff."""
    asked = parse_retry_after(retry_after, now)
    if asked is not None:
        return min(asked, RETRY_AFTER_MAX_S)
    return backoff_s(refusals, rand)


T = TypeVar("T")


class RateStore(Protocol):
    """Where the per-origin backoff state lives: `update(fn)` runs `fn` on the state
    ({origin: record}) and keeps what it changed (phase.py's keeps it in
    checks/rate-limit.json, under a lock, so every helper of the run shares it)."""

    def update(self, fn: Callable[[dict[str, dict[str, Any]]], T]) -> T: ...


class MemoryRateStore:
    """A RateStore in memory (one process; tests and runs outside the playbook)."""

    def __init__(self) -> None:
        self.origins: dict[str, dict[str, Any]] = {}

    def update(self, fn: Callable[[dict[str, dict[str, Any]]], T]) -> T:
        return fn(self.origins)


@dataclass(frozen=True)
class RateDecision:
    """What to do after a 429/503: `retry` (the wait is over, try again) or stop (the
    origin is now rate_limited; `record` says so)."""

    retry: bool
    waited: float
    origin: str
    refusals: int
    why: str
    record: dict[str, Any] | None = None


def stopped_why(record: dict[str, Any]) -> str:
    """One line for a stopped origin (wrappers print it; finalize.py's report block too)."""
    return (
        f"{RATE_LIMITED}: {record.get('origin')} kept answering HTTP {record.get('http_status')}"
        f" after {record.get('retries', 0)} backed-off retries"
        f" ({float(record.get('waited_s', 0)):.0f} s waited): stopped for this run, not pushed"
        " through"
    )


class RateLimiter:
    """The bounded backoff every wrapper runs a site load through (CURRENT RULES 20).

    `refused(url, status, retry_after)` after a 429/503: waits (Retry-After, at most
    RETRY_AFTER_MAX_S, else the jittered backoff) and says retry, or stops the origin when
    it already had BACKOFF_RETRIES backed-off retries in a row or its waits would pass
    ORIGIN_WAIT_MAX_S. `ok(url)` after any other answer ends the streak. `stopped(url)`
    says whether the origin is stopped (then nothing more is loaded from it). State is per
    origin and lives in `store`; `sleep`, `now` and `rand` are injectable for tests, and
    `on_stop` hears each origin the moment it is stopped, once (the wrappers print
    RATE_LIMITED_LINE); a decision's `record` is set only then."""

    def __init__(
        self,
        store: RateStore | None = None,
        *,
        sleep: Callable[[float], None] = time.sleep,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
        rand: Callable[[], float] = random.random,
        on_stop: Callable[[dict[str, Any]], None] | None = None,
    ) -> None:
        self.store: RateStore = store or MemoryRateStore()
        self.sleep = sleep
        self.now = now
        self.rand = rand
        self.on_stop = on_stop

    def stopped(self, url: str) -> dict[str, Any] | None:
        origin = origin_of(url)

        def look(state: dict[str, dict[str, Any]]) -> dict[str, Any] | None:
            rec = state.get(origin)
            return dict(rec) if rec is not None and rec.get("status") == RATE_LIMITED else None

        return self.store.update(look)

    def ok(self, url: str) -> None:
        origin = origin_of(url)

        def reset(state: dict[str, dict[str, Any]]) -> None:
            rec = state.get(origin)
            if rec is not None and rec.get("status") != RATE_LIMITED and rec.get("refusals"):
                rec["refusals"] = 0
                rec["retries"] = 0

        self.store.update(reset)

    def refused(
        self,
        url: str,
        status: int,
        retry_after: str | None = None,
        evidence: dict[str, Any] | None = None,
    ) -> RateDecision:
        """`evidence` (rate_evidence) is kept on the origin's record, the latest one."""
        origin = origin_of(url)
        moment = self.now()

        def decide(state: dict[str, dict[str, Any]]) -> RateDecision:
            rec = state.setdefault(
                origin,
                {"origin": origin, "status": "backing_off", "refusals": 0, "retries": 0,
                 "waited_s": 0.0},
            )  # fmt: skip
            if rec.get("status") == RATE_LIMITED:
                # Already stopped (by this or another helper): no new record, no new line.
                return RateDecision(False, 0.0, origin, int(rec.get("refusals", 0)),
                                    stopped_why(rec))  # fmt: skip
            rec["refusals"] = int(rec.get("refusals", 0)) + 1
            rec["http_status"] = int(status)
            rec["url"] = url.removesuffix(CHROMIUM_KEY_SUFFIX)[:300]
            if evidence is not None:
                rec["evidence"] = dict(evidence)
            rec["last_at"] = moment.strftime("%Y-%m-%dT%H:%M:%SZ")
            retries = int(rec.get("retries", 0))
            wait = rate_limit_wait(rec["refusals"], retry_after, now=moment, rand=self.rand)
            waited = float(rec.get("waited_s", 0.0))
            if retries >= BACKOFF_RETRIES or waited + wait > ORIGIN_WAIT_MAX_S:
                rec["status"] = RATE_LIMITED
                rec["at"] = rec["last_at"]
                rec["stopped_because"] = (
                    f"{retries} backed-off retries in a row, still refused"
                    if retries >= BACKOFF_RETRIES
                    else f"the next wait ({wait:.0f} s) would pass {ORIGIN_WAIT_MAX_S:.0f} s"
                    " waited for this origin"
                )
                return RateDecision(False, 0.0, origin, rec["refusals"], stopped_why(rec),
                                    dict(rec))  # fmt: skip
            rec["retries"] = retries + 1
            rec["waited_s"] = round(waited + wait, 3)
            how = "Retry-After" if parse_retry_after(retry_after, moment) is not None else "backoff"
            why = (
                f"HTTP {status}: waited {wait:.1f} s ({how}), retry {retries + 1} of"
                f" {BACKOFF_RETRIES}"
            )
            return RateDecision(True, wait, origin, rec["refusals"], why)

        decision = self.store.update(decide)
        if decision.retry and decision.waited > 0:
            self.sleep(decision.waited)  # never under the store's lock
        if decision.record is not None and self.on_stop is not None:
            self.on_stop(decision.record)
        return decision


# ─── The counters' printed lines (the wrappers print them, the guard reads them) ──


def counter_line(phase: str, fetched: int, rendered: int) -> str:
    """phase.py's line for one phase's loads (start, end, revise, pages.py status)."""
    return f"{phase} pages: {fetched} plain GETs, {rendered} Chromium pages"


#: counter_line, read back: (phase, fetched, rendered). Agent v13 and earlier printed each
#: number against the then plan (`3/40 plain GETs`).
COUNTER_LINE: Final = re.compile(
    r"^(P[0-8]) pages: (\d+)(?:/\d+)? plain GETs, (\d+)(?:/\d+)? Chromium pages\s*$", re.M
)


def run_total_line(fetched: int, rendered: int) -> str:
    """phase.py status's run total."""
    return f"pages: {fetched} fetched, {rendered} rendered"


def pages_tag(phase: str, used_in_phase: int) -> str:
    """pages.py's tag after each page it loaded: the phase's loads of that kind so far."""
    return f"[{phase}: {used_in_phase} loaded]"


#: pages_tag, read back: (phase, loads in the phase). Agent v13 and earlier printed it
#: against the then plan (`[P5: 3/5 plan]`, v8 and earlier `, 280 left under the ceiling`).
PAGES_TAG: Final = re.compile(
    r"\[(P[0-8]): (\d+)(?: loaded|/\d+ plan(?:, \d+ left under the ceiling)?)\]\s*$"
)


#: run_total_line, read back.
RUN_TOTAL_LINE: Final = re.compile(r"^pages: (\d+) fetched, (\d+) rendered\s*$", re.M)
