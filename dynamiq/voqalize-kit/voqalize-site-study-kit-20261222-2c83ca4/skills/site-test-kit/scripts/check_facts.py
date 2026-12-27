"""P7 check 3: every fact's quote is on its page, verbatim -> checks/facts.json.

    python check_facts.py [BUNDLE] [--no-render] [--max-renders N] [--origin-map FROM=TO]

For each `facts.jsonl` line (spec §4.2.6, §5.6), its `url` is loaded once per
URL, the cheapest way first:

1. a plain GET with the discovery user agent (sitekit `limits.DISCOVERY_USER_AGENT`);
   HTML is reduced to its text (scripts and styles dropped,
   `sitekit.quotes.html_text`), a PDF is read with `pypdf`, a JSON body (a protocol answer) contributes its strings, anything
   else is read as text;
2. only if a quote on that URL is still not found, or the plain read was refused
   (HTTP 429/503 after the backoff, or its origin stopped as `rate_limited`), the page
   is rendered in Chromium (Playwright) and matched against `innerText`, then
   `textContent` (collapsed sections). There is no render ceiling (CURRENT RULES 20);
   `--max-renders N` bounds only the renders of quotes a plain read missed, never the
   re-read of a page plain HTTP was refused (DECISIONS W5-B).

Both sides are normalised before matching: Unicode NFKC, invisible format
characters removed, typographic quotes and dashes made plain, whitespace
collapsed, case folded, and no space between any currency symbol and its digits
("$ 25" = "$25", "1 499 €" = "1 499€"). If that fails, both sides are compared
with all whitespace removed ("Rs. 1,499" = "Rs.1,499"), still verbatim otherwise.
The normalising, the match and the HTML text are sitekit's (`sitekit.quotes`:
`normalise`, `find_quote`, `html_text`), the one contract the STARTER and the
control plane's re-check of a self-run study or a knowledge edit use too.

A `source_kind: "protocol"` fact whose quote is not on its `url` (an endpoint
such as /api/mcp that a GET cannot read) is `protocol_only`: allowed, counted as
matched, at most 10 % of facts (sitekit `limits.FACTS_PROTOCOL_ONLY_MAX_PCT`).

Never read: refused paths (sitekit `is_refused_path` on a path that is not private) - a
fact there is unmatched, the page is not fetched, and redirects onto one are not
followed. Private pages (account, login, order lookup) are read logged out, read-only, as
discovery reads them (the playbook's read_rules.py, CURRENT RULES 7, K1). The renderer sends GET requests
only (anything else is aborted: looking never commits).

Pass rule: every fact matched (the rubric's floor is 98 %, sitekit
`FACTS_MATCH_MIN_PCT`; an unmatched fact must be fixed or removed before
finalize) and each fact's `used_in` files exist. Exit 0 on pass, 1 on fail.

`--origin-map https://www.example.com=http://127.0.0.1:8000` fetches the site
from another origin (a staging copy or a local fixture); the bundle is not changed.

Every page goes through the playbook's load wrapper (`phase.py load`: paced, logged
in the open phase in `checks/pages.jsonl`), like every page the playbook reads. There
is no page count to stay under; with no phase open, or after P8 has ended (finalize),
it exits 2 before loading anything and writes nothing: the last checks/facts.json
stands. Without a phase log (a local run outside the playbook) nothing is logged.

Rate limits (the playbook's page_budget.RateLimiter, shared with pages.py through
checks/rate-limit.json): a 429 or 503 answer is waited for (Retry-After, at most
120 s, else an exponential backoff with jitter) and tried again, each try counted;
an origin still refusing after 5 backed-off retries in a row is stopped for the run
(`rate_limited`). A page plain HTTP was refused is then re-read through Chromium, whose
loads have their own backoff key (page_budget.chromium_key, `<origin>#chromium`, as
probe.py's P1 Chromium load: the plain GETs' stop never skips it), each render counted
(W5-B). A fact whose page neither could read (both refused) is `fact_unverifiable`
("unverifiable: rate limited"), not `quote_not_found`: its quote was never compared, so
it is not a wrong quote. It is not matched (the check fails and the facts it names are
in `unmatched`), finalize.py raises the stopped origin and the bundle is partial; run
the check again once the site answers.

Browser mode (DECISIONS W6-B, the playbook's browser_mode.py): a fact URL whose origin is in
`checks/browser-mode.json` (plain HTTP refused at P1 while Chromium read the site) is never fetched over plain HTTP: an HTML page is rendered at
once (no ceiling), a PDF, JSON or text URL is read by a same-origin fetch() inside a page
that loaded the site (its `/`, one counted render the first time; the fetch counted as a
GET), all under the origin's Chromium backoff key. Chromium refused too: the facts are
`fact_unverifiable`, as above.

Every render waits a browser check ("Just a moment...") out in the page, at most 15 s and
never clicking (the playbook's challenge.py); a page still showing one is not rendered
("blocked: browser check did not clear ...").
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import re
import sys
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

# The skill directory is uploaded as is: never leave __pycache__ in it.
sys.dont_write_bytecode = True

from kit_common import (  # noqa: E402
    bundle_arg,
    chromium_executable,
    is_blocked,
    playbook_phase,
    require_sitekit,
    write_text,
)

require_sitekit()

from pydantic import ValidationError  # noqa: E402

from sitekit import limits  # noqa: E402
from sitekit.base import parse_json  # noqa: E402
from sitekit.bundle import Fact  # noqa: E402
from sitekit.checks import CheckIssue, FactsCheck, FactsMetrics, render_check_report  # noqa: E402
from sitekit.quotes import find_quote, html_text  # noqa: E402
from sitekit.refused import is_private_path, is_refused_path  # noqa: E402

FETCH_TIMEOUT_S: Final = 25
FETCH_MAX_BYTES: Final = 15 * 1024 * 1024
PDF_MAX_PAGES: Final = 300
RENDER_TIMEOUT_MS: Final = 30_000
RENDER_SETTLE_MS: Final = 6_000
#: No render ceiling (CURRENT RULES 20): `--max-renders` is optional and bounds only the
#: renders of quotes a plain read missed, never the re-read of a page plain HTTP was refused.
MAX_RENDERS_DEFAULT: Final[int | None] = None

# ─── Normalisation and reading a page ─────────────────────────────────────────
# One contract with the control plane's re-check and the STARTER (sitekit.quotes):
# a quote this check keeps is never refused there, and the other way round.


def _json_strings(value: Any) -> Iterator[str]:
    if isinstance(value, str):
        yield html_text(value) if "<" in value else value
    elif isinstance(value, dict):
        for v in value.values():  # pyright: ignore[reportUnknownVariableType]
            yield from _json_strings(v)
    elif isinstance(value, list):
        for v in value:  # pyright: ignore[reportUnknownVariableType]
            yield from _json_strings(v)


def pdf_text(data: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    return "\n".join((page.extract_text() or "") for page in reader.pages[:PDF_MAX_PAGES])


@dataclass
class Page:
    url: str
    text: str | None = None
    kind: str = "html"  # html | pdf | json | text
    error: str | None = None
    rendered: list[str] = field(default_factory=lambda: list[str]())


def body_text(data: bytes, content_type: str, url: str) -> tuple[str, str]:
    """(kind, text) of a fetched body."""
    ctype = content_type.split(";")[0].strip().lower()
    if ctype == "application/pdf" or data[:5] == b"%PDF-" or url.lower().endswith(".pdf"):
        return "pdf", pdf_text(data)
    charset = "utf-8"
    if m := re.search(r"charset=([\w-]+)", content_type, re.I):
        charset = m.group(1)
    try:
        text = data.decode(charset, errors="replace")
    except LookupError:
        text = data.decode("utf-8", errors="replace")
    if ctype.endswith(("json", "+json")):
        try:
            return "json", "\n".join(_json_strings(json.loads(text)))
        except ValueError:
            return "text", text
    if "html" in ctype or "xml" in ctype or text.lstrip()[:1] == "<":
        return "html", html_text(text)
    return "text", text


def refusal(url: str) -> str | None:
    """Why a URL is never read, or None: the playbook's read_rules.read_refusal (private
    pages are read logged out, read-only; refused paths never). Without the playbook next
    to the kit, private pages are not read either."""
    if playbook_phase() is not None:
        import read_rules  # pyright: ignore[reportMissingImports]  (playbook_phase put it on the path)

        why: str | None = read_rules.read_refusal(  # pyright: ignore[reportUnknownMemberType]
            url, is_private=is_private_path, is_refused=is_refused_path
        )
        return why
    if is_private_path(url):
        return "a private page (the playbook's read rule is not next to the kit): not read"
    if is_refused_path(url):
        return "a refused path (checkout, payment, account or a state change): never read"
    return None


class _NoUnsafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(
        self, req: urllib.request.Request, fp: Any, code: int, msg: str, headers: Any, newurl: str
    ) -> urllib.request.Request | None:
        if (why := refusal(newurl)) is not None:
            raise urllib.error.HTTPError(newurl, code, f"redirect refused: {why}", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_OPENER: Final = urllib.request.build_opener(_NoUnsafeRedirect)


def run_rate_limiter(bundle: Path) -> Any:
    """The run's shared page_budget.RateLimiter (checks/rate-limit.json), or None when the
    playbook is not next to the kit (a local run of this script alone: no backoff)."""
    phase = playbook_phase()
    return phase.rate_limiter(bundle) if phase is not None else None


def _rate_statuses() -> frozenset[int]:
    phase = playbook_phase()
    return phase.page_budget.RATE_LIMIT_STATUSES if phase is not None else frozenset({429, 503})


def chromium_key(url: str) -> str:
    """The rate limiter's key for a Chromium load of `url`: the playbook's
    page_budget.chromium_key (a plain GET's backoff or stop never skips a Chromium
    re-read); outside the playbook, no rate limiter reads it."""
    phase = playbook_phase()
    return str(phase.page_budget.chromium_key(url)) if phase is not None else url


def fetch(url: str) -> tuple[bytes, str]:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": limits.DISCOVERY_USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/pdf,application/json,text/plain;q=0.9,*/*;q=0.5",
        },
    )
    with _OPENER.open(request, timeout=FETCH_TIMEOUT_S) as response:
        data = response.read(FETCH_MAX_BYTES + 1)
        if len(data) > FETCH_MAX_BYTES:
            raise ValueError(f"body over {FETCH_MAX_BYTES} bytes")
        return data, response.headers.get("Content-Type", "")


# ─── Rendering (Chromium, only when the plain read misses a quote) ────────────


def _browser_mode() -> Any:
    """The playbook's browser_mode.py (W6-B), or None when the playbook is not next to the
    kit (then no origin is in browser mode)."""
    if playbook_phase() is None:
        return None
    import browser_mode  # pyright: ignore[reportMissingImports]  (playbook_phase put it on the path)

    return browser_mode  # pyright: ignore[reportUnknownVariableType]


def _challenge() -> Any:
    """The playbook's challenge.py (browser-check signals and the bounded wait), or None
    when the playbook is not next to the kit (then no wait)."""
    if playbook_phase() is None:
        return None
    import challenge  # pyright: ignore[reportMissingImports]  (playbook_phase put it on the path)

    return challenge  # pyright: ignore[reportUnknownVariableType]


def _goto(page: Any, url: str) -> tuple[Any, str | None]:
    """`page.goto(url)` with a browser check waited out in the page (never clicked): the
    latest document response, and why the load is blocked (a check still there) or None."""
    ch = _challenge()
    watch = ch.NavWatch(page) if ch is not None else None
    resp = page.goto(url, wait_until="domcontentloaded", timeout=RENDER_TIMEOUT_MS)
    if ch is None:
        return resp, None
    settled = ch.wait_out(page, watch, resp)
    return settled.response, (f"blocked: {settled.note()}" if settled.blocked else None)


def in_browser_mode(bundle: Path, *urls: str) -> bool:
    """Whether any of `urls` (a fact's URL, the URL it is read from) has its origin in
    browser mode (checks/browser-mode.json): read through Chromium only, never plain HTTP."""
    phase = playbook_phase()
    if phase is None:
        return False
    return any(phase.in_browser_mode(bundle, u) is not None for u in urls)


class Renderer:
    """One headless Chromium for the whole run, started on first use. Its loads go through
    the run's rate limiter under their own key (`chromium_key`); every load (a retry and an
    in-page fetch too) goes through `on_load(kind, url)` (the load wrapper: paced and logged)
    before it is made. `max_renders` (None: no bound) bounds only the `capped` renders.
    `fetch_data` (browser mode) reads a URL by a same-origin fetch() in a page that loaded
    its origin's `/`."""

    def __init__(
        self,
        max_renders: int | None,
        limiter: Any = None,
        on_load: Callable[[str, str], None] | None = None,
    ) -> None:
        self.max_renders = max_renders
        self.limiter = limiter
        self.on_load = on_load
        self.count = 0
        self.capped = 0
        self.refused = False  # the last render() was refused by a 429/503 (or a stop)
        self._pw: Any = None
        self._browser: Any = None
        self._context: Any = None
        self.unavailable: str | None = None
        self._base: Any = None  # the page fetch_data runs fetch() in
        self._base_origin: str | None = None

    def _spend(self, url: str, kind: str = "render") -> None:
        if kind == "render":
            self.count += 1
        if self.on_load is not None:
            self.on_load(kind, url)

    def _start(self) -> None:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.unavailable = "playwright is not installed (setup.sh installs it)"
            return
        try:
            self._pw = sync_playwright().start()
            self._browser = self._pw.chromium.launch(executable_path=chromium_executable())
            self._context = self._browser.new_context(
                user_agent=limits.DISCOVERY_USER_AGENT, java_script_enabled=True
            )
            # A real visitor's navigator.platform, not Linux x86 (limits.NAV_PLATFORM_*).
            if nav_script := limits.nav_platform_init_script(os.environ):
                self._context.add_init_script(nav_script)

            def guard(route: Any) -> None:
                request = route.request
                # Looking never commits: no POST/PUT/DELETE, no private or refused page.
                if request.method not in ("GET", "HEAD") or (
                    request.is_navigation_request() and refusal(request.url) is not None
                ):
                    route.abort()
                else:
                    route.continue_()

            self._context.route("**/*", guard)
        except Exception as exc:
            self.unavailable = f"Chromium did not start: {exc}"[:300]
            self.close()

    def render(self, url: str, *, capped: bool = True) -> list[str] | str:
        """[innerText, textContent] of the rendered page, or why it was not rendered
        (`refused` then says whether the site refused it: 429/503 after the backoff, or the
        Chromium key already stopped)."""
        self.refused = False
        if capped and self.max_renders is not None and self.capped >= self.max_renders:
            return f"render cap reached ({self.max_renders} pages)"
        if self._context is None and self.unavailable is None:
            self._start()
        if self.unavailable is not None:
            return self.unavailable
        if self._context is None:
            return "Chromium did not start"
        key = chromium_key(url)
        if self.limiter is not None and (stop := self.limiter.stopped(key)) is not None:
            self.refused = True
            return f"skipped: {_stopped_why(stop)}"
        if capped:
            self.capped += 1
        self._spend(url)
        page = self._context.new_page()
        try:
            resp, blocked = _goto(page, url)
            if blocked is not None:
                return blocked
            while resp is not None and resp.status in _rate_statuses():
                if self.limiter is None:  # no backoff outside the playbook: refused once
                    self.refused = True
                    return f"HTTP {resp.status} (Chromium)"
                decision = self.limiter.refused(key, resp.status, resp.headers.get("retry-after"))
                if not decision.retry:
                    self.refused = True
                    return decision.why
                self._spend(url)  # a retry is a page of its own
                resp, blocked = _goto(page, url)
                if blocked is not None:
                    return blocked
            if self.limiter is not None:
                self.limiter.ok(key)
            if (why := refusal(page.url)) is not None:
                return f"redirected to {why}"
            # A page that never goes idle is still read.
            with contextlib.suppress(Exception):
                page.wait_for_load_state("networkidle", timeout=RENDER_SETTLE_MS)
            if (why := refusal(page.url)) is not None:  # a script moved it there
                return f"redirected to {why}"
            texts = page.evaluate(
                "() => [document.body ? document.body.innerText : '',"
                " document.body ? document.body.textContent : '']"
            )
            return [str(t) for t in texts]
        except Exception as exc:
            return f"render failed: {exc}"[:300]
        finally:
            page.close()

    def fetch_data(self, url: str) -> tuple[bytes, str] | str:
        """(body, content type) of `url` read by an in-page fetch(), or why not (`refused`
        then says whether the site refused it: 429/503 after the backoff, or stopped)."""
        self.refused = False
        bm = _browser_mode()
        if bm is None:
            return "browser mode needs the playbook next to the kit"
        if self._context is None and self.unavailable is None:
            self._start()
        if self.unavailable is not None:
            return self.unavailable
        if self._context is None:
            return "Chromium did not start"
        key = chromium_key(url)
        origin = bm.origin_of(url)
        while True:
            if self.limiter is not None and (stop := self.limiter.stopped(key)) is not None:
                self.refused = True
                return f"skipped: {_stopped_why(stop)}"
            if self._base_origin != origin:
                base = bm.base_url(url)
                self._spend(base)  # the page fetch() runs in: a render
                if self._base is None:
                    self._base = self._context.new_page()
                self._base_origin = None
                try:
                    resp, blocked = _goto(self._base, base)
                except Exception as exc:
                    return f"render failed: {exc}"[:300]
                if blocked is not None:
                    return blocked
                if resp is not None and resp.status in _rate_statuses():
                    if self.limiter is None:
                        self.refused = True
                        return f"HTTP {resp.status} (Chromium)"
                    decision = self.limiter.refused(
                        key, resp.status, resp.headers.get("retry-after")
                    )
                    if not decision.retry:
                        self.refused = True
                        return decision.why
                    continue
                if (why := refusal(self._base.url)) is not None:
                    return f"redirected to {why}"
                self._base_origin = origin
            self._spend(url, "fetch")
            got = bm.fetch_in_page(self._base, url, max_bytes=FETCH_MAX_BYTES)
            if got.status in _rate_statuses():
                if self.limiter is None:
                    self.refused = True
                    return f"HTTP {got.status} (Chromium fetch)"
                decision = self.limiter.refused(key, got.status, got.headers.get("retry-after"))
                if not decision.retry:
                    self.refused = True
                    return decision.why
                continue
            if got.error is not None:
                return got.error
            if self.limiter is not None:
                self.limiter.ok(key)
            if got.url != url and (why := refusal(got.url)) is not None:
                return f"redirected to {why}"
            if not 200 <= got.status < 300:
                return f"HTTP {got.status} (Chromium fetch)"
            if got.truncated:
                return f"body over {FETCH_MAX_BYTES} bytes"
            return got.body, got.content_type

    def close(self) -> None:
        if self._base is not None:
            with contextlib.suppress(Exception):
                self._base.close()
            self._base = None
        for closer in (self._context, self._browser):
            if closer is not None:
                with contextlib.suppress(Exception):
                    closer.close()
        if self._pw is not None:
            with contextlib.suppress(Exception):
                self._pw.stop()
        self._pw = self._browser = self._context = None


