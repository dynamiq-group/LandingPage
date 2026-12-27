"""P6 routing probe: how a page move goes on this site, measured, never guessed.

    python3 pages.py routing FROM TARGET [TARGET [TARGET]]

FROM is a page with links (the home page); each TARGET a page-map candidate on the same
origin. For each target, FROM is loaded fresh (one counted render) and the page is moved
to the target inside that document, two ways:

- **push:** `history.pushState` to the target and a `popstate` event, as the executor's
  `history_push` router does;
- **click:** FROM loaded again (only when it shows a visible link to exactly the target)
  and that link pressed, as a visitor would.

After each move (SETTLE_MS) the probe reads: did the URL become the target, did this
document stay (a marker set on `window` before the move is still there, and no document
was requested), and did the main content change. All three is a move in the page
(`in_app`). A document the move requests is recorded and aborted: nothing more is loaded.
Each load also reads whether Next's router (`next.router.push`) or React Router's data
router (`__reactRouterDataRouter.navigate`) is on the page.

`checks/routing.json` keeps every probe and the router they point to (`decide`):
`next` or `react_router` when that router is on the page, `history_push` when the push
moved the page in place for every target, else `full_load`; `null` when nothing could be
probed. The adapter author sets `navigation.router` from it; validate_bundle.py warns when
adapter.json reloads (`full_load`) where the probe found routing in the page.

Pages pass pages.py's guard as on any render: GET only, never a private, refused or
robots-disallowed page, the site's own origins only.
"""

from __future__ import annotations

import secrets
from collections.abc import Callable, Sequence
from typing import Any, Final

#: The most targets one probe moves to.
TARGETS_MAX: Final = 3
#: How long a move has to show (and the most a probe waits after one).
SETTLE_MS: Final = 2_500
POLL_MS: Final = 100
#: The main content compared before and after a move (characters).
TEXT_CHARS: Final = 4_000
#: Where the result goes, under the bundle directory.
ROUTING_FILE: Final = "checks/routing.json"
#: The routers the executor knows by a global, and the global it calls.
ROUTER_GLOBALS: Final = {"next": "next.router", "react_router": "__reactRouterDataRouter"}

_LINK_JS: Final = r"""
  const linkTo = (target) => {
    const want = new URL(target, location.href);
    for (const a of document.querySelectorAll("a[href]")) {
      if (a.hasAttribute("download") || !/^(?:_self)?$/i.test(a.getAttribute("target") || "")) continue;
      let to;
      try { to = new URL(a.getAttribute("href"), document.baseURI); } catch { continue; }
      if (to.origin !== want.origin || to.pathname !== want.pathname || to.search !== want.search) continue;
      const r = a.getBoundingClientRect();
      const cs = getComputedStyle(a);
      if (r.width > 0 && r.height > 0 && cs.visibility !== "hidden" && cs.display !== "none") return a;
    }
    return null;
  };
"""

_READ_JS: Final = r"""
  const read = () => {
    const main = document.querySelector("main, [role=main]") || document.body;
    const get = (path) => path.split(".").reduce((o, k) => (o == null ? undefined : o[k]), window);
    return {
      path: location.pathname + location.search,
      text: String((main && main.innerText) || "").replace(/\s+/g, " ").trim().slice(0, TEXT_CHARS),
      title: document.title,
      marker: window.__vqRoutingMarker || null,
      next_router: typeof get("next.router.push") === "function",
      react_router: typeof get("__reactRouterDataRouter.navigate") === "function",
    };
  };
""".replace("TEXT_CHARS", str(TEXT_CHARS))

#: Before a move: set the marker, read the page, and say whether a link to the target shows.
BEFORE_JS: Final = (
    "([target, marker]) => {"
    + _LINK_JS
    + _READ_JS
    + "window.__vqRoutingMarker = marker; return { ...read(), link: !!linkTo(target) }; }"
)
AFTER_JS: Final = "() => {" + _READ_JS + "return read(); }"
PUSH_JS: Final = (
    "(target) => { history.pushState(history.state, '', target);"
    " window.dispatchEvent(new PopStateEvent('popstate', { state: history.state })); return true; }"
)
CLICK_JS: Final = (
    "(target) => {"
    + _LINK_JS
    + "const a = linkTo(target); if (!a) return false; a.click(); return true; }"
)


