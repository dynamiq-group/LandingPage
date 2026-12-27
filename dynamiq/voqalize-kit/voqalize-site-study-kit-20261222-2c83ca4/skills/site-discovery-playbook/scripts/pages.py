#!/usr/bin/env python3
"""Read site pages, paced and logged: every page the agent reads in P3-P7 goes through here.

    python3 pages.py fetch URL [URL ...]               # plain GET -> files, one line per page
    python3 pages.py render URL [URL ...] [--text] [--inject FILE] [--js FILE] [--wait-ms N]
                       [--viewport desktop|phone]
    python3 pages.py routing FROM TARGET [TARGET ...]  # P6: how a page move goes (routing.py)
    python3 pages.py status                            # the loads per phase

Each page goes through the load wrapper (`phase.py load`) BEFORE it is requested: at least
page_budget.MIN_LOAD_INTERVAL_S after the previous one, logged in the OPEN phase (the cost
per phase). There is no page count to stay under. A page is refused only with no phase open
or after P8 has ended (finalize); a revision round (`phase.py revise grader|self`) loads again.
Exit 3 means a page was refused: finish the step with what you have.

Rate limits (reference/blocked.md): a 429 or 503 answer is waited for (Retry-After, at
most 120 s a wait, else an exponential backoff with jitter) and the page tried again, each
try counted (`rate-limited URL: ...` lines); an origin still refusing after 5 backed-off
retries in a row (or past 600 s waited) is stopped for the run (`RATE_LIMITED URL: ...`,
a `VQ_RATE_LIMITED` line, checks/rate-limit.json) and its later URLs are skipped. Exit 4
means an origin is rate_limited: finish with what you have; finalize.py reports it and the
bundle is partial. Plain GETs and Chromium loads have their own keys per origin (`render`
and every browser-mode read use `<origin>#chromium`): a plain-HTTP stop never stops a
render (DECISIONS W6-A). A load that broke in transit (a connection reset, a TLS error, a
timeout) and a 404 in a burst of them from one origin are tried once more after
TRANSIENT_RETRY_WAIT_S (a `retry URL: ...` line), never more.

Browser mode (DECISIONS W6-B, browser_mode.py): an origin in `checks/browser-mode.json`
(probe.py put it there at P1: plain HTTP refused while Chromium read the site) is never
read over plain HTTP. `fetch` of its URLs goes through Chromium: an HTML page is a page load
(counted as a render), JSON / XML / text / a sitemap / a PDF a same-origin fetch()
inside a page that loaded the site (counted as a fetch; that page, the origin's `/`, is one
more render the first time). Lines say `(browser mode)`. Chromium refused too: the usual
backoff on its Chromium key, then rate_limited (exit 4).

`fetch` is plain HTTP with the discovery user agent; `render` is one headless Chromium
navigation per URL (domcontentloaded, then `--wait-ms`). Each saves the body (rendered HTML)
to `--out` (default `$VQ_WORK/pages/`) and prints `status bytes type -> file`; `--text`
also saves the page's text (`.txt`): what it shows, then under CLOSED_SECTIONS_HEADING the
text of its closed sections (collapsed accordion and FAQ answers, closed `<details>`,
hidden tab panels), read from the DOM without clicking anything. A page that takes a
payment (read_rules.payment_page: a payment provider's form or frame, card fields, a form
posting to a checkout or payment path) says so on its line: sample it and map its own form
like any form (a top-up's number and amount); its card fields and the payment provider stay
the visitor's. A page that only tells how or when to pay is an ordinary page. `--js FILE` runs the function in FILE
(`() => {...}`, read-only DOM inspection) on each page and saves its JSON result (`.json`);
`--inject FILE` (repeatable) first adds a local script to each page, e.g. the test kit's
`lib/executor.js` to try a locator with the real executor (P6). `--viewport` sets the window:
`desktop` 1280x800 or `phone` 390x844 with touch (filter drawers often exist only on phones; Call 5); a
phone render is one more counted page, like any other.
Read the files with a short script; never print a whole page into the conversation.

Private pages (account, login, register, order status, wishlist, addresses ...) ARE read,
logged out and READ-ONLY, to map them (CURRENT RULES 7, K1; read_rules.py): GET only, the
page's form controls frozen and submitting refused before any --js / --inject code runs,
and no navigation away from the page. Never read, never counted: refused paths
(checkout, cart changes, COMMIT), robots.txt Disallow for our agent (from the probe's copy
of each origin's robots.txt in `$VQ_WORK/probe/robots/<host>.txt`; with the customer's
reader_override_robots grant, which probe.py leaves in `$VQ_WORK/probe/robots-override.json`,
public pages robots.txt asks crawlers to skip may be read), and hosts that are not
one of the site's origins (discovery.json `site.origins`, or `--origin`). In a session, an
origin whose robots.txt the probe never saved is not read at all.

A browser check ("Just a moment...", challenge.py's signals) on a rendered page is waited out
in the page, at most challenge.CHALLENGE_WAIT_S, never clicked; the line then says `(browser
check cleared after N s)`. Still a check after the wait: `error URL: blocked: browser check
did not clear ...`, nothing saved, and it is not a rate limit.

Chromium sends GET only: any other request a page makes is aborted, and every request to a
site host (frames, fetch, XHR, not only the page itself) obeys the rules above. `--js` and
`--inject` code only inspects the page it runs on: while it runs, and until the next URL,
every document, fetch or XHR request to a site host is aborted (one page per URL, counted).
URLs may be relative to the site's first origin.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final
from urllib.parse import urljoin, urlsplit

sys.dont_write_bytecode = True  # no __pycache__ in the skill dir (ant apply uploads it)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import browser_mode  # noqa: E402  (sibling module: reading through Chromium only, W6-B)
import challenge  # noqa: E402  (sibling module: browser-check signals and the bounded wait)
import phase  # noqa: E402  (sibling script)
import read_rules  # noqa: E402  (sibling module: what discovery may read)
import reveal  # noqa: E402  (sibling module: P3 reveal mode)
import routing  # noqa: E402  (sibling module: P6 routing probe)

try:
    from sitekit import limits
    from sitekit.refused import is_private_path, is_refused_path
except ImportError:  # pragma: no cover - exercised only in a sandbox without setup
    print("pages.py: sitekit is not installed; run scripts/setup.sh first", file=sys.stderr)
    raise SystemExit(2) from None

URLS_PER_CALL_MAX: Final = 20
LOAD_TIMEOUT_MS: Final = 45_000
DEFAULT_WAIT_MS: Final = 1_500
NAME_MAX: Final = 120
DEFAULT_WORK: Final = Path.home() / "vq-work"
#: The kit's built executor library (build.sh): reveal mode's gate, the only library it
#: injects. The offline tests alone may name a stand-in (REVEAL_LIB_TEST_ENV, honoured only
#: under VQ_LOCAL_TEST=1 outside a session).
KIT_EXECUTOR: Final = Path(__file__).resolve().parents[2] / "site-test-kit" / "lib" / "executor.js"
REVEAL_LIB_TEST_ENV: Final = "VQ_TEST_REVEAL_LIB"
#: A load that failed in transit (Phase 2, problem 18): the connection reset, closed or
#: aborted, a TLS handshake that broke, a timeout, an empty reply. Tried once more after
#: TRANSIENT_RETRY_WAIT_S before it is reported as an error. A certificate error is the
#: site's own and is not retried.
TRANSIENT_LOAD_ERROR: Final = re.compile(
    r"net::ERR_(?:CONNECTION_(?:RESET|CLOSED|ABORTED|TIMED_OUT)|TIMED_OUT|NETWORK_CHANGED"
    r"|EMPTY_RESPONSE|HTTP2_PROTOCOL_ERROR|SSL_PROTOCOL_ERROR|SOCKET_NOT_CONNECTED)"
    r"|Connection ?Reset|connection reset|ECONNRESET|RemoteDisconnected|IncompleteRead"
    r"|SSLEOFError|SSLZeroReturnError|EOF occurred in violation of protocol|timed out"
    r"|Timeout \d+ms exceeded",
    re.IGNORECASE,
)
TRANSIENT_RETRY_WAIT_S: Final = 5.0
#: A burst of "not found" answers from one origin (this many in a row before this one):
#: often a site or CDN briefly failing rather than pages that do not exist, so the next
#: 404 is tried once more after the same wait.
NOT_FOUND_BURST: Final = 3


def reveal_lib() -> Path:
    """The executor library reveal mode injects: the kit's build, or in an offline test (no
    session, VQ_LOCAL_TEST=1) the stand-in REVEAL_LIB_TEST_ENV names."""
    test_lib = os.environ.get(REVEAL_LIB_TEST_ENV)
    if test_lib and os.environ.get(phase.LOCAL_TEST_ENV) == "1" and phase.session_outputs() is None:
        return Path(test_lib)
    return KIT_EXECUTOR


#: render --viewport: the window a page is rendered in (COMPONENT-PLAN §4.1, Call 5 A).
VIEWPORTS: Final[dict[str, tuple[int, int]]] = {"desktop": (1280, 800), "phone": (390, 844)}

#: The heading `--text` puts above the text of the page's closed sections.
CLOSED_SECTIONS_HEADING: Final = "[Closed sections: text the page shows when each is opened]"

#: render --text: the page's visible text, then the text its closed sections hold (a
#: collapsed accordion or FAQ answer, a closed `<details>`, a panel an `aria-expanded=false`
#: control opens, a hidden tab panel), read from the DOM as it is: nothing is clicked,
#: opened or waited for (Confuturo 2026-11-10: the claims page's e-mail address was only
#: in collapsed FAQ answers and never reached the knowledge). Each closed section comes
#: with its opener's label. Not read: menus, dialogs and a panel that is mostly links (a
#: navigation drawer), and anything inside a script, style or template.
PAGE_TEXT_JS: Final = r"""(heading) => {
  const SKIP = "script,style,noscript,template,svg";
  const BLOCK = /^(ADDRESS|ARTICLE|ASIDE|BLOCKQUOTE|BR|DD|DETAILS|DIALOG|DIV|DL|DT|FIELDSET|FIGCAPTION|FIGURE|FOOTER|FORM|H[1-6]|HEADER|HR|LI|MAIN|NAV|OL|P|PRE|SECTION|SUMMARY|TABLE|TBODY|TD|TH|THEAD|TR|UL)$/;
  const AWAY = "nav,[role=navigation],[role=menu],[role=menubar],[role=dialog],[role=alertdialog],[aria-modal=true],dialog";
  const tidy = (s) => s.split("\n").map((l) => l.replace(/\s+/g, " ").trim()).filter(Boolean).join("\n");
  const textOf = (root, skip) => {
    const parts = [];
    const walk = (n) => {
      if (n.nodeType === 3) { parts.push(n.nodeValue.replace(/\s+/g, " ")); return; }
      if (n.nodeType !== 1 || n === skip || n.matches(SKIP)) return;
      const block = BLOCK.test(n.tagName);
      if (block) parts.push("\n");
      for (const c of n.childNodes) walk(c);
      if (block) parts.push("\n");
    };
    walk(root);
    return tidy(parts.join(""));
  };
  const linkShare = (el, total) => {
    let links = 0;
    for (const a of el.querySelectorAll("a")) links += (a.textContent || "").replace(/\s+/g, "").length;
    return total ? links / total : 0;
  };
  const shown = (el) => (el.checkVisibility ? el.checkVisibility() : el.getClientRects().length > 0);
  const visible = tidy(document.body ? document.body.innerText : "");
  const found = []; // [el, label, skip]
  for (const d of document.querySelectorAll("details:not([open])")) {
    const s = d.querySelector(":scope > summary");
    found.push([d, s ? textOf(s) : "", s]);
  }
  for (const t of document.querySelectorAll("[aria-expanded=false][aria-controls]")) {
    for (const id of (t.getAttribute("aria-controls") || "").split(/\s+/)) {
      const p = id && document.getElementById(id);
      if (p && !p.contains(t)) found.push([p, textOf(t), null]);
    }
  }
  const named = '[class*="accordion" i],[class*="collaps" i],[class*="faq" i],[role=tabpanel],[role=region]';
  for (const p of document.querySelectorAll(named)) {
    if (shown(p) || !p.parentElement || !shown(p.parentElement)) continue;
    let opener = null;
    if (p.id) {
      const q = JSON.stringify(p.id);
      const ref = JSON.stringify("#" + p.id);
      try {
        opener = document.querySelector(`[aria-controls~=${q}],[data-bs-target=${ref}],[data-target=${ref}],[href=${ref}]`);
      } catch { opener = null; }
    }
    found.push([p, opener ? textOf(opener) : "", null]);
  }
  found.sort((a, b) => (a[0] === b[0] ? 0 : a[0].compareDocumentPosition(b[0]) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1));
  const taken = [];
  const out = [];
  let size = 0;
  for (const [el, label, skip] of found) {
    if (taken.some((t) => t === el || t.contains(el)) || el.closest(AWAY)) continue;
    if (el.tagName !== "DETAILS" && shown(el) && (el.innerText || "").trim()) continue; // open now: already in the visible text
    const text = textOf(el, skip);
    if (!text || linkShare(el, text.replace(/\s+/g, "").length) > 0.7) continue;
    taken.push(el);
    out.push(label && !text.startsWith(label) ? `${label}\n${text}` : text);
    size += text.length;
    if (size > 200000) break;
  }
  return out.length ? `${visible}\n\n${heading}\n\n${out.join("\n\n")}` : visible;
}"""


@dataclass
class Page:
    url: str
    status: int
    ctype: str
    body: bytes
    final_url: str
    error: str | None = None
    text: str | None = None
    js: Any = None
    retry_after: str | None = None  # the Retry-After header of a 429/503 answer
    challenge: str | None = None  # a browser check waited out on this load (challenge.py)
    served: str | None = None  # a render's HTML as the server sent it (before any script)


def page_text(page: Any) -> str:
    """`--text`: the rendered page's visible text and its closed sections' text
    (`PAGE_TEXT_JS`); the visible text alone if that read fails."""
    try:
        text = page.evaluate(PAGE_TEXT_JS, CLOSED_SECTIONS_HEADING)
        if isinstance(text, str):
            return text
    except Exception:  # playwright raises its own error types
        pass
    return str(page.inner_text("body"))


def _served(resp: Any) -> str | None:
    """The HTML the server sent for a render (what `read_rules.payment_page` judges)."""
    try:
        return None if resp is None else str(resp.text())
    except Exception:  # a redirect's or a cached answer's body may be unavailable
        return None


def payment_note(page: Page) -> str:
    """` (a page that takes a payment: ...; its own form follows the form rule)` for an HTML
    page that takes a payment (`read_rules.payment_page`), else empty: the agent samples it
    and maps its own form; card fields and the payment provider stay the visitor's."""
    html = page.served
    if html is None and "html" in page.ctype:
        html = page.body.decode("utf-8", "replace")
    why = read_rules.payment_page(html, page.final_url or page.url) if html else None
    if not why:
        return ""
    return f" ({why}; its own form follows the form rule, card and provider stay the visitor's)"