# ─── Page loads (the playbook's load wrapper) ─────────────────────────────────


class LoadRefused(Exception):
    """The load wrapper refuses: no phase open, or finalized (the message says why)."""


@dataclass
class Loads:
    """This run's page loads, each through the playbook's load wrapper (`phase.load`: paced
    and logged in the open phase) before it is made; outside the playbook, only counted."""

    bundle: Path
    phase: str | None = None
    used: dict[str, int] = field(default_factory=lambda: {"fetch": 0, "render": 0})

    @classmethod
    def open(cls, bundle: Path) -> Loads:
        """Raises LoadRefused (before anything loads) when nothing may load now."""
        phase = playbook_phase()
        if phase is None:
            return cls(bundle)
        try:
            return cls(bundle, phase=phase.gate(bundle))
        except phase.LoadRefused as exc:
            raise LoadRefused(str(exc)) from None

    def __call__(self, kind: str, url: str) -> None:
        phase = playbook_phase()
        if phase is not None:
            try:
                phase.load(self.bundle, kind, by="check_facts.py", url=url)
            except phase.LoadRefused as exc:
                raise LoadRefused(str(exc)) from None
        self.used[kind] += 1

    def line(self) -> str:
        where = f" ({self.phase})" if self.phase else " (not logged: no phase log)"
        return f"{self.used['fetch']} GETs, {self.used['render']} renders{where}"


