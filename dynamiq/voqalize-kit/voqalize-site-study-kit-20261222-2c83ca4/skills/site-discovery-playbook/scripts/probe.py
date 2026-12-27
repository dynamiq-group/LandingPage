#!/usr/bin/env python3
"""P1 reachability + P2 protocol probe for one site; writes the draft bundle files.

    python3 probe.py --input $VQ_WORK/input.json            # P1 then P2 (normal run)
    python3 probe.py --input $VQ_WORK/input.json --p1-only  # reachability only
    python3 probe.py --chromium-retry                       # at a phase start: retry
                                                            # Chromium on a chromium_blocked origin

One command does what would otherwise take dozens of model turns, so the model reads a
short summary instead of raw responses (reference/cost.md). It:

1. P1, browser first: per origin, one Chromium load of `/` under the origin's Chromium
   backoff key (P2 parses the rendered DOM). A browser-check interstitial ("Just a
   moment...", a vendor challenge marker) is waited for in the same page, at most
   CHALLENGE_WAIT_S, and the page read again; nothing is ever clicked (a checkbox or a
   captcha is a block). An origin is blocked only when EVERY method is: Chromium still shows
   a block signal (401/403, a challenge page, no answer) AND the plain GET of `/` does not
   read it. Chromium blocked while the plain GET reads `/`: "browser blocked, plain HTTP
   reads", not blocked; recorded in checks/browser-mode.json (`chromium_blocked`, a
   VQ_CHROMIUM_BLOCKED line), P2 reads it over plain HTTP, a Known weaknesses line, and
   `probe.py --chromium-retry` retries Chromium at each later phase start. Every origin
   blocked (or unreachable): one wait of BLOCK_RETRY_WAIT_S, one more Chromium load and plain
   GET; still blocked -> the BLOCKED bundle (manifest.json,
   discovery.json, report.md), exit 3. A 429/503 is the site asking us to slow down: it is
   waited for through the run's RateLimiter (page_budget.py) and tried again; still refused
   after the backoff, the origin is stopped as rate_limited (raised, the bundle partial),
   never called blocked; when EVERY origin is so, the terminal blocked bundle is written
   with the reason `rate_limited` (exit 3, `BLOCKED (rate_limited)`). The 429/503 evidence
   (status, Retry-After, Server, cf-ray present, <= 300 scrubbed body characters) goes into
   checks/rate-limit.json and the VQ_RATE_LIMITED line. The plain GET of `/` is kept as
   `plain_http: ok | refused(<status>) | blocked`, with no limiter or backoff: it decides
   whether P2's data reads go plain or in-page (browser mode, checks/browser-mode.json),
   and whether the site is read at all when Chromium is blocked. Only an origin that
   refuses every method (a bot block) is a blocked host; nothing else is.
2. P2: probes the protocols in the playbook order (reference/protocols.md), reads
   robots.txt and the sitemaps, drafts the page inventory without fetching each page,
   and writes the DRAFT discovery.json plus a CHECKPOINT manifest.json (status
   partial) and report.md, so a run stopped by its budget still leaves a correct
   partial bundle. P3-P8 then refine and overwrite these files. On a browser-mode origin
   every P2 read goes through Chromium, never plain HTTP (browser_mode.py): robots.txt,
   protocol answers, sitemaps and text files by a same-origin
   fetch() inside a page that loaded the site (a POST probe too), HTML by a page load; each
   counted, under the origin's Chromium backoff key (no plain retries).

Everything bulky (llms.txt, sitemap URLs, WordPress pages, JSON-LD) goes to the work
dir ($VQ_WORK/probe/), never to stdout. Marks P1 and P2 in checks/phase-log.jsonl.

robots.txt is obeyed for our reader unless the first message carries the customer's grant,
`reader_override_robots` {granted_by, granted_at, text_version} (CURRENT RULES 9): then
public pages robots.txt asks crawlers to skip may be read (never private pages, commits or
logins), the grant goes into manifest.json exactly as given, and $VQ_WORK/probe/
robots-override.json carries it to pages.py and the test kit. A malformed grant is not
used (robots.txt is obeyed) and is named as a weakness.

Every request goes through the load wrapper (`phase.load`: paced, logged in the open phase);
there is no request cap, and the run's time cap is the only time limit.

Exit codes: 0 probed, 3 blocked (blocked bundle written, also for rate_limited), 2 usage
or setup error. P1 can wait up to 10 minutes per origin for a rate limit: the playbook runs
probe.py in the background under nohup and polls it with wait_bg.py (W4-C).
Contracts (user agent, limits, private and refused paths, schemas) come from the
installed sitekit wheel; nothing here re-types them.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import urllib.robotparser
import zlib
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from html import unescape as html_unescape
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Final
from urllib.parse import urljoin, urlsplit

# No __pycache__ inside the skill directory (`ant apply` uploads every file there).
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import browser_mode  # noqa: E402  (sibling module: reading through Chromium only, W6-B)
import challenge  # noqa: E402  (sibling module: browser-check signals and the bounded wait)
import page_budget  # noqa: E402  (sibling module: the plan and the RateLimiter)
import phase  # noqa: E402  (sibling script, stdlib only; after the path insert)
import read_rules  # noqa: E402  (sibling module: what discovery may read)

try:
    from sitekit import limits
    from sitekit.refused import is_private_path, is_refused_path
    from sitekit.validate import validate_json, validate_model
except ImportError:  # pragma: no cover - exercised only in a sandbox without setup
    print("probe.py: sitekit is not installed; run scripts/setup.sh first", file=sys.stderr)
    raise SystemExit(2) from None

# ─── Caps (reference/cost.md) ─────────────────────────────────────────────────

REQUEST_TIMEOUT_S: Final = 15.0
# 10 MiB, sitekit's `reader.BODY_MAX_BYTES` (owner, 2026-11-10).
BODY_MAX_BYTES: Final = 10 * 1024 * 1024
# Every child sitemap is read: this is only a safety bound on files (an index of indexes
# of thousands); the URL cap below bounds the cost and is shared fairly across the files.
SITEMAP_FILES_MAX: Final = 200
SITEMAP_URLS_PARSE_MAX: Final = 5_000
INVENTORY_KEEP_MAX: Final = 500
# Structural pages (the home page's navigation, hub pages, parents of several inventoried
# URLs, shallow paths) are kept ahead of the spread, at most this many of the 500.
STRUCTURAL_KEEP_MAX: Final = 150
# A URL that is the parent path of at least this many inventoried URLs is structural ...
PARENT_KEEP_MIN: Final = 3
# ... and one with at least this many (or a page linking to this many of one pattern) is a
# hub: the listing of that pattern's items, whatever its URL words.
HUB_ITEMS_MIN: Final = 5
# A shallow path has at most this many segments (a language prefix not counted).
SHALLOW_DEPTH_MAX: Final = 1
JSONLD_SAMPLE_PAGES: Final = 3
ONE_OFF_MAX: Final = 25
# Private pages listed apart in inventory.json for P3 to map (read-only, logged out: K1).
PRIVATE_LIST_MAX: Final = 20
SAMPLE_MAX: Final = {
    "item": limits.ADAPTER_SAMPLE_ITEM_PAGES,
    "listing": limits.ADAPTER_SAMPLE_LISTINGS,
    "article": 3,
    "policy": 10,
    "contact": 3,
    "cart": 1,
    "home": 1,
}

DEFAULT_WORK: Final = Path.home() / "vq-work"
# Known platform defaults for the visitor-facing search / sort URLs (reference data).
SEARCH_DEFAULTS: Final = (
    Path(__file__).resolve().parent.parent / "reference" / "platform-search-defaults.json"
)
EGRESS_CA: Final = "/etc/ssl/certs/egress-gateway-ca-production.pem"

# ─── Block signals (reference/blocked.md) ─────────────────────────────────────

# A 429 or 503 is the site asking us to slow down (CURRENT RULES 20), never a block by
# itself: it goes through the run's RateLimiter (page_budget.py). Only a 401/403, a
# challenge page (also one served with a 429/503) or no answer at all is a block signal.
BLOCK_STATUSES: Final = (401, 403)
SLOW_DOWN_STATUSES: Final = page_budget.RATE_LIMIT_STATUSES
# Text a WAF puts on its block or challenge page; matched case-insensitively, and only
# on a block status or on a challenge-sized page (a 200 home page that merely loads a
# reCAPTCHA form script is NOT blocked).
BLOCK_TEXT: Final = (
    "Access Denied",
    "Reference #",
    "cf-chl",
    "captcha",
    "Attention Required",
    "Just a moment",
    "Request blocked",
    "Incapsula incident",
    "Pardon Our Interruption",
    "Request unsuccessful",
)
# The challenge signals and the bounded wait have one copy, challenge.py (the test kit's
# `const CHALLENGE` is pinned equal to it): every Chromium load waits a browser check out.
CHALLENGE_MARKERS: Final = challenge.CHALLENGE_MARKERS
CHALLENGE_TITLES: Final = challenge.CHALLENGE_TITLES
CHALLENGE_VISIBLE_MAX_CHARS: Final = challenge.CHALLENGE_VISIBLE_MAX_CHARS
CHALLENGE_WAIT_S: Final = challenge.CHALLENGE_WAIT_S
CHALLENGE_POLL_MS: Final = challenge.CHALLENGE_POLL_MS

# Our product token in robots.txt and the MCP client name, from sitekit's user agent
# ("Mozilla/5.0 (compatible; <Token>/<version>; +<url>)").
_UA_TOKEN = re.search(r"compatible;\s*([\w.-]+)/([\w.]+)", limits.DISCOVERY_USER_AGENT)
READER_TOKEN: Final = _UA_TOKEN.group(1) if _UA_TOKEN else limits.DISCOVERY_USER_AGENT
READER_VERSION: Final = _UA_TOKEN.group(2) if _UA_TOKEN else "1"

# ─── HTTP ─────────────────────────────────────────────────────────────────────


@dataclass
class Resp:
    url: str
    status: int  # 0 = no HTTP response (DNS, TLS, reset, timeout)
    headers: dict[str, str] = field(default_factory=dict[str, str])
    body: bytes = b""
    error: str | None = None
    truncated: bool = False
    via: str = "http"
    # Not loaded: the origin is stopped as rate_limited (it kept answering 429/503 after
    # the backoff); `error` says so. Never a block signal.
    rate_limited: bool = False
    # Chromium only: seconds waited for a browser-check interstitial to clear by itself
    # (CHALLENGE_WAIT_S at most), or None when the page showed none.
    challenge_wait: float | None = None

    @property
    def content_type(self) -> str:
        return self.headers.get("content-type", "").lower()

    def text(self) -> str:
        m = re.search(r"charset=([\w-]+)", self.content_type)
        try:
            return self.body.decode(m.group(1) if m else "utf-8", errors="replace")
        except LookupError:
            return self.body.decode("utf-8", errors="replace")

    def json(self) -> Any:
        try:
            return json.loads(self.text())
        except ValueError:
            return None

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300


class _NoPrivateRedirect(urllib.request.HTTPRedirectHandler):
    """Follow redirects, but never onto a refused (COMMIT) path. A private page (account,
    login: read_rules.py) may be landed on: discovery reads it logged out, GET only (K1)."""

    def redirect_request(  # type: ignore[override]
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> urllib.request.Request | None:
        if read_rules.read_refusal(newurl, is_private=is_private_path, is_refused=is_refused_path):
            raise urllib.error.HTTPError(
                newurl, 399, f"redirect to a refused path: {newurl}", headers, fp
            )
        return super().redirect_request(req, fp, code, msg, headers, newurl)


# Logs one page in the open phase before it is requested (`phase.load`): url -> None when
# logged, else why it was refused (no phase open, or the bundle is finalized).
PageCounter = Callable[[str], str | None]


def phase_counter(outputs: Path, kind: str) -> PageCounter:
    """`phase.load` for one page of `kind`, as a PageCounter (refusal -> its message)."""

    def count(url: str) -> str | None:
        try:
            phase.load(outputs, kind, by="probe.py", url=url)
        except phase.LoadRefused as exc:
            return str(exc)
        return None

    return count


def is_challenge(resp: Resp) -> list[str]:
    """The challenge-page markers in `resp`'s body (a WAF's JS or captcha challenge)."""
    low = resp.text().lower()
    return [m for m in CHALLENGE_MARKERS if m in low]


def is_slow_down(resp: Resp) -> bool:
    """A 429/503 that is not a challenge page: the site asks us to slow down."""
    return resp.status in SLOW_DOWN_STATUSES and not is_challenge(resp)


def _warn(line: str) -> None:
    print(f"probe.py: {line}", file=sys.stderr, flush=True)


def evidence_of(resp: Resp) -> dict[str, Any]:
    """A 429/503 answer's evidence (page_budget.rate_evidence; W4-D)."""
    return page_budget.rate_evidence(resp.status, resp.headers, resp.text())


def through_limiter(
    url: str,
    load: Callable[[], Resp],
    *,
    limiter: page_budget.RateLimiter | None,
    counter: PageCounter | None,
    via: str,
    key: str | None = None,
    backoff: bool = True,
) -> tuple[Resp, str | None]:
    """Count and load `url`, obeying the site's slow-down signals (CURRENT RULES 20): a
    429/503 (not a challenge page) is waited for through `limiter` (Retry-After, else the
    jittered backoff) and loaded again, each try a counted page; an origin that still
    refuses after the backoff is stopped (rate_limited) and nothing more is loaded from it.
    `key` is the backoff key (default `url`, i.e. its origin; a Chromium load at P1 has its
    own, page_budget.chromium_key). With `backoff` False the page is loaded once and a
    429/503 comes back as it is, nothing waited or recorded: the caller decides (P1 tries
    P1's plain GET). Returns (the answer, why the counter refused or None)."""
    prefix = "skipped" if via == "http" else "chromium skipped"
    k = key or url
    while True:
        if limiter is not None and (stop := limiter.stopped(k)) is not None:
            why = page_budget.stopped_why(stop)
            return Resp(url, 0, error=f"{prefix}: {why}", via=via, rate_limited=True), None
        if counter is not None and (refused := counter(url)) is not None:
            return Resp(url, 0, error=f"{prefix}: {refused}", via=via), refused
        resp = load()
        if limiter is None:
            return resp, None
        if not is_slow_down(resp):
            limiter.ok(k)
            return resp, None
        if not backoff:
            return resp, None
        decision = limiter.refused(
            k, resp.status, resp.headers.get("retry-after"), evidence_of(resp)
        )
        if decision.retry:
            _warn(f"rate-limited {url}: {decision.why}; trying again")
            continue
        _warn(f"RATE_LIMITED {url}: {decision.why}")
        return Resp(url, 0, error=f"{prefix}: {decision.why}", via=via, rate_limited=True), None