def _slug(url: str) -> str:
    parts = urlsplit(url)
    raw = f"{parts.netloc}{parts.path}" + (f"_{parts.query}" if parts.query else "")
    return re.sub(r"[^A-Za-z0-9._-]+", "_", raw).strip("_")[:NAME_MAX] or "page"


def _ext(ctype: str) -> str:
    for key, ext in (("json", ".json"), ("html", ".html"), ("xml", ".xml"), ("pdf", ".pdf")):
        if key in ctype:
            return ext
    return ".txt"


def site_origins(outputs: Path) -> list[str]:
    """The site's origins, from discovery.json (else manifest.json)."""
    for rel in ("discovery.json", "manifest.json"):
        try:
            doc: Any = json.loads((outputs / rel).read_text(encoding="utf-8"))
            origins = doc["site"]["origins"]
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if isinstance(origins, list) and origins:
            return [str(o) for o in origins]  # pyright: ignore[reportUnknownVariableType,reportUnknownArgumentType]
    return []


def site_origin(outputs: Path) -> str | None:
    origins = site_origins(outputs)
    return origins[0] if origins else None


def robots_file(work: Path, host: str) -> Path:
    """Where probe.py saves an origin's robots.txt (empty: the origin has none)."""
    return work / "probe" / "robots" / f"{host}.txt"