# ─── The check ────────────────────────────────────────────────────────────────


@dataclass
class FactResult:
    fact_id: str
    matched: bool
    how: str  # plain | plain-compact | rendered | rendered-compact | pdf | protocol_only | why not
    protocol_only: bool = False
    #: Its page could not be read at all (plain HTTP and Chromium both refused: rate
    #: limited): the quote was never compared (`fact_unverifiable`, not `quote_not_found`).
    unverifiable: bool = False


def map_origin(url: str, origin_map: list[tuple[str, str]]) -> str:
    for src, dst in origin_map:
        if url == src or url.startswith(src.rstrip("/") + "/"):
            return dst.rstrip("/") + url[len(src.rstrip("/")) :]
    return url


def read_facts(bundle: Path) -> tuple[list[Fact], list[CheckIssue]]:
    facts: list[Fact] = []
    issues: list[CheckIssue] = []
    path = bundle / "facts.jsonl"
    if not path.is_file():
        issues.append(
            CheckIssue(
                code="facts_missing",
                severity="error",
                path="facts.jsonl",
                message="facts.jsonl is required unless blocked",
            )
        )
        return facts, issues
    seen: set[str] = set()
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            fact = Fact.model_validate(parse_json(line))
        except (ValueError, ValidationError) as exc:
            issues.append(
                CheckIssue(
                    code="fact_invalid",
                    severity="error",
                    path=f"facts.jsonl#{n}",
                    message=str(exc)[:300],
                )
            )
            continue
        if fact.id in seen:
            issues.append(
                CheckIssue(
                    code="fact_invalid",
                    severity="error",
                    path=f"facts.jsonl#{n}",
                    message=f"duplicate id {fact.id}",
                )
            )
            continue
        seen.add(fact.id)
        facts.append(fact)
    return facts, issues