class Client:
    """Plain HTTP with our user agent; each request is logged in the open phase
    (checks/pages.jsonl) when a counter is given, and a 429/503 goes through the run's
    RateLimiter when one is given. There is no request cap. Only a counter refusal (no
    phase open, the bundle finalized) stops the client."""

    def __init__(
        self,
        user_agent: str,
        *,
        proxies: dict[str, str] | None = None,
        counter: PageCounter | None = None,
        limiter: page_budget.RateLimiter | None = None,
        browser: BrowserRead | None = None,
        browser_origins: Iterable[str] = (),
        render_counter: PageCounter | None = None,
    ) -> None:
        self.user_agent = user_agent
        # Browser mode (W6-B): requests to these origins go through `browser` (Chromium:
        # data by an in-page fetch counted by `counter`, HTML by a page load counted by
        # `render_counter`), under the origin's Chromium backoff key; never plain HTTP.
        self.browser = browser
        self.browser_origins = frozenset(page_budget.origin_of(o) for o in browser_origins)
        self.render_counter = render_counter
        self.counter = counter
        self.limiter = limiter
        self.count = 0
        self.closed: str | None = None  # why nothing more is requested (a counter refusal)
        handlers: list[urllib.request.BaseHandler] = [_NoPrivateRedirect()]
        if proxies is not None:
            handlers.append(urllib.request.ProxyHandler(proxies))
        self._opener = urllib.request.build_opener(*handlers)

    def request(
        self,
        url: str,
        *,
        method: str = "GET",
        headers: dict[str, str] | None = None,
        data: bytes | None = None,
        backoff: bool = True,
    ) -> Resp:
        """One counted request (`backoff`: through_limiter's)."""
        if self.closed is not None:
            return Resp(url, 0, error=f"skipped: {self.closed}")
        in_browser = self.browser is not None and page_budget.origin_of(url) in self.browser_origins
        if method == "GET" and (
            why := read_rules.read_refusal(
                url, is_private=is_private_path, is_refused=is_refused_path
            )
        ):
            return Resp(url, 0, error=f"skipped: {why}")
        if in_browser:
            assert self.browser is not None
            browser = self.browser
            accept = (headers or {}).get("Accept")
            data_like = browser_mode.is_data_url(url, accept=accept, method=method)
            resp, refused = through_limiter(
                url,
                lambda: browser.read(
                    url, method=method, headers=headers, data=data, page_load=not data_like
                ),
                limiter=self.limiter,
                counter=self.counter if data_like else (self.render_counter or self.counter),
                via="chromium",
                key=page_budget.chromium_key(url),
                backoff=backoff,
            )
            if refused is not None:
                self.closed = refused
            else:
                self.count += 1
            return resp
        resp, refused = through_limiter(
            url,
            lambda: self._send(url, method, headers, data),
            limiter=self.limiter,
            counter=self.counter,
            via="http",
            backoff=backoff,
        )
        if refused is not None:
            self.closed = refused  # no phase open / finalized: nothing more
        return resp

    def _send(
        self, url: str, method: str, headers: dict[str, str] | None, data: bytes | None
    ) -> Resp:
        self.count += 1
        hdrs = {"User-Agent": self.user_agent, "Accept": "*/*"} | (headers or {})
        req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
        try:
            with self._opener.open(req, timeout=REQUEST_TIMEOUT_S) as r:
                return _read(r, r.geturl(), r.status)
        except urllib.error.HTTPError as e:
            if e.code == 399:
                return Resp(url, 0, error=str(e.reason))
            return _read(e, url, e.code)
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
            reason = getattr(e, "reason", e)
            return Resp(url, 0, error=f"{type(e).__name__}: {reason}"[:300])


def _read(r: Any, url: str, status: int) -> Resp:
    headers = {k.lower(): v for k, v in r.headers.items()} if r.headers else {}
    try:
        body = r.read(BODY_MAX_BYTES + 1) or b""
    except (OSError, ValueError):
        body = b""
    truncated = len(body) > BODY_MAX_BYTES
    body = body[:BODY_MAX_BYTES]
    if body[:2] == b"\x1f\x8b":
        body, cut = gunzip_capped(body, BODY_MAX_BYTES)
        truncated = truncated or cut
    return Resp(url, status, headers, body, truncated=truncated)


def gunzip_capped(data: bytes, limit: int) -> tuple[bytes, bool]:
    """Inflate gzip ``data`` to at most ``limit`` bytes (a .xml.gz bomb never inflates in
    full): (the bytes, True when there was more). Bad data comes back as it was."""
    inflater = zlib.decompressobj(16 + zlib.MAX_WBITS)
    try:
        out = inflater.decompress(data, limit)
    except zlib.error:
        return data, False
    return out, bool(inflater.unconsumed_tail)


# A Chromium load: url -> Resp (via="chromium"). None when Chromium is unavailable.
BrowserLoad = Callable[[str], Resp]


class BrowserRead:
    """What a browser-mode Client reads through (W6-B): `read(url, method=, headers=, data=,
    page_load=)` -> Resp (via "chromium"); PlaywrightBrowser is the real one."""

    def read(
        self,
        url: str,
        *,
        method: str = "GET",
        headers: dict[str, str] | None = None,
        data: bytes | None = None,
        page_load: bool = False,
    ) -> Resp:
        raise NotImplementedError


class PlaywrightBrowser(BrowserRead):
    """One headless Chromium for P1 (each page it loads is counted in P1's plan) and, for a
    browser-mode origin (W6-B), P2's reads: `read` loads an HTML page, or runs a same-origin
    fetch() inside a page that loaded the origin's `/` (`on_base` counts that page, a render,
    and says why it was refused, or None). Only GET leaves its pages, apart from the one
    request our own in-page fetch sends; no page is opened on a refused path."""

    def __init__(self, user_agent: str, *, challenge_wait_s: float = CHALLENGE_WAIT_S) -> None:
        from playwright.sync_api import sync_playwright  # installed by setup.sh

        self.challenge_wait_s = challenge_wait_s

        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(
            headless=True, executable_path=phase.chromium_executable()
        )
        self._context = self._browser.new_context(user_agent=user_agent)
        # A real visitor's navigator.platform, not Linux x86 (sitekit limits.NAV_PLATFORM_*).
        if nav_script := limits.nav_platform_init_script(os.environ):
            self._context.add_init_script(nav_script)
        self._context.route("**/*", self._guard)
        self.on_base: PageCounter | None = None
        self._bases: dict[str, Any] = {}  # origin -> a page that loaded its `/`
        self._own: tuple[str, str] | None = None  # the non-GET our fetch() may send

    def _guard(self, route: Any) -> None:
        req = route.request
        if req.method not in ("GET", "HEAD", "OPTIONS") and self._own != (req.method, req.url):
            route.abort("blockedbyclient")
            return
        if req.is_navigation_request() and read_rules.read_refusal(
            req.url, is_private=is_private_path, is_refused=is_refused_path
        ):
            route.abort("blockedbyclient")
            return
        route.fallback()

    def __call__(self, url: str) -> Resp:
        page = self._context.new_page()
        watch = challenge.NavWatch(page)
        try:
            response = page.goto(url, wait_until="domcontentloaded", timeout=30_000)
            page.wait_for_timeout(1_500)  # let a JS challenge show itself
            status = response.status if response is not None else 0
            headers = dict(response.headers) if response is not None else {}
            ctype = headers.get("content-type", "").lower()
            if response is not None and ctype and "html" not in ctype:
                return Resp(page.url, status, headers, response.body(), via="chromium")
            # A browser check is waited out in this page (challenge.py), never clicked.
            settled = challenge.wait_out(page, watch, response, wait_s=self.challenge_wait_s)
            last = settled.response
            html = page.content()
            got = Resp(page.url or url, last.status if last is not None else 0,
                       dict(last.headers) if last is not None else {}, html.encode("utf-8"),
                       via="chromium")  # fmt: skip
            got.challenge_wait = settled.waited_s
            return got
        except Exception as e:  # playwright raises its own error types
            return Resp(url, 0, error=f"chromium: {e}"[:300], via="chromium")
        finally:
            page.close()

    def read(
        self,
        url: str,
        *,
        method: str = "GET",
        headers: dict[str, str] | None = None,
        data: bytes | None = None,
        page_load: bool = False,
    ) -> Resp:
        if page_load and method == "GET":
            return self(url)
        origin = browser_mode.origin_of(url)
        base = self._bases.get(origin)
        if base is None:
            home = browser_mode.base_url(url)
            if self.on_base is not None and (why := self.on_base(home)) is not None:
                return Resp(url, 0, error=f"skipped: the page fetch() runs in: {why}",
                            via="chromium")  # fmt: skip
            page = self._context.new_page()
            watch = challenge.NavWatch(page)
            try:
                response = page.goto(home, wait_until="domcontentloaded", timeout=30_000)
                settled = challenge.wait_out(page, watch, response, wait_s=self.challenge_wait_s)
            except Exception as e:  # playwright raises its own error types
                page.close()
                return Resp(url, 0, error=f"chromium: {e}"[:300], via="chromium")
            response = settled.response
            status = response.status if response is not None else 0
            if settled.blocked:  # still a browser check after the wait: a blocked load
                body = b""
                with contextlib.suppress(Exception):
                    body = page.content().encode("utf-8")  # its markers: a block, not a 429
                page.close()
                return Resp(url, status, dict(response.headers) if response is not None else {},
                            body, error=f"chromium: {settled.note()}", via="chromium")  # fmt: skip
            if not 200 <= status < 400:
                page.close()
                hdrs = dict(response.headers) if response is not None else {}
                return Resp(url, status, hdrs, error=None if status else "chromium: no answer",
                            via="chromium")  # fmt: skip
            base = self._bases[origin] = page
        self._own = (method.upper(), url) if method.upper() != "GET" else None
        try:
            got = browser_mode.fetch_in_page(base, url, method=method, headers=headers,
                                             data=data, max_bytes=BODY_MAX_BYTES)  # fmt: skip
        finally:
            self._own = None
        if got.error is not None:
            return Resp(url, 0, error=got.error, via="chromium")
        body, truncated = got.body, got.truncated
        if body[:2] == b"\x1f\x8b":
            body, cut = gunzip_capped(body, BODY_MAX_BYTES)
            truncated = truncated or cut
        if got.url != url and read_rules.read_refusal(
            got.url, is_private=is_private_path, is_refused=is_refused_path
        ):
            return Resp(url, 0, error=f"redirect to a refused path: {got.url}", via="chromium")
        return Resp(got.url or url, got.status, dict(got.headers), body, truncated=truncated,
                    via="chromium")  # fmt: skip

    def close(self) -> None:
        for page in self._bases.values():
            with contextlib.suppress(Exception):
                page.close()
        self._context.close()
        self._browser.close()
        self._pw.stop()


# ─── HTML helpers ─────────────────────────────────────────────────────────────


_VOID_TAGS: Final = frozenset(
    {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source",
     "track", "wbr"}
)  # fmt: skip
#: The page's frame: its header, navigation and footer (by element, or by ARIA landmark role
#: on any element). A link there is the site's own structure (a section, a "see all" page).
FRAME_TAGS: Final = frozenset({"header", "nav", "footer"})
FRAME_ROLES: Final = frozenset({"banner", "navigation", "contentinfo"})


class _PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lang: str | None = None
        self.title = ""
        self.meta: dict[str, str] = {}
        self.links: list[dict[str, str]] = []
        self.anchors: list[str] = []
        # The anchors inside the page's frame (FRAME_TAGS / FRAME_ROLES): its navigation.
        self.frame_anchors: list[str] = []
        self.jsonld: list[str] = []
        self.text_len = 0
        self.scripts = 0
        self._in: str | None = None
        self._buf: list[str] = []
        # Open frame elements: [tag, nested same-name depth] (only frames are tracked).
        self._frames: list[list[Any]] = []

    def _frame_start(self, tag: str, a: dict[str, str]) -> None:
        if self._frames and self._frames[-1][0] == tag:
            self._frames[-1][1] += 1
        elif tag in FRAME_TAGS or a.get("role", "").lower() in FRAME_ROLES:
            self._frames.append([tag, 0])

    def _frame_end(self, tag: str) -> None:
        if self._frames and self._frames[-1][0] == tag:
            if self._frames[-1][1]:
                self._frames[-1][1] -= 1
            else:
                self._frames.pop()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k: v or "" for k, v in attrs}
        if tag not in _VOID_TAGS:
            self._frame_start(tag, a)
        if tag == "html" and a.get("lang"):
            self.lang = a["lang"]
        elif tag == "meta":
            key = a.get("property") or a.get("name")
            if key and "content" in a:
                self.meta[key.lower()] = a["content"]
        elif tag == "link":
            self.links.append(a)
        elif tag == "a" and a.get("href"):
            self.anchors.append(a["href"])
            if self._frames:
                self.frame_anchors.append(a["href"])
        elif tag == "script":
            self.scripts += 1
            self._in = "jsonld" if "ld+json" in a.get("type", "").lower() else "script"
            self._buf = []
        elif tag in ("style", "title"):
            self._in = tag
            self._buf = []

    def handle_endtag(self, tag: str) -> None:
        self._frame_end(tag)
        if self._in == "jsonld" and tag == "script":
            self.jsonld.append("".join(self._buf))
        elif self._in == "title" and tag == "title":
            self.title = " ".join("".join(self._buf).split())
        if tag in ("script", "style", "title"):
            self._in = None

    def handle_data(self, data: str) -> None:
        if self._in is not None:
            self._buf.append(data)
        else:
            self.text_len += len(data.strip())


def parse_html(text: str) -> _PageParser:
    p = _PageParser()
    try:
        p.feed(text)
        p.close()
    except Exception:  # malformed HTML: keep what was parsed
        pass
    return p


def _looks_html(body: str) -> bool:
    return body.lstrip()[:1] == "<"


# ─── Block detection ──────────────────────────────────────────────────────────


#: A load that never reached the site (no DNS answer, connection refused, no route, the
#: proxy tunnel failed): our side or the address, never the site refusing us. Chromium's
#: net:: codes and urllib's messages.
UNREACHABLE_ERROR: Final = re.compile(
    r"ERR_NAME_NOT_RESOLVED|ERR_NAME_RESOLUTION_FAILED|ERR_CONNECTION_REFUSED"
    r"|ERR_ADDRESS_UNREACHABLE|ERR_INTERNET_DISCONNECTED|ERR_NETWORK_CHANGED"
    r"|ERR_TUNNEL_CONNECTION_FAILED|ERR_PROXY_CONNECTION_FAILED|ERR_PROXY_\w+"
    r"|Name or service not known|nodename nor servname|getaddrinfo failed"
    r"|Temporary failure in name resolution|Connection refused|No route to host"
    r"|Network is unreachable|Tunnel connection failed",
    re.I,
)


def is_unreachable(resp: Resp) -> bool:
    """Whether `resp` is a load that never reached the site (UNREACHABLE_ERROR): not a
    block, never in blocked_hosts."""
    return resp.status == 0 and UNREACHABLE_ERROR.search(resp.error or "") is not None


def block_signals(resp: Resp) -> list[str]:
    """Why `resp` (a load of `/`) looks blocked; empty when it does not. A 429/503 is a
    slow-down (the RateLimiter's), not a block, unless its page is a challenge page; a
    rate_limited origin is raised as rate_limited, never as blocked; an unreachable one
    (`is_unreachable`) is not blocked either. A connection the site resets, times out or
    fails in TLS is (no HTTP response)."""
    if resp.rate_limited:
        return []
    if resp.status == 0:
        if (resp.error and "skipped" in resp.error) or is_unreachable(resp):
            return []
        return [f"no HTTP response ({resp.error or 'connection failed'})"]
    text = resp.text()
    low = text.lower()
    found = [t for t in BLOCK_TEXT if t.lower() in low]
    if resp.status in BLOCK_STATUSES:
        return [f"HTTP {resp.status}", *found]
    markers = is_challenge(resp)
    if resp.status in SLOW_DOWN_STATUSES:
        # A challenge served with a 429/503 (Cloudflare's "Just a moment") is a block.
        return [f"HTTP {resp.status}", *found, *markers] if markers else []
    page = parse_html(text)
    if markers and page.text_len <= CHALLENGE_VISIBLE_MAX_CHARS:
        return [f"challenge page (HTTP {resp.status})", *markers]
    if resp.ok and not text.strip() and resp.via == "http":
        return []  # an empty 200 is odd but not a WAF signal; Chromium decides
    return []