def robots_grant(work: Path) -> dict[str, Any] | None:
    """The customer's reader_override_robots grant probe.py left for us
    (probe/robots-override.json, written only from a valid grant in the first message),
    or None: robots.txt is obeyed."""
    path = work / "probe" / "robots-override.json"
    try:
        grant = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    keys = ("granted_by", "granted_at", "text_version")
    if not isinstance(grant, dict) or set(grant) != set(keys):  # pyright: ignore[reportUnknownArgumentType]
        return None
    ok = all(isinstance(grant[k], str) and grant[k].strip() for k in keys)  # pyright: ignore[reportUnknownMemberType]
    return grant if ok else None  # pyright: ignore[reportUnknownVariableType]


class RobotsRule:
    """robots.txt Disallow for our agent, from the probe's saved copies (no extra request),
    one per site origin. A host that is not a site origin is never read. `strict` (in a
    session): an origin whose robots.txt was never saved is not read either.

    With the customer's grant (`robots_grant`, CURRENT RULES 9) a Disallow no longer keeps
    the reader off a public page; the origin list and the saved copies still hold, a private
    page robots.txt disallows stays unread, and the callers check refused paths first
    (`never_read`), grant or not."""

    def __init__(
        self, work: Path, origins: list[str] | str | None, *, strict: bool = False
    ) -> None:
        if isinstance(origins, str):
            origins = [origins]
        self.strict = strict
        self.grant = robots_grant(work)
        self._robots: dict[str, Any] = {}  # host -> probe.Robots, or None when not saved
        for i, origin in enumerate(origins or []):
            host = (urlsplit(origin).hostname or "").lower()
            if not host or host in self._robots:
                continue
            path = robots_file(work, host)
            if not path.is_file() and i == 0 and (work / "probe" / "robots.txt").is_file():
                path = work / "probe" / "robots.txt"  # an older probe's copy of the first origin
            self._robots[host] = self._load(origin, path) if path.is_file() else None

    @staticmethod
    def _load(origin: str, path: Path) -> Any:
        import probe  # sibling; needs sitekit, which pages.py has already imported

        resp = probe.Resp(f"{origin}/robots.txt", 200, {"content-type": "text/plain"},
                          path.read_bytes())  # fmt: skip
        return probe.read_robots(resp)

    @property
    def hosts(self) -> set[str]:
        return set(self._robots)

    def is_site(self, url: str) -> bool:
        return (urlsplit(url).hostname or "").lower() in self._robots

    def why_not(self, url: str) -> str | None:
        """Why robots (or the origin list) keeps our agent off `url`, or None."""
        host = (urlsplit(url).hostname or "").lower()
        if not self._robots:
            return "no site origin is known (discovery.json or --origin)" if self.strict else None
        if host not in self._robots:
            return f"{host or url} is not one of the site's origins"
        robots = self._robots[host]
        if robots is None:
            if self.strict:
                return f"robots.txt for {host} was never read (probe.py saves one per origin)"
            return None
        if robots.allowed(url) or (self.grant is not None and not is_private_path(url)):
            return None  # the grant lifts a Disallow on PUBLIC pages only (CURRENT RULES 9)
        return "robots.txt disallows it for our agent"

    def allowed(self, url: str) -> bool:
        return self.why_not(url) is None

    def disallow_line(self, url: str) -> str | None:
        """The robots.txt line that keeps our agent off `url` (`Disallow: /cart`), as the
        evidence of a row the test kit could not test; None when robots allows it (or the
        grant lifts it). The longest matching rule of the groups that apply to us wins, as in
        RFC 9309; `*` and a closing `$` are honoured."""
        if self.why_not(url) != "robots.txt disallows it for our agent":
            return None
        robots = self._robots.get((urlsplit(url).hostname or "").lower())
        parts = urlsplit(url)
        target = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
        best: str | None = None
        for rule in getattr(robots, "disallows", None) or []:
            pattern = re.escape(rule).replace(r"\*", ".*")
            if pattern.endswith(r"\$"):
                pattern = pattern[:-2] + "$"
            if re.match(pattern, target) and (best is None or len(rule) > len(best)):
                best = rule
        return f"Disallow: {best}" if best is not None else None