def run(page: Any, target: str, how: str, navigations: list[str]) -> dict[str, Any]:
    """Move the loaded `page` (a Playwright page) to `target` (a same-origin path) by `how`
    (`push` or `click`) and measure it; `navigations` collects the document requests the
    loader aborted meanwhile (cleared here first)."""
    navigations.clear()
    marker = secrets.token_hex(8)
    before: dict[str, Any] = page.evaluate(BEFORE_JS, [target, marker])
    row: dict[str, Any] = {
        "how": how,
        "target": target,
        "next_router": bool(before.get("next_router")),
        "react_router": bool(before.get("react_router")),
        # FROM shows a visible link to exactly the target (the click is tried only then).
        "link": bool(before.get("link")),
    }
    if how == "click" and not row["link"]:
        return row
    moved = page.evaluate(PUSH_JS if how == "push" else CLICK_JS, target)
    if not moved:
        return row | {"error": "the move did not start"}
    waited = 0
    while waited < SETTLE_MS and not navigations:
        page.wait_for_timeout(POLL_MS)
        waited += POLL_MS
    after: dict[str, Any] | None
    try:
        after = page.evaluate(AFTER_JS)
    except Exception:  # the document went (an error page after the aborted request)
        after = None
    return row | measure(before, after, target, document_request=bool(navigations))


def measure(
    before: dict[str, Any], after: dict[str, Any] | None, target: str, *, document_request: bool
) -> dict[str, Any]:
    """What one move did: the URL is the target, this document stayed, the content changed;
    all three (and no document requested) is `in_app`."""
    kept = (
        after is not None and after.get("marker") == before.get("marker") and not document_request
    )
    url_matched = after is not None and after.get("path") == target
    changed = after is not None and (
        after.get("text") != before.get("text") or after.get("title") != before.get("title")
    )
    return {
        "document_request": document_request,
        "kept_document": kept,
        "url_matched": url_matched,
        "content_changed": changed,
        "in_app": kept and url_matched and changed,
    }


def decide(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """The router the probes point to, and the evidence it rests on (module docstring)."""
    probed = [r for r in rows if "error" not in r]
    pushes = [r for r in probed if r["how"] == "push"]
    clicks = [r for r in probed if r["how"] == "click" and r.get("link")]
    next_router = any(r.get("next_router") for r in probed)
    react_router = any(r.get("react_router") for r in probed)
    push_works = bool(pushes) and all(r.get("in_app") for r in pushes)
    router: str | None
    if not probed:
        router = None
    elif next_router:
        router = "next"
    elif react_router:
        router = "react_router"
    elif push_works:
        router = "history_push"
    else:
        router = "full_load"
    out: dict[str, Any] = {
        "next_router": next_router,
        "react_router": react_router,
        "push_works": push_works,
        "click_in_app": any(r.get("in_app") for r in clicks),
        "click_reloads": any(r.get("document_request") for r in clicks),
        "router": router,
        "in_app_routing": router not in (None, "full_load"),
    }
    if router in ROUTER_GLOBALS:
        out["router_global"] = ROUTER_GLOBALS[router]
    return out


def probe(
    from_url: str,
    targets: Sequence[str],
    load_and_move: Callable[[str, str, str], dict[str, Any] | None],
) -> list[dict[str, Any]]:
    """Every probe for `targets`: `load_and_move(from_url, target, how)` loads FROM fresh
    and moves (None: no more loads may be made). The click is tried only where FROM showed
    a link to the target on the push's load."""
    rows: list[dict[str, Any]] = []
    for target in targets[:TARGETS_MAX]:
        push = load_and_move(from_url, target, "push")
        if push is None:
            break
        rows.append(push)
        if "error" in push or not push.get("link"):
            continue
        click = load_and_move(from_url, target, "click")
        if click is None:
            break
        rows.append(click)
    return rows
