"""Browser-check interstitials: the one copy of the signals and the bounded wait.

Every Chromium page load the run makes goes through `wait_out` right after `goto`: probe.py
(P1 and its in-page reads), pages.py render, check_facts.py's renders. The test kit
(run_adapter_checks.mjs) carries the same values as one JSON line, `const CHALLENGE = {...}`,
and a test pins it equal to `SIGNALS` here.

A browser check (Cloudflare's "Just a moment...", Akamai, Imperva, AWS WAF, PerimeterX /
DataDome) usually clears by itself: its script runs and the page navigates to the real one.
`wait_out` waits for that in the SAME page, polling every CHALLENGE_POLL_MS for at most
CHALLENGE_WAIT_S, until the document has navigated away, the title has changed or the
signals are gone, then hands back the latest main-frame document response. Nothing on the
page is ever clicked or typed into: a "verify you are human" checkbox or a captcha stays a
challenge, and a page still showing one after the wait counts as blocked (the caller's
existing per-page handling).
"""

from __future__ import annotations

import contextlib
import time
from dataclasses import dataclass, field
from typing import Any, Final

#: Markers a vendor's challenge page carries (matched case-insensitively in the HTML).
CHALLENGE_MARKERS: Final = (
    "cf-chl",
    "_cf_chl_opt",
    "challenge-platform",
    "/_sec/cp_challenge",
    "bm-verify",
    "px-captcha",
    "captcha-delivery",
    "_incapsula_resource",
    "awswaf",
)
#: Titles a challenge page shows (matched case-insensitively at the start of the title).
CHALLENGE_TITLES: Final = ("just a moment", "attention required", "please wait", "one moment")
#: Statuses a challenge page is served with; on any other status only a challenge-sized page
#: (at most CHALLENGE_VISIBLE_MAX_CHARS of visible text) is one, so a normal page that merely
#: loads a vendor script is never mistaken for a challenge.
CHALLENGE_STATUSES: Final = (401, 403, 429, 503)
CHALLENGE_VISIBLE_MAX_CHARS: Final = 300
#: The bounded wait for a challenge to clear by itself, and how often it is looked at.
CHALLENGE_WAIT_S: Final = 15.0
CHALLENGE_POLL_MS: Final = 500

#: What the test kit's `const CHALLENGE` must equal (tests pin it).
SIGNALS: Final = {
    "markers": list(CHALLENGE_MARKERS),
    "titles": list(CHALLENGE_TITLES),
    "statuses": list(CHALLENGE_STATUSES),
    "visible_max_chars": CHALLENGE_VISIBLE_MAX_CHARS,
    "wait_s": CHALLENGE_WAIT_S,
    "poll_ms": CHALLENGE_POLL_MS,
}

# The page's title, HTML (capped) and visible-text length, read without touching anything.
STATE_JS: Final = (
    "() => ({title: document.title || '',"
    " html: document.documentElement ? document.documentElement.outerHTML.slice(0, 300000) : '',"
    " visible: document.body ? (document.body.innerText || '').trim().length : 0})"
)


def signals(status: int | None, html: str, title: str, visible: int) -> list[str]:
    """The challenge signals of one page state; empty when it is not a challenge page."""
    low = html.lower()
    found = [m for m in CHALLENGE_MARKERS if m in low]
    t = title.strip().lower()
    if any(t.startswith(x) for x in CHALLENGE_TITLES):
        found.append(f"title {title.strip()[:60]!r}")
    if not found:
        return []
    if status in CHALLENGE_STATUSES or visible <= CHALLENGE_VISIBLE_MAX_CHARS:
        return found
    return []


class NavWatch:
    """The main frame's document responses of `page`, in order (attach before `goto`)."""

    def __init__(self, page: Any) -> None:
        self.page = page
        self.responses: list[Any] = []
        page.on("response", self._on)

    def _on(self, r: Any) -> None:
        with contextlib.suppress(Exception):
            if r.request.is_navigation_request() and r.frame == self.page.main_frame:
                self.responses.append(r)

    def close(self) -> None:
        with contextlib.suppress(Exception):
            self.page.remove_listener("response", self._on)

    def latest(self, first: Any) -> Any:
        return self.responses[-1] if self.responses else first


@dataclass
class Settled:
    response: Any  # the latest main-frame document response (playwright Response) or None
    waited_s: float | None = None  # None: no challenge was seen
    still: list[str] = field(default_factory=list[str])  # signals left after the wait

    @property
    def blocked(self) -> bool:
        return bool(self.still)

    def note(self) -> str | None:
        """One line for a log, or None when no challenge was seen."""
        if self.waited_s is None:
            return None
        if self.still:
            return (
                f"browser check did not clear in {self.waited_s:g} s"
                f" ({', '.join(self.still)}); never clicked"
            )
        return f"browser check cleared after {self.waited_s:g} s"


def state(page: Any) -> dict[str, Any] | None:
    """The page's title, HTML and visible-text length; None while it is navigating."""
    try:
        got = page.evaluate(STATE_JS)
    except Exception:  # navigating: the execution context was destroyed
        return None
    return got if isinstance(got, dict) else None  # pyright: ignore[reportUnknownVariableType]


def _status(resp: Any) -> int | None:
    return int(resp.status) if resp is not None else None


def page_signals(page: Any, resp: Any) -> list[str] | None:
    """The challenge signals of `page` as it stands (`resp`: its document response), or
    None while it is navigating."""
    s = state(page)
    if s is None:
        return None
    return signals(_status(resp), str(s.get("html", "")), str(s.get("title", "")),
                   int(s.get("visible", 0) or 0))  # fmt: skip


def wait_out(
    page: Any,
    watch: NavWatch,
    first: Any,
    *,
    wait_s: float = CHALLENGE_WAIT_S,
    poll_ms: int = CHALLENGE_POLL_MS,
) -> Settled:
    """Right after `goto`: when the page is a challenge, wait (at most `wait_s`, in this
    page) for it to clear by itself; then the latest document response. Never clicks."""
    try:
        return _wait_out(page, watch, first, wait_s=wait_s, poll_ms=poll_ms)
    finally:
        watch.close()


def _wait_out(page: Any, watch: NavWatch, first: Any, *, wait_s: float, poll_ms: int) -> Settled:
    found = page_signals(page, watch.latest(first))
    if found is not None and not found:
        return Settled(watch.latest(first))
    start = time.monotonic()  # a challenge, or a page still navigating: look again
    still: list[str] = found or []
    while time.monotonic() - start < wait_s:
        page.wait_for_timeout(poll_ms)
        now = page_signals(page, watch.latest(first))
        if now is None:
            continue  # navigating away from the challenge: look again
        still = now
        if not still:
            with contextlib.suppress(Exception):
                page.wait_for_load_state("domcontentloaded", timeout=10_000)
            break
    return Settled(watch.latest(first), round(time.monotonic() - start, 1), still)