def never_read(url: str, robots: RobotsRule) -> str | None:
    """Why this URL is not read, or None. Private pages ARE read, logged out and read-only
    (read_rules.py, K1); refused paths and robots.txt Disallow are not."""
    if why := read_rules.read_refusal(url, is_private=is_private_path, is_refused=is_refused_path):
        return why
    return robots.why_not(url)


# ─── Loaders (tests pass their own) ───────────────────────────────────────────


def http_loader(user_agent: str) -> Callable[[str], Page]:
    import probe  # the probe's client: our UA, no redirect onto a private or refused path

    client = probe.Client(user_agent)  # pages.py runs its own RateLimiter (read_pages)

    def load(url: str) -> Page:
        r = client.request(url, headers={"Accept": "text/html,application/json,*/*;q=0.8"})
        return Page(url, r.status, r.content_type, r.body, r.url, r.error,
                    retry_after=r.headers.get("retry-after"))  # fmt: skip

    return load


# Requests that read a document or data: what --js / --inject code could use to read more
# pages than the one it was given.
READ_TYPES: Final = frozenset({"document", "fetch", "xhr", "eventsource", "websocket"})


class ChromiumLoader:
    """One headless Chromium; GET only. Every request to a site host obeys never_read
    (private, refused, robots, not an origin), not only the page's own navigation; while
    --js / --inject code runs on a page, and until the next URL, that page may not read
    another site document (fetch, XHR, frame, navigation)."""

    def __init__(
        self,
        user_agent: str,
        *,
        wait_ms: int,
        text: bool,
        js: str | None,
        inject: list[Path] | None = None,
        robots: RobotsRule | None = None,
        viewport: tuple[int, int] | None = None,
        on_base: Callable[[str], str | None] | None = None,
        reveal_lib: Path | None = None,
        on_reload: Callable[[str], str | None] | None = None,
    ) -> None:
        from playwright.sync_api import sync_playwright  # installed by setup.sh

        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(
            headless=True, executable_path=phase.chromium_executable()
        )
        self._context = self._browser.new_context(
            user_agent=user_agent,
            service_workers="block",
            viewport={"width": viewport[0], "height": viewport[1]} if viewport else None,
            # A phone render is a touch screen too, as the test kit's phone run is.
            has_touch=viewport == VIEWPORTS["phone"],
        )
        # A real visitor's navigator.platform, not Linux x86 (sitekit limits.NAV_PLATFORM_*).
        if nav_script := limits.nav_platform_init_script(os.environ):
            self._context.add_init_script(nav_script)
        self._page = self._context.new_page()
        self._scripted = False  # --js / --inject ran on self._page
        self._private_loaded = False  # self._page holds a private page (read-only: K1)
        self.blocked: list[str] = []  # site requests aborted (why + url), for the output
        self._robots = robots or RobotsRule(Path("/nonexistent"), None)
        self._context.route("**/*", self._guard)
        self.wait_ms, self.text, self.js = wait_ms, text, js
        self.inject = list(inject or [])
        # Browser mode (W6-B): counts the origin's `/` an in-page fetch runs in (a render;
        # returns why it was refused, or None), and the origin the current page has loaded.
        self.on_base = on_base
        self._loaded_origin: str | None = None
        # Browser mode reads data as it came (a JSON page load keeps its JSON, not the
        # HTML Chromium wraps it in).
        self.raw_non_html = False
        # Reveal mode (reveal.py): the executor library its clicks are gated by, and what
        # it aborted while revealing (non-GET requests, page navigations).
        self.reveal_lib = reveal_lib
        self.on_reload = on_reload  # logs a reveal's reload (a render); why it is refused
        self._revealing = False
        self._reveal_reload: str | None = None  # the one navigation a reveal may make
        self.non_get: list[dict[str, Any]] = []
        self.navigations: list[str] = []
        # Routing probe (routing.py): a move it makes never loads a document (recorded in
        # `navigations` and aborted); the page's own GETs go through as on any render.
        self._routing = False

    def _block(self, route: Any, why: str) -> None:
        self.blocked.append(f"{why}: {route.request.url[:200]}")
        route.abort("blockedbyclient")

    def _guard(self, route: Any) -> None:
        req = route.request
        if req.method not in ("GET", "HEAD", "OPTIONS"):
            self.non_get.append({"method": req.method, "url": req.url,
                                 "resource_type": req.resource_type})  # fmt: skip
            route.abort("blockedbyclient")
            return
        url = req.url
        main_frame = req.is_navigation_request() and req.frame == self._page.main_frame
        if main_frame and self._routing:
            # A routing probe's move loads nothing: a document it asks for is the evidence.
            self.navigations.append(url)
            route.abort("blockedbyclient")
            return
        if main_frame and self._revealing and url.split("#")[0] != self._reveal_reload:
            # A reveal never leaves the page: a click that navigates is a link.
            self.navigations.append(url)
            route.abort("blockedbyclient")
            return
        if main_frame and (
            why := read_rules.read_refusal(
                url, is_private=is_private_path, is_refused=is_refused_path
            )
        ):
            self._block(route, why)
            return
        if main_frame and self._private_loaded:
            # A private page is read where it loaded: no navigation away from it (no form
            # submit, no login, no register), whatever its code or --js does.
            self._block(route, "navigation from a private page (read-only)")
            return
        if (self._robots.is_site(url) or main_frame) and (why := never_read(url, self._robots)):
            self._block(route, why)
            return
        if (
            self._scripted
            and not self._revealing  # what a revealed panel loads (GET) is the page's own
            and not self._routing
            and self._robots.is_site(url)
            and req.resource_type in READ_TYPES
            and req.frame.page == self._page
        ):
            self._block(route, "requested by --js/--inject code (one page per URL)")
            return
        route.fallback()

    def __call__(self, url: str) -> Page:
        if self._scripted or self._private_loaded:  # a fresh page: nothing the last page's
            self._page.close()  # code started lives on
            self._page = self._context.new_page()
            self._scripted = False
            self._private_loaded = False
        self._loaded_origin = None
        watch = challenge.NavWatch(self._page)
        try:
            resp = self._page.goto(url, wait_until="domcontentloaded", timeout=LOAD_TIMEOUT_MS)
            # A browser check is waited out in this page (challenge.py), never clicked; still
            # one after the wait: this load is blocked (an error line, nothing saved).
            settled = challenge.wait_out(self._page, watch, resp)
            resp = settled.response
            if settled.blocked:
                return Page(url, resp.status if resp is not None else 0, "text/html", b"",
                            self._page.url, f"blocked: {settled.note()}")  # fmt: skip
            if resp is not None and resp.status in phase.page_budget.RATE_LIMIT_STATUSES:
                # The site says slow down: nothing is read or run on this answer.
                return Page(url, resp.status, "text/html", b"", self._page.url,
                            retry_after=resp.headers.get("retry-after"))  # fmt: skip
            if resp is not None and resp.ok:
                self._loaded_origin = browser_mode.origin_of(self._page.url)
            ctype = (resp.headers.get("content-type", "") if resp is not None else "").lower()
            if self.raw_non_html and resp is not None and ctype and "html" not in ctype:
                return Page(url, resp.status, ctype, resp.body(), self._page.url)
            if read_rules.is_private_read(self._page.url, is_private=is_private_path):
                # Logged out, read-only (K1): the form controls frozen and submitting refused
                # before the page settles or any --js / --inject code runs.
                self._private_loaded = True
                self._page.evaluate(read_rules.FREEZE_FORMS_JS)
            self._page.wait_for_timeout(self.wait_ms)
            final = self._page.url
            html = self._page.content()
            page = Page(url, resp.status if resp else 0, "text/html", html.encode("utf-8"), final,
                        challenge=settled.note(), served=_served(resp))  # fmt: skip
            if self.text:
                page.text = page_text(self._page)
            if self.inject or self.js:
                self._scripted = True
            for script in self.inject:
                self._page.add_script_tag(path=str(script))
            if self.js:
                page.js = self._page.evaluate(self.js)
            if self.js and self.reveal_lib is not None and isinstance(page.js, dict):
                page.js["reveal"] = self._reveal()
            return page
        except Exception as e:  # playwright raises its own error types
            return Page(url, 0, "", b"", url, f"chromium: {e}"[:300])

    def route_probe(self, url: str, target: str, how: str) -> dict[str, Any]:
        """routing.py: `url` loaded fresh, then moved to `target` by `how` (push or click)
        in that document, and what the move did; `{"error": ...}` when the page did not
        load (`status` 429/503 for a rate limit)."""
        page = self(url)
        if page.error or page.status in phase.page_budget.RATE_LIMIT_STATUSES or page.status >= 400:
            return {"how": how, "target": target, "status": page.status,
                    "error": page.error or f"{url} answered {page.status}"}  # fmt: skip
        self._scripted = True  # the next URL gets a fresh page
        self._routing = True
        try:
            return routing.run(self._page, target, how, self.navigations)
        except Exception as e:  # playwright raises its own error types
            return {"how": how, "target": target, "error": f"chromium: {e}"[:300]}
        finally:
            self._routing = False

    def _reveal(self) -> dict[str, Any]:
        """Reveal mode on the page just read (reveal.py): its executor library injected,
        each opener clicked through the library's gate and the page read again."""
        assert self.js is not None
        assert self.reveal_lib is not None
        if not self.reveal_lib.is_file():
            return {"enabled": False, "why": f"no executor library at {self.reveal_lib}: run"
                    " build.sh (the kit's lib/executor.js)", "reveals": []}  # fmt: skip
        js = self.js
        if reveal.page_refusal(self._page.url) is None:
            self._page.add_script_tag(path=str(self.reveal_lib))
        self._revealing = True
        try:
            return reveal.run_reveal(
                self._page,
                lambda: self._page.evaluate(js),
                self.non_get,
                self.navigations,
                self._reload_after_reveal,
            )
        finally:
            self._revealing = False

    def _reload_after_reveal(self, url: str) -> bool:
        """Load `url` again after an opener that did not restore the page: a logged render
        (`on_reload`), through every check of `_guard` but the reveal's navigation abort.
        False when it was refused or failed (the page stays as the opener left it)."""
        if self.on_reload is not None and (why := self.on_reload(url)) is not None:
            self.blocked.append(f"reveal reload refused ({why}): {url[:200]}")
            return False
        self._reveal_reload = url.split("#")[0]
        watch = challenge.NavWatch(self._page)
        try:
            resp = self._page.goto(url, wait_until="domcontentloaded", timeout=LOAD_TIMEOUT_MS)
            settled = challenge.wait_out(self._page, watch, resp)  # never clicked
            resp = None if settled.blocked else settled.response
        except Exception as e:  # playwright raises its own error types
            self.blocked.append(f"reveal reload failed ({str(e)[:120]}): {url[:200]}")
            return False
        finally:
            self._reveal_reload = None
        if resp is None or not resp.ok:
            return False
        self._page.wait_for_timeout(self.wait_ms)
        assert self.reveal_lib is not None
        self._page.add_script_tag(path=str(self.reveal_lib))
        return True

    def fetch_data(self, url: str) -> Page:
        """Browser mode (W6-B): `url` read by a same-origin fetch() inside a page that has
        loaded its origin (the origin's `/` is loaded first when the current page is not one
        of it: counted through `on_base`, refused by never_read like any page). A 429/503
        to either comes back as that status (the caller backs off on the Chromium key)."""
        origin = browser_mode.origin_of(url)
        if self._loaded_origin != origin or self._scripted or self._private_loaded:
            base = browser_mode.base_url(url)
            if why := never_read(base, self._robots):
                return Page(url, 0, "", b"", url, f"the page fetch() runs in ({base}): {why}")
            if self.on_base is not None and (refused := self.on_base(base)) is not None:
                return Page(url, 0, "", b"", url, f"the page fetch() runs in: {refused}")
            loaded = self(base)
            if loaded.status in phase.page_budget.RATE_LIMIT_STATUSES:
                return Page(url, loaded.status, "", b"", url, retry_after=loaded.retry_after)
            if loaded.error or self._loaded_origin != origin:
                return Page(url, 0, "", b"", url,
                            loaded.error or f"{base} did not load ({loaded.status})")  # fmt: skip
        got = browser_mode.fetch_in_page(self._page, url)
        if got.error:
            return Page(url, 0, "", b"", url, got.error)
        return Page(url, got.status, got.content_type.lower(), got.body, got.url,
                    retry_after=got.headers.get("retry-after"))  # fmt: skip

    def close(self) -> None:
        self._context.close()
        self._browser.close()
        self._pw.stop()