UNVERIFIABLE: Final = "unverifiable: rate limited"
#: Why a browser-mode origin's page was not read over plain HTTP (W6-B).
BROWSER_ONLY: Final = "browser mode: plain HTTP not used for this origin"


def _settle(
    results: dict[str, FactResult],
    pending: list[Fact],
    error: str | None,
    render: bool,
    *,
    unverifiable: bool = False,
) -> None:
    """The facts still unmatched on a URL: protocol_only, not found (with why), or, when
    the page could not be read at all because the site refused it, unverifiable."""
    for fact in pending:
        if fact.source_kind == "protocol":
            results[fact.id] = FactResult(fact.id, True, "protocol_only", protocol_only=True)
        elif unverifiable:
            results[fact.id] = FactResult(
                fact.id, False, f"{UNVERIFIABLE} ({error})", unverifiable=True
            )
        else:
            reason = (
                error
                or "quote not found on the page (plain read"
                + (", rendered" if render else "")
                + ")"
            )
            results[fact.id] = FactResult(fact.id, False, reason)


def _stopped_why(record: dict[str, Any]) -> str:
    phase = playbook_phase()
    if phase is not None:
        return str(phase.page_budget.stopped_why(record))
    return f"rate_limited: {record.get('origin')}"


class RateLimitedError(Exception):
    """The origin is stopped for this run: it kept answering 429/503 after the backoff."""