def vendor_guess(resp: Resp) -> str:
    h = resp.headers
    low = resp.text().lower()
    server = h.get("server", "").lower()
    cookies = h.get("set-cookie", "").lower()
    if "akamaighost" in server or "reference #" in low or "_abck" in cookies or "bm_sz" in cookies:
        return "akamai"
    if server == "cloudflare" or "cf-ray" in h or "cf-chl" in low or "attention required" in low:
        return "cloudflare"
    if "x-iinfo" in h or "incap_ses" in cookies or "incapsula" in low:
        return "imperva"
    if "x-amzn-waf-action" in h or "awswaf" in low:
        return "aws_waf"
    if any(m in low for m in ("px-captcha", "captcha-delivery", "datadome", "perimeterx")):
        return "other"
    return "unknown"


#: What a plain GET of `/` at P1 says about plain HTTP to an origin (no limiter, no
#: backoff): `ok`, `refused(<status>)` (a 429/503 or another error status) or `blocked`
#: (401/403, a challenge page, no answer). It decides whether P2's data reads go plain or
#: in-page (browser mode), and, when Chromium is blocked, whether plain HTTP still reads the
#: site (then it is not blocked: "If any method reads the page, the site is not blocked").
PlainHttp = str


def plain_capability(resp: Resp) -> PlainHttp:
    if block_signals(resp):
        return "blocked"
    if resp.ok:
        return "ok"
    return f"refused({resp.status})"


@dataclass
class Attempt:
    """One Chromium load of `/` (its own backoff key): the reachability verdict."""

    browser: Resp
    signals: list[str]
    # The last 429/503 Chromium got, kept as the rate-limit evidence (W4-D), or None.
    slow_down: Resp | None = None

    @property
    def blocked(self) -> bool:
        return bool(self.signals)


def chromium_block_why(a: Attempt) -> str:
    """One line on a Chromium block: status, signals, and the challenge wait if any."""
    b = a.browser
    why = f"Chromium HTTP {b.status}" if b.status else f"Chromium {b.error}"
    if b.challenge_wait is not None:
        why += f", challenge not cleared after {b.challenge_wait:g} s"
    sig = [x for x in dict.fromkeys(a.signals) if not x.startswith("HTTP ")]
    return why + (f"; signals: {', '.join(sig)}" if sig else "")


@dataclass
class OriginReach:
    origin: str
    attempts: list[Attempt]
    started_at: str
    # The plain GETs of `/`: one per Chromium attempt (the first try, and the retry when
    # every method on every origin was blocked).
    plains: list[Resp]
    retried_at: str | None = None

    @property
    def plain(self) -> Resp:
        return self.plains[-1]

    @property
    def chromium_blocked(self) -> bool:
        """Chromium's last load of `/` shows a block signal (after the challenge wait)."""
        return self.attempts[-1].blocked

    @property
    def blocked(self) -> bool:
        """Blocked by EVERY method: Chromium shows a block signal and plain HTTP does not
        read `/` either. Chromium blocked while plain HTTP reads it is not blocked
        (`chromium_blocked` alone: the run continues over plain HTTP)."""
        return self.chromium_blocked and self.plain_http != "ok"

    @property
    def unreachable(self) -> str | None:
        """Why Chromium never reached the origin (`is_unreachable`) while plain HTTP did not
        read it either, or None."""
        b = self.attempts[-1].browser
        return b.error if is_unreachable(b) and self.plain_http != "ok" else None

    @property
    def plain_http(self) -> PlainHttp:
        return plain_capability(self.plain)

    @property
    def plain_home(self) -> Resp | None:
        """The plain GET of `/` when it read the page (P2's home page when Chromium did not)."""
        return self.plain if self.plain_http == "ok" else None

    @property
    def page(self) -> Resp | None:
        """The rendered `/` Chromium read (P2 parses the rendered DOM), or None."""
        b = self.attempts[-1].browser
        return b if b.ok and not self.attempts[-1].signals else None

    @property
    def rate_limited(self) -> str | None:
        """Why the origin is stopped as rate_limited (Chromium kept answering 429/503 after
        the backoff), or None. Such an origin is not blocked by bot protection."""
        b = self.attempts[-1].browser
        return b.error if b.rate_limited else None


HOME_ACCEPT: Final = {"Accept": "text/html,*/*;q=0.8"}


def _attempt(
    origin: str,
    browser: BrowserLoad,
    limiter: page_budget.RateLimiter | None,
    counter: PageCounter | None,
) -> Attempt:
    """One Chromium load of `/` under the origin's Chromium key: a 429/503 (not a challenge
    page) is waited for through the run's RateLimiter (Retry-After, else the jittered
    backoff) and loaded again, each try a logged page; still refused after the backoff, the
    origin is stopped as rate_limited (raised; with every origin so, the rate_limited
    blocked bundle)."""
    url = origin + "/"
    key = page_budget.chromium_key(url)
    slow: Resp | None = None
    while True:
        if limiter is not None and (stop := limiter.stopped(key)) is not None:
            why = page_budget.stopped_why(stop)
            br = Resp(url, 0, error=f"chromium skipped: {why}", via="chromium", rate_limited=True)
            break
        if counter is not None and (refused := counter(url)) is not None:
            br = Resp(url, 0, error=f"chromium skipped: {refused}", via="chromium")
            break
        br = browser(url)
        if not is_slow_down(br):
            if limiter is not None:
                limiter.ok(key)
            break
        slow = br
        if limiter is None:
            break
        decision = limiter.refused(key, br.status, br.headers.get("retry-after"), evidence_of(br))
        if decision.retry:
            _warn(f"rate-limited {url} (Chromium): {decision.why}; trying again")
            continue
        _warn(f"RATE_LIMITED {url}: {decision.why}")
        br = Resp(url, 0, error=f"chromium skipped: {decision.why}", via="chromium",
                  rate_limited=True)  # fmt: skip
        break
    return Attempt(br, block_signals(br), slow)


def reachability(
    origins: list[str],
    client: Client,
    browser: BrowserLoad,
    *,
    retry_wait_s: float,
    limiter: page_budget.RateLimiter | None = None,
    counter: PageCounter | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> list[OriginReach]:
    """P1, browser first: per origin one Chromium load of `/` (the verdict; a browser-check
    interstitial is waited for in the page first, CHALLENGE_WAIT_S) and one plain GET of `/`
    (`plain_http`, never backed off). An origin is blocked only when every method is: with
    Chromium blocked but the plain GET reading `/`, the run goes on over plain HTTP. One
    shared wait and a second Chromium load and plain GET when every origin is blocked or
    unreachable (a challenge or a network failure can be transient)."""
    reaches: list[OriginReach] = []
    for o in origins:
        started = phase.now_iso()
        attempt = _attempt(o, browser, limiter, counter)
        plain = client.request(o + "/", headers=HOME_ACCEPT, backoff=False)
        reaches.append(OriginReach(o, [attempt], started, [plain]))
    if all(r.blocked or r.unreachable for r in reaches):
        sleep(retry_wait_s)
        for r in reaches:
            r.retried_at = phase.now_iso()
            r.attempts.append(_attempt(r.origin, browser, limiter, counter))
            r.plains.append(client.request(r.origin + "/", headers=HOME_ACCEPT, backoff=False))
    return reaches


# ─── Site input ───────────────────────────────────────────────────────────────


@dataclass
class SiteInput:
    site_id: str
    run_id: str
    origins: list[str]
    declared_platform: str | None = None
    language_hint: str | None = None
    # The first message's reader_override_robots, exactly as given, when it is a valid
    # grant ({granted_by, granted_at, text_version}); None: robots.txt is obeyed.
    reader_override_robots: dict[str, Any] | None = None
    # Why a reader_override_robots in the first message was not used (malformed), or None.
    robots_grant_note: str | None = None


ROBOTS_GRANT_KEYS: Final = ("granted_by", "granted_at", "text_version")
#: Where probe.py leaves the grant for pages.py and the test kit (their RobotsRule).
ROBOTS_OVERRIDE_NAME: Final = "robots-override.json"


def robots_grant(raw: object) -> tuple[dict[str, Any] | None, str | None]:
    """The first message's `reader_override_robots` as (grant, None) when it is a valid
    grant, exactly as given; (None, why) when it is present but malformed (then robots.txt
    is obeyed); (None, None) when absent. Valid = manifest.reader_override_robots's own
    schema and model (sitekit, frozen): exactly granted_by, granted_at (date-time) and
    text_version, non-empty."""
    if raw is None:
        return None, None
    if not isinstance(raw, dict) or set(raw) != set(ROBOTS_GRANT_KEYS):  # pyright: ignore[reportUnknownArgumentType]
        return None, "reader_override_robots is not {granted_by, granted_at, text_version}"
    grant: dict[str, Any] = dict(raw)  # pyright: ignore[reportUnknownArgumentType]
    if not all(isinstance(grant[k], str) and grant[k].strip() for k in ROBOTS_GRANT_KEYS):
        return None, "reader_override_robots has an empty or non-text field"
    site = SiteInput("check", "check", ["https://example.invalid"])
    doc = manifest_doc(site, name="check", status="partial", platform="unknown",
                       note="check", blocked_hosts=[], langs=[])  # fmt: skip
    doc["reader_override_robots"] = grant
    problems = validate_json("manifest", doc) or validate_model("manifest", doc)
    if problems:
        return None, f"reader_override_robots is not a valid grant: {problems[0][:160]}"
    return grant, None


def write_robots_grant(work: Path, grant: dict[str, Any] | None) -> None:
    """Leave the grant where pages.py and the test kit read it (probe/robots-override.json),
    or remove a stale one: without a grant robots.txt is obeyed."""
    path = work / "probe" / ROBOTS_OVERRIDE_NAME
    if grant is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(grant, indent=2) + "\n", encoding="utf-8")


def load_input(args: argparse.Namespace) -> SiteInput:
    data: dict[str, Any] = {}
    if args.input:
        data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    origins = args.origin or data.get("origins") or []
    site_id = args.site_id or data.get("site_id")
    run_id = args.run_id or data.get("run_id")
    if not origins or not site_id or not run_id:
        raise SystemExit("probe.py: need site_id, run_id and at least one origin (--input)")
    clean: list[str] = []
    for o in origins:
        parts = urlsplit(o if "://" in o else "https://" + o)
        if parts.scheme not in ("http", "https") or not parts.netloc:
            raise SystemExit(f"probe.py: bad origin {o!r}")
        clean.append(f"{parts.scheme}://{parts.netloc}")
    grant, note = robots_grant(data.get("reader_override_robots"))
    return SiteInput(
        site_id=str(site_id),
        run_id=str(run_id),
        origins=list(dict.fromkeys(clean)),
        declared_platform=data.get("declared_platform"),
        language_hint=data.get("language_hint"),
        reader_override_robots=grant,
        robots_grant_note=note,
    )


# ─── P2 probes ────────────────────────────────────────────────────────────────

PROTOCOL_ORDER: Final = (
    "ucp_wellknown",
    "ucp_mcp",
    "shopify_mcp",
    "llms_txt",
    "llms_full_txt",
    "agents_md",
    "wp_pages",
    "wc_store",
    "markdown_accept",
    "jsonld",
    "robots",
    "sitemap",
)
MCP_PROTOCOL_VERSION: Final = "2025-06-18"


def _probe(name: str, request: str, result: str, **extra: Any) -> dict[str, Any]:
    entry: dict[str, Any] = {"name": name, "request": request, "result": result}
    for key, value in extra.items():
        if value is None:
            continue
        if key == "notes":
            value = str(value)[: limits.PROTOCOL_NOTES_MAX_CHARS]
        entry[key] = value
    return entry


def _classify_failure(resp: Resp) -> tuple[str, str | None]:
    """result + notes for a response that is not a usable answer."""
    if resp.status == 0:
        if resp.error and resp.error.startswith("skipped"):
            return "error", resp.error
        return "error", resp.error
    sig = block_signals(resp)
    if resp.status in BLOCK_STATUSES or sig:
        return "blocked", ", ".join(sig) or f"HTTP {resp.status}"
    if resp.status in SLOW_DOWN_STATUSES:  # a slow-down (rate limit), never a block
        return "error", f"HTTP {resp.status} (the site asked us to slow down)"
    if resp.status in (404, 410) or 300 <= resp.status < 500:
        return "absent", f"HTTP {resp.status}"
    return "error", f"HTTP {resp.status}"


def _same_site(url: str, hosts: set[str]) -> bool:
    host = (urlsplit(url).hostname or "").lower()
    if host in hosts:
        return True
    bases = {h.removeprefix("www.") for h in hosts}
    return any(host == b or host.endswith("." + b) for b in bases)


def _rel(url: str, origin: str) -> str:
    """A same-origin URL as path+query (what discovery.json stores); others unchanged."""
    p = urlsplit(url)
    o = urlsplit(origin)
    if p.netloc and p.netloc != o.netloc:
        return url
    return (p.path or "/") + (f"?{p.query}" if p.query else "")


def _find_mcp_endpoint(doc: Any) -> str | None:
    """The first string under an `endpoint` key that names an MCP endpoint, anywhere."""
    stack: list[Any] = [doc]
    while stack:
        node = stack.pop(0)
        if isinstance(node, dict):
            for k, v in node.items():  # type: ignore[union-attr]
                if k == "endpoint" and isinstance(v, str) and "mcp" in v.lower():
                    return v
                stack.append(v)
        elif isinstance(node, list):
            stack.extend(node)  # type: ignore[arg-type]
    return None


def _jsonrpc_payload(resp: Resp) -> Any:
    """A JSON-RPC response from a JSON body or from the last SSE `data:` line."""
    text = resp.text()
    if "event-stream" in resp.content_type or text.lstrip().startswith(("event:", "data:")):
        payload = None
        for line in text.splitlines():
            if line.startswith("data:"):
                try:
                    payload = json.loads(line[5:].strip())
                except ValueError:
                    continue
        return payload
    return resp.json()


def _tool_names(payload: Any) -> list[str] | None:
    if not isinstance(payload, dict):
        return None
    result = payload.get("result")  # type: ignore[union-attr]
    if not isinstance(result, dict):
        return None
    tools = result.get("tools")  # type: ignore[union-attr]
    if not isinstance(tools, list):
        return None
    return [str(t.get("name")) for t in tools if isinstance(t, dict) and t.get("name")]  # type: ignore[union-attr]


def _tool_defs(payload: Any) -> list[dict[str, Any]]:
    """The tools/list answer's tool objects (name, description, inputSchema), as given."""
    result = payload.get("result") if isinstance(payload, dict) else None  # type: ignore[union-attr]
    tools = result.get("tools") if isinstance(result, dict) else None  # type: ignore[union-attr]
    if not isinstance(tools, list):
        return []
    return [t for t in tools if isinstance(t, dict) and t.get("name")]  # type: ignore[union-attr]