# ─── The command ──────────────────────────────────────────────────────────────


#: How one URL is read: (the page kind it is counted as, its rate-limit key, the loader,
#: a note for its lines).
Route = tuple[str, str, Callable[[str], Page], str]


def read_pages(
    kind: str,
    urls: list[str],
    *,
    outputs: Path,
    out: Path,
    robots: RobotsRule,
    load: Callable[[str], Page],
    emit: Callable[[str], None] = print,
    limiter: Any = None,
    route: Callable[[str], Route] | None = None,
) -> int:
    """Count, load and save each URL in turn; 3 when a page was refused (the rest are not
    loaded), 4 when an origin is rate_limited (its URLs are skipped, the others still
    load), else 0. `limiter` is the run's page_budget.RateLimiter (phase.rate_limiter by
    default; tests pass one with a fake sleep). A render's rate-limit key is its origin's
    Chromium key (W6-A); `route` (browser mode, W6-B) decides per URL how it is read."""
    out.mkdir(parents=True, exist_ok=True)
    rate = limiter if limiter is not None else phase.rate_limiter(outputs)
    statuses = phase.page_budget.RATE_LIMIT_STATUSES

    def plain(url: str) -> Route:
        key = url if kind == "fetch" else phase.page_budget.chromium_key(url)
        return kind, key, load, ""

    how = route or plain
    stopped_any = False
    sleep: Callable[[float], None] = getattr(rate, "sleep", None) or time.sleep
    not_found_streak: dict[str, int] = {}  # per origin: 404 answers in a row
    for i, url in enumerate(urls):
        why = never_read(url, robots)
        if why:
            emit(f"skip {url}: {why}")
            continue
        url_kind, key, loader, note = how(url)
        if (stop := rate.stopped(key)) is not None:
            emit(f"skip {url}{note}: {phase.page_budget.stopped_why(stop)}")
            stopped_any = True
            continue
        page: Page | None = None
        done: Any = None
        retried = False
        origin = browser_mode.origin_of(url)
        while page is None:
            try:
                done = phase.load(outputs, url_kind, by=f"pages.py {kind}{note}", url=url)
            except phase.LoadRefused as exc:
                emit(f"REFUSED {url}: {exc}")
                if urls[i + 1 :]:
                    emit(f"not loaded: {len(urls) - i - 1} more URL(s)")
                return 3
            got = loader(url)
            if got.error is None and got.status in statuses:
                decision = rate.refused(key, got.status, got.retry_after)
                if decision.retry:
                    emit(f"rate-limited {url}{note}: {decision.why}; trying again")
                    continue
                emit(f"RATE_LIMITED {url}{note}: {decision.why}")
                stopped_any = True
                break
            # One more try after a wait, never more (problem 18): a load that broke in
            # transit, or a 404 in the middle of a burst of them from this origin.
            why_retry = (
                f"{got.error} (in transit)"
                if got.error is not None and TRANSIENT_LOAD_ERROR.search(got.error)
                else f"404 after {not_found_streak.get(origin, 0)} in a row from {origin}"
                if got.error is None
                and got.status == 404
                and not_found_streak.get(origin, 0) >= NOT_FOUND_BURST
                else None
            )
            if why_retry is not None and not retried:
                retried = True
                emit(f"retry {url}{note}: {why_retry}; waiting {TRANSIENT_RETRY_WAIT_S:g} s"
                     " and trying once more")  # fmt: skip
                sleep(TRANSIENT_RETRY_WAIT_S)
                continue
            if got.error is None:
                not_found_streak[origin] = (
                    not_found_streak.get(origin, 0) + 1 if got.status == 404 else 0
                )
            rate.ok(key)
            page = got
        owner: Any = getattr(loader, "__self__", loader)  # a bound fetch_data: its loader
        blocked: list[str] = getattr(owner, "blocked", [])
        if blocked:
            emit(f"blocked {len(blocked)} site request(s) on {url}: {blocked[0]}")
            blocked.clear()
        if page is None:
            continue
        if page.error:
            emit(f"error {url}: {page.error}")
            continue
        if page.final_url != url and (why := never_read(page.final_url, robots)):
            emit(f"skip {url}: redirected to {page.final_url}, {why} (not saved)")
            continue
        name = _slug(page.final_url or url)
        ext = ".html" if kind == "render" else _ext(page.ctype)
        if kind == "fetch" and url_kind == "render" and "html" in page.ctype:
            ext = ".html"
        (out / f"{name}{ext}").write_bytes(page.body)
        extra = ""
        if page.text is not None:
            (out / f"{name}.txt").write_text(page.text, encoding="utf-8")
            extra += f" +{name}.txt"
        if page.js is not None:
            (out / f"{name}.json").write_text(
                json.dumps(page.js, ensure_ascii=False), encoding="utf-8"
            )
            extra += f" +{name}.json"
        tag = (
            ""
            if done is None or done.phase is None
            else " " + phase.page_budget.pages_tag(done.phase, done.in_phase)
        )
        emit(
            f"{page.status} {len(page.body)}B {page.ctype or '-'} -> {out / (name + ext)}{extra}{tag}"
            + note
            + payment_note(page)
            + (f" ({page.challenge})" if page.challenge else "")
        )
    return 4 if stopped_any else 0