def fetch_paced(
    target: str, fetcher: Callable[[str], tuple[bytes, str]], limiter: Any, loads: Loads
) -> tuple[bytes, str]:
    """`fetcher(target)` through the load wrapper and the run's rate limiter: a 429/503 is
    waited for and tried again (each try a load), until the origin is stopped (then the
    HTTPError is raised with the rate_limited reason)."""
    if limiter is not None and (stop := limiter.stopped(target)) is not None:
        raise RateLimitedError(_stopped_why(stop))
    while True:
        loads("fetch", target)
        try:
            got = fetcher(target)
        except urllib.error.HTTPError as exc:
            if limiter is None or exc.code not in _rate_statuses():
                raise
            retry_after = exc.headers.get("Retry-After") if exc.headers is not None else None
            decision = limiter.refused(target, exc.code, retry_after)
            if not decision.retry:
                raise RateLimitedError(decision.why) from None
            continue
        if limiter is not None:
            limiter.ok(target)
        return got


def check(
    bundle: Path,
    *,
    origin_map: list[tuple[str, str]] | None = None,
    render: bool = True,
    max_renders: int | None = MAX_RENDERS_DEFAULT,
    fetcher: Callable[[str], tuple[bytes, str]] = fetch,
    loads: Loads | None = None,
    limiter: Any = None,
) -> tuple[FactsCheck, list[FactResult]]:
    """Raises LoadRefused (before loading anything) when the load wrapper refuses the run.
    `limiter`: the run's rate limiter (run_rate_limiter by default; tests pass their own)."""
    origin_map = origin_map or []
    if limiter is None:
        limiter = run_rate_limiter(bundle)
    facts, issues = read_facts(bundle)
    by_url: dict[str, list[Fact]] = {}
    for fact in facts:
        by_url.setdefault(fact.url, []).append(fact)
        missing = [p for p in fact.used_in if not (bundle / p).is_file()]
        if missing:
            issues.append(
                CheckIssue(
                    code="used_in_missing",
                    severity="error",
                    path=f"facts.jsonl:{fact.id}",
                    message=f"{fact.id}: used_in names {missing}, not in the bundle",
                )
            )

    if loads is None:
        loads = Loads.open(bundle)
    renderer: Renderer | None = None
    results: dict[str, FactResult] = {}
    # Pass 1: plain reads of every URL. Pass 2: render only the URLs a plain read missed or
    # was refused (429/503 after the backoff, or the origin stopped: W5-B), and every URL of
    # a browser-mode origin (W6-B: never read over plain HTTP; data by an in-page fetch).
    misses: list[tuple[str, list[Fact], str | None, bool]] = []  # (target, pending, error, refused)
    browser_fetches: list[tuple[str, str, list[Fact]]] = []  # (url, target, facts): W6-B data
    bm = _browser_mode()
    try:
        for url, group in by_url.items():
            why = refusal(url)
            if why is not None:
                for fact in group:
                    results[fact.id] = FactResult(fact.id, False, why)
                continue
            target = map_origin(url, origin_map)
            if bm is not None and in_browser_mode(bundle, url, target):
                if bm.is_data_url(target):
                    browser_fetches.append((url, target, list(group)))
                elif render:
                    misses.append((target, list(group), BROWSER_ONLY, True))
                else:
                    _settle(results, list(group), f"{BROWSER_ONLY}; no render (--no-render)",
                            render, unverifiable=True)  # fmt: skip
                continue
            text: str | None = None
            kind = "html"
            error: str | None = None
            refused = False  # the site refused the plain read (rate limited)
            try:
                data, ctype = fetch_paced(target, fetcher, limiter, loads)
                kind, text = body_text(data, ctype, url)
            except LoadRefused as exc:  # the phase closed under us
                error = f"not loaded: {exc}"
            except RateLimitedError as exc:
                error, refused = str(exc), True
            except urllib.error.HTTPError as exc:
                error = f"HTTP {exc.code}: {exc.reason}"
                refused = exc.code in _rate_statuses()
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"[:200]
            pending: list[Fact] = []
            for fact in group:
                how = find_quote(fact.quote, text) if text is not None else None
                if how is not None:
                    label = "pdf" if kind == "pdf" else "plain"
                    results[fact.id] = FactResult(
                        fact.id, True, label if how == "exact" else f"{label}-compact"
                    )
                else:
                    pending.append(fact)
            needs_render = any(f.source_kind != "protocol" for f in pending)
            redirected = error is not None and "redirect refused" in error
            if (
                needs_render
                and render
                and (refused or kind not in ("pdf", "json"))
                and not redirected
            ):
                misses.append((target, pending, error, refused))
                continue
            _settle(results, pending, error, render, unverifiable=refused)
        if misses or browser_fetches:
            # A refused page is always re-read; a missed quote's render is bounded only by
            # an explicit --max-renders. A browser-mode data URL needs its origin's `/`
            # loaded once (the page its fetch() runs in).
            renderer = Renderer(max_renders, limiter, on_load=loads)
        for url, target, pending in browser_fetches:
            assert renderer is not None
            try:
                got_data = renderer.fetch_data(target)
            except LoadRefused as exc:
                got_data = f"not loaded: {exc}"
            if isinstance(got_data, str):
                _settle(results, pending, f"{BROWSER_ONLY}; Chromium: {got_data}", render,
                        unverifiable=renderer.refused)  # fmt: skip
                continue
            kind, text = body_text(got_data[0], got_data[1], url)
            for fact in list(pending):
                how = find_quote(fact.quote, text)
                if how is not None:
                    label = "pdf" if kind == "pdf" else "rendered"
                    results[fact.id] = FactResult(
                        fact.id, True, label if how == "exact" else f"{label}-compact"
                    )
                    pending.remove(fact)
            _settle(results, pending, f"quote not found on the page ({BROWSER_ONLY})", render)
        for target, pending, error, refused in misses:
            assert renderer is not None
            try:
                got = renderer.render(target, capped=not refused)
            except LoadRefused as exc:
                got = f"not loaded: {exc}"
            if isinstance(got, list):
                for fact in list(pending):
                    how = next((h for t in got if (h := find_quote(fact.quote, t))), None)
                    if how is not None:
                        results[fact.id] = FactResult(
                            fact.id, True, "rendered" if how == "exact" else "rendered-compact"
                        )
                        pending.remove(fact)
                if refused:  # Chromium read the page: a quote not on it is not found
                    error = f"quote not found on the page (rendered; plain read refused: {error})"
            elif refused:  # neither plain HTTP nor Chromium could read the page
                _settle(results, pending, f"{error}; Chromium: {got}", render, unverifiable=True)
                continue
            elif error is None:
                error = got
            _settle(results, pending, error, render)
    finally:
        if renderer is not None:
            renderer.close()

    ordered = [results[f.id] for f in facts]
    unmatched = [r.fact_id for r in ordered if not r.matched]
    protocol_only = [r.fact_id for r in ordered if r.protocol_only]
    for r in ordered:
        if not r.matched:
            fact = next(f for f in facts if f.id == r.fact_id)
            issues.append(
                CheckIssue(
                    code="fact_unverifiable" if r.unverifiable else "quote_not_found",
                    severity="error",
                    path=f"facts.jsonl:{r.fact_id}",
                    message=f"{r.fact_id} at {fact.url}: {r.how}"[:500],
                )
            )
    total = len(facts) + sum(1 for i in issues if i.code == "fact_invalid")
    matched = len(facts) - len(unmatched)
    pct = round(100 * matched / total, 1) if total else 0.0
    if total and 100 * len(protocol_only) / total > limits.FACTS_PROTOCOL_ONLY_MAX_PCT:
        issues.append(
            CheckIssue(
                code="protocol_only_share",
                severity="error",
                path="facts.jsonl",
                message=(
                    f"{len(protocol_only)} of {total} facts are protocol_only; at most"
                    f" {limits.FACTS_PROTOCOL_ONLY_MAX_PCT:g} % - quote a page that states them"
                ),
            )
        )
    if not facts and not issues:
        issues.append(
            CheckIssue(
                code="facts_missing",
                severity="error",
                path="facts.jsonl",
                message="no facts: every fact in knowledge needs a line",
            )
        )
    counts: dict[str, int] = {}
    for r in ordered:
        if r.matched:
            counts[r.how] = counts.get(r.how, 0) + 1
    notes = ", ".join(f"{n} {how}" for how, n in sorted(counts.items()))
    notes = f"matched by: {notes}" if notes else ""
    unverifiable = sum(1 for r in ordered if r.unverifiable)
    if unverifiable:
        notes = (f"{notes}; " if notes else "") + (
            f"{unverifiable} {UNVERIFIABLE} (page refused to plain HTTP and Chromium:"
            " not a wrong quote; run again once the site answers)"
        )
    if renderer is not None and renderer.unavailable:
        notes = (f"{notes}; " if notes else "") + f"rendering unavailable: {renderer.unavailable}"
    report = FactsCheck.model_validate(
        {
            "schema_version": limits.SCHEMA_VERSION,
            "check": "facts",
            "status": "fail" if issues else "pass",
            "passed": matched,
            "failed": total - matched,
            **({"notes": notes[: limits.CHECK_NOTES_MAX_CHARS]} if notes else {}),
            "errors": issues,
            "warnings": [],
            "metrics": FactsMetrics(
                total=total,
                matched=matched,
                matched_pct=pct,
                unmatched=unmatched,
                protocol_only=protocol_only,
            ),
        }
    )
    return report, ordered