def mcp_tools_list(client: Client, url: str) -> tuple[Resp, list[str] | None]:
    """tools/list over MCP streamable HTTP (read-only); initialize first if required."""
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}

    def call(body: dict[str, Any], extra: dict[str, str] | None = None) -> Resp:
        data = json.dumps(body).encode()
        return client.request(url, method="POST", headers=headers | (extra or {}), data=data)

    resp = call({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
    tools = _tool_names(_jsonrpc_payload(resp)) if resp.ok else None
    if tools is not None or resp.status in (0, 401, 403, 404, 405, 410, 429, 503):
        return resp, tools
    # Some servers need the handshake first (still read-only).
    init = call(
        {
            "jsonrpc": "2.0",
            "id": 0,
            "method": "initialize",
            "params": {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": READER_TOKEN, "version": READER_VERSION},
            },
        }
    )
    if not init.ok:
        return resp, None
    session = init.headers.get("mcp-session-id")
    extra = {"Mcp-Session-Id": session} if session else {}
    call({"jsonrpc": "2.0", "method": "notifications/initialized"}, extra)
    resp = call({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}, extra)
    return resp, _tool_names(_jsonrpc_payload(resp)) if resp.ok else None


def _text_doc(client: Client, origin: str, path: str, name: str) -> tuple[dict[str, Any], Resp]:
    resp = client.request(origin + path, headers={"Accept": "text/plain, text/markdown, */*"})
    if resp.ok:
        body = resp.text()
        if not body.strip() or _looks_html(body) or "html" in resp.content_type:
            return _probe(name, f"GET {path}", "absent", notes="HTML page, not a text file"), resp
        links = len(re.findall(r"\]\((https?://|/)[^)]+\)", body))
        note = f"{len(resp.body)} bytes, {links} links" + (", truncated" if resp.truncated else "")
        return _probe(name, f"GET {path}", "present", endpoint=path, notes=note), resp
    result, notes = _classify_failure(resp)
    return _probe(name, f"GET {path}", result, notes=notes), resp


def wp_total(resp: Resp, items: list[Any]) -> int:
    try:
        return int(resp.headers.get("x-wp-total", ""))
    except ValueError:
        return len(items)


# ─── Robots and sitemaps ──────────────────────────────────────────────────────

LOC_RE: Final = re.compile(r"<loc>\s*(?:<!\[CDATA\[)?\s*([^<\]]+?)\s*(?:\]\]>)?\s*</loc>", re.I)


@dataclass
class Robots:
    present: bool
    parser: urllib.robotparser.RobotFileParser
    sitemaps: list[str]
    disallows: list[str]
    # The customer's reader_override_robots grant (CURRENT RULES 9): public pages robots.txt
    # asks crawlers to skip may be read. Private and refused pages stay unread whatever this
    # says (they are checked before robots everywhere).
    override: bool = False
    # Disallow patterns with `*` or a closing `$` (groups that apply to us): Python's
    # robotparser ignores both, so `Disallow: /collections/*sort_by*` (a Shopify default)
    # would not keep the reader off a sorted collection. Matched here, on the safe side: an
    # Allow line does not lift them (F-FILT, 2026-10-15).
    wildcards: list[str] = field(default_factory=list[str])

    def allowed(self, url: str) -> bool:
        if self.override or not self.present:
            return True
        if not self.parser.can_fetch(READER_TOKEN, url):
            return False
        parts = urlsplit(url)
        target = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
        return not any(robots_pattern_matches(rule, target) for rule in self.wildcards)


def robots_pattern_matches(rule: str, target: str) -> bool:
    """RFC 9309 matching of one rule against a path + query: `*` any run of characters, a
    closing `$` the end."""
    pattern = re.escape(rule).replace(r"\*", ".*")
    if pattern.endswith(r"\$"):
        pattern = pattern[:-2] + "$"
    return re.match(pattern, target) is not None


def save_robots(probe_dir: Path, host: str, resp: Resp) -> bool:
    """Keep an origin's robots.txt for pages.py and the test kit (probe/robots/<host>.txt):
    the body when it answered, empty when it has none (4xx: no rules). Not saved when the
    server failed (5xx, no answer): then nothing on that origin is read later."""
    if resp.ok:
        text = resp.text()
        body = b"" if _looks_html(text) else resp.body
    elif 400 <= resp.status < 500:
        body = b""
    else:
        return False
    path = probe_dir / "robots" / f"{host.lower()}.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    return True


def read_robots(resp: Resp) -> Robots:
    rp = urllib.robotparser.RobotFileParser()
    text = resp.text() if resp.ok and not _looks_html(resp.text()) else ""
    rp.parse(text.splitlines())
    sitemaps = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", text)
    disallows: list[str] = []
    applies = False
    in_agents = False  # consecutive User-agent lines open one group
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        key, value = (s.strip() for s in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            match = value == "*" or value.lower() in READER_TOKEN.lower()
            applies = (applies or match) if in_agents else match
            in_agents = True
            continue
        in_agents = False
        if key == "disallow" and applies and value and value not in disallows:
            disallows.append(value)
    wildcards = [d for d in disallows if "*" in d or d.endswith("$")]
    return Robots(bool(text), rp, sitemaps, disallows[:20], wildcards=wildcards)


def _sitemap_group(url: str) -> str:
    name = urlsplit(url).path.rsplit("/", 1)[-1]
    return re.sub(r"[\d_-]*(\.xml(\.gz)?)?$", "", name.lower())


def fair_share(groups: Sequence[Sequence[str]], cap: int) -> tuple[list[str], int]:
    """(kept, dropped): at most `cap` items across `groups`, each group given an equal share
    (water-filling, smallest group first: a small group keeps everything and what it leaves
    goes to the larger ones), each group's share spread across it (`_spread`). Kept items
    stay in group order, so no group is ever left out while another is cut."""
    shares = [0] * len(groups)
    left = max(cap, 0)
    order = sorted(range(len(groups)), key=lambda i: len(groups[i]))
    for k, i in enumerate(order):
        # More groups than room: one each, smallest first, until the room is gone.
        share = max(left // (len(order) - k), 1 if left else 0)
        shares[i] = min(len(groups[i]), share)
        left -= shares[i]
    kept = [u for g, n in zip(groups, shares, strict=True) for u in _spread(list(g), n)]
    return kept, sum(len(g) for g in groups) - len(kept)


def walk_sitemaps(client: Client, roots: list[str]) -> tuple[list[str], int, list[str]]:
    """(page URLs, sitemap files read, notes): an index is read breadth-first, one child
    per kind (products, pages, collections, ...) before a second of any kind. Every child
    sitemap is read (SITEMAP_FILES_MAX is only a safety bound); the URL cap
    (SITEMAP_URLS_PARSE_MAX) is then shared fairly across the files (`fair_share`), so a
    small sitemap (the site's section pages, say) is never dropped behind a large one."""
    per_file: list[list[str]] = []
    over = 0  # URLs a file listed past the whole cap (never kept)
    files = 0
    notes: list[str] = []
    queue = list(dict.fromkeys(roots))
    seen: set[str] = set()
    while queue and files < SITEMAP_FILES_MAX:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        resp = client.request(url, headers={"Accept": "application/xml,text/xml,*/*"})
        files += 1
        if not resp.ok:
            notes.append(f"{_rel(url, url)}: HTTP {resp.status or resp.error}")
            continue
        body = resp.text()
        locs = [html_unescape(loc) for loc in LOC_RE.findall(body)]
        if "<sitemapindex" in body[:2000].lower():
            children = [c for c in locs if c not in seen]
            groups: dict[str, list[str]] = {}
            for c in children:
                groups.setdefault(_sitemap_group(c), []).append(c)
            ordered: list[str] = []
            while any(groups.values()):
                for g in list(groups):
                    if groups[g]:
                        ordered.append(groups[g].pop(0))
            queue.extend(ordered)
        else:
            # No file can keep more than the whole cap: store at most that (spread).
            unique = list(dict.fromkeys(locs))
            per_file.append(_spread(unique, SITEMAP_URLS_PARSE_MAX))
            over += len(unique) - len(per_file[-1])
    unread = len({u for u in queue if u not in seen})
    if unread:
        notes.append(f"{unread} sitemap files not read (safety bound {SITEMAP_FILES_MAX} files)")
    urls, dropped = fair_share(per_file, SITEMAP_URLS_PARSE_MAX)
    dropped += over
    if dropped:
        notes.append(
            f"{dropped} sitemap URLs not kept (cap {SITEMAP_URLS_PARSE_MAX}, shared across"
            f" {len(per_file)} files)"
        )
    return list(dict.fromkeys(urls)), files, notes


# ─── Inventory draft (P3 starts from this) ────────────────────────────────────

TYPE_RULES: Final = (
    ("cart", re.compile(r"^/cart/?$", re.I)),
    ("item", re.compile(r"/(products?|item|p|dp)/[^/]+/?$|-p-\d+", re.I)),
    (
        "listing",
        re.compile(r"/(collections?|product-category|categor(y|ies)|shop|c|search)(/|$)", re.I),
    ),
    ("article", re.compile(r"/(blogs?|news|articles?|stories|journal)(/|$)", re.I)),
    (
        "policy",
        re.compile(
            r"/(policies|privacy|terms|refund|returns?|shipping|cookie|legal|disclaimer)", re.I
        ),
    ),
    ("contact", re.compile(r"/(contact|contact-us|locations?|find-us|store-locator)(/|$)", re.I)),
)


NOT_A_PAGE_RE: Final = re.compile(
    r"\.(xml|xml\.gz|json|txt|csv|tsv|jpe?g|png|gif|webp|svg|css|js|zip)$", re.I
)


def page_type(url: str) -> str:
    path = urlsplit(url).path or "/"
    if path in ("", "/"):
        return "home"
    for name, rule in TYPE_RULES:
        if rule.search(path):
            return name
    return "other"


def _spread(items: list[str], n: int) -> list[str]:
    """n items spread evenly across the list (a sample, not the first n)."""
    if len(items) <= n:
        return items
    if n <= 0:
        return []
    step = len(items) / n
    return [items[int(i * step)] for i in range(n)]


# ─── Structure: hub pages and the site's own navigation ──────────────────────


def _segments(path: str) -> list[str]:
    return [s for s in path.split("/") if s]


def _norm(url: str) -> str:
    """A URL's path with no trailing slash ("/" for the root): `/x/` and `/x` are one page."""
    return "/" + "/".join(_segments(urlsplit(url).path or "/"))


def _parent(norm: str) -> str | None:
    """The parent path of a normalized path; None for the root."""
    if norm == "/":
        return None
    return norm.rsplit("/", 1)[0] or "/"


def lang_prefixes(page: _PageParser | None) -> set[str]:
    """The site's language prefixes, as its own hreflang alternates name them: the one-segment
    paths (`/fr/`, `/en-gb/`) the home page's `<link rel=alternate hreflang>` point to. Never
    guessed from a path's shape (`/p/`, `/dp/` are not languages)."""
    found: set[str] = set()
    for link in page.links if page is not None else []:
        if link.get("rel", "").lower() == "alternate" and link.get("hreflang"):
            segs = _segments(urlsplit(link.get("href", "")).path)
            if len(segs) == 1:
                found.add(segs[0].lower())
    return found


def _depth(norm: str, langs: set[str]) -> int:
    """Path segments, a leading language prefix not counted (`/fr/x` is as shallow as `/x`)."""
    segs = _segments(norm)
    return len(segs) - (1 if segs and segs[0].lower() in langs else 0)


def child_counts(urls: Iterable[str]) -> dict[str, int]:
    """Normalized path -> how many distinct direct children (`/x/a`, `/x/b` for `/x`) the URLs
    hold. Direct children are one URL pattern (`/x/*`), with or without a language prefix
    (`/fr/x` counts `/fr/x/a`)."""
    children: dict[str, set[str]] = {}
    for u in urls:
        norm = _norm(u)
        parent = _parent(norm)
        if parent is not None and parent != "/":
            children.setdefault(parent, set()).add(norm)
    return {p: len(c) for p, c in children.items()}


def listed_patterns(page: _PageParser, base: str, hosts: set[str]) -> dict[str, int]:
    """Parent path -> how many distinct same-pattern pages (its direct children) the page's
    own content links to, its frame (header, navigation, footer) left out: the frame repeats
    on every page. A page that links to HUB_ITEMS_MIN or more of one pattern lists them."""
    frame = {urljoin(base, a) for a in page.frame_anchors}
    links = [urljoin(base, a) for a in page.anchors]
    own = [u for u in links if u not in frame and _same_site(u, hosts)]
    return child_counts(own)


def is_listing_page(page: _PageParser, base: str, hosts: set[str]) -> int:
    """How many same-pattern pages a rendered page lists (0 when fewer than HUB_ITEMS_MIN):
    a page whose own content links to many pages of one pattern is a listing, whatever its
    URL says."""
    best = max(listed_patterns(page, base, hosts).values(), default=0)
    return best if best >= HUB_ITEMS_MIN else 0


def see_all_links(anchors: Sequence[str]) -> list[str]:
    """The links that are the parent path of at least two other links on the same page: the
    "see all" target beside its items (`/x` next to `/x/a`, `/x/b`), in any language."""
    counts = child_counts(anchors)
    return [a for a in anchors if counts.get(_norm(a), 0) >= 2 and _norm(a) != "/"]


@dataclass
class Inventory:
    seen: int
    kept: list[str]
    excluded_private: int  # private pages: not sampled; listed in `private` for P3 to map
    excluded_refused: int
    excluded_robots: int
    by_type: dict[str, list[str]]
    samples: dict[str, list[str]]
    one_off: list[str]
    private: list[str] = field(default_factory=list[str])
    # Hub pages (path -> how many same-pattern pages they list): listings found from the
    # inventory's own shape (or a rendered page's links), whatever their URL words.
    hubs: dict[str, int] = field(default_factory=dict[str, int])
    # The home page's navigation (frame and "see all" links) that is inventoried.
    navigation: list[str] = field(default_factory=list[str])
    # Pages kept in the inventory but never sampled (read_rules.never_sample: checkout,
    # login and account pages, the site's own refusals): path -> why.
    never_sampled: dict[str, str] = field(default_factory=dict[str, str])
    # Sampled pages read that take a payment (read_rules.payment_page): path -> why. Owner
    # 2026-11-10, payment-page forms follow the form rule: sampled like any page, their
    # own forms inventoried and drafted; the payment provider is never followed.
    payment_pages: dict[str, str] = field(default_factory=dict[str, str])


def never_sampled(url: str, site_patterns: Sequence[str] = ()) -> str | None:
    """Why probe.py never picks `url` as a sample to fetch (read_rules.never_sample)."""
    why: str | None = read_rules.never_sample(
        url, is_private=is_private_path, is_refused=is_refused_path, site_patterns=site_patterns
    )
    return why


def site_refusals(work: Path) -> list[str]:
    """The site's own refused url_patterns P3 noted (`$VQ_WORK/site-refusals.md`), for a
    probe run again later; none on a first run."""
    found: list[str] = read_rules.load_site_refusals([work / "site-refusals.md"])
    return found


def _structural(
    candidates: list[str], navigation: Sequence[str], langs: set[str]
) -> tuple[list[str], dict[str, int]]:
    """(pages kept ahead of the sample, hubs): the home page's navigation first, then hub
    pages (most items first), then every parent of PARENT_KEEP_MIN or more inventoried
    URLs, then shallow paths; at most STRUCTURAL_KEEP_MAX. Only inventoried URLs are kept:
    a parent path nobody links to is never invented (it may not exist)."""
    by_norm: dict[str, str] = {}
    for u in candidates:
        by_norm.setdefault(_norm(u), u)
    counts = child_counts(candidates)
    parents = sorted(
        (n for n, c in counts.items() if c >= PARENT_KEEP_MIN and n in by_norm),
        key=lambda n: (-counts[n], len(n)),
    )
    # A language's root (`/fr/`) is that language's home page, never a hub.
    hubs = {n: counts[n] for n in parents if counts[n] >= HUB_ITEMS_MIN and _depth(n, langs)}
    shallow = sorted(
        (n for n in by_norm if _depth(n, langs) <= SHALLOW_DEPTH_MAX),
        key=lambda n: (len(_segments(n)), len(n), n),
    )
    order = [_norm(u) for u in navigation] + parents + shallow
    pinned = [by_norm[n] for n in dict.fromkeys(order) if n in by_norm]
    return pinned[:STRUCTURAL_KEEP_MAX], hubs


def _stratum(url: str, langs: set[str]) -> tuple[str, int]:
    """A URL's pattern for the spread: its first path segment (after a language prefix) and
    its depth, so `/products/*`, `/collections/*` and `/blog/2024/*` are sampled apart."""
    segs = _segments(urlsplit(url).path)
    if segs and segs[0].lower() in langs:
        segs = segs[1:]
    return (segs[0].lower() if segs else "", len(segs))


def draft_inventory(
    urls: list[str],
    origin: str,
    hosts: set[str],
    robots: Robots,
    *,
    navigation: Sequence[str] = (),
    langs: set[str] | None = None,
    site_patterns: Sequence[str] = (),
) -> Inventory:
    """The draft inventory: structural pages (`_structural`) always kept, the rest spread
    fairly across URL patterns (`fair_share` over `_stratum`), up to INVENTORY_KEEP_MAX; a
    hub page whose URL says nothing is a `listing`. `navigation`: the home page's frame and
    "see all" links (absolute URLs). A page `never_sampled` names (a checkout, login or
    account page, the site's own refusals in `site_patterns`) stays in
    the inventory, so P3 can point at it, but is never a sample or a one-off to read."""
    langs = langs or set()
    kept: list[str] = []
    private_urls: list[str] = []
    private = refused = disallowed = 0
    for u in urls:
        if not _same_site(u, hosts) or NOT_A_PAGE_RE.search(urlsplit(u).path):
            continue
        if is_private_path(u):
            private += 1
            if robots.allowed(u):
                private_urls.append(u)
        elif is_refused_path(u):
            refused += 1
        elif not robots.allowed(u):
            disallowed += 1
        else:
            kept.append(u)
    allowed = {_norm(u) for u in kept}
    nav = [u for u in navigation if _same_site(u, hosts) and _norm(u) in allowed]
    pinned, hubs = _structural(kept, nav, langs)
    pinned_set = set(pinned)
    strata: dict[tuple[str, int], list[str]] = {}
    for u in kept:
        if u not in pinned_set:
            strata.setdefault(_stratum(u, langs), []).append(u)
    rest, _ = fair_share(list(strata.values()), INVENTORY_KEEP_MAX - len(pinned))
    kept = pinned + rest
    by_type: dict[str, list[str]] = {}
    never: dict[str, str] = {}
    for u in kept:
        t = page_type(u)
        if t == "other" and _norm(u) in hubs:
            t = "listing"  # a hub: the page that lists one pattern's items (C)
        by_type.setdefault(t, []).append(_rel(u, origin))
        if (why := never_sampled(u, site_patterns)) is not None:
            never[_rel(u, origin)] = why
    samples = {
        t: _spread([p for p in v if p not in never], SAMPLE_MAX.get(t, 3))
        for t, v in by_type.items()
        if t != "other"
    }
    samples = {t: v for t, v in samples.items() if v}
    samples.setdefault("home", ["/"])
    one_off = sorted(
        (p for p in by_type.get("other", []) if p not in never),
        key=lambda p: (p.count("/"), len(p)),
    )[:ONE_OFF_MAX]
    private_pages = [_rel(u, origin) for u in _spread(private_urls, PRIVATE_LIST_MAX)]
    by_norm = {_norm(u): _rel(u, origin) for u in kept}
    hub_paths = {by_norm[n]: c for n, c in hubs.items() if n in by_norm}
    nav_paths = list(dict.fromkeys(_rel(u, origin) for u in nav))
    return Inventory(len(urls), kept, private, refused, disallowed, by_type, samples, one_off,
                     private_pages, hub_paths, nav_paths, never)  # fmt: skip


def note_payment_page(inv: Inventory, path: str, why: str) -> None:
    """A read page that takes a payment (`read_rules.payment_page`): it stays a sample or a
    one-off (owner 2026-11-10: payment-page forms follow the form rule), listed in
    `payment_pages` so its own form is inventoried and its gateway is never followed."""
    inv.payment_pages[path] = why


def mark_listing(inv: Inventory, path: str, items: int) -> bool:
    """A read page that lists `items` same-pattern pages (`is_listing_page`) and was a
    one-off (`other`) becomes a listing hub; True when it moved."""
    if items < HUB_ITEMS_MIN or path not in inv.by_type.get("other", []):
        return False
    if path in inv.never_sampled:
        return False
    inv.by_type["other"].remove(path)
    inv.by_type.setdefault("listing", []).append(path)
    if path in inv.one_off:
        inv.one_off.remove(path)
    listings = inv.samples.setdefault("listing", [])
    if len(listings) < SAMPLE_MAX["listing"]:
        listings.append(path)
    inv.hubs[path] = items
    return True


# ─── Platform, languages, currencies, name ────────────────────────────────────


#: What the home page shows of a platform before any platform endpoint is requested: a
#: Shopify asset host or theme object or its headers; a WordPress asset path, a wp-json
#: link, its generator tag, or WooCommerce markup.
_SHOPIFY_SIGNAL: Final = re.compile(r"cdn\.shopify\.com|Shopify\.theme|myshopify\.com", re.I)
_WORDPRESS_SIGNAL: Final = re.compile(
    r"/wp-content/|/wp-includes/|/wp-json/|wp-json|<meta[^>]+generator[^>]+wordpress"
    r"|woocommerce",
    re.I,
)


def home_platform_signals(home: Resp | None) -> set[str] | None:
    """The platforms ("shopify", "wordpress") the home page shows, or None when there is no
    home page to read (then nothing is cheaper, and every probe runs)."""
    if home is None or not home.ok:
        return None
    html = home.text()
    h = {k.lower() for k in home.headers}
    found: set[str] = set()
    if _SHOPIFY_SIGNAL.search(html) or {"x-shopid", "x-shopify-stage"} & h:
        found.add("shopify")
    if _WORDPRESS_SIGNAL.search(html) or any("wp-json" in str(v) for v in home.headers.values()):
        found.add("wordpress")
    return found


def detect_platform(
    home: Resp | None, probes: dict[str, dict[str, Any]], declared: str | None
) -> tuple[str, list[str]]:
    evidence: list[str] = []
    html = home.text() if home is not None else ""
    h = home.headers if home is not None else {}
    present = {n for n, p in probes.items() if p["result"] == "present"}
    shopify = [
        e
        for e, hit in (
            ("cdn.shopify.com asset URLs", "cdn.shopify.com" in html),
            ("Shopify.theme in page script", "Shopify.theme" in html),
            ("x-shopid / x-shopify-stage header", "x-shopid" in h or "x-shopify-stage" in h),
        )
        if hit
    ]
    wp = [
        e
        for e, hit in (
            ("wp-content asset URLs", "/wp-content/" in html),
            ("/wp-json/ answers", "wp_pages" in present or "wc_store" in present),
            ("wp-json link in the page", "/wp-json/" in html),
        )
        if hit
    ]
    if shopify:
        return "shopify", shopify
    if wp:
        if "wc_store" in present or "woocommerce" in html.lower():
            return "woocommerce", [*wp, "WooCommerce Store API or markup"]
        return "wordpress", wp
    if "Magento_" in html or "mage/cookies" in html:
        return "magento", ["Magento_ static assets"]
    if "__NEXT_DATA__" in html or "/_next/static/" in html:
        return "nextjs", ["__NEXT_DATA__ or /_next/static/ in the page"]
    if (
        home is not None
        and parse_html(html).text_len < 200
        and re.search(r'<div id="(root|app)"\s*>\s*</div>', html)
    ):
        return "react_spa", ["empty root element, content rendered by script"]
    if declared:
        evidence.append(f"declared by the customer: {declared}")
        return declared, evidence
    return ("custom" if home is not None else "unknown"), evidence


def languages(page: _PageParser | None, hint: str | None) -> list[str]:
    langs: list[str] = []
    if page is not None:
        if page.lang:
            langs.append(page.lang)
        for link in page.links:
            if link.get("rel", "").lower() == "alternate" and link.get("hreflang"):
                code = link["hreflang"]
                if code.lower() != "x-default":
                    langs.append(code)
    if not langs and hint:
        langs.append(hint)
    return list(dict.fromkeys(langs))[:20]


def _walk_jsonld(doc: Any) -> Iterable[dict[str, Any]]:
    stack: list[Any] = [doc]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            yield node  # type: ignore[misc]
            stack.extend(node.values())  # type: ignore[union-attr]
        elif isinstance(node, list):
            stack.extend(node)  # type: ignore[arg-type]


def jsonld_summary(pages: list[_PageParser]) -> dict[str, Any]:
    types: dict[str, int] = {}
    currencies: set[str] = set()
    names: list[str] = []
    for p in pages:
        for raw in p.jsonld:
            try:
                doc = json.loads(raw)
            except ValueError:
                continue
            for node in _walk_jsonld(doc):
                t = node.get("@type")
                for tt in t if isinstance(t, list) else [t]:  # type: ignore[union-attr]
                    if isinstance(tt, str):
                        types[tt] = types.get(tt, 0) + 1
                cur = node.get("priceCurrency")
                if isinstance(cur, str) and cur.strip():
                    currencies.add(cur.strip().upper())
                if t in (
                    "Organization",
                    "WebSite",
                    "Store",
                    "LocalBusiness",
                    "Hospital",
                    "MedicalOrganization",
                ) and isinstance(node.get("name"), str):
                    names.append(node["name"])
    return {"types": types, "currencies": sorted(currencies), "names": names}


def site_name(page: _PageParser | None, ld: dict[str, Any], origin: str) -> str:
    candidates: list[str] = []
    if page is not None:
        candidates.append(page.meta.get("og:site_name", ""))
    candidates.extend(ld.get("names", []))
    if page is not None and page.title:
        candidates.append(re.split(r"\s+[|\u2013\u2014-]\s+", page.title)[0])
    for c in candidates:
        c = " ".join(c.split())
        if c:
            return c[: limits.SITE_NAME_MAX_CHARS]
    return urlsplit(origin).hostname or origin


def currencies_from(home: Resp | None, ld: dict[str, Any], wc_items: list[Any]) -> list[str]:
    found: set[str] = set(ld.get("currencies", []))
    html = home.text() if home is not None else ""
    for m in re.finditer(r'Shopify\.currency\s*=\s*\{[^}]*"active"\s*:\s*"([A-Z]{3})"', html):
        found.add(m.group(1))
    for m in re.finditer(r'(?:og|product):price:currency"\s+content="([A-Za-z]{3})"', html):
        found.add(m.group(1).upper())
    for item in wc_items[:5]:
        if isinstance(item, dict):
            prices = item.get("prices")  # type: ignore[union-attr]
            if isinstance(prices, dict) and isinstance(prices.get("currency_code"), str):  # type: ignore[union-attr]
                found.add(prices["currency_code"].upper())  # type: ignore[index,union-attr]
    return sorted(found)


# ─── Bundle writers ───────────────────────────────────────────────────────────


def _check(note: str) -> dict[str, Any]:
    return {
        "status": "skipped",
        "passed": 0,
        "failed": 0,
        "notes": note[: limits.CHECK_NOTES_MAX_CHARS],
    }


def manifest_doc(
    site: SiteInput,
    *,
    name: str,
    status: str,
    platform: str,
    note: str,
    blocked_hosts: list[str],
    langs: list[str],
) -> dict[str, Any]:
    site_part: dict[str, Any] = {"site_id": site.site_id, "origins": site.origins, "name": name}
    if langs:
        site_part["languages"] = langs
    grant = (
        {"reader_override_robots": dict(site.reader_override_robots)}
        if site.reader_override_robots is not None
        else {}
    )
    return grant | {
        "schema_version": limits.SCHEMA_VERSION,
        "site": site_part,
        "run_id": site.run_id,
        "status": status,
        "platform": platform,
        "compiled_at": phase.now_iso(),
        "coverage": {"questions": 0, "l1_or_live_pct": 0, "one_lookup_pct": 0, "unanswered": []},
        "conflicts": [],
        "checks": {k: _check(note) for k in ("validate", "lint", "facts", "adapter", "coverage")},
        "network": {"blocked_hosts": blocked_hosts, "user_agent": limits.DISCOVERY_USER_AGENT},
        "cost": {"list_cost_cents": None},
    }


def _validated(kind: str, doc: dict[str, Any]) -> dict[str, Any]:
    problems = validate_json(kind, doc) or validate_model(kind, doc)
    if problems:
        raise SystemExit(f"probe.py: internal error, {kind} draft is invalid: {problems[:3]}")
    return doc


def _write_json(path: Path, doc: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _guard(outputs: Path, force: bool) -> None:
    if force:
        return
    existing = [
        n for n in ("discovery.json", "manifest.json", "report.md") if (outputs / n).exists()
    ]
    if existing:
        raise SystemExit(
            f"probe.py: {', '.join(existing)} already exist in {outputs}; P3-P8 may have "
            "refined them. Pass --force to overwrite with a fresh probe."
        )


def _fmt_time(ts: str | None) -> str:
    return ts.replace("T", " ").replace("Z", " UTC") if ts else "-"


def _excerpt(resp: Resp) -> str:
    return " ".join(resp.text().split())[: limits.BLOCKED_BODY_EXCERPT_MAX_CHARS]


ALLOWLIST_TEMPLATE: Final = (
    "To allow the reader, ask the site's administrator to allowlist the user agent "
    "`{ua}` in their bot-protection settings. Our source IP addresses are not fixed, so "
    'an IP allowlist will not work. Then press "I\'ve allowlisted it — try again".'
)


def write_blocked(
    outputs: Path, site: SiteInput, reaches: list[OriginReach], platform: str
) -> dict[str, Any]:
    """The blocked bundle (reference/blocked.md): manifest, discovery, report. finalize.py
    packs it. Every origin is blocked or unreachable; only the blocked ones (a bot block)
    are `blocked_hosts`: with none blocked, the report says the site was not reached and
    there is nothing to allowlist."""
    refusing = [r for r in reaches if r.blocked]
    first = refusing[0] if refusing else reaches[0]
    last = first.attempts[-1]
    evidence_resp = last.browser
    signals = list(dict.fromkeys(last.signals)) or [f"unreachable ({first.unreachable})"[:200]]
    status = evidence_resp.status
    blocked: dict[str, Any] = {
        "at": first.retried_at or first.started_at,
        "http_status": status,
        "signals": signals,
        "vendor_guess": vendor_guess(evidence_resp),
    }
    excerpt = _excerpt(evidence_resp)
    if excerpt:
        blocked["body_excerpt"] = excerpt
    discovery = _validated(
        "discovery",
        {
            "schema_version": limits.SCHEMA_VERSION,
            "platform": platform,
            "blocked": blocked,
            "protocols": [],
        },
    )
    hosts = [urlsplit(r.origin).hostname or r.origin for r in refusing]
    host = urlsplit(first.origin).hostname or first.origin
    manifest = _validated(
        "manifest",
        manifest_doc(
            site,
            name=host,
            status="blocked",
            platform=platform if platform in _PLATFORMS else "unknown",
            note="blocked at P1",
            blocked_hosts=hosts,
            langs=[],
        ),
    )
    ua = limits.DISCOVERY_USER_AGENT
    lines = (
        [
            f"# {host} — discovery report",
            "",
            "## Summary",
            f"{host} ({site.origins[0]}) blocked our reader at the first request. Status: blocked. "
            "Nothing past reachability was attempted. Caveats:",
            f"1. The block looks like a bot-protection rule ({blocked['vendor_guess']}), not an"
            " outage: Chromium (after waiting for any browser check to clear) and a plain GET"
            " were both refused.",
        ]
        if refusing
        else [
            f"# {host} — discovery report",
            "",
            "## Summary",
            f"{host} ({site.origins[0]}) could not be reached from our reader (no DNS answer, the"
            " connection refused or the network path failed). Status: blocked. Nothing past"
            " reachability was attempted. Caveats:",
            "1. This is not a bot block: there is nothing to allowlist. Check the site address.",
        ]
    )
    lines += [
        f"2. A retry after {limits.BLOCK_RETRY_WAIT_S} seconds failed the same way"
        if first.retried_at
        else "2. No retry was needed to decide.",
        "3. Discovery can run again once the site allowlists our reader."
        if refusing
        else "3. Discovery can run again once the address answers.",
        "",
        "## What we found",
        "Not reached: protocols and page types were not probed because the home page was not read.",
        "",
        "## How each action is wired",
        "Not reached.",
        "",
        "## Knowledge",
        "Not written.",
        "",
        "## Known weaknesses",
        "The whole site is unreadable to the reader until it is allowlisted."
        if refusing
        else "The whole site was unreachable from the reader during this study.",
        "",
        "## Blocked",
        f"- Time: {_fmt_time(first.started_at)}"
        + (f", retried {_fmt_time(first.retried_at)}." if first.retried_at else "."),
    ]
    for r in reaches:
        for n, a in enumerate(r.attempts, 1):
            label = "first try" if n == 1 else "retry"
            b = a.browser
            plain = r.plains[n - 1] if n - 1 < len(r.plains) else None
            lines.append(
                f"- `{r.origin}/` {label}: Chromium HTTP {b.status or b.error}"
                + (
                    f" (the browser check did not clear in {b.challenge_wait:g} s)"
                    if b.challenge_wait is not None and a.blocked
                    else ""
                )
                + (f"; signals: {', '.join(a.signals)}" if a.blocked else "")
                + (f"; plain GET: {plain_capability(plain)}" if plain is not None else "")
                + "."
            )
    lines += [
        f"- User agent: `{ua}`.",
        "- Headers: "
        + ", ".join(
            f"`{k}: {evidence_resp.headers[k]}`"[:120]
            for k in ("server", "content-type", "cf-ray", "x-iinfo")
            if k in evidence_resp.headers
        )
        + ("" if evidence_resp.headers else "none recorded"),
        f"- Vendor guess: {blocked['vendor_guess']}.",
        "- Body excerpt:",
        "",
        "```",
        excerpt or "(empty body)",
        "```",
        "",
        ALLOWLIST_TEMPLATE.format(ua=ua) if refusing else "Nothing to allowlist.",
        "",
    ]
    _write_json(outputs / "discovery.json", discovery)
    _write_json(outputs / "manifest.json", manifest)
    (outputs / "report.md").write_text("\n".join(lines), encoding="utf-8")
    return discovery


#: The customer-facing line for a study stopped by the site's rate limit (W4-B).
RATE_LIMITED_COPY: Final = "The site kept asking us to slow down. Try the study again later."


def write_rate_limited_blocked(
    outputs: Path, site: SiteInput, reaches: list[OriginReach], platform: str
) -> dict[str, Any]:
    """The terminal bundle when every origin kept refusing (429/503) at P1 through the
    backoff, to plain HTTP and Chromium (W4-B; CURRENT RULES 20's RAISE): the blocked
    bundle's three files, no schema change. The reason is the free-text signal
    `rate_limited` (first in discovery.blocked.signals); a 429/503 is not a bot block, so
    no host goes into manifest.network.blocked_hosts for it and there is nothing to
    allowlist: the report says to try again later."""
    limited = [r for r in reaches if r.rate_limited is not None]
    first = limited[0]
    last = first.attempts[-1]
    slow = last.slow_down
    status = slow.status if slow is not None else 429
    ev = evidence_of(slow) if slow is not None else None
    signals = [page_budget.RATE_LIMITED, f"HTTP {status} after the backoff"]
    if ev is not None and ev["retry_after"]:
        signals.append(f"Retry-After {ev['retry_after']}")
    blocked: dict[str, Any] = {
        "at": first.started_at,
        "http_status": status,
        "signals": signals,
        "vendor_guess": vendor_guess(slow) if slow is not None else "unknown",
    }
    if ev is not None and ev["body"]:
        blocked["body_excerpt"] = ev["body"]
    discovery = _validated(
        "discovery",
        {
            "schema_version": limits.SCHEMA_VERSION,
            "platform": platform,
            "blocked": blocked,
            "protocols": [],
        },
    )
    host = urlsplit(first.origin).hostname or first.origin
    blocked_hosts = [urlsplit(r.origin).hostname or r.origin for r in reaches if r.blocked]
    manifest = _validated(
        "manifest",
        manifest_doc(
            site,
            name=host,
            status="blocked",
            platform=platform if platform in _PLATFORMS else "unknown",
            note="rate_limited at P1: the site kept answering 429/503 after the backoff",
            blocked_hosts=blocked_hosts,
            langs=[],
        ),
    )
    why = (first.rate_limited or "").removeprefix("skipped: ")
    lines = [
        f"# {host} — discovery report",
        "",
        "## Summary",
        f"{host} ({site.origins[0]}) kept asking our reader to slow down (HTTP {status}) from"
        " the first request. Status: blocked, reason rate_limited. "
        f"{RATE_LIMITED_COPY} Nothing past reachability was attempted. Caveats:",
        "1. This is the site's rate limit (429/503, no challenge page), not a bot-protection"
        " block: there is nothing to allowlist.",
        "2. Chromium was refused; the reader waited what the site asked and backed off, then"
        " stopped for this run instead of pushing through.",
        "3. A later study usually gets through once the site's limit has reset.",
        "",
        "## What we found",
        "Not reached: protocols and page types were not probed because the home page"
        " kept answering 429/503.",
        "",
        "## How each action is wired",
        "Not reached.",
        "",
        "## Knowledge",
        "Not written.",
        "",
        "## Known weaknesses",
        f"The whole site was unreadable to the reader during this study (rate_limited). {RATE_LIMITED_COPY}",
        "",
        "## Blocked",
        f"- Reason: rate_limited ({why}).",
        f"- Time: {_fmt_time(first.started_at)}.",
    ]
    for r in reaches:
        a = r.attempts[-1]
        b = a.browser
        s = a.slow_down
        lines.append(
            f"- `{r.origin}/`: Chromium {b.error or f'HTTP {b.status}'}"
            + (f"; last refusal HTTP {s.status}" if s is not None else "")
            + f"; plain GET {r.plain_http}"
            + ("; blocked" if r.blocked else "")
        )
    if ev is not None:
        lines += [
            f"- Retry-After: {ev['retry_after'] or 'not sent'}.",
            f"- Server: {ev['server'] or 'not sent'}; cf-ray header: {'present' if ev['cf_ray'] else 'absent'}.",
        ]
    lines += [
        f"- User agent: `{limits.DISCOVERY_USER_AGENT}`.",
        f"- Vendor guess: {blocked['vendor_guess']}.",
        "- Body excerpt (scrubbed):",
        "",
        "```",
        (ev["body"] if ev is not None else "") or "(empty body)",
        "```",
        "",
        RATE_LIMITED_COPY,
        "",
    ]
    _write_json(outputs / "discovery.json", discovery)
    _write_json(outputs / "manifest.json", manifest)
    (outputs / "report.md").write_text("\n".join(lines), encoding="utf-8")
    return discovery


_PLATFORMS: Final = (
    "shopify", "woocommerce", "wordpress", "magento", "nextjs", "react_spa", "static", "custom", "unknown",
)  # fmt: skip


def robots_line(site: SiteInput) -> str:
    """report.md's one line on robots.txt: obeyed, or the customer's grant."""
    g = site.reader_override_robots
    if g is None:
        why = f" ({site.robots_grant_note})" if site.robots_grant_note else ""
        return f"robots.txt: obeyed for our reader{why}."
    return (
        f"robots.txt: the customer's grant (reader_override_robots, by {g['granted_by']} at "
        f"{g['granted_at']}, wording {g['text_version']}) lets the reader read public pages "
        "robots.txt asks crawlers to skip; private pages, commits and logins stay refused."
    )


def checkpoint_report(
    name: str,
    site: SiteInput,
    platform: str,
    protocols: list[dict[str, Any]],
    inv: Inventory,
    notes: dict[str, Any],
) -> str:
    rows = "\n".join(
        f"| {p['name']} | `{p['request']}` | {p['result']} | {p.get('notes', '')} |"
        for p in protocols
    )
    weak = notes.get("weaknesses") or ["None recorded yet."]
    special = notes.get("site_specific_pages") or []
    lines = [
        f"# {name} — discovery report",
        "",
        "## Summary",
        f"{name} ({', '.join(site.origins)}), platform {platform}. Status: partial (checkpoint "
        "written after P2; P3-P8 replace this report). Caveats:",
        "1. Only reachability and the agent protocols have been checked so far.",
        "2. Page types below are guessed from URLs, not yet confirmed on rendered pages.",
        "3. No knowledge, adapter or checks exist yet.",
        "",
        "## What we found",
        "| Protocol | Request | Result | Notes |",
        "|---|---|---|---|",
        rows,
        "",
        f"Inventory (from sitemaps and published lists, no page fetched): {inv.seen} URLs seen, "
        f"{len(inv.kept)} kept; {inv.excluded_private} private (listed apart, to map read-only),"
        f" {inv.excluded_refused} refused and {inv.excluded_robots} robots-disallowed URLs"
        " excluded from the samples.",
        robots_line(site),
        "Page types (guessed): "
        + (", ".join(f"{t} {len(v)}" for t, v in sorted(inv.by_type.items())) or "none"),
        "Languages: " + (", ".join(notes.get("languages", [])) or "not stated") + ". "
        "Currencies seen: " + (", ".join(notes.get("currencies", [])) or "none") + ".",
    ]
    if special:
        lines.append(
            "Site-specific private or state-changing pages the generic rules miss: "
            + "; ".join(f"`{s['path']}` ({s['reason']})" for s in special)
            + "."
        )
    lines += [
        "",
        "## How each action is wired",
        "Not reached (P6).",
        "",
        "## Knowledge",
        "Not written yet (P4-P5).",
        "",
        "## Known weaknesses",
        *[f"- {w}" for w in weak],
        "",
    ]
    return "\n".join(lines)


# ─── P2: the protocol probe, one method per step ─────────────────────────────

WP_PAGES_PATH: Final = "/wp-json/wp/v2/pages?per_page=100&_fields=id,slug,link,title,parent"
WC_STORE_PATH: Final = "/wp-json/wc/store/v1/products?per_page=5"
WOO_SPECIAL_SLUGS: Final = {
    "checkout": "WooCommerce checkout (COMMIT)",
    "my-account": "WooCommerce account page (private)",
    "cart": "WooCommerce cart page (LOOK only; add only inside actions.add_to_cart)",
}


class ProtocolProbe:
    """P2 for one origin. Each method records its protocol entries in `self.probes`."""

    def __init__(
        self,
        site: SiteInput,
        origin: str,
        hosts: set[str],
        home: Resp | None,
        client: Client,
        probe_dir: Path,
    ) -> None:
        self.site = site
        self.origin = origin
        self.hosts = hosts
        self.home = home
        self.home_page = parse_html(home.text()) if home is not None else None
        # The platforms the home page already shows (None when it was not read: then every
        # probe runs, there being no cheaper signal).
        self.signals = home_platform_signals(home)
        self.c = client
        self.dir = probe_dir
        self.probes: dict[str, dict[str, Any]] = {}
        self.texts: list[str] = []  # llms.txt, llms-full.txt, agents.md bodies
        self.special: list[dict[str, str]] = []  # site-specific private / COMMIT pages
        self.wp_links: list[str] = []
        self.wc_items: list[Any] = []
        self.ucp_endpoint = "/api/ucp/mcp"
        self.tool_defs: dict[str, list[dict[str, Any]]] = {}  # tools/list answers, by probe
        self.robots = Robots(False, urllib.robotparser.RobotFileParser(), [], [])
        self.robots_resp = Resp(origin + "/robots.txt", 0, error="not fetched")
        # The site's own refused url_patterns (P3's site-refusals.md, on a later run).
        self.site_patterns = site_refusals(probe_dir.parent)

    def url(self, path: str) -> str:
        return urljoin(self.origin + "/", path)

    def get(self, path: str, accept: str = "*/*") -> Resp:
        return self.c.request(self.url(path), headers={"Accept": accept})

    def record(self, name: str, request: str, result: str, **extra: Any) -> None:
        self.probes[name] = _probe(name, request, result, **extra)

    def record_failure(self, name: str, request: str, resp: Resp, absent_note: str) -> None:
        result, note = _classify_failure(resp) if not resp.ok else ("absent", absent_note)
        self.record(name, request, result, notes=note)

    # robots.txt is read first so every sample page respects it; recorded at (9).
    def read_robots(self, other_origins: Sequence[str] = ()) -> None:
        self.robots_resp = self.get("/robots.txt", "text/plain")
        self.robots = read_robots(self.robots_resp)
        save_robots(self.dir, urlsplit(self.origin).hostname or "", self.robots_resp)
        for origin in other_origins:  # pages.py reads no origin whose robots.txt it lacks
            host = urlsplit(origin).hostname or ""
            if host and host != urlsplit(self.origin).hostname:
                save_robots(self.dir, host, self.c.request(
                    urljoin(origin + "/", "robots.txt"), headers={"Accept": "text/plain"}
                ))  # fmt: skip

    # (1)
    def ucp_wellknown(self) -> None:
        request = "GET /.well-known/ucp"
        r = self.get("/.well-known/ucp", "application/json")
        doc = r.json() if r.ok else None
        if isinstance(doc, dict):
            self.ucp_endpoint = _find_mcp_endpoint(doc) or self.ucp_endpoint
            endpoint = _rel(self.ucp_endpoint, self.origin)
            self.record("ucp_wellknown", request, "present", endpoint=endpoint)
        else:
            self.record_failure("ucp_wellknown", request, r, "200 but not JSON (soft 404)")

    def not_signalled(self, platform: str) -> bool:
        """The home page was read and shows no sign of `platform` (home_platform_signals):
        its platform-only endpoints are not requested (Phase 2: cheaper signals first)."""
        return self.signals is not None and platform not in self.signals

    def record_not_probed(self, name: str, request: str, platform: str) -> None:
        note = f"not probed: the home page shows no {platform} signal"
        self.record(name, request, "absent", notes=note)

    # (2), (3)
    def mcp(self) -> None:
        for name, path in (("ucp_mcp", self.ucp_endpoint), ("shopify_mcp", "/api/mcp")):
            url = self.url(path)
            rel = _rel(url, self.origin)
            request = f"POST {rel} tools/list"
            ucp_declared = self.probes.get("ucp_wellknown", {}).get("result") == "present"
            if self.not_signalled("shopify") and not (name == "ucp_mcp" and ucp_declared):
                # The storefront MCP endpoints are Shopify's (a UCP endpoint elsewhere is
                # declared by /.well-known/ucp, read first).
                self.record_not_probed(name, request, "Shopify")
                continue
            if not _same_site(url, self.hosts):
                host = urlsplit(url).hostname
                note = f"endpoint on {host}, outside the site's hosts; not probed"
                self.record(name, request, "error", notes=note)
                continue
            resp, tools = mcp_tools_list(self.c, url)
            if tools is not None:
                self.record(name, request, "present", endpoint=rel, tools=tools)
                self.tool_defs[name] = _tool_defs(_jsonrpc_payload(resp))
                _write_json(self.dir / f"{name}-tools.json", self.tool_defs[name])
            else:
                self.record_failure(name, request, resp, "answered, but not an MCP tools/list")

    # (4)
    def text_docs(self) -> None:
        for name, path in (
            ("llms_txt", "/llms.txt"),
            ("llms_full_txt", "/llms-full.txt"),
            ("agents_md", "/agents.md"),
        ):
            entry, resp = _text_doc(self.c, self.origin, path, name)
            self.probes[name] = entry
            if entry["result"] == "present":
                (self.dir / path.lstrip("/")).write_bytes(resp.body)
                self.texts.append(resp.text())

    # (5)
    def wordpress(self) -> None:
        if self.not_signalled("wordpress"):
            self.record_not_probed("wp_pages", f"GET {WP_PAGES_PATH}", "WordPress")
            self.record_not_probed("wc_store", f"GET {WC_STORE_PATH}", "WordPress")
            return
        r = self.get(WP_PAGES_PATH, "application/json")
        items = r.json() if r.ok else None
        if isinstance(items, list):
            pages = [p for p in items if isinstance(p, dict)]  # type: ignore[misc]
            note = f"{wp_total(r, pages)} pages"
            endpoint = "/wp-json/wp/v2/pages"
            self.record(
                "wp_pages", f"GET {WP_PAGES_PATH}", "present", endpoint=endpoint, notes=note
            )
            slim = [{k: p.get(k) for k in ("id", "slug", "link")} for p in pages]
            _write_json(self.dir / "wp-pages.json", slim)
            for p in pages:
                if isinstance(p.get("link"), str):
                    self.wp_links.append(p["link"])
                reason = WOO_SPECIAL_SLUGS.get(str(p.get("slug", "")))
                if reason and p.get("id") is not None:
                    self.special.append({"path": f"/?page_id={p['id']}", "reason": reason})
        else:
            self.record_failure("wp_pages", f"GET {WP_PAGES_PATH}", r, "not a JSON list")

        r = self.get(WC_STORE_PATH, "application/json")
        items = r.json() if r.ok else None
        if not isinstance(items, list):
            self.record_failure("wc_store", f"GET {WC_STORE_PATH}", r, "not a JSON list")
            return
        self.wc_items = items  # type: ignore[assignment]
        total = wp_total(r, self.wc_items)
        endpoint = "/wp-json/wc/store/v1/products"
        note = f"{total} products"
        self.record("wc_store", f"GET {WC_STORE_PATH}", "present", endpoint=endpoint, notes=note)

    # (6)
    def markdown_accept(self) -> None:
        request = "GET / Accept: text/markdown"
        r = self.get("/", "text/markdown")
        if not r.ok:
            self.record_failure("markdown_accept", request, r, "")
        elif "markdown" not in r.content_type:
            note = f"answered {r.content_type.split(';')[0] or 'no type'}"
            self.record("markdown_accept", request, "absent", notes=note)
        elif _looks_html(r.text()):
            note = "Content-Type says markdown but the body is HTML; ignored."
            self.record("markdown_accept", request, "mislabelled", notes=note)
        else:
            (self.dir / "home.md").write_bytes(r.body)
            self.record("markdown_accept", request, "present", endpoint="/")

    # (8) before (7): the JSON-LD sample pages come from the inventory.
    def sitemaps_and_inventory(self) -> Inventory:
        roots = [self.url(s) for s in self.robots.sitemaps] or [self.url("/sitemap.xml")]
        urls, files, notes = walk_sitemaps(self.c, roots)
        if not urls and not self.robots.sitemaps:
            for alt in ("/sitemap_index.xml", "/wp-sitemap.xml"):
                more, n, _ = walk_sitemaps(self.c, [self.url(alt)])
                files += n
                if more:
                    urls, roots = more, [self.url(alt)]
                    break
        root = _rel(roots[0], self.origin)
        if urls:
            note = "; ".join([f"{len(urls)} URLs from {files} files", *notes])
            self.record("sitemap", f"GET {root}", "present", endpoint=root, notes=note)
        else:
            self.record("sitemap", f"GET {root}", "absent", notes="; ".join(notes) or None)

        if self.robots.present:
            note = (
                f"{len(self.robots.sitemaps)} sitemap lines, "
                f"{len(self.robots.disallows)} Disallow rules for us"
            )
            self.record("robots", "GET /robots.txt", "present", notes=note)
        else:
            self.record_failure("robots", "GET /robots.txt", self.robots_resp, "empty or HTML")

        llms_links = [self.url(m) for t in self.texts for m in re.findall(r"\]\(([^)\s]+)\)", t)]
        home = self.home_page
        anchors = [self.url(a) for a in (home.anchors if home else [])]
        frame = [self.url(a) for a in (home.frame_anchors if home else [])]
        every = list(dict.fromkeys(urls + self.wp_links + llms_links + anchors))
        inv = draft_inventory(
            every,
            self.origin,
            self.hosts,
            self.robots,
            navigation=list(dict.fromkeys(frame + see_all_links(anchors))),
            langs=lang_prefixes(home),
            site_patterns=self.site_patterns,
        )
        self.write_inventory(inv)
        return inv

    def write_inventory(self, inv: Inventory) -> None:
        hubs = sorted(inv.hubs.items(), key=lambda kv: -kv[1])
        _write_json(
            self.dir / "inventory.json",
            {
                "seen": inv.seen,
                "kept": [_rel(u, self.origin) for u in inv.kept],
                "by_type_counts": {t: len(v) for t, v in inv.by_type.items()},
                "samples": inv.samples,
                "one_off_pages": inv.one_off,
                # Hub pages: each lists `items` same-pattern pages (its children, or the
                # pages its own content links to). A collection's page-map entry points at
                # its hub, never at one of its items.
                "hubs": [{"path": h, "items": n} for h, n in hubs],
                # The home page's own navigation (header, nav, footer, "see all" links).
                "navigation": inv.navigation,
                # Private pages (account, login, order lookup ...): P3 may open them logged
                # out, read-only, to map them as page types (K1); never sampled for reads.
                "private_pages": inv.private,
                # Inventoried pages no script samples on its own (checkout, login,
                # account, the site's refusals): path -> why.
                "never_sampled": inv.never_sampled,
                # Sampled pages that take a payment (a top-up or bill payment form that
                # hands off to a payment provider): path -> why. Their own forms are
                # mapped like any form; card fields and the provider stay the visitor's.
                "payment_pages": inv.payment_pages,
                "excluded": {
                    "private": inv.excluded_private,
                    "refused": inv.excluded_refused,
                    "robots": inv.excluded_robots,
                },
            },
        )

    # (7)
    def jsonld(self, inv: Inventory) -> dict[str, Any]:
        pages = [self.home_page] if self.home_page is not None else []
        kinds = ("item", "listing", "contact", "policy", "article")
        picks = [s for t in kinds for s in inv.samples.get(t, [])[:1]]
        picks += [p for p in inv.one_off if p not in picks]
        # Never a refused checkout or payment path, a checkout, login or account page, nor
        # one the site's own refusals list (test run 2, #12). A page that takes a payment
        # is judged by what it does once read (read_rules.payment_page), never by a word
        # in its URL (Confuturo 2026-11-10: a pension payment calendar is a sample), and
        # stays a sample (owner 2026-11-10: its own form follows the form rule).
        picks = [p for p in picks if never_sampled(self.url(p), self.site_patterns) is None]
        listed = False
        for path in picks[:JSONLD_SAMPLE_PAGES]:
            if not self.robots.allowed(self.url(path)):
                continue
            resp = self.get(path, "text/html")
            if resp.ok and (pays := read_rules.payment_page(resp.text(), self.url(path))):
                note_payment_page(inv, path, pays)
                listed = True  # the inventory is written again
            if resp.ok:
                page = parse_html(resp.text())
                pages.append(page)
                n = is_listing_page(page, self.url(path), self.hosts)
                listed = mark_listing(inv, path, n) or listed
        if listed:
            self.write_inventory(inv)
        ld = jsonld_summary(pages)
        _write_json(self.dir / "jsonld.json", ld)
        request = f"GET / and {len(pages) - 1} sample page(s), read application/ld+json"
        note = ", ".join(f"{t} x{n}" for t, n in sorted(ld["types"].items())) or None
        self.record("jsonld", request, "present" if ld["types"] else "absent", notes=note)
        return ld


# ─── Search: the platform's documented URL and the protocols' search tools ─────

_QUERY_FIELDS: Final = ("query", "q", "search", "keyword", "keywords", "term", "search_term")
_SORT_FIELD: Final = re.compile(r"sort|order_?by|^order$", re.I)


def search_defaults(path: Path = SEARCH_DEFAULTS) -> dict[str, Any]:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return doc if isinstance(doc, dict) else {}  # pyright: ignore[reportUnknownVariableType]


def _schema_fields(schema: Any, prefix: str = "", depth: int = 0) -> list[tuple[str, bool]]:
    """(dotted path, has sub-fields) for every property of a JSON Schema, 3 levels deep."""
    props = schema.get("properties") if isinstance(schema, dict) else None  # type: ignore[union-attr]
    if not isinstance(props, dict):
        return []
    out: list[tuple[str, bool]] = []
    for key, sub in props.items():  # type: ignore[union-attr]
        path = f"{prefix}{key}"
        inner = _schema_fields(sub, path + ".", depth + 1) if depth < 2 else []
        out.append((path, bool(inner)))
        out.extend(inner)
    return out


def protocol_search(
    tool_defs: dict[str, list[dict[str, Any]]], wc_store: bool, defaults: dict[str, Any]
) -> dict[str, Any] | None:
    """(a) what the site's agent protocol says about search, from the saved tools/list
    answers (no new request): the search tool, its query, sort and filter fields."""
    for name in ("ucp_mcp", "shopify_mcp"):
        tools = tool_defs.get(name) or []
        tool = next(
            (
                t
                for t in tools
                if "search" in str(t["name"]).lower()
                and not re.search(r"polic|faq", str(t["name"]), re.I)
            ),
            None,
        )
        if tool is None:
            continue
        fields = _schema_fields(tool.get("inputSchema"))
        leaves = [f for f, nested in fields if not nested]
        query = next(
            (f for f, _ in sorted(fields, key=lambda x: x[0].count("."))
             if f.rsplit(".", 1)[-1].lower() in _QUERY_FIELDS),
            None,
        )  # fmt: skip
        return {
            "protocol": name,
            "tool": str(tool["name"]),
            "query_field": query,
            "sort_fields": [f for f in leaves if _SORT_FIELD.search(f.rsplit(".", 1)[-1])],
            "filter_fields": [f for f in leaves if "filter" in f.lower()],
            "call": None,
        }
    if wc_store:
        api = (defaults.get("protocols") or {}).get("wc_store_api") or {}
        if api:
            return {
                "protocol": "wc_store",
                "tool": str(api.get("endpoint", "/wp-json/wc/store/v1/products")),
                "query_field": api.get("query_param"),
                "sort_fields": [
                    str(x) for x in (api.get("sort_param"), api.get("order_param")) if x
                ],
                "filter_fields": [str(x) for x in api.get("filter_params") or []],
                "call": None,
            }
    return None


def platform_search(
    platform: str,
    tool_defs: dict[str, list[dict[str, Any]]],
    wc_store: bool,
    defaults: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """(discovery.json search fields, protocol_search): a known platform's documented
    search URL (`search_url_template`; robots.txt governs our reader, never the visitor's
    browser, so a Disallow on /search never leaves it empty) and what the agent protocol
    says about search. No sort or filter grammar: those are component site tools."""
    defaults = search_defaults() if defaults is None else defaults
    proto = protocol_search(tool_defs, wc_store, defaults)
    plat = (defaults.get("platforms") or {}).get(platform)
    template = (
        ((plat or {}).get("search") or {}).get("url_template") if isinstance(plat, dict) else None
    )
    return ({"search_url_template": template} if template else {}), proto


def draft_discovery(
    p: ProtocolProbe,
    inv: Inventory,
    platform: str,
    evidence: list[str],
    grammar_fields: dict[str, Any] | None = None,
) -> dict[str, Any]:
    probes = p.probes
    cart: dict[str, Any] | None = None
    if platform == "shopify":
        cart = {
            "kind": "shopify_ajax",
            "add_endpoint": "/cart/add.js",
            "count_source": "GET /cart.js item_count",
        }
    elif probes["wc_store"]["result"] == "present":
        cart = {
            "kind": "woocommerce_store",
            "add_endpoint": "/wp-json/wc/store/v1/cart/add-item",
            "count_source": "GET /wp-json/wc/store/v1/cart items_count",
        }
    ucp = probes["ucp_mcp"]
    search: dict[str, Any] = {
        "ucp_endpoint": ucp.get("endpoint") if ucp["result"] == "present" else None,
        "wc_store": probes["wc_store"]["result"] == "present",
        "search_url_template": None,  # a platform's documented default, else none
        "sort_param": None,
    }
    search |= grammar_fields or {}
    page_inventory: dict[str, Any] = {"types": inv.samples, "one_off_pages": inv.one_off}
    if p.robots.disallows and not p.robots.override:
        page_inventory["robots_disallowed_skipped"] = p.robots.disallows
    return _validated(
        "discovery",
        {
            "schema_version": limits.SCHEMA_VERSION,
            "platform": platform,
            "platform_evidence": evidence,
            "blocked": False,
            "protocols": [probes[n] for n in PROTOCOL_ORDER],
            "search": search,
            "cart": cart,
            "page_inventory": page_inventory,
        },
    )


# ─── The probe run ────────────────────────────────────────────────────────────


@dataclass
class ProbeResult:
    blocked: bool
    discovery: dict[str, Any]
    summary: dict[str, Any]


def run(
    site: SiteInput,
    outputs: Path,
    work: Path,
    *,
    browser: BrowserLoad,
    retry_wait_s: float = float(limits.BLOCK_RETRY_WAIT_S),
    p1_only: bool = False,
    proxies: dict[str, str] | None = None,
    sleep: Callable[[float], None] = time.sleep,
    limiter: page_budget.RateLimiter | None = None,
) -> ProbeResult:
    """P1 then P2. `browser` loads a page in Chromium (P1's verdict and, for a browser-mode
    origin, P2's reads). `sleep` is the block retry's wait and, unless `limiter` is given,
    the rate-limit backoff's (the run's shared RateLimiter, phase.rate_limiter)."""
    ua = limits.DISCOVERY_USER_AGENT
    probe_dir = work / "probe"
    probe_dir.mkdir(parents=True, exist_ok=True)
    write_robots_grant(work, site.reader_override_robots)

    # P1 ─ reachability
    phase.mark(outputs, "P1", "start")
    rate = limiter if limiter is not None else phase.rate_limiter(outputs, sleep=sleep)
    try:
        # The plain GET: no limiter, no backoff; retried only with the Chromium retry.
        p1 = Client(ua, proxies=proxies, counter=phase_counter(outputs, "fetch"))
        reaches = reachability(
            site.origins,
            p1,
            browser,
            retry_wait_s=retry_wait_s,
            limiter=rate,
            counter=phase_counter(outputs, "render"),
            sleep=sleep,
        )
        if all(r.blocked or r.unreachable for r in reaches):
            # Nothing was read: blocked by the site, or (not a block) never reached.
            discovery = write_blocked(outputs, site, reaches, site.declared_platform or "unknown")
            summary = {"status": "blocked", "requests": p1.count, "evidence": discovery["blocked"]}
            _write_json(probe_dir / "summary.json", summary)
            return ProbeResult(True, discovery, summary)
        if all(
            r.blocked or r.unreachable or (r.rate_limited is not None and r.plain_home is None)
            for r in reaches
        ):
            # Every origin kept refusing (429/503) through the backoff, or is blocked, and
            # plain HTTP read none of them: nothing was read, so a partial bundle could never
            # validate. RAISE it as a terminal blocked bundle, reason rate_limited.
            discovery = write_rate_limited_blocked(
                outputs, site, reaches, site.declared_platform or "unknown"
            )
            summary = {
                "status": "blocked",
                "reason": page_budget.RATE_LIMITED,
                "requests": p1.count,
                "evidence": discovery["blocked"],
            }
            _write_json(probe_dir / "summary.json", summary)
            return ProbeResult(True, discovery, summary)
    finally:
        phase.mark(outputs, "P1", "end")
    # A rate_limited origin is not blocked: it stays in (last), is raised, never pushed.
    # An origin only plain HTTP reads (Chromium blocked) comes after those Chromium reads.
    live = sorted(
        (r for r in reaches if not r.blocked and not r.unreachable),
        key=lambda r: (r.rate_limited is not None, r.page is None),
    )
    # Browser blocked, plain HTTP reads: not blocked. Recorded beside browser mode
    # (checks/browser-mode.json `chromium_blocked`); Chromium is retried at the next phase
    # start (`probe.py --chromium-retry`); P2 reads the origin over plain HTTP.
    chromium_blocked: list[OriginReach] = [r for r in live if r.chromium_blocked]
    for r in chromium_blocked:
        b = r.attempts[-1].browser
        phase.set_chromium_blocked(outputs, r.origin, chromium_block_why(r.attempts[-1]),
                                   plain_status=r.plain.status, chromium_status=b.status)  # fmt: skip
    # Browser mode: plain HTTP not ok at P1 while Chromium read `/`: every later read of
    # the origin goes through Chromium (no plain retries).
    browser_origins: list[str] = []
    for r in live:
        page = r.page
        if page is None or r.plain_http == "ok":
            continue
        phase.set_browser_mode(outputs, r.origin,
                               f"plain HTTP {r.plain_http} at P1 while Chromium read it",
                               plain_status=r.plain.status, chromium_status=page.status)  # fmt: skip
        browser_origins.append(r.origin)
    # Only an origin that refuses us (a bot block on Chromium) is a blocked host; a host the
    # sandbox could not reach for any other reason never is.
    blocked_hosts = [urlsplit(r.origin).hostname or r.origin for r in reaches if r.blocked]
    weaknesses: list[str] = []
    for r in live:
        if r.rate_limited is not None:
            weaknesses.append(
                f"{r.origin} is rate_limited at P1 ({r.rate_limited.removeprefix('chromium skipped: ')});"
                " nothing more is loaded from it this run; the bundle is partial."
            )
    for r in chromium_blocked:
        weaknesses.append(
            f"Browser blocked, plain HTTP reads: Chromium got a bot check on {r.origin}/"
            f" ({chromium_block_why(r.attempts[-1])}) while a plain GET read the page. The run"
            " goes on over plain HTTP (checks/browser-mode.json `chromium_blocked`); Chromium"
            " is retried at each phase start (`probe.py --chromium-retry`), and until it clears"
            " renders and the test kit may get the check page. Allowlisting the reader's user"
            " agent lets Chromium read it."
        )
    for r in live:
        if r.origin in browser_origins:
            weaknesses.append(
                f"Plain HTTP to {r.origin} is {r.plain_http} while Chromium reads it: the origin"
                " is in browser mode (checks/browser-mode.json), so P2-P7 read it through"
                " Chromium only, which renders more and costs more."
            )
    if blocked_hosts:
        weaknesses.append(f"Blocked origins (skipped): {', '.join(blocked_hosts)}.")
    for r in reaches:
        if r.unreachable:
            weaknesses.append(
                f"{r.origin} could not be reached ({r.unreachable[:120]}): not a block, nothing"
                " to allowlist; it was skipped."
            )
    if site.robots_grant_note:
        weaknesses.append(f"{site.robots_grant_note}: robots.txt is obeyed.")
    reach_summary = {
        r.origin: {
            "blocked": r.blocked,
            "chromium_status": r.attempts[-1].browser.status,
            "plain_http": r.plain_http,
            "retried": r.retried_at is not None,
        }
        | ({"rate_limited": True} if r.rate_limited is not None else {})
        | ({"chromium_blocked": True} if r.chromium_blocked and not r.blocked else {})
        | ({"unreachable": True} if r.unreachable else {})
        for r in reaches
    }
    if p1_only:
        summary = {"status": "reachable", "reachability": reach_summary, "requests": p1.count}
        _write_json(probe_dir / "summary.json", summary)
        return ProbeResult(False, {}, summary)

    # P2 ─ protocols on the first reachable origin (the others are aliases or listed)
    phase.mark(outputs, "P2", "start")
    inventoried: int | None = None  # site URLs the sitemaps etc. listed, counted here
    try:
        # No request cap and no phase deadline: the run's budget and time cap are the limits.
        reader = browser if isinstance(browser, BrowserRead) else None
        if isinstance(reader, PlaywrightBrowser):
            reader.on_base = phase_counter(outputs, "render")
        in_browser = reader is not None and live[0].origin in browser_origins
        client = Client(
            ua,
            proxies=proxies,
            counter=phase_counter(outputs, "fetch"),
            limiter=rate,
            browser=reader,
            browser_origins=browser_origins if reader is not None else (),
            render_counter=phase_counter(outputs, "render"),
        )
        hosts = {urlsplit(r.origin).hostname or "" for r in reaches}
        home = live[0].page or live[0].plain_home  # Chromium's render, else the plain GET's
        p = ProtocolProbe(site, live[0].origin, hosts, home, client, probe_dir)
        p.read_robots([r.origin for r in live[1:]])
        p.robots.override = site.reader_override_robots is not None
        p.ucp_wellknown()
        p.mcp()
        p.text_docs()
        p.wordpress()
        p.markdown_accept()
        inv = p.sitemaps_and_inventory()
        inventoried = inv.seen
        ld = p.jsonld(inv)
        if client.closed is not None:
            weaknesses.append(
                f"P2 stopped ({client.closed}); later probes are recorded as error (skipped)."
            )
        key = page_budget.chromium_key(p.origin) if in_browser else p.origin
        if live[0].rate_limited is None and (stop := rate.stopped(key)) is not None:
            weaknesses.append(
                f"{page_budget.stopped_why(stop)} during P2; later probes are recorded as error"
                " (skipped); the bundle is partial."
            )

        platform, evidence = detect_platform(p.home, p.probes, site.declared_platform)
        if platform not in _PLATFORMS:
            platform = "custom"
        wc_present = p.probes["wc_store"]["result"] == "present"
        grammar_fields, proto = platform_search(platform, p.tool_defs, wc_present)
        discovery = draft_discovery(p, inv, platform, evidence, grammar_fields)
        langs = languages(p.home_page, site.language_hint)
        currencies = currencies_from(p.home, ld, p.wc_items)
        name = site_name(p.home_page, ld, p.origin)
        notes = {
            "languages": langs,
            "currencies": currencies,
            "weaknesses": weaknesses,
            "site_specific_pages": p.special,
        }
        manifest = _validated(
            "manifest",
            manifest_doc(
                site,
                name=name,
                status="partial",
                platform=platform,
                note="not reached: checkpoint written by probe.py after P2",
                blocked_hosts=blocked_hosts,
                langs=langs,
            ),
        )
        protocols = discovery["protocols"]
        _write_json(outputs / "discovery.json", discovery)
        _write_json(outputs / "manifest.json", manifest)
        (outputs / "report.md").write_text(
            checkpoint_report(name, site, platform, protocols, inv, notes), encoding="utf-8"
        )
        summary = {
            "status": "probed",
            "origin": p.origin,
            "name": name,
            "platform": platform,
            "platform_evidence": evidence,
            "reachability": reach_summary,
            "protocols": {e["name"]: e["result"] for e in protocols},
            "languages": langs,
            "currencies": currencies,
            "inventory_counts": {t: len(v) for t, v in inv.by_type.items()},
            # The pages that list a collection (inventory.json `hubs`), most items first.
            "hubs": [h for h, _ in sorted(inv.hubs.items(), key=lambda kv: -kv[1])][:10],
            "search_url": discovery["search"].get("search_url_template")
            or "none: the type_search tool is drafted from the site's own search form (P3)",
            "protocol_search": proto,
            "site_specific_pages": p.special,
            "weaknesses": weaknesses,
            "robots": robots_line(site),
            "requests": {"P1": p1.count, "P2": client.count},
            "browser_mode": sorted(browser_origins),
            "chromium_blocked": sorted(r.origin for r in chromium_blocked),
        }
        _write_json(probe_dir / "summary.json", summary)
        return ProbeResult(False, discovery, summary)
    finally:
        # The URL count comes from the probe's own walk, not the agent (validate's depth rule).
        counts = {"pages_inventoried": inventoried} if inventoried is not None else None
        phase.mark(outputs, "P2", "end", counts=counts)


def chromium_retry(
    outputs: Path,
    browser: BrowserLoad,
    *,
    limiter: page_budget.RateLimiter | None = None,
) -> list[str]:
    """At a phase start (P3-P7): one Chromium load of `/` (the challenge wait included) per
    origin recorded as `chromium_blocked` (browser blocked, plain HTTP reads), at most once
    per phase, counted as a render in the open phase. Read -> the record is cleared (Chromium
    works again); still blocked -> the try is recorded and the run goes on over plain HTTP."""
    records = phase.chromium_blocked(outputs)
    if not records:
        return ["chromium-retry: no origin is chromium_blocked; nothing to retry"]
    open_phase = phase.replay(outputs).open
    if open_phase is None:
        return ["chromium-retry: no phase is open; start the phase first"]
    rate = limiter if limiter is not None else phase.rate_limiter(outputs)
    counter = phase_counter(outputs, "render")
    lines: list[str] = []
    for origin, rec in sorted(records.items()):
        if rec.get("retried_in") == open_phase:
            lines.append(f"CHROMIUM STILL BLOCKED {origin}: already retried in {open_phase}")
            continue
        a = _attempt(origin, browser, rate, counter)
        b = a.browser
        if b.ok and not a.blocked:
            phase.clear_chromium_blocked(outputs, origin, chromium_status=b.status)
            lines.append(
                f"CHROMIUM READS {origin} again (HTTP {b.status}): renders and the test kit"
                " work as usual"
            )
        elif b.error and b.error.startswith("chromium skipped"):
            lines.append(f"CHROMIUM NOT RETRIED {origin}: {b.error}")
        else:
            phase.note_chromium_retry(outputs, origin, open_phase, chromium_block_why(a))
            lines.append(
                f"CHROMIUM STILL BLOCKED {origin} ({chromium_block_why(a)}): keep reading it"
                " over plain HTTP (`pages.py fetch`); retry at the next phase start"
            )
    return lines


def _print_summary(result: ProbeResult, outputs: Path, work: Path) -> None:
    s = result.summary
    if result.blocked and s.get("reason") == page_budget.RATE_LIMITED:
        ev = s["evidence"]
        print(
            f"BLOCKED (rate_limited): HTTP {ev['http_status']} after the backoff, plain HTTP"
            f" and Chromium; {RATE_LIMITED_COPY}"
        )
        print(f"Wrote the blocked bundle to {outputs}. Next: run finalize.py, then stop.")
        return
    if result.blocked:
        ev = s["evidence"]
        print(
            f"BLOCKED: HTTP {ev['http_status']}, {ev.get('vendor_guess')}; signals: {', '.join(ev['signals'])}"
        )
        print(f"Wrote the blocked bundle to {outputs}. Next: run finalize.py, then stop.")
        return
    if s["status"] == "reachable":
        print("REACHABLE: " + json.dumps(s["reachability"]))
        return
    print(f"PROBED {s['origin']}: {s['name']} - platform {s['platform']}")
    for origin in s.get("chromium_blocked", []):
        print(
            f"BROWSER BLOCKED, PLAIN HTTP READS {origin}: not blocked; read it with"
            " `pages.py fetch`; at each phase start run `probe.py --chromium-retry`"
        )
    print("protocols: " + ", ".join(f"{k}={v}" for k, v in s["protocols"].items()))
    print(f"languages: {s['languages']}  currencies: {s['currencies']}")
    print(f"inventory (guessed types): {s['inventory_counts']}")
    if s.get("hubs"):
        print(f"hub pages (each lists a collection; inventory.json `hubs`): {s['hubs']}")
    print(f"search URL: {s['search_url']}")
    if s.get("protocol_search"):
        ps = s["protocol_search"]
        print(
            f"protocol search: {ps['protocol']} {ps['tool']} (query {ps['query_field']},"
            f" sort {ps['sort_fields']}, filters {ps['filter_fields']})"
        )
    if s.get("robots"):
        print(s["robots"])
    for w in s["weaknesses"]:
        print(f"weakness: {w}")
    print(f"requests: {s['requests']}")
    print(
        f"Wrote draft discovery.json + checkpoint manifest.json/report.md to {outputs}; details in {work / 'probe'}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="probe.py", description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("--input", help="the session's first user message, saved as JSON")
    parser.add_argument("--site-id")
    parser.add_argument("--run-id")
    parser.add_argument("--origin", action="append", help="repeatable; overrides --input origins")
    parser.add_argument(
        "--outputs", help="bundle dir (default $VQ_OUTPUTS or /mnt/session/outputs)"
    )
    parser.add_argument("--work", help="scratch dir (default $VQ_WORK or ~/vq-work)")
    parser.add_argument("--p1-only", action="store_true", help="reachability only")
    parser.add_argument("--retry-wait", type=float, default=float(limits.BLOCK_RETRY_WAIT_S))
    parser.add_argument("--force", action="store_true", help="overwrite existing bundle files")
    parser.add_argument(
        "--chromium-retry",
        action="store_true",
        help="at a phase start: retry Chromium on the origins recorded as chromium_blocked",
    )
    args = parser.parse_args(argv)
    if args.chromium_retry:
        return _chromium_retry_main(phase.outputs_dir(args.outputs))

    site = load_input(args)
    outputs = phase.outputs_dir(args.outputs)
    work = Path(args.work or os.environ.get("VQ_WORK") or DEFAULT_WORK)
    outputs.mkdir(parents=True, exist_ok=True)
    if not args.p1_only:
        _guard(outputs, args.force)
    if Path(EGRESS_CA).exists() and not os.environ.get("SSL_CERT_FILE"):
        print(
            "probe.py: the egress CA is not trusted; source ~/.vq-env (setup.sh)", file=sys.stderr
        )
        return 2

    try:
        browser = PlaywrightBrowser(limits.DISCOVERY_USER_AGENT)
    except Exception as e:  # missing playwright or browser: P1's verdict needs Chromium
        print(
            f"probe.py: Chromium unavailable ({str(e)[:160]}): reachability is Chromium's"
            " verdict; run setup.sh (its smoke test starts Chromium)",
            file=sys.stderr,
        )
        return 2
    try:
        result = run(
            site, outputs, work, browser=browser, retry_wait_s=args.retry_wait, p1_only=args.p1_only
        )
    except phase.PhaseError as exc:  # e.g. a re-run after P3 has started
        print(f"probe.py: {exc}", file=sys.stderr)
        return 2
    finally:
        browser.close()
    _print_summary(result, outputs, work)
    return 3 if result.blocked else 0


def _chromium_retry_main(outputs: Path) -> int:
    if not phase.chromium_blocked(outputs):
        print("chromium-retry: no origin is chromium_blocked; nothing to retry")
        return 0
    try:
        browser = PlaywrightBrowser(limits.DISCOVERY_USER_AGENT)
    except Exception as e:  # missing playwright or browser
        print(f"probe.py: Chromium unavailable ({str(e)[:160]})", file=sys.stderr)
        return 2
    try:
        print("\n".join(chromium_retry(outputs, browser)))
    finally:
        browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