def browser_fetch(
    urls: list[str],
    modes: set[str],
    *,
    outputs: Path,
    out: Path,
    robots: RobotsRule,
    ua: str,
    wait_ms: int = DEFAULT_WAIT_MS,
    emit: Callable[[str], None] = print,
    limiter: Any = None,
) -> int:
    """`fetch` when some URLs' origins are in browser mode (W6-B): those go through Chromium
    (an HTML page a page load counted as a render; data an in-page fetch counted as a fetch,
    its origin's `/` a render the first time), all under the origin's Chromium key; the
    others are plain GETs as before."""

    def count_base(base: str) -> str | None:
        try:
            phase.load(outputs, "render", by="pages.py fetch (browser mode: the page fetch() runs in)",
                       url=base)  # fmt: skip
        except phase.LoadRefused as exc:
            return str(exc)
        return None

    try:
        browser = ChromiumLoader(ua, wait_ms=wait_ms, text=False, js=None, robots=robots,
                                 on_base=count_base)  # fmt: skip
    except Exception as e:  # missing playwright or browser: plain HTTP is refused anyway
        emit(f"pages.py: Chromium unavailable ({str(e)[:160]}); browser-mode URLs not read")
        return 2
    browser.raw_non_html = True
    http = http_loader(ua)
    chromium_key = phase.page_budget.chromium_key

    def route(url: str) -> Route:
        if url not in modes:
            return "fetch", url, http, ""
        if browser_mode.is_data_url(url):
            return "fetch", chromium_key(url), browser.fetch_data, " (browser mode)"
        return "render", chromium_key(url), browser, " (browser mode)"

    try:
        return read_pages("fetch", urls, outputs=outputs, out=out, robots=robots, load=http,
                          emit=emit, limiter=limiter, route=route)  # fmt: skip
    finally:
        browser.close()


