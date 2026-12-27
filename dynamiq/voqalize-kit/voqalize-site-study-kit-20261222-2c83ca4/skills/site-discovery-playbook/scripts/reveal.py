"""P3 reveal mode: open what a visitor opens (a drawer, an accordion, a tab) and look again.

    python3 pages.py render URL... --js inspect-components.js --reveal

Some components exist only once their opener is clicked (a "Filters" button that builds its
panel on click). After the inspector has read the page as it loaded, reveal mode clicks each
OPENER once, reads the page again with the same inspector, and closes it:

- **Candidates, by structure:** `aria-expanded="false"` (with `aria-controls` or a sibling
  panel), a closed `<details>`'s `<summary>`, `role="tab"` with `aria-selected="false"`, an
  `aria-haspopup` menu button; a button whose words read as a filter, sort or section opener
  (the lexicon only adds candidates of that shape: a button, never a link or a submit); a
  role-less opener (a div or span with no role and no link, button or field inside) that
  names a hidden element by aria-controls / data-target, or whose words read as an opener
  and which takes a click (onclick, tabindex, its own pointer cursor).
- **Never clicked:** a link that changes the path, a submit (or a button in a POST form
  without `type=button`), anything inside a consent banner, anything sitekit's NEVER list
  signals (`refused.never_signals`: commit, payment, account, consent, opt-in words, a CMP
  banner, a refused or private path) or an add-to-cart, quantity or cart-clear control. The
  same judgement runs on every control a strategy clicks (a summary, a role=button part,
  the other control of the panel), not only on the candidate; and every click goes
  through the executor's own gate first (`actRefusal(el, run, {kind:
  "click"})`, the kit's built executor library, injected into the page).
- **Off until the gate exists:** without the executor's `actRefusal` (the kit's pinned
  snippet does not carry it yet), reveal mode does nothing and says so; the page is read as
  it loaded. Never on a private, cart, checkout or payment page.
- **Every non-GET is aborted** (pages.py's Chromium sends GET only) and recorded. A request
  the page sends on its own (a beacon ping, a third-party host, or a method + path it sent
  idle before the first click) is background; any other same-origin non-GET marks the
  opener `reveal_refused` (method and path) and nothing reaches the site.
- **Retry other strategies** when a click shows nothing: the opener's own `<summary>`, its
  `role=button` part, then the control that names the same `aria-controls` panel.
- **Close** by Escape, else the same control; verify the restore against the state before
  the opening click (aria state, details shut, panel hidden, URL unchanged), and reload the
  page when it is not restored (a logged load through the loader's checks); the remaining
  openers are found again on the fresh page. When that reload is refused, reveal mode
  stops on the page. A click that navigates is
  undone (back) and reported as a link.

Bounds (a plan, never a page count): at most REVEALS_MAX openers per page, SETTLE_MS after a
click, REVEAL_SECONDS_MAX per page. Each reveal is part of the page's one render.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from typing import Any, Final
from urllib.parse import urlsplit

try:
    from sitekit import refused
except ImportError:  # pragma: no cover - exercised only in a sandbox without setup
    raise SystemExit("reveal.py: sitekit is not installed; run scripts/setup.sh first") from None

REVEALS_MAX: Final = 12
SETTLE_MS: Final = 1_500
BASELINE_MS: Final = 800
REVEAL_SECONDS_MAX: Final = 60.0
#: The executor library's global (the kit's lib/executor.js) and the gate it must expose.
EXECUTOR_GLOBAL: Final = "voqalizeExecutor"
GATE: Final = "actRefusal"
#: A run the executor's gate is asked about: a LOOK click of discovery's own.
GATE_RUN: Final = {"template": "custom", "action_class": "look", "purpose": "reveal"}
#: Words that make a plain button an opener candidate (ranking only; structure decides).
OPENER_WORDS: Final = (
    r"^(?:more )?filters?$|^filter(?: and| &) sort$|^refine|^sort(?: by)?\b|^size (?:chart|guide)$"
    r"|^specifications?$|^details$|^description$|^ingredients$|^delivery\b|^faqs?$|^show more$"
)

#: What reveal mode judges before a click (`never_reason`), for a candidate and for each
#: other target a strategy clicks (its summary, its role=button part, the other control of
#: the same panel): its words, tag, role, type, link, form and consent banner.
_FACTS_JS: Final = r"""
  const targetId = (el) => (el.getAttribute("aria-controls") || el.getAttribute("data-target") || el.getAttribute("data-bs-target") || "").trim().replace(/^#/, "");
  const facts = (el) => {
    const form = el.closest("form");
    const a = el.closest("a[href]");
    let path = null;
    if (a) {
      try {
        const u = new URL(a.getAttribute("href"), location.href);
        path = u.origin === location.origin ? u.pathname + u.search : u.href;
      } catch {
        path = null;
      }
    }
    return {
      label: String((el.getAttribute("aria-label") || el.innerText || el.textContent || "")).replace(/\s+/g, " ").trim().slice(0, 120),
      tag: el.tagName.toLowerCase(),
      role: el.getAttribute("role"),
      type: (el.getAttribute("type") || "").toLowerCase(),
      href: path,
      changes_path: !!(a && path && path.split("?")[0] !== location.pathname),
      form_method: form ? (form.getAttribute("method") || "get").toLowerCase() : null,
      form_action: form ? form.getAttribute("action") : null,
      controls: el.getAttribute("aria-controls"),
      inside_cmp: !!el.closest("[id*=cookie i], [id*=consent i], [class*=cookie i], [class*=consent i], [id^=onetrust], [id*=didomi i], [id*=usercentrics i]"),
    };
  };
"""

CANDIDATES_JS: Final = (
    r"""(words) => {"""
    + _FACTS_JS
    + r"""
  const shown = (el) => {
    if (!el || !el.getBoundingClientRect) return false;
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && cs.visibility !== "hidden" && cs.display !== "none";
  };
  const text = (el) => String((el.getAttribute("aria-label") || el.innerText || el.textContent || "")).replace(/\s+/g, " ").trim().slice(0, 120);
  const re = new RegExp(words, "i");
  const out = [];
  const seen = new Set();
  const add = (el, how) => {
    if (!el || seen.has(el) || !shown(el) || el.closest("#voqalize-site, [data-voqalize]")) return;
    seen.add(el);
    out.push({ i: out.length, how, ...facts(el), label: text(el) });
    (window.__vqReveal ||= []).push(el);
  };
  window.__vqReveal = [];
  for (const el of document.querySelectorAll('[aria-expanded="false"]')) {
    const panel = el.getAttribute("aria-controls") && document.getElementById(el.getAttribute("aria-controls"));
    if (panel || el.nextElementSibling) add(el, "aria_expanded");
  }
  for (const d of document.querySelectorAll("details:not([open]) > summary")) add(d, "details");
  for (const t of document.querySelectorAll('[role="tab"][aria-selected="false"]')) add(t, "tab");
  for (const m of document.querySelectorAll('button[aria-haspopup="true"], button[aria-haspopup="menu"], [role="button"][aria-haspopup]')) add(m, "menu");
  for (const b of document.querySelectorAll('button, [role="button"]')) {
    if (re.test(text(b))) add(b, "words");
  }
  // A role-less opener (a div or span the theme's script makes clickable): one that names a
  // hidden element it shows, or whose words read as an opener and which takes a click (a
  // click handler attribute, a tabindex, its own pointer cursor).
  const pointer = (el) => getComputedStyle(el).cursor === "pointer" && !(el.parentElement && getComputedStyle(el.parentElement).cursor === "pointer");
  for (const el of document.body.getElementsByTagName("*")) {
    if (el.matches("a[href], button, input, select, textarea, summary, label, [role], svg *") || el.closest("a[href], button, label, summary")) continue;
    if (el.querySelector("a[href], button, input, select, textarea")) continue;
    const t = text(el);
    if (!t || t.length > 60) continue;
    const target = document.getElementById(targetId(el));
    if (target && !shown(target)) add(el, "roleless");
    else if (re.test(t) && (el.hasAttribute("onclick") || el.hasAttribute("tabindex") || pointer(el))) add(el, "roleless");
  }
  return out;
}"""
)

#: Strategy `s`'s target for candidate `i` (the candidate, its summary, its role=button
#: part, the other control of the same panel), held for CLICK_JS, with its facts; null
#: when the strategy has none.
TARGET_JS: Final = (
    r"""([i, s]) => {"""
    + _FACTS_JS
    + r"""
  const el = (window.__vqReveal || [])[i];
  if (!el || !el.isConnected) return { error: "gone" };
  const id = el.getAttribute("aria-controls");
  const targets = [
    el,
    el.tagName === "DETAILS" ? el.querySelector(":scope > summary") : el.querySelector("summary"),
    el.matches('[role="button"]') ? null : el.querySelector('[role="button"]'),
    id ? [...document.querySelectorAll(`[aria-controls="${CSS.escape(id)}"]`)].find((x) => x !== el) : null,
  ];
  const target = targets[s];
  if (!target) return null;
  window.__vqTarget = target;
  return facts(target);
}"""
)

#: Click the held target through the executor's gate. `snap`: the opening click records
#: candidate `i`'s state before it (what OPENED_JS and RESTORED_JS compare against); the
#: closing click must not overwrite it.
CLICK_JS: Final = r"""([i, gate, run, snap]) => {
  const el = (window.__vqReveal || [])[i];
  const target = window.__vqTarget;
  if (!el || !target || !target.isConnected) return { error: "gone" };
  const why = window.voqalizeExecutor[gate](target, run, { kind: "click" });
  if (why) return { refused: String(why) };
  if (snap) {
    const id = el.getAttribute("aria-controls") || (el.getAttribute("data-target") || el.getAttribute("data-bs-target") || "").trim().replace(/^#/, "");
    const panel = id ? document.getElementById(id) : null;
    window.__vqBefore = {
      expanded: el.getAttribute("aria-expanded"),
      selected: el.getAttribute("aria-selected"),
      open: el.parentElement && el.parentElement.tagName === "DETAILS" ? el.parentElement.open : null,
      panelShown: panel ? !!(panel.offsetWidth || panel.offsetHeight) : null,
      nodes: document.getElementsByTagName("*").length,
    };
  }
  target.click();
  return { clicked: true };
}"""

#: Whether candidate `i` opened something after its click.
OPENED_JS: Final = r"""(i) => {
  const el = (window.__vqReveal || [])[i];
  const b = window.__vqBefore || {};
  if (!el) return false;
  if (!el.isConnected) return true; // it replaced itself with what it opens
  const id = el.getAttribute("aria-controls") || (el.getAttribute("data-target") || el.getAttribute("data-bs-target") || "").trim().replace(/^#/, "");
  const panel = id ? document.getElementById(id) : null;
  if (b.expanded === "false" && el.getAttribute("aria-expanded") === "true") return true;
  if (b.selected === "false" && el.getAttribute("aria-selected") === "true") return true;
  if (b.open === false && el.parentElement && el.parentElement.open) return true;
  if (b.panelShown === false && panel && (panel.offsetWidth || panel.offsetHeight)) return true;
  return document.getElementsByTagName("*").length > (b.nodes || 0) + 3;
}"""

#: Whether candidate `i` is shut again (its state as before the click).
RESTORED_JS: Final = r"""(i) => {
  const el = (window.__vqReveal || [])[i];
  const b = window.__vqBefore || {};
  if (!el || !el.isConnected) return false;
  if (b.expanded === "false" && el.getAttribute("aria-expanded") !== "false") return false;
  if (b.selected === "false" && el.getAttribute("aria-selected") !== "false") return false;
  if (b.open === false && el.parentElement && el.parentElement.open) return false;
  const id = el.getAttribute("aria-controls") || (el.getAttribute("data-target") || el.getAttribute("data-bs-target") || "").trim().replace(/^#/, "");
  const panel = id ? document.getElementById(id) : null;
  if (b.panelShown === false && panel && (panel.offsetWidth || panel.offsetHeight)) return false;
  return true;
}"""


def gate_present(page: Any) -> bool:
    return bool(page.evaluate(f"() => typeof window.{EXECUTOR_GLOBAL}?.{GATE} === 'function'"))


def never_reason(c: Mapping[str, Any]) -> str | None:
    """Why candidate `c` is never clicked by reveal mode (structure and sitekit's NEVER
    list), or None."""
    if c.get("changes_path"):
        return "a link to another page"
    if c.get("tag") == "input" and c.get("type") in ("submit", "image", "reset"):
        return "a submit"
    if c.get("tag") == "button" and c.get("form_method") and c.get("type") in ("", "submit"):
        return "a button that submits its form (no type=button)"
    if c.get("inside_cmp"):
        return "inside a consent banner: the visitor's choice"
    label = str(c.get("label") or "")
    signals = refused.never_signals(
        {
            "tag": c.get("tag"),
            "role": c.get("role"),
            "type": c.get("type"),
            "words": [label],
            "clickable": True,
            "href": c.get("href"),
            "form_method": c.get("form_method"),
            "form_action": c.get("form_action"),
            "inside_cmp": bool(c.get("inside_cmp")),
        }
    )
    if signals:
        return f"NEVER ({', '.join(signals)})"
    if refused.is_add_to_cart_label(label) or refused.is_cart_clear_label(label):
        return "a cart control"
    if any(w in refused.words(label).split() for w in ("quantity", "qty", "increase", "decrease")):
        return "a quantity control"
    return None


def page_refusal(url: str) -> str | None:
    """Why reveal mode never runs on `url`: a private, cart, checkout or payment page."""
    if refused.private_read(url):
        return "a private page (read-only, never revealed)"
    if refused.look_only(url):
        return "a LOOK-only page (cart, checkout, payment)"
    return None


def classify(
    requests: list[dict[str, Any]], origin: str, baseline: set[tuple[str, str]]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """(background, the opener's own) among the non-GET requests aborted after a click."""
    host = urlsplit(origin).netloc
    background: list[dict[str, Any]] = []
    own: list[dict[str, Any]] = []
    for r in requests:
        parts = urlsplit(str(r.get("url")))
        key = (str(r.get("method")), parts.path)
        if r.get("resource_type") in ("ping", "beacon") or parts.netloc != host or key in baseline:
            background.append(r)
        else:
            own.append({"method": key[0], "path": key[1]})
    return background, own


def run_reveal(
    page: Any,
    inspect: Callable[[], Any],
    non_get: list[dict[str, Any]],
    navigations: list[str],
    reload: Callable[[str], bool],
    *,
    clock: Callable[[], float] = time.monotonic,
) -> dict[str, Any]:
    """Reveal the page's openers one at a time (see the module doc). `inspect` reads the page
    with the inspector; `non_get` and `navigations` are the loader's records of the non-GET
    requests and the page navigations it aborted (cleared here around each click);
    `reload(url)` loads the page again when an opener did not restore it (a logged load
    through the loader's own checks, the executor library injected again; False when it
    was refused). After a reload the remaining openers are found again on the fresh page."""
    url = page.url
    if (why := page_refusal(url)) is not None:
        return {"enabled": False, "why": why, "reveals": []}
    if not gate_present(page):
        return {
            "enabled": False,
            "why": f"the executor's {GATE} is not in the kit's build yet: reveal mode stays off",
            "reveals": [],
        }
    origin = f"{urlsplit(url).scheme}://{urlsplit(url).netloc}"
    non_get.clear()
    page.wait_for_timeout(BASELINE_MS)
    baseline = {(str(r["method"]), urlsplit(str(r["url"])).path) for r in non_get}
    candidates: list[dict[str, Any]] = page.evaluate(CANDIDATES_JS, OPENER_WORDS)
    out: dict[str, Any] = {"enabled": True, "reveals": [], "refused": [], "skipped": []}
    began = clock()
    tried = 0
    seen: set[tuple[str, str]] = set()
    k = 0
    while k < len(candidates):
        c = candidates[k]
        k += 1
        if (c["label"], c["how"]) in seen:
            continue  # handled on the page before its reload
        seen.add((c["label"], c["how"]))
        if tried >= REVEALS_MAX or clock() - began > REVEAL_SECONDS_MAX:
            out["skipped"].append({"label": c["label"], "why": "past the page's reveal plan"})
            continue
        if (why := never_reason(c)) is not None:
            out["skipped"].append({"label": c["label"], "why": why})
            continue
        tried += 1
        entry = _reveal_one(page, c, inspect, non_get, navigations, origin, baseline, reload)
        (out["refused"] if entry.get("refused") else out["reveals"]).append(entry)
        if entry.get("reloaded") is False:
            # Left as the opener changed it (its reload refused or failed): nothing more
            # is read from this page.
            out["skipped"] += [{"label": x["label"], "why": "the page was not restored"}
                               for x in candidates[k:]]  # fmt: skip
            break
        if entry.get("reloaded"):
            # A fresh page: the candidates held by the old one are gone; the rest are
            # found again on it.
            candidates = page.evaluate(CANDIDATES_JS, OPENER_WORDS)
            k = 0
    return out


STRATEGIES: Final = ("self", "summary", "role_button", "aria_controls")


def _reveal_one(
    page: Any,
    c: Mapping[str, Any],
    inspect: Callable[[], Any],
    non_get: list[dict[str, Any]],
    navigations: list[str],
    origin: str,
    baseline: set[tuple[str, str]],
    reload: Callable[[str], bool],
) -> dict[str, Any]:
    entry: dict[str, Any] = {"label": c["label"], "how": c["how"]}
    url0 = page.url
    for strategy, name in enumerate(STRATEGIES):
        target = page.evaluate(TARGET_JS, [c["i"], strategy])
        if target is None:
            continue
        if target.get("error"):
            entry["refused"] = target["error"]
            return entry
        if strategy and (why := never_reason(target)) is not None:
            # The candidate passed; this other control it would click does not.
            entry.setdefault("not_clicked", []).append({"strategy": name, "why": why})
            continue
        non_get.clear()
        navigations.clear()
        got = page.evaluate(CLICK_JS, [c["i"], GATE, GATE_RUN, True])
        if got.get("error") or got.get("refused"):
            entry["refused"] = got.get("refused") or got.get("error")
            return entry
        page.wait_for_timeout(SETTLE_MS)
        background, own = classify(list(non_get), origin, baseline)
        if background:
            entry["background"] = [{"method": r["method"], "url": str(r["url"])[:200]}
                                   for r in background]  # fmt: skip
        if own:
            entry["refused"] = "reveal_refused: it sends " + ", ".join(
                f"{r['method']} {r['path']}" for r in own
            )
            entry["requests"] = own
            _close(page, c, entry, url0, reload)
            return entry
        if navigations or urlsplit(page.url).path != urlsplit(url0).path:
            # The navigation was aborted (never loaded): a link, not an opener.
            entry["refused"] = "a link (it navigates): never followed"
            if page.url != url0:
                entry["reloaded"] = reload(url0)
            return entry
        if not page.evaluate(OPENED_JS, c["i"]):
            continue  # nothing opened: the next strategy (F4)
        entry["strategy"] = name
        entry["result"] = inspect()
        _close(page, c, entry, url0, reload)
        return entry
    entry["opened"] = False
    return entry


def _close(
    page: Any,
    c: Mapping[str, Any],
    entry: dict[str, Any],
    url0: str,
    reload: Callable[[str], bool],
) -> None:
    """Shut what the click opened: Escape, else the same target again (its before-state
    kept: RESTORED_JS compares against the state before the opening click); reload when
    it is still not restored."""
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)
    if not page.evaluate(RESTORED_JS, c["i"]):
        page.evaluate(CLICK_JS, [c["i"], GATE, GATE_RUN, False])
        page.wait_for_timeout(300)
    if not page.evaluate(RESTORED_JS, c["i"]) or page.url != url0:
        entry["reloaded"] = reload(url0)
