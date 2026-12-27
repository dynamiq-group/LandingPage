"""Browser mode: reading an origin whose plain HTTP is refused, through Chromium (DECISIONS W6-B).

Inside the sandbox some fronts (Shopify's Cloudflare, 2026-10-18) answer every NON-browser
request with 429 while Chromium gets 200. probe.py records such an origin at P1 in
`checks/browser-mode.json` (phase.py `set_browser_mode`: plain HTTP refused with 429/503, or
a 401/403 block, while Chromium read `/`). From then on every READ of that origin goes through Chromium, never plain HTTP:

- an HTML page is a page load (one Chromium navigation: a counted `render`);
- JSON, XML, text, a sitemap or a PDF (`is_data_url`), and any non-GET protocol
  probe, is a same-origin `fetch()` evaluated inside a page that has loaded the site, so the
  site's cookies and challenge state apply (`fetch_in_page`; a counted `fetch`; the page it
  runs in is a counted `render` of the origin's `/` the first time).

Each load still goes through its wrapper (counted, paced, robots / private / refused rules)
and the run's RateLimiter under the origin's Chromium key (page_budget.chromium_key: a plain
stop never stops it); a 429/503 is waited for and retried there, and an origin Chromium keeps
refusing is stopped as rate_limited as before. There is no ceiling (CURRENT RULES 20).

Standard library only (the callers bring Playwright): pages.py, probe.py and the test kit's
check_facts.py share these pieces.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass, field
from typing import Any, Final
from urllib.parse import urlsplit

#: Path endings read with an in-page fetch() (data, not a page to render).
DATA_SUFFIXES: Final = (
    ".json", ".xml", ".txt", ".rss", ".atom", ".csv", ".pdf", ".md", ".gz", ".webmanifest",
    ".jsonl", ".ics", ".yaml", ".yml",
)  # fmt: skip
#: Path segments that answer data whatever their ending (WordPress's REST API, MCP / UCP).
DATA_SEGMENTS: Final = ("/wp-json", "/.well-known/", "/api/")
#: The most of one in-page fetch's body kept (bytes); more is cut and marked truncated.
FETCH_MAX_BYTES: Final = 15 * 1024 * 1024

#: The in-page fetch: [url, method, headers, body (text or null), max bytes] -> {status, url,
#: headers, body (base64), truncated} or {error}. Same origin, credentials included.
IN_PAGE_FETCH_JS: Final = r"""async ([u, method, headers, body, max]) => {
  try {
    const r = await fetch(u, { method, headers: headers || {}, body: body === null ? undefined : body,
                               credentials: "include", redirect: "follow", cache: "no-store" });
    let buf = new Uint8Array(await r.arrayBuffer());
    const truncated = buf.length > max;
    if (truncated) buf = buf.subarray(0, max);
    let s = "";
    for (let i = 0; i < buf.length; i += 0x8000) s += String.fromCharCode.apply(null, buf.subarray(i, i + 0x8000));
    const h = {};
    r.headers.forEach((v, k) => { h[k.toLowerCase()] = v; });
    return { status: r.status, url: r.url, headers: h, body: btoa(s), truncated };
  } catch (e) {
    return { error: String(e && e.message || e).slice(0, 300) };
  }
}"""


def origin_of(url: str) -> str:
    parts = urlsplit(url)
    return f"{parts.scheme.lower()}://{parts.netloc.lower()}"


def base_url(url: str) -> str:
    """The page an in-page fetch of `url` runs in: its origin's `/`."""
    return origin_of(url) + "/"


def is_data_url(url: str, *, accept: str | None = None, method: str = "GET") -> bool:
    """Whether `url` is read with an in-page fetch() (data) rather than a page load (HTML):
    any non-GET, a data path ending or segment, or an Accept that does not ask for HTML."""
    if method.upper() not in ("GET", "HEAD"):
        return True
    path = (urlsplit(url).path or "/").lower()
    if path.endswith(DATA_SUFFIXES) or any(seg in path for seg in DATA_SEGMENTS):
        return True
    if accept is not None:
        low = accept.lower()
        return "text/html" not in low and "*/*" not in low.split(",")[0]
    return False


@dataclass
class Fetched:
    """One in-page fetch's answer (status 0 with `error` when none came)."""

    url: str
    status: int
    headers: dict[str, str] = field(default_factory=dict[str, str])
    body: bytes = b""
    truncated: bool = False
    error: str | None = None

    @property
    def content_type(self) -> str:
        return self.headers.get("content-type", "")


def fetch_in_page(
    page: Any,
    url: str,
    *,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    data: bytes | None = None,
    max_bytes: int = FETCH_MAX_BYTES,
) -> Fetched:
    """`fetch(url)` evaluated in `page` (a Playwright page that has loaded `url`'s origin)."""
    # The browser sets its own User-Agent; a forbidden header would make fetch() throw.
    hdrs = {k: v for k, v in (headers or {}).items() if k.lower() not in ("user-agent", "host")}
    body = data.decode("utf-8", errors="replace") if data is not None else None
    try:
        got = page.evaluate(IN_PAGE_FETCH_JS, [url, method.upper(), hdrs, body, max_bytes])
    except Exception as e:  # playwright raises its own error types
        return Fetched(url, 0, error=f"chromium fetch: {e}"[:300])
    if not isinstance(got, dict) or "error" in got:
        why = got.get("error") if isinstance(got, dict) else "no answer"  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
        return Fetched(url, 0, error=f"chromium fetch: {why}"[:300])
    raw: dict[str, Any] = got  # pyright: ignore[reportUnknownVariableType]
    try:
        payload = base64.b64decode(str(raw.get("body") or ""))
    except ValueError:
        payload = b""
    # btoa() of a binary string: each char is one byte (latin-1).
    return Fetched(
        str(raw.get("url") or url),
        int(raw.get("status") or 0),
        {str(k): str(v) for k, v in (raw.get("headers") or {}).items()},
        payload,
        bool(raw.get("truncated")),
    )