def _probe_line(row: dict[str, Any]) -> str:
    """One routing probe, in a few words."""
    if "error" in row:
        return str(row["error"])
    if row["how"] == "click" and not row.get("link"):
        return "no link to it"
    seen = ("in_app", "document_request", "url_matched", "content_changed")
    return ", ".join(k for k in seen if row.get(k)) or "nothing changed"


def probe_routing(
    urls: list[str],
    *,
    outputs: Path,
    robots: RobotsRule,
    ua: str,
    wait_ms: int = DEFAULT_WAIT_MS,
    viewport: tuple[int, int] | None = None,
    emit: Callable[[str], None] = print,
) -> int:
    """`routing FROM TARGET...` (routing.py): every load counted (`phase.load`, a render)
    before it is made, the probes and their verdict written to `checks/routing.json`.
    2 on a bad call or no Chromium, 3 when a load was refused, 4 on a rate limit, else 0."""
    if len(urls) < 2:
        emit("pages.py routing: give the page to start from and 1 to 3 target pages")
        return 2
    from_url, targets = urls[0], urls[1 : 1 + routing.TARGETS_MAX]
    origin = browser_mode.origin_of(from_url)
    paths: list[str] = []
    for url in [from_url, *targets]:
        why = never_read(url, robots)
        if why is None and is_private_path(urlsplit(url).path):
            why = "a private page (the probe moves only between public pages)"
        if why is None and browser_mode.origin_of(url) != origin:
            why = "not on the starting page's origin"
        if why:
            emit(f"skip {url}: {why}")
            if url == from_url:
                return 2
            continue
        if url != from_url:
            parts = urlsplit(url)
            paths.append(parts.path + (f"?{parts.query}" if parts.query else ""))
    if not paths:
        emit("pages.py routing: no target to probe")
        return 2
    try:
        browser = ChromiumLoader(ua, wait_ms=wait_ms, text=False, js=None, robots=robots,
                                 viewport=viewport)  # fmt: skip
    except Exception as e:  # missing playwright or browser
        emit(f"pages.py: Chromium unavailable ({str(e)[:160]}); run setup.sh")
        return 2
    code = 0

    def load_and_move(url: str, target: str, how: str) -> dict[str, Any] | None:
        nonlocal code
        try:
            phase.load(outputs, "render", by=f"pages.py routing ({how})", url=url)
        except phase.LoadRefused as exc:
            emit(f"REFUSED {url}: {exc}")
            code = 3
            return None
        row = browser.route_probe(url, target, how)
        if row.get("status") in phase.page_budget.RATE_LIMIT_STATUSES:
            emit(f"RATE_LIMITED {url}: answered {row['status']}; probe stopped")
            code = 4
            return None
        emit(f"{how} {target}: {_probe_line(row)}")
        return row

    try:
        rows = routing.probe(from_url, paths, load_and_move)
    finally:
        browser.close()
    verdict = routing.decide(rows)
    doc = {
        "from": from_url,
        "probed_at": phase.now_iso(),
        "targets": paths,
        **verdict,
        "probes": rows,
    }
    out = outputs / routing.ROUTING_FILE
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    emit(f"router: {verdict['router']} -> {out}")
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pages.py", description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("command", choices=("fetch", "render", "routing", "status"))
    parser.add_argument("urls", nargs="*")
    parser.add_argument("--out", help="where the files go (default $VQ_WORK/pages)")
    parser.add_argument(
        "--origin", help="for relative URLs (default: discovery.json's first origin)"
    )
    parser.add_argument(
        "--outputs", help="bundle dir (default $VQ_OUTPUTS or /mnt/session/outputs)"
    )
    parser.add_argument("--work", help="scratch dir (default $VQ_WORK or ~/vq-work)")
    parser.add_argument("--text", action="store_true", help="render: also save the visible text")
    parser.add_argument(
        "--js", help="render: a file with a read-only `() => {...}` to run per page"
    )
    parser.add_argument(
        "--inject",
        action="append",
        default=[],
        help="render: a local script to add to each page before --js (repeatable)",
    )
    parser.add_argument("--wait-ms", type=int, default=DEFAULT_WAIT_MS, help="render: settle time")
    parser.add_argument(
        "--reveal",
        action="store_true",
        help="render --js: also open each opener (drawers, accordions, tabs) once and read"
        " the page again (reveal.py; off until the kit's executor gates clicks)",
    )
    parser.add_argument(
        "--viewport",
        choices=sorted(VIEWPORTS),
        help="render: the window size (desktop 1280x800, phone 390x844); default Chromium's",
    )
    args = parser.parse_args(argv)

    outputs = phase.outputs_dir(args.outputs)
    strict = phase.session_outputs() is not None  # in a session: no robots copy, no read
    if args.command == "status":
        print("\n".join(phase.pages_line(outputs, p) for p in phase.PHASES))
        return 0
    if not args.urls:
        parser.error("give at least one URL")
    if len(args.urls) > URLS_PER_CALL_MAX:
        parser.error(f"at most {URLS_PER_CALL_MAX} URLs per call (samples, never crawls)")
    work = Path(args.work or os.environ.get("VQ_WORK") or DEFAULT_WORK)
    origins = site_origins(outputs)
    if strict and not origins:
        origins = site_origins(phase.counting_outputs(outputs))
    if args.origin:
        origins = [args.origin, *[o for o in origins if o != args.origin]]
    origin = origins[0] if origins else None
    urls: list[str] = []
    for u in args.urls:
        if not urlsplit(u).scheme:
            if not origin:
                parser.error(f"{u} is relative and no origin is known (--origin)")
            u = urljoin(origin, u)
        urls.append(u)
    js = Path(args.js).read_text(encoding="utf-8") if args.js else None
    inject = [Path(f) for f in args.inject]
    if missing := [str(f) for f in inject if not f.is_file()]:
        parser.error(f"--inject: no such file: {', '.join(missing)}")
    ua = limits.DISCOVERY_USER_AGENT
    out = Path(args.out) if args.out else work / "pages"
    robots = RobotsRule(work, origins, strict=strict)
    if args.command == "fetch":
        modes = {u for u in urls if phase.in_browser_mode(outputs, u) is not None}
        if not modes:
            return read_pages(
                "fetch", urls, outputs=outputs, out=out, robots=robots, load=http_loader(ua)
            )
        return browser_fetch(urls, modes, outputs=outputs, out=out, robots=robots, ua=ua,
                             wait_ms=args.wait_ms)  # fmt: skip

    def count_reload(page_url: str) -> str | None:
        try:
            phase.load(outputs, "render", by="pages.py render (reveal: reload after an opener)",
                       url=page_url)  # fmt: skip
        except phase.LoadRefused as exc:
            return str(exc)
        return None

    if args.command == "routing":
        return probe_routing(urls, outputs=outputs, robots=robots, ua=ua, wait_ms=args.wait_ms,
                             viewport=VIEWPORTS[args.viewport] if args.viewport else None)  # fmt: skip

    try:
        browser = ChromiumLoader(
            ua,
            wait_ms=args.wait_ms,
            text=args.text,
            js=js,
            inject=inject,
            robots=robots,
            viewport=VIEWPORTS[args.viewport] if args.viewport else None,
            reveal_lib=reveal_lib() if args.reveal else None,
            on_reload=count_reload,
        )
    except Exception as e:  # missing playwright or browser
        print(f"pages.py: Chromium unavailable ({str(e)[:160]}); run setup.sh", file=sys.stderr)
        return 2
    try:
        return read_pages("render", urls, outputs=outputs, out=out, robots=robots, load=browser)
    finally:
        browser.close()


if __name__ == "__main__":
    sys.exit(main())