def _skipped() -> FactsCheck:
    return FactsCheck.model_validate(
        {
            "schema_version": limits.SCHEMA_VERSION,
            "check": "facts",
            "status": "skipped",
            "passed": 0,
            "failed": 0,
            "errors": [],
            "warnings": [],
            "metrics": FactsMetrics(
                total=0, matched=0, matched_pct=0.0, unmatched=[], protocol_only=[]
            ),
        }
    )


def _origin_pair(text: str) -> tuple[str, str]:
    src, sep, dst = text.partition("=")
    if not sep or not re.match(r"^https?://", src) or not re.match(r"^https?://", dst):
        raise argparse.ArgumentTypeError("expected FROM=TO, both http(s) origins")
    return src.rstrip("/"), dst.rstrip("/")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    bundle_arg(parser)
    parser.add_argument("--no-render", action="store_true", help="plain reads only (no Chromium)")
    parser.add_argument(
        "--max-renders",
        type=int,
        default=MAX_RENDERS_DEFAULT,
        help="bound the renders of missed quotes (default: none; refused pages always re-read)",
    )
    parser.add_argument(
        "--origin-map", type=_origin_pair, action="append", default=[], metavar="FROM=TO"
    )
    args = parser.parse_args(argv)
    bundle: Path = args.bundle
    out = bundle / "checks" / "facts.json"
    if is_blocked(bundle):
        write_text(out, render_check_report(_skipped()))
        print("facts skipped: the bundle is blocked")
        return 0
    try:
        loads = Loads.open(bundle)
        report, _ = check(
            bundle,
            origin_map=args.origin_map,
            render=not args.no_render,
            max_renders=args.max_renders,
            loads=loads,
        )
    except LoadRefused as exc:
        print(f"check_facts: refused, nothing loaded: {exc}", file=sys.stderr)
        print("The last checks/facts.json stands.", file=sys.stderr)
        return 2
    write_text(out, render_check_report(report))
    for issue in report.errors:
        print(f"error: {issue.code} at {issue.path}: {issue.message}", file=sys.stderr)
    m = report.metrics
    unverifiable = sum(1 for i in report.errors if i.code == "fact_unverifiable")
    print(
        f"facts {report.status}: {m.matched}/{m.total} matched ({m.matched_pct:.1f} %),"
        f" {len(m.protocol_only)} protocol_only"
        + (f", {unverifiable} {UNVERIFIABLE}" if unverifiable else "")
        + (f"; {report.notes}" if report.notes else "")
    )
    print(f"check_facts pages: {loads.line()}")
    return 1 if report.status == "fail" else 0


if __name__ == "__main__":
    raise SystemExit(main())
