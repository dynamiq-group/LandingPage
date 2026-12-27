#!/usr/bin/env python3
"""A page type's UI components and the site tools they support (P3, P6, P7).

    python3 pages.py render URL... --js "$PLAYBOOK/scripts/inspect-components.js" [--viewport phone]
    python3 components.py inventory PAGE.json... --page-type TYPE [--kind KIND] [--out FILE]
    python3 components.py workflows INVENTORY.json... [--adapter FILE] [--questions FILE] [--out FILE]
    python3 components.py adopt [WORKFLOWS.json] [--tools ID,...]   # P6: drafts -> adapter.json
    python3 components.py wording TEMPLATE [--language LANG] [--name FORM]  # a guarded template's words
    python3 components.py prune [--tools ID,...] [--rca FILE] [--outputs DIR]
                                                                     # P7: give tools up + orphans

One format: every page type is studied as its components, and every capability is a site
tool built from them. Filters and sort exist only as component tools (the real control
clicked, its state read back); a URL is used only as a tool's `shortcut` the test kit proves
equal to clicking. Nothing here loads a page.

`inventory` reads the `.json` results `pages.py render --js inspect-components.js` saved (one
per rendered page: every sample of the page type, and its phone render) and writes the page
type's `components[]` and `reads` to `$VQ_WORK/components/<TYPE>.json`: each component is the
site's own markup and words (sitekit's `Component`), its locators built only from lint-safe
strategies (data-testid, a stable id, a data-* hook, aria-label, role + name, a label, a form
name), its states read only through sitekit's fixed `StateSource` reads (never a CSS class),
and what was left out and why. Found by structure first, the site's words only ranking:

- the listing grid the visitor SEES (a grid a search app hides is left out, its reason in
  `left_out`; a grid hidden until an opener is used is a `section`, that opener its
  toggle), its cards as rows (`ref` from the card's link; `text` its name: the heading,
  else the title link's attribute, else the picture's alt, never a badge), read by
  `reads.listing` with the page, sort and active filters;
- filters (checkbox, radio, chips, selects, link lists, ranges), the sort, pagination,
  load more, infinite scroll, active filters with clear, filter drawers and their openers
  (a form's own submit is its Apply and its reset its Clear, in any language), dialog
  triggers, tabs, sections (details/summary, aria-expanded + aria-controls) and site-wide
  popups (`adapter.overlays`; a cookie banner never gets a close);
- forms: a GET search box (one hidden until its opener is used, a magnifier icon, keeps
  that opener as its `open` part: the search tool opens it first), a coupon box, a language / region / currency switcher, and any
  other form with its typing parts' purposes (sitekit's consent, secret and personal-field
  rules: consent controls are consent parts, never fields; the submit is point-only);
- action candidates: every other visible control that does not navigate, with its label,
  toggle state (aria-pressed / aria-checked) and its paired undo control.

A private page (account, orders) is mapped logged out and read-only: only its
sections, as `account_section` components to point at; no form, no action.

`workflows` reads the inventories and drafts the TOOLS they support: only the visitor's
next steps (owner decision 2026-11-11, Superzoo: 13 of 18 drafted tools were things a
visitor only looks at, and proving them took most of the study). The templates in
site-adapter-author/reference/tool-templates.md are hints, never a limit: filter, range,
sort, next / previous / go to page, load / show more, clear filters, a section that reveals
a hidden grid of cards, and the guarded ones (type_search from the search box, fill_form,
apply_coupon on the cart page, switch_locale), plus CUSTOM tools from the action candidates.
What a visitor only looks at, or the agent only points to, is never a tool: an info
dialog, a set of tabs, a section (an accordion, an FAQ toggle, a closed `<details>`), a
carousel's or slider's controls, and a one-way control off a listing. Each is listed under
`not_offered` as LOOK_ONLY: what the call opens with Stage's reveal cue (`site.reveal`, from
the `reveal` the inventory records: its kind, its tabs or slides and what each shows; the kit
proves it once per kind, `reveals.py`) or points at with its show cue (`site.show`). A candidate becomes a custom tool only
when none of these holds: a NEVER signal (sitekit's list), a typing part with a personal
purpose, a guarded kind (the add_to_cart form, cart lines), a LOOK-only or private page, a
look-only control (above). No undo is needed to try a control (owner decision 0,
2026-11-05). With structural evidence of its undo, a toggle (two tools on one control, each
refused by its `when.state` once applied) or a paired control (two tools; never two that
step through one region, `aria-controls`) is a REVERSIBLE (unproven) pair the test kit's
two-phase proof decides (its dry run, every non-GET aborted, comes first). A check with one
non-personal typing part (a postcode, a city: a store finder) is a custom tool the kit must
dry-run first (`dry_run_first`). Any other candidate is a one-way tool (press once, read
what it shows) only on a listing page type and only when no other page type has the same
control (a load-more or clear-all button; a control the whole site shares is chrome); the
kit tries it in one run and follows the page, pop-up or tab it opens.

Each draft is checked with sitekit itself (the `Tool` model, every step's class, the C3
wording, `sitekit.lint` over the drafted adapter, no two titles alike); a draft that fails is
REFUSED with the reason. The drafts are ranked (listing controls first, then those that serve
the most P4 questions, the action candidates last) and allocated to the caps (`allocate`: at
most `SITE_TOOLS_MAX` per site and `CONTEXT_TOOLS_MAX` declarations per page type with its
built-ins, a pair together); what does not fit is listed under `over_cap`. Each draft gives
the kit's test args (condition C1) and the components its proof cache key reads.

A guarded template's title and description are sitekit's, in the site's language
(`tools.guarded_wording`: `--language`, else the first message's `language_hint`, else the
manifest's first language; English when sitekit has no table for it), so a Spanish site
ships its form, search and account tools in Spanish rather than dropping them.
`wording TEMPLATE` prints that pair for a tool written by hand. A form's fill and send
drafts are titled by that fixed title, ": " and the form's own heading
(`tools.named_guarded_title`; `wording fill_form --name NAME` for one written by hand), so
each form behind a next step has its own tool with its own title; two forms with one heading
are two components (keyed by their root too), a form tool merges across page types only over
the same form, and a clash is told apart by the page-map page that holds each form.
`inventory` also writes the page type's forms and inspected pages into the outputs'
`checks/forms.json`, which the test kit's `next_step_form_unwired` reads (decisions
2026-11-11). Every other draft's title
and description frame ("Show the <label>", "Filter by <facets>", "Sort the listing", ...)
is sitekit's in the same language too (`tools.draft_wording`: English, Spanish, Brazilian
Portuguese; English for any other), around the site's own words.

`adopt` copies the drafts into adapter.json and allocates the caps again against the real
adapter (its own tools count first), so the shipped set never depends on a skeleton.

`prune` is the P7 step that gives tools up: `--tools` removes those tools from
adapter.json (and their test args from checks/tool-tests.json), and every component no
remaining tool uses goes with them (the test kit's kit_common.prune_components; finalize.py
prunes the same way), never a region (a section, dialog trigger, popup or quick view) or a
filter. A tool is given up as soon as its root cause is confirmed and no workaround works,
with that record: `--rca FILE`, JSON {cause, evidence, workarounds: [{tried, result}],
decision}, the evidence quoted word for word from what the kit recorded for a try of one of
the tools on its current definition that did not pass (kit_common.rca_problems). Tools that
fail for one cause go together under one record. No count of failing runs is asked for and
none is enough without it. Each tool asked for is judged on its own
(kit_common.removal_refusal): one that passes, one the kit never tried, one whose current
definition has not run, and, with no RCA, every other, is kept (named, with the reason)
while the others go; a tool whose origin is stopped as rate-limited for the run, or that
lint refuses before any kit run, goes with no RCA. A malformed RCA writes nothing. It exits
1, writing nothing, when every tool asked for was kept. It keeps every tool it removes, with
its RCA, in checks/held-tools.json for a person (finalize.py's `### Needs a person`).

A coupon box is a form whose one typing field is a code box (`coupon_box_of`): a callback
or lead form is never one, whatever a field or tick box says. A consent sentence picked up
beside a field is never its label or its purpose.
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import re
import sys
from collections.abc import Iterable, Iterator, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final
from urllib.parse import parse_qsl, quote, urlsplit

sys.dont_write_bytecode = True  # no __pycache__ in the skill dir (ant apply uploads it)
sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    from pydantic import ValidationError

    from sitekit import bundle, limits, lint, refused, tools
except ImportError:  # pragma: no cover - exercised only in a sandbox without setup
    print("components.py: sitekit is not installed; run scripts/setup.sh first", file=sys.stderr)
    raise SystemExit(2) from None

DEFAULT_WORK: Final = Path.home() / "vq-work"
ID_RE: Final = re.compile(limits.ID_PATTERN)
#: An id that looks generated (React ids, hashes with digits, long digit runs): not a hook.
GENERATED_ID: Final = re.compile(r"^:r|(?=[0-9a-f]*\d)[0-9a-f]{6,}|\d{4,}|^(?:ui|id)-", re.I)
#: A range's unit as shown beside its input: a currency sign, a 3-letter code, a short unit.
_UNIT: Final = re.compile(r"[^\w\s]{1,3}|[A-Z]{3}|[A-Za-z]{1,3}\.?")
#: The phone width (pages.py --viewport phone is 390 wide).
PHONE_MAX_WIDTH: Final = 600
#: ByRoleName's roles (bundle.ByRoleName), and the tags that carry them implicitly.
_ROLES: Final = frozenset(get for get in bundle.ByRoleName.model_fields["role"].annotation.__args__)  # pyright: ignore[reportAttributeAccessIssue, reportOptionalMemberAccess, reportUnknownMemberType, reportUnknownVariableType]
_IMPLICIT_ROLE: Final[Mapping[str, str]] = {
    "button": "button",
    "summary": "button",
    "a": "link",
    "dialog": "dialog",
    "select": "combobox",
    "option": "option",
    "h1": "heading",
    "h2": "heading",
    "h3": "heading",
    "h4": "heading",
    "li": "listitem",
}
_LABEL_ELEMENTS: Final = frozenset(
    {"button", "a", "summary", "label", "h1", "h2", "h3", "h4", "li", "span"}
)
#: Words too common to tie a component to a question.
_STOPWORDS: Final = frozenset(
    {
        "what", "which", "when", "where", "does", "have", "your", "with", "this", "that",
        "from", "they", "there", "about", "would", "should", "will", "could", "their", "them",
        "then", "than", "into", "more", "most", "also", "only", "just", "like", "make", "need",
        "want", "show", "tell", "know", "help", "please", "each", "other", "some", "many",
        "much", "very",
    }
)  # fmt: skip


# ─── Locators from the inspector's descriptors ────────────────────────────────


def _hook(value: object) -> str | None:
    """A markup value usable as a stable hook, or None: never generated, hashed or a
    utility class (the same patterns sitekit.lint refuses)."""
    if not isinstance(value, str) or not value.strip() or len(value) > 80:
        return None
    v = value.strip()
    if GENERATED_ID.search(v) or any(p.search(v) for p in lint.HASHED_ID_PATTERNS):
        return None
    if any(lint.TAILWIND_TOKEN.search(t) for t in v.split()):
        return None
    return v


def _role(d: Mapping[str, Any]) -> str | None:
    role = (d.get("role") or "").split()[0].lower() if d.get("role") else ""
    if role in _ROLES:
        return role
    if role:
        return None
    tag = str(d.get("tag") or "")
    if tag == "a" and not d.get("href"):
        return None
    if tag == "input" and str(d.get("type") or "").lower() in ("button", "submit"):
        return "button"
    if tag == "input" and str(d.get("type") or "").lower() == "radio":
        return "radio"
    return _IMPLICIT_ROLE.get(tag)


def _name(d: Mapping[str, Any]) -> str:
    return " ".join(str(d.get("text") or "").split())[:80]


def locator(d: Mapping[str, Any] | None, purpose: str = "control") -> dict[str, Any] | None:
    """A draft Locator for one inspected element, or None when it gives nothing stable.

    `container` (a facet group, a grid, a panel): data-testid, id, a data-* hook, aria-label.
    `control` (a button, link, tab, summary): data-testid, id, aria-label, role + name; a
    role-less opener (a clickable div or span): its data-* hook, then the words of the
    element inside it that carries them.
    `input` (a facet's inputs, a select, a range box): its form name, then its id.
    Never a CSS class; a css_stable only for an attribute (`[aria-current='page']`)."""
    if not d:
        return None
    any_of: list[dict[str, Any]] = []
    testid = _hook(d.get("testid"))
    # An id another element shares names nothing for sure (getElementById finds the first).
    ident = _hook(d.get("id")) if d.get("unique_id") is not False else None
    data = _data_hook(d)
    aria = _hook(d.get("aria_label"))
    role = _role(d)
    name = _name(d)
    if purpose == "input":
        if d.get("name"):
            any_of.append({"form_name": str(d["name"])})
        if ident:
            any_of.append({"id": ident})
    elif purpose == "container":
        if testid:
            any_of.append({"test_id": testid})
        if ident:
            any_of.append({"id": ident})
        if data:
            any_of.append(data)
        if aria:
            any_of.append({"aria_label": aria})
        if role in ("dialog", "region") and name:
            any_of.append({"role": role, "name": name, "match": "prefix"})
    else:
        if testid:
            any_of.append({"test_id": testid})
        if ident:
            any_of.append({"id": ident})
        if aria:
            any_of.append({"aria_label": aria})
        if d.get("roleless") and data:
            # A div or span the theme's script makes clickable has no role: its own hook.
            any_of.append(data)
        if role and name:
            # A name followed by a count that changes ("Filter (2 products)"): its words, prefix.
            match = "prefix" if d.get("name_prefix") else "casefold"
            any_of.append({"role": role, "name": name, "match": match})
        elif name and d.get("tag") in _LABEL_ELEMENTS:
            any_of.append({"label_text": name, "match": "casefold", "element": d["tag"]})
        elif (
            (inner := d.get("label_el"))
            and inner.get("tag") in _LABEL_ELEMENTS
            and inner.get("text")
        ):
            # A role-less opener's words sit in one element inside it (a click there reaches it).
            any_of.append(
                {"label_text": _name(inner), "match": "casefold", "element": inner["tag"]}
            )
    any_of = any_of[: limits.LOCATOR_STRATEGIES_MAX]
    return {"any_of": any_of} if any_of else None


def _data_hook(d: Mapping[str, Any]) -> dict[str, Any] | None:
    """A data-* hook that names this element alone: a value no other element carries
    (data-entity-type="section" on every section is no hook), or a value-less marker
    attribute (`data-filter-dropdown=""`) only this element has. An older inspector result
    without `unique_data` keeps its first usable value."""
    unique = d.get("unique_data")
    for k, v in (d.get("data") or {}).items():
        if not re.fullmatch(r"data-[a-z0-9-]+", k):
            continue
        if isinstance(unique, list):
            if k not in unique:
                continue
            if v == "":
                return {"data_attr": {"name": k}}
        if _hook(v):
            return {"data_attr": {"name": k, "value": v}}
    return None


def openers_locator(descs: Sequence[Mapping[str, Any]]) -> dict[str, Any] | None:
    """One Locator for every button that opens the same drawer (a desktop "Filter and sort"
    and a phone-only "Filter"): each opener's strategies, taken in turns (first strategies
    first), at most LOCATOR_STRATEGIES_MAX. The executor takes the first strategy with
    exactly one VISIBLE match, so the same tool clicks whichever opener the visitor's width
    shows (Call 5 A: proven at desktop and at phone width)."""
    lists = [loc["any_of"] for d in descs if (loc := locator(d, "control")) is not None]
    merged: list[dict[str, Any]] = []
    for depth in range(max((len(x) for x in lists), default=0)):
        for strategies in lists:
            if depth < len(strategies) and strategies[depth] not in merged:
                merged.append(strategies[depth])
    merged = merged[: limits.LOCATOR_STRATEGIES_MAX]
    return {"any_of": merged} if merged else None


def _cut_words(text: str, n: int) -> str:
    """`text` (words joined by "_") at most `n` characters, cut only between words (a single
    word longer than `n` is the one case cut inside a word)."""
    text = text.strip("_")
    if len(text) <= n:
        return text
    cut = text[: n + 1]
    i = cut.rfind("_")
    return (text[:i] if i > 0 else text[:n]).strip("_")


def _slug(text: str, fallback: str, n: int = 32) -> str:
    s = _cut_words(re.sub(r"[^a-z0-9]+", "_", text.lower()), n)
    return s if s and s[0].isalpha() else _cut_words(f"{fallback}_{s}" if s else fallback, n)


#: Words an id leaves out ("The plant size" -> plant_size).
_ID_STOPWORDS: Final = frozenset({"a", "an", "the"})
#: A sort's input name (Shopify sort_by, WooCommerce orderby, ...).
_SORT_NAME: Final = re.compile(r"(?:sort|order)(?:[_-]?by|[_-]?order)?", re.I)
#: A group's own words that make it the sort ("Sort", "Sort by:", "Order by").
_SORT_WORDS: Final = re.compile(r"^\s*(?:sort|order)(?: by| order)?\b", re.I)
#: Option words that read as orderings, not as filter values.
_ORDERING: Final = re.compile(
    r"\b(?:low to high|high to low|lowest|highest|ascending|descending|newest|oldest"
    r"|new to old|old to new|latest|best[- ]?sell(?:ing|ers?)|featured|alphabetical(?:ly)?"
    r"|a ?[-\u2013] ?z|z ?[-\u2013] ?a|relevance|most popular|popularity|top rated|recommended)\b",
    re.I,
)


def _reads_as_sort(name: object, label: object, values: Iterable[object]) -> bool:
    """A control that orders the listing rather than narrowing it (F1): its input name,
    its own words, or most of its options read as orderings."""
    if isinstance(name, str) and _SORT_NAME.fullmatch(name.strip()):
        return True
    if _SORT_WORDS.match(str(label or "")):
        return True
    words = [str(v) for v in values if v]
    return len(words) >= 2 and 2 * sum(bool(_ORDERING.search(w)) for w in words) >= len(words)


_OPENER_VERB: Final = re.compile(
    r"^(?:show|view|see|open|expand|reveal"
    r"|ver|mostrar|abrir|desplegar|expandir|exibir|conferir)(?!\w)",
    re.I,
)


def _w(language: str | None, key: str, **values: str) -> str:
    """A drafted frame in the site's language (sitekit `tools.draft_wording`; English when
    sitekit has none for it): a Spanish heading is never framed "Show the el reclamo"."""
    return tools.draft_wording(key, language, **values)


def _show_title(label: str, language: str | None = None) -> str:
    """A section tool's title: an opener worded as a command ("Show all results", "Ver
    más") is the title as it stands; any other label reads "Show the <label>" in the site's
    language."""
    text = " ".join(str(label).split()).strip(" :")
    if _OPENER_VERB.match(text):
        return text[0].upper() + text[1:]
    return _w(language, "show_label", label=_phrase(label))


def _phrase(label: str) -> str:
    """A site label as words inside a sentence: "Filter by: Plant Type" -> "plant type".
    A lead-in the sentence already says ("Filter by", "Shop by", "Sort by", "By") and an
    article are cut; capitalised words are lowered, an acronym ("SPF", "A-Z") is kept."""
    text = " ".join(str(label).split()).strip(" :")
    cut = re.sub(
        r"^(?:(?:filter|shop|sort|browse|refine|narrow)(?: results)?(?: by)?|by)\b[\s:]*",
        "",
        text,
        flags=re.I,
    )
    cut = re.sub(r"^(?:the|a|an)\s+", "", cut, flags=re.I).strip(" :")
    text = cut or text
    return " ".join(w if len(w) > 1 and w.isupper() else w.lower() for w in text.split())


def _tool_id(prefix: str, labels: Sequence[str], n: int = 41) -> str:
    """A readable tool id from whole words (F2): the prefix, then each label's words in order
    (lead-ins, articles and repeated words left out) while they fit in `n`; never a word cut
    in two unless the first label's first word alone is longer than the id."""
    out, seen = prefix, set[str]()
    for label in labels:
        words = [
            w
            for w in re.findall(r"[a-z0-9]+", _phrase(label).lower())
            if w not in _ID_STOPWORDS and w not in seen
        ]
        if not words:
            continue
        piece = "_".join(words)
        if len(out) + 1 + len(piece) <= n:
            out = f"{out}_{piece}"
            seen.update(words)
            continue
        if out == prefix:
            out = _cut_words(f"{out}_{piece}", n)
        break
    return out if out != prefix else f"{prefix}_listing"[:n]


def _with_suffix(base: str, n: int, limit: int = 41) -> str:
    """`base` with "_<n>" at most `limit` characters, cut only between words."""
    tail = f"_{n}"
    return f"{_cut_words(base, limit - len(tail))}{tail}"


#: A value's count as the site shows it beside the label: "Blue (12)".
_COUNT: Final = re.compile(r"\(\s*(\d[\d,]*)\s*(?:[^)]*)\)")
#: Sort values that keep the listing's own order (the default, not an ordering to prove).
DEFAULT_SORTS: Final = frozenset(
    {"", "manual", "featured", "menu_order", "relevance", "default", "best-match", "position"}
)


def _label(text: object, fallback: str = "") -> str:
    """A site label with its counts and "n selected" cut, on one line."""
    clean = re.sub(
        r"\(\s*\d[\d,]*\s*(?:products?|items?|results?)?\s*\)", "", str(text or ""), flags=re.I
    )
    clean = " ".join(re.sub(r"\b\d+\s+selected\b", "", clean, flags=re.I).split()).strip(" :")
    return clean[: limits.COMPONENT_LABEL_MAX_CHARS] or fallback


#: A price or an amount in a reveal's words: a summary stops before it (prices are read on
#: the page, never written in the knowledge).
_MONEY: Final = re.compile(
    r"(?:[$€£¥]|\b(?:USD|EUR|GBP|CLP|MXN|BRL|ARS|COP|PEN|UF|R\$|S/)\s?)\s*\d"
    r"|\d[\d.,]*\s*(?:%|€|\$|USD|EUR|CLP|pesos?\b|d[oó]lares\b|reais\b)",
    re.I,
)
#: A reveal summary's longest words, and its shortest worth keeping.
SUMMARY_MAX: Final = 120
SUMMARY_MIN: Final = 12


def reveal_summary(text: object, label: str = "") -> str | None:
    """What a tab, slide, section or dialog shows, in its own first words: its label left
    off the front, cut before any price or amount, at its first sentence's end and at a
    word within SUMMARY_MAX characters. None when too little is left."""
    words = " ".join(str(text or "").split())
    if label and words.casefold().startswith(label.casefold()):
        words = words[len(label) :].lstrip(" :.-\u2013")
    if m := _MONEY.search(words):
        words = words[: m.start()]
    if m := re.search(r"[.!?](?:\s|$)", words):
        words = words[: m.start() + 1]
    if len(words) > SUMMARY_MAX:
        words = words[:SUMMARY_MAX].rsplit(" ", 1)[0]
    words = words.strip(" ,;:-\u2013(")
    return words if len(words) >= SUMMARY_MIN else None


def _with_summary(reveal: dict[str, Any], text: object, label: str) -> dict[str, Any]:
    summary = reveal_summary(text, label)
    return {**reveal, "summary": summary} if summary else reveal


def _count(text: object) -> int | None:
    m = _COUNT.search(str(text or ""))
    return int(m.group(1).replace(",", "")) if m else None


# ─── inventory ────────────────────────────────────────────────────────────────

#: A tag name usable in css_stable (custom elements included: hdt-card, product-card).
_TAG: Final = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")


#: The main landmark a structural grid locator starts from (the page has exactly one).
_LANDMARKS: Final = ("main", "[role='main']")
#: `<grid tag> > <card tag>`, the grid's parent tag first when that alone is ambiguous, and
#: a list role: tags, one attribute and `>` only (a css_stable lint accepts).
_STRUCTURAL_ROWS: Final = re.compile(
    r"(?:[a-z][a-z0-9-]* > )?[a-z][a-z0-9-]*(?:\[role='list'\])? > [a-z][a-z0-9-]*"
)


def _card_css(tag: str, hook: object) -> str | None:
    """The listing card as a css_stable: its tag, narrowed by the hook every card carries
    (`div[data-testid^='product-card-']`, `li[data-product-id]`) when the inspector saw one."""
    if not _TAG.fullmatch(tag):
        return None
    if isinstance(hook, dict):
        name, prefix = str(hook.get("name") or ""), str(hook.get("prefix") or "")  # pyright: ignore[reportUnknownMemberType, reportUnknownArgumentType]
        if re.fullmatch(r"data-[a-z0-9-]+", name):
            if prefix and re.fullmatch(r"[A-Za-z_-]{3,40}", prefix):
                return f"{tag}[{name}^='{prefix}']"
            return f"{tag}[{name}]"
    return tag


def _viewport(page: Mapping[str, Any]) -> str:
    w = (page.get("viewport") or {}).get("w")
    return "phone" if isinstance(w, int | float) and w <= PHONE_MAX_WIDTH else "desktop"


class _Inventory:
    """Components for one page type, merged over its rendered pages."""

    def __init__(self, page_type: str, kind: str | None) -> None:
        self.page_type = page_type
        self.kind = kind
        self.entries: dict[str, dict[str, Any]] = {}
        self.order: list[str] = []
        self.left_out: list[dict[str, str]] = []
        self.overlays: dict[str, dict[str, Any]] = {}
        self.builtins: list[dict[str, Any]] = []
        self.pages: list[dict[str, Any]] = []
        self.grid: str | None = None  # the listing grid component's id
        self.ids: set[str] = set()

    def _id(self, key: str, base: str) -> str:
        if key in self.entries:
            return str(self.entries[key]["component"]["id"])
        cid, n = _cut_words(base, 48), 2
        while cid in self.ids:
            cid, n = _with_suffix(base, n, 48), n + 1
        self.ids.add(cid)
        return cid

    def skip(self, what: str, why: str, url: str) -> None:
        entry = {"what": what[:120], "why": why, "page": url}
        if entry not in self.left_out:
            self.left_out.append(entry)

    def add(
        self,
        key: str,
        base_id: str,
        component: dict[str, Any],
        *,
        kind: str,
        url: str,
        viewport: str,
        visible: bool,
        **meta: Any,
    ) -> None:
        """One component seen on one page: new, or merged into the one seen before."""
        cid = self._id(key, base_id)
        component = {"id": cid, **component}
        if "values" in component:
            component["values"] = _values(component["values"])
            if not component["values"]:
                self.skip(f"{kind} {component.get('label')}", "shows no values", url)
                return
        try:
            bundle.Component.model_validate(component)
        except ValidationError as exc:
            first = exc.errors()[0]
            self.skip(
                f"{kind} {component.get('label')}",
                f"not a valid component: {'.'.join(map(str, first['loc']))} {first['msg']}",
                url,
            )
            return
        if key not in self.entries:
            self.entries[key] = {
                "key": key,
                "component": component,
                "kind": kind,
                "viewports": [],
                "seen_on": [],
                "visible": False,
                **meta,
            }
            self.order.append(key)
        entry = self.entries[key]
        if "values" in component:
            have = {v["label"] for v in entry["component"].get("values") or []}
            merged = list(entry["component"].get("values") or [])
            merged += [v for v in component["values"] if v["label"] not in have]
            entry["component"]["values"] = merged[: limits.COMPONENT_VALUES_MAX]
        if viewport not in entry["viewports"]:
            entry["viewports"].append(viewport)
        if url not in entry["seen_on"]:
            entry["seen_on"].append(url)
        entry["visible"] = entry["visible"] or visible
        for k, v in meta.items():
            if entry.get(k) is None and v is not None:
                entry[k] = v


def _values(raw: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for v in raw:
        label = str(v.get("label") or "")
        if not label or label.casefold() in seen:
            continue
        seen.add(label.casefold())
        item: dict[str, Any] = {"label": label[: limits.COMPONENT_LABEL_MAX_CHARS]}
        if v.get("site_value"):
            item["site_value"] = str(v["site_value"])[: limits.COMPONENT_LABEL_MAX_CHARS]
        if isinstance(v.get("count"), int):
            item["count"] = v["count"]
        out.append(item)
    return out[: limits.COMPONENT_VALUES_MAX]


def _apply_mode(f: Mapping[str, Any], panel: Mapping[str, Any] | None) -> str:
    if f.get("kind") == "links":
        return "instant"
    apply = f.get("apply") or (panel.get("apply") if panel else None)
    if apply and f.get("autosubmit") and str(apply.get("type") or "").lower() == "button":
        # A form the theme's own element re-renders on every change (Dawn's facet form): its
        # "Apply" is a plain button that only shuts the drawer, so a choice applies at once.
        return "instant"
    if apply:
        return "panel_apply"
    if f.get("autosubmit"):
        return "instant"
    return "unknown"


def _root_for(inv: _Inventory, f: Mapping[str, Any], what: str, url: str) -> dict[str, Any] | None:
    """A filter control's root: its own group box, else its form, else its filter area;
    never one option's own input or label (the group is the component, R2)."""
    for d in (f.get("box"), f.get("form"), f.get("area")):
        if d and str(d.get("tag")) in ("input", "label", "option"):
            continue
        if (loc := locator(d, "container")) is not None:
            return loc
    inv.skip(what, "no stable hook for its group, form or filter area: declare it by hand", url)
    return None


def _facet(inv: _Inventory, f: Mapping[str, Any], panels: list[Any], url: str, vp: str) -> None:
    kind = str(f.get("kind"))
    name = f.get("name")
    label = _label(f.get("label"), _label(str(name or "").rsplit(".", 1)[-1].replace("_", " ")))
    what = f"{kind} filter {label or name}"
    raw_values = list(f.get("values") or [])
    if kind in ("radio", "select") and _reads_as_sort(
        name, f.get("label"), [_label(v.get("label")) for v in raw_values]
    ):
        # The sort, wherever it sits (a drawer's sort radios): never a filter (F1).
        _sort(
            inv,
            {
                **f,
                "kind": "radios" if kind == "radio" else "select",
                "control": f.get("control") or {"tag": "input", "name": name, "data": {}},
                "options": [
                    {"label": v.get("label"), "value": v.get("value"), "selected": v.get("checked")}
                    for v in raw_values
                    if kind != "select" or v.get("value")
                ],
            },
            panels,
            url,
            vp,
        )
        return
    if (f.get("method") or "get") != "get":
        # A filter form that posts changes server state by rule 6 (Call 10 A).
        inv.skip(what, "its form posts: a POST is COMMIT (Call 10), never a site tool", url)
        return
    if not label:
        inv.skip(what, "no label a visitor would say", url)
        return
    root = _root_for(inv, f, what, url)
    if root is None:
        return
    panel = panels[f["panel"]] if isinstance(f.get("panel"), int) else None
    values: list[dict[str, Any]] = []
    for v in f.get("values") or []:
        if kind == "select" and not v.get("value"):
            continue  # a placeholder option ("Any", "Choose")
        values.append(
            {
                "label": _label(v.get("label")),
                "site_value": v.get("value") or None,
                "count": _count(v.get("label")) if not v.get("disabled") else 0,
            }
        )
    component: dict[str, Any] = {"hint": "facet", "label": label, "root": root}
    parts: dict[str, Any] = {}
    state: dict[str, Any] = {}
    if kind in ("checkbox", "radio"):
        parts["options"] = {"any_of": [{"form_name": str(name)}]}
        state["selected"] = {"read": "checked", "part": "options"}
    elif kind == "select":
        parts["select"] = locator(f.get("control"), "input") or {
            "any_of": [{"form_name": str(name)}]
        }
        state["selected"] = {"read": "select_value", "part": "select"}
    if kind in ("checkbox", "radio", "select") and name:
        # The applied values as the URL carries them (a GET filter form): readable after a
        # reload even when the controls sit in a shut drawer, where `selected` reads nothing.
        state["applied"] = {"read": "url_param", "param": str(name)}
    elif kind == "chips":
        state["selected"] = {"read": "aria_pressed"}
    elif kind == "links":
        state["selected"] = {"read": "url_param", "param": str(name)}
    if f.get("expand"):
        parts["expand"] = {
            "any_of": [{"label_text": label, "match": "prefix", "element": "summary"}]
        }
    if parts:
        component["parts"] = parts
    component["values"] = values
    component["state"] = state
    inv.add(
        f"facet:{name or label}",
        f"filter_{_slug(label, 'filter')}",
        component,
        kind=f"{kind}_facet",
        url=url,
        viewport=vp,
        visible=bool(f.get("visible")),
        param=name,
        apply=_apply_mode(f, panel),
        panel=_panel_key(panel),
        apply_control=f.get("apply"),
        multi=kind in ("checkbox", "chips"),
    )


def _panel_key(panel: Mapping[str, Any] | None) -> str | None:
    return f"panel:{_name(panel['open'])}" if panel and panel.get("open") else None


def _range(inv: _Inventory, r: Mapping[str, Any], panels: list[Any], url: str, vp: str) -> None:
    label = _label(r.get("label"), "Price")
    what = f"range {label}"
    if (r.get("method") or "get") != "get":
        inv.skip(what, "its form posts: a POST is COMMIT (Call 10), never a site tool", url)
        return
    lo, hi = r.get("min"), r.get("max")
    if not isinstance(hi, int | float) or (isinstance(lo, int | float) and lo >= hi):
        inv.skip(what, "the page shows no upper bound: a number argument must be bounded", url)
        return
    root = _root_for(inv, r, what, url)
    if root is None:
        return
    mn, mx = locator(r.get("min_input"), "input"), locator(r.get("max_input"), "input")
    if mn is None or mx is None:
        inv.skip(what, "its inputs have no form name or stable id", url)
        return
    for d in (r.get("min_input"), r.get("max_input")):
        words = [str(d.get(k)) for k in ("name", "id", "aria_label", "text") if d and d.get(k)]
        if any(refused.is_secret_field(w) for w in words):
            inv.skip(what, "a secret field is never typed into", url)
            return
    # The form's Apply is not inside the range's own box: the tool presses the panel's or
    # the shared `filters_apply` component instead.
    parts: dict[str, Any] = {"min_input": mn, "max_input": mx}
    names = [str((r.get(k) or {}).get("name") or "") for k in ("min_input", "max_input")]
    # A typed value is never read back from its input (sitekit step_placement): the GET
    # form puts the applied bounds in the URL, read there when the inputs have form names.
    state: dict[str, Any] = (
        {
            "min": {"read": "url_param", "param": names[0]},
            "max": {"read": "url_param", "param": names[1]},
        }
        if all(names)
        else {}
    )
    min_label = locator(r.get("min_label"), "control") if r.get("min_label") else None
    if r.get("expand") and min_label is not None:
        # Its own summary, clicked (a LOOK) only while the min field's label is not drawn:
        # a theme may keep a silently opened panel hidden until its summary is clicked.
        parts["expand"] = {
            "any_of": [{"label_text": label, "match": "prefix", "element": "summary"}]
        }
        parts["min_label"] = min_label
        state["shown"] = {
            "read": "text",
            "part": "min_label",
            "source": {"from": "text", "transform": "first_line"},
        }
    # A unit is a currency sign or a short code beside the input ("$", "EUR", "kg"), never a
    # word such as the facet's own label.
    unit_text = str(r.get("unit_text") or "").strip()
    unit = unit_text.rstrip(".") if _UNIT.fullmatch(unit_text) else None
    rng: dict[str, Any] = {
        "min": float(lo) if isinstance(lo, int | float) else 0.0,
        "max": float(hi),
    }
    if unit:
        rng["unit"] = unit
    panel = panels[r["panel"]] if isinstance(r.get("panel"), int) else None
    inv.add(
        f"range:{names[0]}",
        f"range_{_slug(label, 'range')}",
        {
            "hint": "facet",
            "label": label,
            "root": root,
            "parts": parts,
            "typing_parts": ["min_input", "max_input"],
            "range": rng,
            **({"state": state} if state else {}),
        },
        kind="range",
        url=url,
        viewport=vp,
        visible=bool(r.get("visible")),
        params=names,
        apply="panel_apply" if r.get("apply") or (panel and panel.get("apply")) else "unknown",
        panel=_panel_key(panel),
        apply_control=r.get("apply"),
    )


def _sort(inv: _Inventory, s: Mapping[str, Any], panels: list[Any], url: str, vp: str) -> None:
    label = _label(s.get("label"), "Sort by")
    what = f"sort {label}"
    if (s.get("method") or "get") != "get":
        inv.skip(what, "its form posts: a POST is COMMIT (Call 10), never a site tool", url)
        return
    control = s.get("control") or {}
    selected = next((o.get("value") for o in s.get("options") or [] if o.get("selected")), None)
    values = [
        {"label": _label(o.get("label")), "site_value": o.get("value") or None}
        for o in s.get("options") or []
    ]
    panel = panels[s["panel"]] if isinstance(s.get("panel"), int) else None
    name = s.get("name") or control.get("name")
    if s.get("kind") == "radios":
        # Sort radios (a drawer's "Sort by" group): chosen like a single-value facet.
        root = next(
            (
                loc
                for d in (s.get("box"), s.get("form"), s.get("area"))
                if (loc := locator(d, "container"))
            ),
            None,
        )
        if root is None or not name:
            inv.skip(what, "the sort radios have no stable hook for their group or form", url)
            return
        component = {
            "hint": "sort",
            "label": label,
            "root": root,
            "parts": {"options": {"any_of": [{"form_name": str(name)}]}},
            "values": values,
            "state": {
                "value": {"read": "checked", "part": "options"},
                # The order the URL carries (readable when the drawer is shut again).
                "applied": {"read": "url_param", "param": str(name)},
            },
        }
    elif s.get("kind") == "select":
        select = locator(control, "input")
        box = s.get("box") or {}
        own = str(box.get("tag")) == "select" and box.get("name") == control.get("name")
        if own and select is not None:
            # The select is its own box (found by its own aria-label): it is the root, with no
            # part looked for inside it (R5).
            aria = _hook(control.get("aria_label"))
            root = {"any_of": ([{"aria_label": aria}] if aria else []) + select["any_of"]}
            root["any_of"] = root["any_of"][: limits.LOCATOR_STRATEGIES_MAX]
            parts_: dict[str, Any] = {}
            value_read: dict[str, Any] = {"read": "select_value"}
        else:
            root = locator(box, "container") or select
            parts_ = {"select": select}
            value_read = {"read": "select_value", "part": "select"}
        if select is None or root is None:
            inv.skip(what, "the sort select has no form name or stable id", url)
            return
        component = {
            "hint": "sort",
            "label": label,
            "root": root,
            **({"parts": parts_} if parts_ else {}),
            "values": values,
            "state": {"value": value_read}
            | ({"applied": {"read": "url_param", "param": str(name)}} if name else {}),
        }
    else:
        root = locator(control, "container")
        if root is None:
            inv.skip(what, "the sort list has no stable hook", url)
            return
        component = {
            "hint": "sort",
            "label": label,
            "root": root,
            "values": values,
            "state": {"value": {"read": "aria_selected"}},
        }
    mode = _apply_mode({**s, "kind": "radio"}, panel)
    inv.add(
        f"sort:{name or label}",
        "sort",
        component,
        kind=f"sort_{s.get('kind')}",
        url=url,
        viewport=vp,
        visible=bool(s.get("visible")),
        param=name,
        default=selected,
        apply="panel_apply" if mode == "panel_apply" else "instant",
        panel=_panel_key(panel),
    )


def _pagination(inv: _Inventory, p: Mapping[str, Any], url: str, vp: str) -> None:
    root = locator(p.get("root"), "container")
    if root is None:
        inv.skip("pagination", "no stable hook (aria-label, id, data-*) for its container", url)
        return
    parts: dict[str, Any] = {}
    for part in ("next", "prev"):
        if (loc := locator(p.get(part), "control")) is not None:
            parts[part] = loc
    state: dict[str, Any] = {}
    current = p.get("current") or {}
    if current:
        # The current page: its aria-current, else nothing (never a class).
        if current.get("testid") or current.get("id"):
            parts["current"] = locator(current, "container")
        elif p.get("current_label") is not None:
            parts["current"] = {"any_of": [{"css_stable": "[aria-current='page']"}]}
        if parts.get("current"):
            state["page"] = {
                "read": "text",
                "part": "current",
                "source": {"from": "text", "transform": "number"},
            }
    component: dict[str, Any] = {"hint": "pagination", "label": "Pagination", "root": root}
    if parts:
        component["parts"] = {k: v for k, v in parts.items() if v}
    if state:
        component["state"] = state
    inv.add(
        "pagination",
        "pagination",
        component,
        kind="pagination",
        url=url,
        viewport=vp,
        visible=bool(p.get("visible")),
        pages_seen=max(p.get("pages") or [0]) or None,
        numbered_role=p.get("numbered_role") if p.get("numbered") else None,
        name_pattern=p.get("name_pattern") if p.get("numbered") else None,
        path_based=bool(p.get("path_based")),
    )


def _single(
    inv: _Inventory,
    key: str,
    base: str,
    hint: str,
    label: str,
    d: Any,
    part: str | None,
    url: str,
    vp: str,
    visible: bool,
    root_d: Any = None,
) -> None:
    """A component with one control: its own root (and the control as a part)."""
    ctl = locator(d, "control")
    root = locator(root_d, "container") if root_d else None
    if ctl is None:
        inv.skip(f"{hint} {label}", "no stable hook (test id, id, aria-label, role and name)", url)
        return
    component: dict[str, Any] = {"hint": hint, "label": label, "root": root or ctl}
    if part and root is not None:
        component["parts"] = {part: ctl}
    inv.add(
        key,
        base,
        component,
        kind=hint,
        url=url,
        viewport=vp,
        visible=visible,
        part=part if root is not None else None,
    )


def _dialog(inv: _Inventory, d: Mapping[str, Any], url: str, vp: str) -> None:
    label = _label(d.get("label") or d.get("dialog_label"))
    what = f"dialog trigger {label!r}"
    if not label:
        inv.skip(what, "no words a visitor would say", url)
        return
    if (
        refused.is_commit_label(label)
        or refused.is_add_to_cart_label(label)
        or (tools.description_refusal(label) == "names a commit or cart action")
    ):
        inv.skip(what, "worded as a COMMIT or cart act: the visitor's own, never a site tool", url)
        return
    if d.get("in_product_form"):
        inv.skip(what, "inside the add-to-cart form, where a button may submit it", url)
        return
    if d.get("has_form"):
        inv.skip(what, "its dialog holds a form or a field: the visitor's to fill (COMMIT)", url)
        return
    trigger = locator(d.get("trigger"), "control")
    if trigger is None:
        inv.skip(what, "no stable hook for the trigger", url)
        return
    slug = _slug(label, "info")
    inv.add(
        f"trigger:{label}",
        f"{slug}_trigger",
        {"hint": "dialog_trigger", "label": label, "root": trigger},
        kind="dialog_trigger",
        url=url,
        viewport=vp,
        visible=bool(d.get("visible")),
        dialog=f"dialog:{label}",
    )
    dlg = locator(d.get("dialog"), "container")
    if dlg is None and d.get("dialog_label"):
        dlg = {"any_of": [{"role": "dialog", "name": _label(d["dialog_label"]), "match": "prefix"}]}
    if dlg is None:
        return  # closed by Escape (close_dialog_step), checked by the dialog roots
    popup: dict[str, Any] = {"hint": "popup", "label": label, "root": dlg}
    if (close := locator(d.get("close"), "control")) is not None:
        popup["parts"] = {"close": close}
    trigger_id = (inv.entries.get(f"trigger:{label}") or {}).get("component", {}).get("id")
    if trigger_id:
        # Opened on screen by a reveal cue, by its trigger (owner decision 2026-11-11).
        popup["reveal"] = _with_summary(
            {"kind": "dialog", "trigger": trigger_id}, d.get("text"), label
        )
    inv.add(f"dialog:{label}", slug, popup, kind="popup", url=url, viewport=vp, visible=False)


def _unique_labels(labels: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    return [x for x in labels if not (x.casefold() in seen or seen.add(x.casefold()))]


def _carousel(inv: _Inventory, c: Mapping[str, Any], url: str, vp: str) -> None:
    """A carousel: its slides (each by its heading or picture's words, else its place) and
    the controls that step through them, opened on screen by a reveal cue, never a tool."""
    root = locator(c.get("root"), "container")
    steps = {
        name: loc
        for name, key in (
            (limits.REVEAL_NEXT_PART, "next"),
            (limits.REVEAL_PREVIOUS_PART, "previous"),
        )
        if (loc := locator(c.get(key), "control")) is not None
    }
    slides = list(c.get("slides") or [])
    what = f"carousel {_label(c.get('label')) or '?'}"
    if root is None or not steps or len(slides) < 2 or not c.get("slide"):
        inv.skip(what, "no stable hook for it, its slides or a control that steps them", url)
        return
    names = [_label(s.get("label")) or f"{i + 1}" for i, s in enumerate(slides)]
    if len({n.casefold() for n in names}) != len(names):
        names = [f"{i + 1}" for i in range(len(slides))]
    options = [
        _with_summary({"label": n}, s.get("text"), n) for n, s in zip(names, slides, strict=True)
    ][: limits.REVEAL_OPTIONS_MAX]
    label = _label(c.get("label")) or (names[0] if not names[0].isdigit() else "Carousel")
    inv.add(
        f"carousel:{label}",
        _slug(label, "carousel"),
        {
            "hint": "carousel",
            "label": label,
            "root": root,
            "parts": {
                limits.REVEAL_SLIDE_PART: {"any_of": [{"css_stable": str(c["slide"])}]},
                **steps,
            },
            "reveal": {"kind": "carousel", "options": options},
        },
        kind="carousel",
        url=url,
        viewport=vp,
        visible=bool(c.get("visible")),
    )


def _grid(inv: _Inventory, g: Mapping[str, Any], url: str, vp: str) -> None:
    """The listing grid: its cards are the component's rows (`ref` from the card's link,
    `text` and `name` its NAME: the title heading, else the title link's attribute, else the
    picture's alt, never a badge or a label drawn on the card, F3, nor a collection, brand or
    category line beside the title), read by `reads.listing`."""
    root = locator(g.get("root"), "container")
    tag = str(g.get("card_tag") or "")
    root_tag = str((g.get("root") or {}).get("tag") or "")
    if root is None and g.get("root_tag_unique") and _TAG.fullmatch(root_tag):
        root = {"any_of": [{"css_stable": root_tag}]}  # the one <x-grid> on the page
    card_css = _card_css(tag, g.get("card_hook"))
    if root is None and card_css and (card_css != tag or "-" in tag):
        # No hook on the grid, but every card carries one (or is a custom element): the
        # cards are found on the whole page.
        root = {"any_of": [{"css_stable": "body"}]}
    structural = g.get("structural") or {}
    if (
        root is None
        and isinstance(structural, dict)
        and structural.get("landmark") in _LANDMARKS
        and _STRUCTURAL_ROWS.fullmatch(str(structural.get("rows") or ""))
    ):
        # No hook anywhere: the cards by structure inside the page's one main landmark
        # (the inspector kept it only when it finds exactly the grid's cards there).
        root = {"any_of": [{"css_stable": structural["landmark"]}]}
        card_css = str(structural["rows"])
    if root is None or not card_css:
        inv.skip("listing grid", "no stable hook for the grid's container or its cards", url)
        return
    first_line: dict[str, Any] = {"from": "text", "transform": "first_line"}
    name = g.get("name") or {}
    if name.get("from") == "text" and (name.get("css") or name.get("tag")):
        # The card's title heading (the inspector's `css` finds exactly it on each card),
        # never a collection, brand or category line beside it.
        text: dict[str, Any] = {
            "from": "text",
            "target": {"any_of": [{"css_stable": str(name.get("css") or name["tag"])}]},
            "transform": "trim",
            "fallbacks": [first_line],
        }
    elif name.get("from") == "text":
        text = {
            "from": "text",
            "target": {"any_of": [{"css_stable": "[role='heading']"}]},
            "transform": "trim",
            "fallbacks": [first_line],
        }
    elif name.get("from") == "attr" and name.get("attr") in ("title", "aria-label"):
        attr = str(name["attr"])
        text = {
            "from": "attr",
            "name": attr,
            "target": {"any_of": [{"css_stable": f"a[href][{attr}]"}]},
            "fallbacks": [first_line],
        }
    elif name.get("from") == "alt":
        text = {
            "from": "attr",
            "name": "alt",
            "target": {"any_of": [{"css_stable": "img[alt]"}]},
            "fallbacks": [first_line],
        }
    else:
        text = first_line
    inv.add(
        "grid",
        "listing_grid",
        {
            "hint": "listing_grid",
            "label": "Listing",
            "root": root,
            "rows": {
                "each": {"any_of": [{"css_stable": card_css}]},
                "fields": {
                    "ref": {
                        "from": "attr",
                        "name": "href",
                        "target": {"any_of": [{"css_stable": "a[href]"}]},
                    },
                    "text": text,
                    # The watcher leads a card's text with its `name`: the same title,
                    # without the first-line fallback (that line may be a collection line).
                    **(
                        {"name": {k: v for k, v in text.items() if k != "fallbacks"}}
                        if text is not first_line
                        else {}
                    ),
                },
            },
        },
        kind="listing_grid",
        url=url,
        viewport=vp,
        visible=True,
        cards=g.get("cards"),
    )
    if "grid" in inv.entries:
        inv.grid = str(inv.entries["grid"]["component"]["id"])


# ─── Forms (folded in from the assisted declarations: one inventory) ─────────

FIELD_TYPES: Final = {
    "text": "text", "search": "text", "url": "text", "email": "email", "tel": "tel",
    "number": "number", "date": "date",
}  # fmt: skip
#: Input types that take no typed text. Any other type a browser does not know
#: (`type="rut"`, `type="fono"`) is a text box, as the browser draws it (Confuturo
#: 2026-11-10: the quote form's RUT and phone fields were skipped).
NOT_TYPED_INPUTS: Final = frozenset({
    "checkbox", "radio", "hidden", "submit", "button", "reset", "image", "file",
    "password", "range", "color", "time", "datetime-local", "month", "week",
})  # fmt: skip
#: A field's purpose by its own words (label, aria-label, placeholder, name, autocomplete).
PURPOSES: Final = (
    ("email", re.compile(r"e-?mail", re.I)),
    ("phone", re.compile(r"phone|mobile|\btel\b|whats ?app number", re.I)),
    ("dob", re.compile(r"birth|\bdob\b|bday", re.I)),
    ("company", re.compile(r"company|organi[sz]ation|business name", re.I)),
    ("postcode", re.compile(r"post ?code|zip|pin ?code|postal", re.I)),
    ("city", re.compile(r"\bcity\b|\btown\b", re.I)),
    ("address", re.compile(r"address|street|\bline ?[12]\b", re.I)),
    ("quantity", re.compile(r"quantity|\bqty\b|how many", re.I)),
    ("date", re.compile(r"\bdate\b|\bday\b", re.I)),
    ("name", re.compile(r"name", re.I)),
    ("message", re.compile(r"message|comment|enquiry|inquiry|question|details|notes?\b", re.I)),
)
#: A field's length when the page sets none (FieldMeta.max_length is required).
DEFAULT_MAX: Final = {
    "email": 254, "phone": 20, "name": 80, "company": 120, "postcode": 12, "city": 80,
    "address": 200, "dob": 10, "date": 10, "quantity": 6, "message": 2000, "other": 200,
}  # fmt: skip
COUPON_WORDS: Final = re.compile(r"coupon|discount|promo|voucher|gift ?card", re.I)
SWITCHER_WORDS: Final = (
    ("currency", re.compile(r"currenc", re.I)),
    ("language", re.compile(r"language|locale|\blang\b", re.I)),
    ("region", re.compile(r"country|region|market|ship(?:ping)? to", re.I)),
)
PLACEHOLDER_OPTION: Final = re.compile(
    r"^(?:|-+|select.*|choose.*|please (?:select|choose).*|\W*)$", re.I
)


def _control_words(c: Mapping[str, Any]) -> list[str]:
    return [str(c[k]) for k in ("label", "aria_label", "name", "id", "placeholder") if c.get(k)]


def _is_secret(c: Mapping[str, Any]) -> bool:
    if c.get("type") in ("password", "file"):
        return True
    if c.get("autocomplete") and refused.is_secret_autocomplete(str(c["autocomplete"])):
        return True
    # A national id is the visitor's to type, yet the form declares it so the brain can
    # point at it (sitekit `is_national_id`); the executor never types it.
    return any(
        refused.is_secret_field(w) and not refused.is_national_id(w) for w in _control_words(c)
    )


def _is_consent(c: Mapping[str, Any]) -> bool:
    return refused.is_consent_control(
        {"tag": c.get("tag"), "type": c.get("type"), "role": c.get("role"),
         "words": _control_words(c), "options": [str(o) for o in c.get("options") or []]}
    )  # fmt: skip


def _consent_kind(c: Mapping[str, Any]) -> str:
    role = (str(c.get("role") or "").split() or [""])[0].lower()
    if role in ("switch", "combobox", "listbox"):
        return role
    if role in ("radiogroup", "radio") or c.get("type") == "radio":
        return "radio_group"
    return "select" if c.get("tag") == "select" else "checkbox"


def purpose_of(c: Mapping[str, Any], field_type: str) -> str:
    """The nearest purpose by the field's own words, its label first; `other` when none."""
    if field_type == "email":
        return "email"
    if field_type == "tel":
        return "phone"
    for key in ("label", "aria_label", "placeholder", "name", "autocomplete"):
        words = c.get(key)
        if key in ("label", "aria_label") and refused.is_consent_label(str(words or "")):
            continue  # a consent sentence beside the field is not the field's words
        for purpose, pattern in PURPOSES:
            if (
                words
                and pattern.search(str(words))
                and not (field_type == "select" and purpose == "message")
            ):
                return purpose
    return {"textarea": "message", "date": "date"}.get(field_type, "other")


def _field_type(c: Mapping[str, Any]) -> str | None:
    tag = c.get("tag")
    if tag == "textarea":
        return "textarea"
    if tag == "select":
        return "select"
    if tag == "input":
        kind = str(c.get("type") or "text").strip().lower()
        return None if kind in NOT_TYPED_INPUTS else FIELD_TYPES.get(kind, "text")
    return None


def _options(c: Mapping[str, Any]) -> list[str]:
    out: list[str] = []
    for o in c.get("options") or []:
        text = str(o).strip()[: limits.FORM_FIELD_OPTION_MAX_CHARS]
        if text and not PLACEHOLDER_OPTION.match(text) and text not in out:
            out.append(text)
    return out[: limits.FORM_FIELD_OPTIONS_MAX]


def _part_name(text: str, taken: set[str], fallback: str) -> str:
    base = _slug(text, fallback, 28)
    name, n = base, 2
    while name in taken:
        name, n = f"{base}_{n}", n + 1
    taken.add(name)
    return name


def _submit(
    f: Mapping[str, Any], *, behind: bool = False
) -> tuple[dict[str, Any] | None, str | None]:
    """The form's submit (pointed at, never pressed by a form tool) and its own words. A
    form `behind` its opener draws nothing until opened, its submit included."""
    for sub in f.get("submits") or []:
        if sub.get("type") not in ("submit", "image") or not (behind or sub.get("visible", True)):
            continue
        loc = locator(sub, "control")
        if loc is not None:
            return loc, (str(sub.get("words") or "")[: limits.CONTROL_LABEL_MAX_CHARS] or None)
    return None, None


def _forms(
    inv: _Inventory, page: Mapping[str, Any], url: str, vp: str, platform: str | None
) -> None:
    """Each form as a component: a GET search box, a coupon box, a language / region /
    currency switcher, or a form whose typing parts carry sitekit's purposes (consent
    controls as consent parts, never fields; its submit point-only). A form holding a
    password (a login), a secret field, or posting to a private or refused path is left
    out with the reason."""
    for f in page.get("forms") or []:
        where = f"form {f.get('heading') or f.get('n')}"[:120]
        action = str(f.get("action_path") or f.get("action") or "")
        if f.get("in_product_form") or refused.is_add_to_cart_url(action):
            continue  # the item's own add form: the add_to_cart template's
        controls = list(f.get("controls") or [])
        if any(c.get("type") == "password" for c in controls):
            inv.skip(where, "a login or account form: never a tool", url)
            continue
        if _search_box(inv, f, controls, url, vp):
            continue
        if _switcher(inv, f, controls, action, url, vp, platform):
            continue
        if _coupon(inv, f, controls, url, vp):
            continue
        if refused.is_private_path(action) or refused.is_refused_path(action):
            inv.skip(where, "posts to a private or refused path", url)
            continue
        _form(inv, f, controls, where, url, vp)


_FORM_ACTION: Final = re.compile(r"[A-Za-z0-9/_.~%:?=&+-]{1,200}")


def _form_root(f: Mapping[str, Any]) -> dict[str, Any] | None:
    """A form component's root: its own hook, else the <form> by its action attribute or
    its role=search (a css_stable on the form's attributes, never a class). Never the
    part's own locator: the executor finds every part INSIDE the root, so a root that is
    the input itself finds no input."""
    loc = locator(f.get("root"), "container")
    if loc is not None:
        return loc
    if str((f.get("root") or {}).get("tag") or "").lower() != "form":
        return None
    any_of: list[dict[str, Any]] = []
    action = str(f.get("action") or "")
    if _FORM_ACTION.fullmatch(action):
        any_of.append({"css_stable": f"form[action='{action}']"})
    if (f.get("root") or {}).get("role") == "search":
        any_of.append({"css_stable": "form[role='search']"})
    return {"any_of": any_of[: limits.LOCATOR_STRATEGIES_MAX]} if any_of else None


def _search_box(
    inv: _Inventory, f: Mapping[str, Any], controls: list[Any], url: str, vp: str
) -> bool:
    box = next(
        (c for c in controls if c.get("type") == "search" or c.get("role") in ("searchbox", "combobox")
         or (c.get("tag") == "input" and re.search(r"search|\bq\b|^s$", " ".join(_control_words(c)), re.I))),
        None,
    )  # fmt: skip
    if box is None:
        return False
    looks = (
        (f.get("root") or {}).get("role") == "search"
        or box.get("type") == "search"
        or re.search(r"search|[?&]s=", str(f.get("action") or ""), re.I) is not None
    )
    if not looks:
        return False
    if f.get("method") not in (None, "get"):
        inv.skip("search box", "its form posts: only a GET search is NAVIGATE", url)
        return True
    loc = locator(box, "input")
    if loc is None:
        inv.skip("search box", "no form name or stable id for its input", url)
        return True
    root = _form_root(f)
    if root is None:
        inv.skip("search box", "no stable hook for its form (its parts are found inside it)", url)
        return True
    # A box hidden until its opener is used (a magnifier icon, a "Search" toggle): the
    # opener is a part, and the tool opens the box (only when shut) before it types.
    opener = f.get("opener") if not f.get("visible") else None
    parts: dict[str, Any] = {"input": loc}
    submit, _words = _submit(f, behind=bool(opener))
    if submit is not None:
        parts["submit"] = submit
    behind: dict[str, Any] = {}
    if opener:
        open_loc = locator(opener, "control")
        if open_loc is None:
            inv.skip("search box", "hidden until opened, and no stable hook for its opener", url)
            return True
        parts["open"] = open_loc
        behind = {
            "opener": {"part": "open", "closes_with": "toggle"},
            # Shut is read from the opener's own aria-expanded, else from the box's words,
            # which read nothing while it is not drawn (R1).
            "state": {"open": {"read": "aria_expanded", "part": "open"}}
            if opener.get("expanded") in ("true", "false")
            else dict(_BOX_SHOWN),
        }
    inv.add(
        "search_box",
        "search_box",
        {
            "hint": "search_box",
            "label": _label(box.get("label") or box.get("placeholder"), "Search"),
            "root": root,
            "parts": parts,
            **behind,
            "typing_parts": ["input"],
            "fields": {
                "input": {
                    "label": _label(box.get("label") or box.get("placeholder"), "Search"),
                    "type": "text",
                    "purpose": "other",
                    "required": True,
                    "max_length": limits.TOOL_TEXT_ARG_MAX_CHARS,
                }
            },
        },
        kind="search_box",
        url=url,
        viewport=vp,
        visible=bool(f.get("visible")) or bool(opener and opener.get("visible")),
        action=str(f.get("action_path") or f.get("action") or "") or None,
        param=box.get("name"),
    )
    entry = inv.entries.get("search_box")
    if entry is not None:
        _one_search_box(entry, parts.get("open"), drawn=bool(f.get("visible")))
    return True


#: Whether a search box is drawn, read from its own words (none while it is not drawn).
_BOX_SHOWN: Final = {
    "shown": {"read": "text", "source": {"from": "text", "transform": "first_line"}}
}


def _one_search_box(entry: dict[str, Any], open_loc: dict[str, Any] | None, *, drawn: bool) -> None:
    """The responsive header: a box drawn at one width and behind a magnifier at another is
    one search_box (its key is constant, the first sighting kept). Its opener is kept from
    whichever sighting had one; once the box is also seen drawn (`drawn_too`), shut is read
    from the box's own words, since the opener (hidden where the box is drawn) would say
    shut there, and the tool's click on it is optional (`_search_tools`)."""
    comp = entry["component"]
    parts = comp["parts"]
    if open_loc is not None and "open" not in parts:
        parts["open"] = open_loc
        comp["opener"] = {"part": "open", "closes_with": "toggle"}
        comp.setdefault("state", dict(_BOX_SHOWN))
    entry["box_drawn"] = bool(entry.get("box_drawn")) or drawn
    if "open" in parts and entry["box_drawn"]:
        entry["drawn_too"] = True
        comp["state"] = dict(_BOX_SHOWN)


def _switcher(
    inv: _Inventory,
    f: Mapping[str, Any],
    controls: list[Any],
    action: str,
    url: str,
    vp: str,
    platform: str | None,
) -> bool:
    for c in controls:
        if c.get("tag") != "select" and c.get("type") != "radio":
            continue
        words = " ".join([*_control_words(c), action])
        kind = next((k for k, pat in SWITCHER_WORDS if pat.search(words)), None)
        if kind is None or not re.search(
            r"locali[sz]ation|currency|language|locale|country", words, re.I
        ):
            continue
        if f.get("method") == "post" and not refused.LOCALIZATION_PATH.search(
            refused.normalise_path(action)
        ):
            inv.skip(f"{kind} switcher", f"posts to {action!r}: a switcher POSTs only to the"
                     " platform's localization endpoint", url)  # fmt: skip
            return True
        loc = locator(c.get("group") or c, "input" if c.get("tag") == "select" else "container")
        if loc is None:
            inv.skip(f"{kind} switcher", "no stable locator for its control", url)
            return True
        root = _form_root(f)
        if root is None:
            inv.skip(
                f"{kind} switcher",
                "no stable hook for its form (its control is found inside it)",
                url,
            )
            return True
        labels = [
            str(o)[: limits.COMPONENT_LABEL_MAX_CHARS]
            for o in c.get("options") or []
            if str(o).strip()
        ]
        values = [str(v) for v in c.get("values") or []]
        component: dict[str, Any] = {
            "hint": "switcher",
            "label": _label(c.get("label"), kind.capitalize()),
            "root": root,
            "parts": {"control": loc},
            "values": [
                {
                    "label": lab,
                    **(
                        {"site_value": values[i][: limits.COMPONENT_LABEL_MAX_CHARS]}
                        if i < len(values) and values[i] and values[i] != lab
                        else {}
                    ),
                }
                for i, lab in enumerate(labels)
            ],
            "state": {"value": {"read": "select_value", "part": "control"}}
            if c.get("tag") == "select"
            else {"value": {"read": "checked", "part": "control"}},
        }
        submit, _w = _submit(f)
        if submit is not None:
            component["parts"]["submit"] = submit
        inv.add(f"switcher:{kind}", f"switch_{kind}", component, kind="switcher", url=url,
                viewport=vp, visible=bool(f.get("visible")), select=c.get("tag") == "select")  # fmt: skip
        return True
    return False


def coupon_box_of(controls: Sequence[Mapping[str, Any]]) -> Mapping[str, Any] | None:
    """The form's coupon input, or None: a coupon box is a form whose ONE typing field is a
    text input worded as a code (coupon, discount, promo, voucher, gift card). A form that
    also asks for anything else (a name, a phone, a message: a callback, lead or quote
    form) is never a coupon box, whatever one of its fields or tick boxes says, and a
    consent or choice control is never the code box."""
    typing = [
        c for c in controls
        if _field_type(c) is not None and not _is_consent(c) and not _is_secret(c)
    ]  # fmt: skip
    if len(typing) != 1:
        return None
    box = typing[0]
    if box.get("tag") != "input" or _field_type(box) != "text":
        return None
    return box if COUPON_WORDS.search(" ".join(_control_words(box))) else None


def _coupon(inv: _Inventory, f: Mapping[str, Any], controls: list[Any], url: str, vp: str) -> bool:
    box = coupon_box_of(controls)
    if box is None:
        return False
    loc = locator(box, "input")
    apply = next(
        (sub for sub in f.get("submits") or [] if sub.get("type") in ("submit", "button", "")),
        None,
    )
    apply_loc = locator(apply, "control") if apply else None
    if loc is None or apply_loc is None:
        inv.skip("coupon box", "no stable locator for its input or its apply button", url)
        return True
    root = _form_root(f)
    if root is None:
        inv.skip("coupon box", "no stable hook for its form (its parts are found inside it)", url)
        return True
    inv.add(
        "coupon",
        "coupon",
        {
            "hint": "coupon_box",
            "label": _label(box.get("label") or box.get("placeholder"), "Coupon"),
            "root": root,
            "parts": {"input": loc, "apply": apply_loc},
            "typing_parts": ["input"],
            "fields": {
                "input": {
                    "label": _label(box.get("label") or box.get("placeholder"), "Coupon"),
                    "type": "text",
                    "purpose": "other",
                    "required": True,
                    "max_length": 40,
                }
            },
        },
        kind="coupon_box",
        url=url,
        viewport=vp,
        visible=bool(f.get("visible")),
    )
    return True


def _form(
    inv: _Inventory, f: Mapping[str, Any], controls: list[Any], where: str, url: str, vp: str
) -> None:
    parts: dict[str, Any] = {}
    typing: list[str] = []
    fields: dict[str, Any] = {}
    consent: list[dict[str, Any]] = []
    taken: set[str] = set()
    for c in controls:
        what = f"{where}: {str(c.get('label') or c.get('name') or c.get('tag'))[:60]}"
        if _is_secret(c):
            inv.skip(what, "a secret field or file input: never typed into", url)
            continue
        if _is_consent(c):
            label = str(c.get("label") or "").strip()
            if not label or not refused.is_consent_label(label):
                label = next((o for o in _options(c) if refused.is_consent_label(o)), label)
            loc = locator(c.get("group") or c, "control")
            if loc is None or not label:
                inv.skip(what, "a consent control with no stable locator", url)
                continue
            name = _part_name(f"consent {label}", taken, "consent")
            parts[name] = loc
            consent.append({"part": name, "kind": _consent_kind(c),
                            "label": label[: limits.CONSENT_LABEL_MAX_CHARS]})  # fmt: skip
            continue
        field_type = _field_type(c)
        if field_type is None:
            inv.skip(what, "not a typing field: the visitor chooses", url)
            continue
        # The field's own words: a consent sentence printed beside it (picked up as its
        # label) is not its label; its placeholder, aria-label or name stands in.
        own = next(
            (str(c[k]) for k in ("label", "placeholder", "name", "aria_label")
             if c.get(k) and not refused.is_consent_label(str(c[k]))),
            None,
        )  # fmt: skip
        if own is None:
            inv.skip(what, "worded as consent: the visitor fills it", url)
            continue
        loc = locator(c, "input")
        if loc is None:
            inv.skip(what, "no form name or stable id to find it by", url)
            continue
        purpose = purpose_of(c, field_type)
        label = _label(own, "Field")
        name = _part_name(str(c.get("name") or label), taken, "field")
        meta: dict[str, Any] = {
            "label": label,
            "type": field_type,
            "purpose": purpose,
            "required": bool(c.get("required")),
            "max_length": min(
                int(c.get("max_length") or DEFAULT_MAX[purpose]), limits.FORM_FIELD_MAX_CHARS
            ),
        }
        if field_type == "select":
            meta["options"] = _options(c)
        parts[name], fields[name] = loc, meta
        typing.append(name)
    # A form with no hook of its own is found by the element that holds it alone (an id
    # on its wrapper: `#formRRVV > form`, inspect-components.js `holder`). Never a dialog:
    # a form in a pop-up ("Notify me", "Your review") is the dialog's, judged with it.
    holder = f.get("holder") or {}
    in_dialog = holder.get("tag") == "dialog" or holder.get("role") in ("dialog", "alertdialog")
    root = locator(f.get("root"), "container") or (
        None if in_dialog else locator(holder, "container")
    )
    if not typing or root is None:
        inv.skip(where, "no typing field, or no stable hook for the form", url)
        return
    submit, words = _submit(f)
    # A sign-up's submit ("Subscribe", "Join our list"): the form is the visitor's opt-in.
    # Its path alone (/contact) says only that a POST sends visitor data, which a form
    # tool never does (its submit is point-only).
    if words and (
        refused.OPT_IN_LABEL.search(refused.words(words))
        or re.search(r"\b(?:subscribe|sign ?up)\b", words, re.I)
    ):
        inv.skip(where, "a sign-up or opt-in form: the visitor's own act, never a tool", url)
        return
    component: dict[str, Any] = {
        "hint": "form",
        "label": _label(f.get("heading"), "Form"),
        "root": root,
        "parts": parts,
        "typing_parts": typing,
        "fields": fields,
    }
    if submit is not None:
        component["parts"]["submit"] = submit
        component["point_only_parts"] = [{"part": "submit", "label": words or "Submit"}]
    if consent:
        component["consent_parts"] = consent
    # Keyed by its root too: two forms with one heading (an advice form on each product
    # page, each with its own id) are two forms, each with its own fill tool.
    key = f"form:{where}:{json.dumps(root, sort_keys=True)}"
    inv.add(key, _slug(str(f.get("heading") or "form"), "form"), component, kind="form",
            url=url, viewport=vp, visible=bool(f.get("visible")),
            heading=_label(f.get("heading")) or None)  # fmt: skip


def _section(inv: _Inventory, sec: Mapping[str, Any], url: str, vp: str) -> None:
    """A disclosure (details/summary or aria-expanded + aria-controls): a section the
    visitor opens, its toggle the opener (closed by the same toggle)."""
    label = _label(sec.get("label"))
    toggle = locator(sec.get("toggle"), "control")
    panel = locator(sec.get("panel"), "container")
    if not label or toggle is None:
        inv.skip(f"section {label!r}", "no words or no stable hook for its toggle", url)
        return
    if refused.is_commit_label(label):
        inv.skip(f"section {label!r}", "worded as a COMMIT act", url)
        return
    read = (
        {"read": "aria_expanded", "part": "toggle"}
        if sec.get("how") == "aria_expanded"
        else {"read": "text", "source": {"from": "text", "transform": "first_line"}}
    )
    inv.add(
        f"section:{label}",
        _slug(label, "section"),
        {
            "hint": "section",
            "label": label,
            "root": panel or toggle,
            "parts": {"toggle": toggle},
            "opener": {"part": "toggle", "closes_with": "toggle"},
            "state": {"open": read},
            **(
                {"reveal": _with_summary({"kind": "section"}, sec.get("text"), label)}
                if panel is not None
                else {}
            ),
        },
        kind="section",
        url=url,
        viewport=vp,
        visible=bool(sec.get("visible")),
        how=sec.get("how"),
    )


def _hidden_grid_section(inv: _Inventory, h: Mapping[str, Any], url: str, vp: str) -> bool:
    """A grid hidden until its opener is used (a tab, a toggle, a role-less div): a section
    whose toggle is that opener and whose root is the grid, merged with the section the
    same opener already is. False when no opener shows it or it has no stable hook."""
    opener = h.get("opener") or None
    if not opener:
        return False
    label = _label(opener.get("text"))
    toggle = locator(opener, "control")
    grid = locator(h.get("root"), "container")
    if not label or toggle is None or grid is None:
        inv.skip(
            f"hidden grid opened by {label!r}",
            "no words or no stable hook for the opener or the grid",
            url,
        )
        return False
    if refused.is_commit_label(label):
        return False
    _section(
        inv,
        {
            "label": label,
            "toggle": opener,
            "panel": h.get("root"),
            "how": "aria_expanded"
            if opener.get("expanded") in ("true", "false")
            else h.get("opener_how"),
            "visible": bool(opener.get("visible")),
        },
        url,
        vp,
    )
    if (entry := inv.entries.get(f"section:{label}")) is not None:
        entry["reveals_grid"] = {"cards": h.get("cards", 0), "how": h.get("opener_how")}
    return True


def _account_sections(inv: _Inventory, page: Mapping[str, Any], url: str, vp: str) -> None:
    """A private page, mapped logged out and read-only: only its sections, to
    point at (point_account_section); no form, no action, nothing read."""
    for sec in page.get("sections") or []:
        label = _label(sec.get("label"))
        root = locator(sec.get("panel"), "container") or locator(sec.get("toggle"), "control")
        if label and root is not None:
            inv.add(f"account:{label}", _slug(label, "account"),
                    {"hint": "account_section", "label": label, "root": root},
                    kind="account_section", url=url, viewport=vp, visible=bool(sec.get("visible")))  # fmt: skip
    for f in page.get("forms") or []:
        root = locator(f.get("root"), "container")
        label = _label(f.get("heading"))
        if label and root is not None:
            inv.add(f"account:{label}", _slug(label, "account"),
                    {"hint": "account_section", "label": label, "root": root},
                    kind="account_section", url=url, viewport=vp, visible=bool(f.get("visible")))  # fmt: skip


def _action(inv: _Inventory, a: Mapping[str, Any], url: str, vp: str) -> None:
    """An action candidate (DS1): a visible control that does not navigate, as its own
    component with the inspector's facts kept beside it for `workflows` (its NEVER
    signals, typing parts, pair and toggle state are judged there, by sitekit's rules)."""
    label = _label(a.get("label"))
    control = locator(a.get("control"), "control")
    if not label or control is None:
        inv.skip(f"action {label!r}", "no words or no stable hook for the control", url)
        return
    parts: dict[str, Any] = {"control": control}
    state: dict[str, Any] = {}
    acts: dict[str, Any] = {"part": "control", "label": label}
    for attr, read in (("pressed", "aria_pressed"), ("checked", "aria_checked")):
        if a.get(attr) in ("true", "false"):
            state["on"] = {"read": read, "part": "control"}
            acts["toggles"] = state["on"]
            break
    pair = a.get("pair") or None
    if pair and (undo := locator(pair, "control")) is not None:
        parts["undo"] = undo
        acts["undo_part"] = "undo"
    root = locator(a.get("box"), "container") or control
    if not state:
        state["text"] = {"read": "text", "source": {"from": "text"}}
    inv.add(
        f"action:{label}",
        _slug(label, "action"),
        {
            "hint": "action_button",
            "label": label,
            "root": root,
            "parts": parts,
            "state": state,
            "actions": [acts],
        },
        kind="action",
        url=url,
        viewport=vp,
        visible=True,
        candidate=dict(a),
    )


def _with_reveals(
    inv: _Inventory, pages: Sequence[Mapping[str, Any]]
) -> Iterator[Mapping[str, Any]]:
    """Each rendered page, then what reveal mode read once each opener was open (the same
    page with its drawer, accordion or tab shown: the components only it draws are found
    there). Refused and never-clicked openers are named in `left_out`."""
    for page in pages:
        yield page
        found = page.get("reveal") or {}
        url = str(page.get("url") or "?")
        for r in found.get("refused") or []:
            inv.skip(f"opener {r.get('label')!r}", str(r.get("refused")), url)
        for r in found.get("skipped") or []:
            inv.skip(f"opener {r.get('label')!r}", f"not revealed: {r.get('why')}", url)
        for r in found.get("reveals") or []:
            if isinstance(r.get("result"), Mapping):
                yield r["result"]


def inventory(
    pages: Sequence[Mapping[str, Any]],
    page_type: str,
    *,
    kind: str | None = None,
    label: str | None = None,
    platform: str | None = None,
) -> dict[str, Any]:
    """The page type's components from every rendered page given (see the module doc)."""
    inv = _Inventory(page_type, kind)
    private = bool(pages) and all(refused.is_private_path(str(p.get("url") or "")) for p in pages)
    for page in _with_reveals(inv, pages):
        url = str(page.get("url") or "?")
        vp = _viewport(page)
        inv.pages.append({"url": url, "viewport": vp})
        if private:
            _account_sections(inv, page, url, vp)
            continue
        _forms(inv, page, url, vp, platform)
        for sec in page.get("sections") or []:
            _section(inv, sec, url, vp)
        for act in page.get("actions") or []:
            _action(inv, act, url, vp)
        panels: list[Any] = list(page.get("panels") or [])
        # Grids whose cards the visitor never sees (a search app hid the theme's, W8-D), or
        # sees only once an opener is used (a tab, a toggle): that one is a section.
        for h in page.get("hidden_grids") or []:
            if _hidden_grid_section(inv, h, url, vp):
                continue
            root = h.get("root") or {}
            name = "".join(
                f"{k}{root[v]}" for k, v in (("#", "id"), ("data-testid=", "testid")) if root.get(v)
            )
            inv.skip(
                f"listing grid <{root.get('tag') or '?'}{' ' + name if name else ''}>",
                f"hidden from the visitor ({h.get('why') or 'not drawn'}): "
                f"{h.get('visible_cards', 0)} of its {h.get('cards', 0)} cards drawn; "
                "never the listing",
                url,
            )
        if (g := page.get("grid")) and inv.grid is None:
            _grid(inv, g, url, vp)
        for f in page.get("facets") or []:
            _facet(inv, f, panels, url, vp)
        for r in page.get("ranges") or []:
            _range(inv, r, panels, url, vp)
        for s in page.get("sorts") or []:
            _sort(inv, s, panels, url, vp)
        for p in page.get("pagination") or []:
            _pagination(inv, p, url, vp)
        for lm in page.get("load_more") or []:
            _single(
                inv,
                "load_more",
                "load_more",
                "load_more",
                "Load more",
                lm.get("button"),
                "button",
                url,
                vp,
                bool(lm.get("visible")),
                lm.get("box"),
            )
        for m in page.get("infinite") or []:
            if (loc := locator(m.get("marker"), "container")) is not None:
                inv.add(
                    "infinite",
                    "grid_end",
                    {"hint": "infinite_scroll", "label": "End of the grid", "root": loc},
                    kind="infinite_scroll",
                    url=url,
                    viewport=vp,
                    visible=False,
                )
        for a in page.get("active_filters") or []:
            root = locator(a.get("root"), "container")
            if root is None:
                inv.skip("active filters", "no stable hook for the chips' container", url)
                continue
            comp: dict[str, Any] = {
                "hint": "active_filters",
                "label": _label(a.get("label"), "Active filters"),
                "root": root,
                "state": {"chips": {"read": "text", "source": {"from": "text"}}},
            }
            if (clear := locator(a.get("clear"), "control")) is not None:
                comp["parts"] = {"clear": clear}
            inv.add(
                "active_filters",
                "active_filters",
                comp,
                kind="active_filters",
                url=url,
                viewport=vp,
                visible=bool(a.get("visible")),
            )
        for p in panels:
            key = _panel_key(p)
            if not key:
                continue
            # Every opener of this drawer (the inspector lists them in page order): one
            # component the executor resolves at either width.
            opener = openers_locator(p.get("openers") or [p.get("open") or {}])
            if opener is None:
                inv.skip("filter panel opener", "no stable hook for the button that opens it", url)
                continue
            comp = {
                "hint": "filter_panel",
                "label": _label(p.get("label"), "Filter"),
                "root": opener,
            }
            if any(
                (o or {}).get("expanded") in ("true", "false")
                for o in p.get("openers") or [p.get("open")]
            ):
                # Read before the click, so a tool never closes a drawer that is already open.
                comp["state"] = {"expanded": {"read": "aria_expanded"}}
            inv.add(
                key,
                "filter_panel_open",
                comp,
                kind="filter_panel",
                url=url,
                viewport=vp,
                visible=bool(p.get("visible")),
            )
            # A <details> drawer is drawn (its summary) open or shut: its component is what
            # only the OPEN drawer draws, the first hooked element inside it (R1).
            root = (
                locator(p.get("body"), "container")
                if p.get("details")
                else locator(p.get("root"), "container")
            )
            if root is None:
                inv.skip("filter panel", "no stable hook for the panel", url)
                continue
            parts = {
                n: loc
                for n in ("apply", "clear", "close")
                if (loc := locator(p.get(n), "control")) is not None
            }
            comp = {
                "hint": "filter_panel",
                "label": _label(p.get("label"), "Filters"),
                "root": root,
                # Its first words, read only while it is drawn: empty means shut, so a tool
                # opens it only then (its opener says nothing of aria-expanded).
                "state": {
                    "shown": {"read": "text", "source": {"from": "text", "transform": "first_line"}}
                },
            }
            if parts:
                comp["parts"] = parts
            inv.add(
                f"{key}:panel",
                "filter_panel",
                comp,
                kind="filter_panel",
                url=url,
                viewport=vp,
                visible=False,
                opener=key,
            )
        for f in [*(page.get("facets") or []), *(page.get("ranges") or [])]:
            # A form-level Apply button (outside a drawer): one shared component.
            if f.get("apply") and not isinstance(f.get("panel"), int):
                _single(
                    inv,
                    "filters_apply",
                    "filters_apply",
                    "filter_panel",
                    "Apply",
                    f["apply"],
                    None,
                    url,
                    vp,
                    True,
                )
        for d in page.get("dialogs") or []:
            _dialog(inv, d, url, vp)
        for c in page.get("carousels") or []:
            _carousel(inv, c, url, vp)
        for t in page.get("tabs") or []:
            root = locator(t.get("root"), "container")
            texts = dict(
                zip([_label(x) for x in t.get("tabs") or []], t.get("texts") or [], strict=False)
            )
            labels = [_label(x) for x in t.get("tabs") or []]
            labels = [x for x in labels if x and not refused.is_commit_label(x)]
            if root is None or len(labels) < 2:
                inv.skip("tabs", "no stable hook for the tab list, or fewer than two tabs", url)
                continue
            inv.add(
                "tabs",
                "tabs",
                {
                    "hint": "tabs",
                    "label": _label(t.get("label"), "Tabs"),
                    "root": root,
                    "values": [{"label": x} for x in labels],
                    "state": {"selected": {"read": "aria_selected"}},
                    "parts": {limits.REVEAL_TAB_PART: {"any_of": [{"css_stable": "[role='tab']"}]}},
                    "reveal": {
                        "kind": "tabs",
                        "options": [
                            _with_summary({"label": x}, texts.get(x), x)
                            for x in _unique_labels(labels)[: limits.REVEAL_OPTIONS_MAX]
                        ],
                    },
                },
                kind="tabs",
                url=url,
                viewport=vp,
                visible=bool(t.get("visible")),
            )
            inv.add(
                "tab_panel",
                "tab_panel",
                {
                    "hint": "tabs",
                    "label": "Tab panel",
                    "root": {"any_of": [{"css_stable": "[role='tabpanel']"}]},
                    "state": {"text": {"read": "text", "source": {"from": "text"}}},
                },
                kind="tab_panel",
                url=url,
                viewport=vp,
                visible=True,
            )
        for o in page.get("overlays") or []:
            root = locator(o.get("root"), "container")
            if root is None:
                inv.skip(f"{o.get('kind')} popup", "no stable hook", url)
                continue
            oid = _slug(str(o.get("kind")), "popup").replace("_", "-")
            entry: dict[str, Any] = {
                "id": oid,
                "label": _label(o.get("label"), str(o.get("kind"))),
                "root": root,
                "kind": o.get("kind"),
            }
            close = locator(o.get("close"), "control")
            if close is not None and o.get("kind") != "cookie":
                entry["close"] = close  # never a cookie banner's (Call 6)
            try:
                bundle.Overlay.model_validate(entry)
            except ValidationError:
                continue
            inv.overlays.setdefault(oid, entry)
        for b in page.get("builtins") or []:
            item = {
                "hint": b.get("hint"),
                "label": _label(b.get("label") or (b.get("el") or {}).get("text")),
                "note": b.get("note"),
                "page": url,
            }
            if not any(
                x["hint"] == item["hint"] and x["label"] == item["label"] for x in inv.builtins
            ):
                inv.builtins.append(item)
    components = [inv.entries[k] for k in inv.order]
    reads: dict[str, Any] = {}
    if inv.grid is not None:
        listing: dict[str, Any] = {"grid": inv.grid}
        pag = next((e for e in components if e["kind"] == "pagination"), None)
        if pag and "page" in (pag["component"].get("state") or {}):
            listing["page"] = {"component": pag["component"]["id"], "state": "page"}
        sort = next((e for e in components if e["kind"].startswith("sort")), None)
        if sort:
            listing["sort"] = {"component": sort["component"]["id"], "state": "value"}
        act = next((e for e in components if e["kind"] == "active_filters"), None)
        if act:
            listing["active_filters"] = {"component": act["component"]["id"], "state": "chips"}
        reads["listing"] = listing
    return {
        "page_type": page_type,
        "label": label or page_type.replace("-", " ").replace("_", " ").capitalize(),
        "kind": kind or ("listing" if inv.grid else None),
        "private": private,
        "pages": inv.pages,
        "components": components,
        "reads": reads,
        "overlays": list(inv.overlays.values()),
        "builtins": inv.builtins,
        "left_out": inv.left_out,
    }


#: The forms every inventory found, by page type: what the test kit's validate_bundle.py
#: (`next_step_form_unwired`) holds each brief next step's page to.
FORMS_FILE: Final = "checks/forms.json"


def forms_record(result: Mapping[str, Any]) -> dict[str, Any]:
    """One page type's entry in `FORMS_FILE`: the pages its inventory inspected and every
    form it found there (component id, label, root, the pages it was seen on, whether it
    has its own submit and consent the visitor gives)."""
    return {
        "pages": list(dict.fromkeys(str(p.get("url")) for p in result.get("pages") or [])),
        "forms": [
            {
                "component": e["component"]["id"],
                "label": e["component"].get("label"),
                "root": e["component"].get("root"),
                "seen_on": list(e.get("seen_on") or []),
                "submit": "submit" in (e["component"].get("parts") or {}),
                "consent": bool(e["component"].get("consent_parts")),
            }
            for e in result.get("components") or []
            if e.get("kind") == "form"
        ],
    }


def record_forms(outputs: Path, result: Mapping[str, Any]) -> None:
    """Write (replace) the page type's entry in `outputs`/`FORMS_FILE`; a private page
    type (mapped read-only, no form is ever acted on) records nothing."""
    if result.get("private"):
        return
    path = outputs / FORMS_FILE
    doc = _load(path) or {}
    page_types = dict(doc.get("page_types") or {})
    page_types[str(result["page_type"])] = forms_record(result)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"schema_version": "1", "page_types": page_types}, indent=1, ensure_ascii=False)
        + "\n",
        encoding="utf-8",
    )


# ─── workflows: tool drafts ───────────────────────────────────────────────────


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]{4,}", text.lower()) if w not in _STOPWORDS}


def _title(preferred: str, fallback: str, labels: Iterable[str] = ()) -> str:
    """The customer-visible title (condition C3): the preferred wording when it and every
    site label in it pass `tools.title_refusal` as the site wrote them (a lower-cased label
    must not hide a person's name), else the plain general one."""
    if tools.title_refusal(preferred) is None and all(
        tools.title_refusal(label) is None for label in labels
    ):
        return preferred
    return fallback


def _description(preferred: str, fallback: str, labels: Iterable[str] = ()) -> str:
    """The agent's one line (§5): the preferred wording when it and its labels pass
    `tools.description_refusal`, else the plain general one."""
    if (
        len(preferred) <= limits.TOOL_DESCRIPTION_MAX_CHARS
        and tools.description_refusal(preferred) is None
        and all(tools.description_refusal(label) is None for label in labels)
    ):
        return preferred
    return fallback


def _either(words: Sequence[str], last: str = "or", language: str | None = None) -> str:
    """ "a", "a or b", "a, b or c" (the joining word in the site's language)."""
    words = list(words)
    if len(words) <= 1:
        return "".join(words)
    return ", ".join(words[:-1]) + f" {_w(language, last)} " + words[-1]


def _filter_title(phrases: Sequence[str], language: str | None = None) -> str:
    """ "Filter by plant type, size, light or location": every facet the tool sets, in the
    page's order; when that is over the title limit, the first ones that fit "and more"."""
    for k in range(len(phrases), 0, -1):
        title = (
            _w(language, "filter_by", facets=_either(phrases, language=language))
            if k == len(phrases)
            else _w(language, "filter_by_more", facets=", ".join(phrases[:k]))
        )
        if len(title) <= limits.TOOL_TITLE_MAX_CHARS:
            return title
    return _w(language, "filter_listing")


def _arg_name(label: str, taken: set[str]) -> str:
    base = _slug(_phrase(label), "value", 28)
    name, n = base, 2
    while name in taken:
        name, n = f"{base}_{n}", n + 1
    taken.add(name)
    return name


def _ref(component: str, part: str | None = None) -> dict[str, Any]:
    return {"component": component, "part": part} if part else {"component": component}


def _labels(entry: Mapping[str, Any]) -> list[str]:
    return [v["label"] for v in entry["component"].get("values") or []]


def _value_match(entry: Mapping[str, Any]) -> str:
    """`value` when every value's site value is its label (robust to counts in the label),
    else the label, ignoring case."""
    values = entry["component"].get("values") or []
    if values and all(v.get("site_value") == v["label"] for v in values):
        return "value"
    return "label_casefold"


def _test_values(entry: Mapping[str, Any], n: int = 2) -> list[str]:
    """C1: distinct values the kit tries, positive counts first (a zero count proves nothing)."""
    values = entry["component"].get("values") or []
    good = [v["label"] for v in values if v.get("count") is None or v["count"] > 0]
    return (good or [v["label"] for v in values])[:n]


def _components_named(node: Any) -> set[str]:
    """Every component a draft tool's steps and `when` name (`{"component": id}`)."""
    found: set[str] = set()
    if isinstance(node, dict):
        if isinstance(node.get("component"), str):  # pyright: ignore[reportUnknownMemberType]
            found.add(node["component"])  # pyright: ignore[reportUnknownArgumentType]
        for value in node.values():  # pyright: ignore[reportUnknownVariableType]
            found |= _components_named(value)
    elif isinstance(node, list):
        for value in node:  # pyright: ignore[reportUnknownVariableType]
            found |= _components_named(value)
    return found


class _Drafts:
    def __init__(self, inv: Mapping[str, Any], language: str | None = None) -> None:
        self.inv = inv
        #: The site's language: the drafted wording's (`_w`).
        self.language = language
        self.pt = str(inv["page_type"])
        self.kind = inv.get("kind")
        self.entries: list[dict[str, Any]] = list(inv["components"])
        self.by_key = {e["component"]["id"]: e for e in self.entries}
        self.drafts: list[dict[str, Any]] = []
        self.refused: list[dict[str, Any]] = []

    def of(self, kind: str) -> list[dict[str, Any]]:
        return [e for e in self.entries if e["kind"] == kind]

    def find(self, key_kind: str) -> dict[str, Any] | None:
        return next((e for e in self.entries if e["kind"] == key_kind), None)

    def comp_id(self, entry: Mapping[str, Any] | None) -> str | None:
        return entry["component"]["id"] if entry else None

    def add(
        self,
        tool: dict[str, Any],
        *,
        rank: int,
        why: str,
        test: list[dict[str, Any]],
        words: str,
        pair: str | None = None,
        reversibility: str | None = None,
        dry_run_first: bool = False,
        needs: str | None = None,
    ) -> None:
        draft: dict[str, Any] = {
            "tool": tool,
            "rank": rank,
            "why": why,
            "test_args": test,
            "words": words,
            "page_type": self.pt,
        }
        if pair is not None:
            draft["pair"] = pair  # its undo tool: kept, capped and dropped together
        if needs is not None:
            draft["needs"] = needs  # the tool it works after (a submit's fill): never without it
        used = _components_named(tool)
        if used and all(self.by_key.get(c, {}).get("viewports") == ["phone"] for c in used):
            draft["viewports"] = ["phone"]  # a control seen only at phone width: proven there too
        if reversibility is not None:
            # REVERSIBLE (unproven): the structural evidence that allows the kit's
            # two-phase proof (its dry run with every non-GET aborted comes first).
            draft["reversibility"] = {"class": "reversible (unproven)", "evidence": reversibility}
        if dry_run_first:
            draft["dry_run_first"] = True
        self.drafts.append(draft)


def _facet_units(facets_: Sequence[dict[str, Any]], slots: int) -> list[list[dict[str, Any]]]:
    """The filter tools for a page type's facets, in the page's order (F2): one tool per facet
    when `slots` (what the per-context budget leaves) allows, else facets that apply the same
    way (same drawer, same Apply) share tools of at most `TOOL_ARGS_MAX` arguments: the first
    facets keep a tool of their own and the later ones are grouped, using every slot there is.
    A link list is always its own tool (each value is a link)."""
    if len(facets_) <= slots:
        return [[e] for e in facets_]
    links = [e for e in facets_ if e["kind"] == "links_facet"]
    segments: dict[tuple[str, str | None], list[dict[str, Any]]] = {}
    for e in facets_:
        if e["kind"] != "links_facet":
            segments.setdefault((str(e.get("apply")), e.get("panel")), []).append(e)
    room = slots - len(links)
    need = {k: -(-len(m) // limits.TOOL_ARGS_MAX) for k, m in segments.items()}
    spare = max(0, room - sum(need.values()))
    tools_for: dict[tuple[str, str | None], int] = {}
    for k, members in segments.items():
        extra = min(spare, len(members) - need[k])
        tools_for[k] = need[k] + extra
        spare -= extra
    units: list[list[dict[str, Any]]] = [[e] for e in links]
    for k, members in segments.items():
        g = tools_for[k]
        n = len(members)
        singles = (
            n if g >= n else max(0, (limits.TOOL_ARGS_MAX * g - n) // (limits.TOOL_ARGS_MAX - 1))
        )
        units += [[e] for e in members[:singles]]
        rest, groups = members[singles:], g - singles
        if rest and groups > 0:
            even, over = divmod(len(rest), groups)  # the later groups take one more
            at = 0
            for i in range(groups):
                size = even + (1 if i >= groups - over else 0)
                units.append(rest[at : at + size])
                at += size
    order = {id(e): i for i, e in enumerate(facets_)}
    return sorted((u for u in units if u), key=lambda u: order[id(u[0])])


def _filter_tools(d: _Drafts, slots: int) -> None:
    """filter_listing: one tool per facet when the budget allows, else grouped (F2)."""
    facets_ = [e for e in d.entries if e["kind"].endswith("_facet")]
    active = d.find("active_filters")
    for chunk in _facet_units(facets_, max(slots, 0)):
        if chunk[0]["kind"] == "links_facet":
            _link_filter_tool(d, chunk[0], active)
            continue
        apply, panel_key = str(chunk[0].get("apply")), chunk[0].get("panel")
        taken: set[str] = set()
        args: list[dict[str, Any]] = []
        named: list[tuple[str, dict[str, Any]]] = []
        steps: list[dict[str, Any]] = [{"type": "read_state", "of": "cards", "save_as": "before"}]
        opening, shown_ref = _open_steps(d, panel_key)
        # A choice that applies at once may reload the page and shut the drawer again: each
        # value then opens it first (only when shut), inside its own for_each turn.
        each_opens = apply == "instant" and bool(opening) and all(e.get("multi") for e in chunk)
        steps += [] if each_opens else opening
        for e in chunk:
            cid = e["component"]["id"]
            labels = _labels(e)
            multi = bool(e.get("multi"))
            name = _arg_name(e["component"]["label"], taken)
            arg: dict[str, Any] = {
                "name": name,
                "kind": "enum_multi" if multi else "enum",
                "values": labels,
                "from_component": cid,
                "required": False,
            }
            args.append(arg)
            named.append((name, e))
            parts = e["component"].get("parts") or {}
            part = "options" if "options" in parts else ("select" if "select" in parts else None)
            choose: dict[str, Any] = {
                "type": "choose_option",
                "group": _ref(cid, part),
                "value": f"{{args.{name}}}",
                "value_match": _value_match(e),
                "control": "select"
                if part == "select"
                else ("button" if e["kind"] == "chips_facet" else "auto"),
            }
            if multi:
                turn = [*(opening if each_opens else []), choose, {"type": "wait_settled"}]
                steps.append({"type": "for_each", "arg": name, "steps": turn})
            else:
                steps.append({**choose, "when": f"args.{name} != null"})
        steps += _apply_steps(d, apply, panel_key)
        steps.append({"type": "wait_settled"})
        steps.append({"type": "assert_changed", "of": "cards", "before_var": "before"})
        read_back: list[dict[str, Any]] = [{"what": "listing"}]
        if active:
            read_back.append(
                {"what": "state", "component": active["component"]["id"], "names": ["chips"]}
            )
        else:
            read_back += [
                {"what": "state", "component": e["component"]["id"],
                 "names": [n for n in ("selected", "applied") if n in (e["component"].get("state") or {})]}
                for e in chunk[:2]
            ]  # fmt: skip
        labels_ = [e["component"]["label"] for e in chunk]
        phrases = [_phrase(x) for x in labels_]
        tool: dict[str, Any] = {
            "id": _tool_id("filter", labels_),
            "title": _title(
                _filter_title(phrases, d.language), _w(d.language, "filter_listing"), labels_
            ),
            "description": _description(
                _filter_description(
                    phrases, multi=all(e.get("multi") for e in chunk), language=d.language
                ),
                _w(d.language, "d_filter_any"),
                labels_,
            ),
            "template": "filter_listing",
            "available_on": [d.pt],
            "when": {
                "requires": [shown_ref or _ref(chunk[0]["component"]["id"])],
                "dialog": "none_open",
            },
            "args": args,
            "steps": steps,
            "read_back": read_back[: limits.TOOL_READ_BACK_MAX],
            "ends": "same_page",
        }
        d.add(
            tool,
            rank=0,
            why=f"listing filter{'s' if len(chunk) > 1 else ''} ({apply})",
            test=_enum_runs(named),
            words=" ".join(labels_) + " filter",
        )


def _filter_description(phrases: Sequence[str], *, multi: bool, language: str | None = None) -> str:
    """One plain sentence for a filter tool (F3), in the site's language."""
    if len(phrases) == 1:
        return _w(language, "d_filter_one_multi" if multi else "d_filter_one", facet=phrases[0])
    return _w(language, "d_filter_many", facets=_either(phrases, "and", language))


def _open_steps(
    d: _Drafts, panel_key: str | None
) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    """The steps that open a filter drawer, only when it is shut (a LOOK), and what the tool
    requires to be shown (the opener: the drawer need not be open already). Shut is read
    from the opener's own aria-expanded, else from the panel's `shown` text (nothing is
    read from a drawer that is not drawn, a closed <details> drawer included, R1). A drawer
    that says neither is never toggled: the tool then needs the panel shown."""
    opener = next((e for e in d.entries if panel_key and e.get("key") == panel_key), None)
    if opener is None:
        return [], None
    cid = opener["component"]["id"]
    if "expanded" in (opener["component"].get("state") or {}):
        return [
            {
                "type": "read_state",
                "of": "state",
                "component": cid,
                "state": "expanded",
                "save_as": "panel_open",
            },
            {"type": "click", "target": _ref(cid), "when": "vars.panel_open != true"},
        ], _ref(cid)
    panel = next((e for e in d.entries if e.get("opener") == panel_key), None)
    if panel is not None and "shown" in (panel["component"].get("state") or {}):
        return [
            {
                "type": "read_state",
                "of": "state",
                "component": panel["component"]["id"],
                "state": "shown",
                "save_as": "panel_open",
            },
            {"type": "click", "target": _ref(cid), "when": "vars.panel_open == null"},
        ], _ref(cid)
    return [], _ref(panel["component"]["id"]) if panel else _ref(cid)


def _apply_steps(d: _Drafts, apply: str, panel_key: str | None) -> list[dict[str, Any]]:
    """The Apply press of a panel_apply filter: the drawer's own, else the form's shared one."""
    if apply != "panel_apply":
        return []
    panel = next((e for e in d.entries if panel_key and e.get("opener") == panel_key), None)
    if panel and "apply" in (panel["component"].get("parts") or {}):
        return [{"type": "click", "target": _ref(panel["component"]["id"], "apply")}]
    shared = next((e for e in d.entries if e.get("key") == "filters_apply"), None)
    return [{"type": "click", "target": _ref(shared["component"]["id"])}] if shared else []


def _enum_runs(named: Sequence[tuple[str, Mapping[str, Any]]]) -> list[dict[str, Any]]:
    """The kit's argument sets (C1): each enum argument with two distinct values over two
    runs, an enum_multi with two values in one run (its for_each path) and another after."""
    runs: list[dict[str, Any]] = [{}, {}]
    for name, e in named:
        vals = _test_values(e, 3)
        if not vals:
            continue
        if e.get("multi"):
            runs[0][name] = vals[:2]
            if len(vals) > 2:
                runs[1][name] = vals[2:3]
            elif len(vals) == 2:
                runs[1][name] = vals[1:2]
        else:
            runs[0][name] = vals[0]
            if len(vals) > 1:
                runs[1][name] = vals[1]
    return [r for r in runs if r]


def _link_filter_tool(d: _Drafts, e: Mapping[str, Any], active: Mapping[str, Any] | None) -> None:
    """A layered-navigation link list: one click per value, each a GET to the filtered page."""
    cid = e["component"]["id"]
    label = e["component"]["label"]
    name = _arg_name(label, set())
    labels = _labels(e)
    arg: dict[str, Any] = {
        "name": name,
        "kind": "enum",
        "values": labels,
        "from_component": cid,
        "required": True,
    }
    link = {
        "any_of": [{"role": "link", "name": f"{{args.{name}}}", "match": "casefold"}],
        "within": e["component"]["root"],
    }
    read_back: list[dict[str, Any]] = [{"what": "listing"}]
    read_back.append(
        {"what": "state", "component": active["component"]["id"], "names": ["chips"]}
        if active
        else {"what": "state", "component": cid, "names": ["selected"]}
    )
    tool: dict[str, Any] = {
        "id": _tool_id("filter", [label]),
        "title": _title(
            _filter_title([_phrase(label)], d.language), _w(d.language, "filter_listing"), [label]
        ),
        "description": _description(
            _w(d.language, "d_filter_open", facet=_phrase(label)),
            _w(d.language, "d_filter_open_any"),
            [label],
        ),
        "template": "filter_listing",
        "available_on": [d.pt],
        "when": {"requires": [_ref(cid)], "dialog": "none_open"},
        "args": [arg],
        "steps": [
            {"type": "read_state", "of": "cards", "save_as": "before"},
            {"type": "click", "target": link},
            {"type": "wait_settled"},
            {"type": "assert_changed", "of": "cards", "before_var": "before"},
        ],
        "read_back": read_back,
        "ends": "same_page",
    }
    d.add(
        tool,
        rank=0,
        why="listing filter (links: each a GET)",
        test=_enum_runs([(name, e)]),
        words=f"{label} filter",
    )


def _range_tools(d: _Drafts) -> None:
    for e in d.of("range"):
        c = e["component"]
        rng = c["range"]
        label = c["label"]
        phrase = re.sub(r"\s*\brange$", "", _phrase(label)) or _phrase(label)
        base = _slug(phrase, "range", 20)
        lo_name, hi_name = f"min_{base}"[:32], f"max_{base}"[:32]
        bounds = {"min": rng["min"], "max": rng["max"]}
        args = [
            {"name": lo_name, "kind": "number", **bounds, "required": False},
            {"name": hi_name, "kind": "number", **bounds, "required": False},
        ]
        steps: list[dict[str, Any]] = [{"type": "read_state", "of": "cards", "save_as": "before"}]
        opening, shown_ref = _open_steps(d, e.get("panel"))
        steps += opening
        if "shown" in (c.get("state") or {}) and "expand" in (c.get("parts") or {}):
            steps += [
                {
                    "type": "read_state",
                    "of": "state",
                    "component": c["id"],
                    "state": "shown",
                    "save_as": "range_open",
                },
                {
                    "type": "click",
                    "target": _ref(c["id"], "expand"),
                    "when": "vars.range_open == null",
                },
            ]
        steps += [
            {
                "type": "type_text",
                "target": _ref(c["id"], "min_input"),
                "arg": lo_name,
                "when": f"args.{lo_name} != null",
            },
            {
                "type": "type_text",
                "target": _ref(c["id"], "max_input"),
                "arg": hi_name,
                "when": f"args.{hi_name} != null",
            },
        ]
        steps += _apply_steps(d, str(e.get("apply")), e.get("panel"))
        steps += [
            {"type": "wait_settled"},
            {"type": "assert_changed", "of": "cards", "before_var": "before"},
        ]
        tool: dict[str, Any] = {
            "id": f"{base}_range",
            "title": _title(
                _w(d.language, "filter_range", facet=phrase),
                _w(d.language, "filter_a_range"),
                [label],
            ),
            "description": _description(
                _w(d.language, "d_range", facet=phrase),
                _w(d.language, "d_range_any"),
                [label],
            ),
            "template": "range_filter",
            "available_on": [d.pt],
            "when": {"requires": [shown_ref or _ref(c["id"])], "dialog": "none_open"},
            "args": args,
            "steps": steps,
            "read_back": [
                {"what": "listing"},
                *(
                    [{"what": "state", "component": c["id"], "names": ["min", "max"]}]
                    if "min" in (c.get("state") or {})
                    else []
                ),
            ],
            "ends": "same_page",
        }
        span = rng["max"] - rng["min"]
        test = [{lo_name: round(rng["min"] + span / 4), hi_name: round(rng["min"] + 3 * span / 4)}]
        d.add(tool, rank=1, why="listing range filter", test=test, words=f"{label} range price")


def _sort_tools(d: _Drafts) -> None:
    for e in [x for x in d.entries if x["kind"].startswith("sort_")]:
        c = e["component"]
        labels = _labels(e)
        arg: dict[str, Any] = {
            "name": "sort",
            "kind": "enum",
            "values": labels,
            "from_component": c["id"],
            "required": True,
        }
        parts = c.get("parts") or {}
        select = "select" in parts or e["kind"] == "sort_select"
        part = "select" if "select" in parts else ("options" if "options" in parts else None)
        opening, shown_ref = _open_steps(d, e.get("panel"))
        steps = [
            {"type": "read_state", "of": "cards", "save_as": "before"},
            *opening,
            {
                "type": "choose_option",
                "group": _ref(c["id"], part),
                "value": "{args.sort}",
                "value_match": "value" if _value_match(e) == "value" else "label_exact",
                "control": "select" if select else "auto",
            },
            *_apply_steps(d, str(e.get("apply")), e.get("panel")),
            {"type": "wait_settled"},
            {"type": "assert_changed", "of": "cards", "before_var": "before"},
        ]
        tool: dict[str, Any] = {
            "id": "sort_listing",
            "title": _w(d.language, "sort_listing"),
            "description": _sort_description(labels, d.language),
            "template": "sort_listing",
            "available_on": [d.pt],
            "when": {"requires": [shown_ref or _ref(c["id"])], "dialog": "none_open"},
            "args": [arg],
            "steps": steps,
            "read_back": [
                {"what": "listing"},
                {
                    "what": "state",
                    "component": c["id"],
                    "names": [n for n in ("value", "applied") if n in (c.get("state") or {})],
                },
            ],
            "ends": "same_page",
        }
        default = e.get("default")
        order_changing = [
            v["label"]
            for v in c.get("values") or []
            if v.get("site_value") != default
            and str(v.get("site_value") or "") not in DEFAULT_SORTS
        ]
        test = [{"sort": v} for v in order_changing[:2]]
        d.add(tool, rank=0, why="listing sort", test=test, words="sort order cheapest newest price")


def _sort_description(labels: Sequence[str], language: str | None = None) -> str:
    """The sort's one line (F1, F3), naming the site's own orders: "Sorts this listing in the
    order the visitor names: featured, best selling or price low to high." When not all of
    them fit, it names the first ones ("..., such as featured or newest.")."""
    orders = [
        _phrase(x.replace(",", ""))
        for x in labels
        if tools.description_refusal(x) is None and not re.search(r"\d", x)
    ]
    for k in range(min(len(orders), 6), 0, -1):
        key = "d_sort_all" if k == len(orders) else "d_sort_some"
        text = _w(language, key, orders=_either(orders[:k], language=language))
        if (
            len(text) <= limits.TOOL_DESCRIPTION_MAX_CHARS
            and tools.description_refusal(text) is None
        ):
            return text
    return _w(language, "d_sort_any")


def _page_tools(d: _Drafts) -> None:
    pag = d.find("pagination")
    if pag is None:
        return
    c = pag["component"]
    parts = c.get("parts") or {}
    has_page = "page" in (c.get("state") or {})
    before = (
        {
            "type": "read_state",
            "of": "state",
            "component": c["id"],
            "state": "page",
            "save_as": "before",
        }
        if has_page
        else {"type": "read_state", "of": "cards", "save_as": "before"}
    )
    after = (
        {
            "type": "assert_changed",
            "of": "state",
            "component": c["id"],
            "state": "page",
            "before_var": "before",
        }
        if has_page
        else {"type": "assert_changed", "of": "cards", "before_var": "before"}
    )
    read_back: list[dict[str, Any]] = [{"what": "listing"}]
    if has_page:
        read_back.append({"what": "state", "component": c["id"], "names": ["page"]})
    # Pages on their own PATH (WooCommerce /page/2/) load another URL of the listing (R4):
    # the tool `navigates`, its page-n read-back shows where it landed; same_page otherwise.
    ends = "navigates" if pag.get("path_based") else "same_page"
    for part, template, title, words in (
        ("next", "next_page", _w(d.language, "next_page"), _w(d.language, "d_next_page")),
        ("prev", "prev_page", _w(d.language, "prev_page"), _w(d.language, "d_prev_page")),
    ):
        if part not in parts:
            continue
        tool = {
            "id": template,
            "title": title,
            "description": words,
            "template": template,
            "available_on": [d.pt],
            "when": {"requires": [_ref(c["id"], part)], "dialog": "none_open"},
            "args": [],
            "steps": [
                before,
                {"type": "click", "target": _ref(c["id"], part)},
                {"type": "wait_settled"},
                after,
            ],
            "read_back": read_back,
            "ends": ends,
        }
        d.add(tool, rank=0, why="pagination", test=[{}], words="next page more")
    pages_seen = pag.get("pages_seen")
    role = pag.get("numbered_role")
    if has_page and isinstance(pages_seen, int) and pages_seen >= 2 and role in ("link", "button"):
        # A page link is found by its accessible name: the site's own pattern first ("Page
        # {args.page}" where the link shows "2" but is named "Page 2"), then the bare number.
        strategies: list[dict[str, Any]] = []
        pattern = pag.get("name_pattern")
        if isinstance(pattern, str) and pattern.count("{n}") == 1 and pattern != "{n}":
            named = " ".join(pattern.split())[:80].replace("{n}", "{args.page}")
            if "{args.page}" in named:
                strategies.append({"role": role, "name": named, "match": "casefold"})
        strategies.append({"role": role, "name": "{args.page}"})
        target = {"any_of": strategies, "within": c["root"]}
        tool = {
            "id": "go_to_page",
            "title": _w(d.language, "go_to_page"),
            "description": _w(d.language, "d_go_to_page"),
            "template": "go_to_page",
            "available_on": [d.pt],
            "when": {"requires": [_ref(c["id"])], "dialog": "none_open"},
            "args": [
                {"name": "page", "kind": "number", "min": 1, "max": pages_seen, "required": True}
            ],
            "steps": [before, {"type": "click", "target": target}, {"type": "wait_settled"}, after],
            "read_back": read_back,
            "ends": ends,
        }
        d.add(tool, rank=1, why="numbered pagination", test=[{"page": 2}], words="page number")


def _more_tools(d: _Drafts) -> None:
    lm = d.find("load_more")
    if lm is not None:
        c = lm["component"]
        target = _ref(c["id"], lm.get("part")) if lm.get("part") else _ref(c["id"])
        tool = {
            "id": "load_more",
            "title": _w(d.language, "load_more"),
            "description": _w(d.language, "d_load_more"),
            "template": "load_more",
            "available_on": [d.pt],
            "when": {"requires": [target], "dialog": "none_open"},
            "args": [],
            "steps": [
                {"type": "read_state", "of": "count", "save_as": "before"},
                {"type": "click", "target": target},
                {"type": "wait_settled"},
                {"type": "assert_changed", "of": "count", "before_var": "before"},
            ],
            "read_back": [{"what": "listing"}],
            "ends": "same_page",
        }
        d.add(tool, rank=0, why="load more", test=[{}], words="more products load")
    end = d.find("infinite_scroll")
    if end is not None and (d.inv.get("reads") or {}).get("listing"):
        c = end["component"]
        tool = {
            "id": "show_more",
            "title": _w(d.language, "show_more"),
            "description": _w(d.language, "d_show_more"),
            "template": "show_more",
            "available_on": [d.pt],
            "when": {"dialog": "none_open"},
            "args": [],
            "steps": [
                {"type": "read_state", "of": "count", "save_as": "before"},
                {"type": "scroll_more", "times": 3, "end_marker": _ref(c["id"])},
                {"type": "assert_changed", "of": "count", "before_var": "before"},
            ],
            "read_back": [{"what": "listing"}],
            "ends": "same_page",
        }
        d.add(tool, rank=0, why="infinite scroll", test=[{}], words="more products scroll")
    act = d.find("active_filters")
    if act is not None and "clear" in (act["component"].get("parts") or {}):
        c = act["component"]
        tool = {
            "id": "clear_filters",
            "title": _w(d.language, "clear_filters"),
            "description": _w(d.language, "d_clear_filters"),
            "template": "clear_filters",
            "available_on": [d.pt],
            "when": {
                "state": [{"component": c["id"], "state": "chips", "not_empty": True}],
                "dialog": "none_open",
            },
            "args": [],
            "steps": [
                {"type": "read_state", "of": "cards", "save_as": "before"},
                {"type": "click", "target": _ref(c["id"], "clear")},
                {"type": "wait_settled"},
                {"type": "assert_changed", "of": "cards", "before_var": "before"},
            ],
            "read_back": [{"what": "listing"}],
            "ends": "same_page",
        }
        d.add(tool, rank=0, why="clear filters", test=[{}], words="clear reset filters")


#: Why a component a visitor only looks at, or the agent only points to, gets no tool
#: (owner decision 2026-11-11): the knowledge has its words, and Stage's show cue
#: (`site.show`) points at it, its label one of that move's objects.
LOOK_ONLY: Final = (
    "look-only ({what}): the visitor only looks at it, so the call opens it with Stage's"
    " reveal cue (site.reveal, from its recorded reveal) or points at it (site.show); never a"
    " tool"
)


def _look_only(d: _Drafts, label: str, what: str) -> dict[str, Any]:
    return {"candidate": label, "page_type": d.pt, "why": LOOK_ONLY.format(what=what)}


def _info_tools(d: _Drafts) -> list[dict[str, Any]]:
    """An info dialog's trigger and a set of tabs are look-only: listed, never drafted."""
    out = [
        _look_only(d, e["component"]["label"], "information in a dialog")
        for e in d.of("dialog_trigger")
    ]
    tabs = d.find("tabs")
    if tabs is not None:
        out.append(_look_only(d, tabs["component"]["label"], "tabs of text"))
    return out


def _guarded(template: str) -> dict[str, str]:
    """A guarded template's title and description: sitekit's own, as written."""
    title, description = tools.GUARDED_WORDING[template]
    return {"title": title, "description": description}


def _results_page_type(
    action: str | None, here: str, page_types: Sequence[Mapping[str, Any]]
) -> str | None:
    """The declared page type a GET search's results load as: `here` when the form has
    no action (it reloads this page), else the first page type of kind listing whose
    `match.url_patterns` take the action's path, or `here` when this page type's take it.
    None: the results load as a page no page type declares."""
    if not action:
        return here
    path = urlsplit(action).path or "/"
    for pt in page_types:
        pats = (pt.get("match") or {}).get("url_patterns") or []
        if (pt.get("kind") == "listing" or pt.get("id") == here) and any(
            re.search(str(p), path) for p in pats
        ):
            return str(pt.get("id"))
    return None


def _search_open_steps(c: Mapping[str, Any], *, drawn_too: bool = False) -> list[dict[str, Any]]:
    """The steps that open a search box hidden behind its opener (the `open` part), only
    when it is shut (a LOOK), then wait for the box to be drawn; [] for a box always shown.
    Shut is the opener's aria-expanded not true, else the box's `shown` words read nothing.
    A box also seen drawn (`drawn_too`, the responsive header) has its click optional: at
    the width where the box is drawn its opener is not."""
    if "open" not in (c.get("parts") or {}):
        return []
    state = c.get("state") or {}
    name, shut = (
        ("open", "vars.box_open != true") if "open" in state else ("shown", "vars.box_open == null")
    )
    click: dict[str, Any] = {"type": "click", "target": _ref(c["id"], "open"), "when": shut}
    if drawn_too:
        click["optional"] = True
    return [
        {"type": "read_state", "of": "state", "component": c["id"], "state": name, "save_as": "box_open"},
        click,
        {"type": "wait_for", "target": _ref(c["id"], "input")},
    ]  # fmt: skip


def _search_tools(d: _Drafts, page_types: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """type_search from a GET search box: type the visitor's words, submit, read the
    results. Its URL survives only as the shortcut `?<name>={args.query}` (the query slot
    explicit; the kit keeps it only when it gives what typing gives). A box with no submit
    control is drafted only when its results load as a declared page type: on this page
    Enter ends `same_page`; onto a declared listing page type it ends `navigates`, its
    steps exactly type_text then press_key Enter (sitekit's one Enter that navigates).
    Otherwise it is not offered, with why."""
    not_offered: list[dict[str, Any]] = []
    for e in d.of("search_box"):
        c = e["component"]
        has_submit = "submit" in (c.get("parts") or {})
        results = _results_page_type(e.get("action"), d.pt, page_types)
        if not has_submit and results is None:
            not_offered.append({
                "candidate": c["label"], "page_type": d.pt,
                "why": f"a search box with no submit control whose results ({e.get('action')})"
                " load as a page no page type declares: declare that page type, then redraft",
            })  # fmt: skip
            return not_offered
        # Enter onto another page type: a declared listing (`_results_page_type`).
        enter_leaves = not has_submit and results != d.pt
        drawn_too = bool(e.get("drawn_too"))
        opening = _search_open_steps(c, drawn_too=drawn_too)
        tool: dict[str, Any] = {
            "id": "search_site",
            **_guarded("type_search"),
            "template": "type_search",
            "available_on": [d.pt],
            # A box behind an opener need not be shown: its opener must be. One drawn at
            # one width and behind its opener at another requires neither (the steps wait
            # for the box).
            **(
                {}
                if drawn_too
                else {"when": {"requires": [_ref(c["id"], "open" if opening else "input")]}}
            ),
            "args": [
                {
                    "name": "query",
                    "kind": "text",
                    "max_length": limits.TOOL_TEXT_ARG_MAX_CHARS,
                    "required": True,
                }
            ],
            "steps": [
                *opening,
                {"type": "type_text", "target": _ref(c["id"], "input"), "arg": "query"},
                {"type": "click", "target": _ref(c["id"], "submit")}
                if has_submit
                else {"type": "press_key", "key": "Enter", "target": _ref(c["id"], "input")},
                # An Enter that navigates is the tool's last step (sitekit's rule).
                *([] if enter_leaves else [{"type": "wait_settled"}]),
            ],
            "read_back": [{"what": "listing"}],
            # Its own submit loads the results page; Enter ends where its results load.
            "ends": "navigates" if has_submit or enter_leaves else "same_page",
        }
        action, param = e.get("action"), e.get("param")
        if action and param and refused.is_same_origin_path(str(action)):
            tool["shortcut"] = {"url_template": f"{action}?{param}={{args.query}}"}
        d.add(tool, rank=1, why="the site's search box (GET)", test=[{"query": "a"}],
              words="search find look for")  # fmt: skip
        return not_offered
    return not_offered


def _form_tools(d: _Drafts) -> None:
    """fill_form: the visitor's details typed into the form's declared fields and read
    back; consent parts are never touched. With the form's own submit control, also
    submit_form (CONFIRMED, DECISIONS 2026-10-19): it sends what the fill typed, only after
    the visitor heard it read back and said it is correct and to send it (the executor
    checks the confirmation; the test kit proves it and stops the send). It ships only with
    its fill (`needs`)."""
    for e in d.of("form"):
        c = e["component"]
        typing = list(c.get("typing_parts") or [])
        tool: dict[str, Any] = {
            "id": _tool_id("fill", [c["label"]]),
            **_guarded("fill_form"),
            "template": "fill_form",
            "available_on": [d.pt],
            "when": {"requires": [_ref(c["id"])], "dialog": "none_open"},
            "args": [
                {
                    "name": "details",
                    "kind": "map",
                    "keys": typing,
                    "max_length": max(c["fields"][p]["max_length"] for p in typing),
                    "required": True,
                }
            ],
            "steps": [
                {
                    "type": "type_text",
                    "target": _ref(c["id"], p),
                    "arg": "details",
                }
                for p in typing
            ],
            "read_back": [{"what": "item"}],
            "ends": "same_page",
        }
        # A select is a field like any other: its test value is its first option.
        sample = {p: (c["fields"][p].get("options") or ["a"])[0] for p in typing}
        d.add(tool, rank=3, why="a form (the visitor sends it)", test=[{"details": sample}],
              words=f"{c['label']} form enquiry contact")  # fmt: skip
        _name_form(d.drafts[-1], e)
        if "submit" not in (c.get("parts") or {}):
            continue
        send: dict[str, Any] = {
            "id": _tool_id("send", [c["label"]]),
            **_guarded("submit_form"),
            "template": "submit_form",
            "available_on": [d.pt],
            "when": {"requires": [_ref(c["id"], "submit")], "dialog": "none_open"},
            "args": [],
            "steps": [{"type": "submit_form", "target": _ref(c["id"], "submit")}],
            "read_back": [{"what": "item"}],
            "ends": "same_page",
        }
        d.add(send, rank=3, why="the form's own submit, after the visitor's confirmed read-back",
              test=[{}], words=f"send submit {c['label']} form", needs=tool["id"])  # fmt: skip
        _name_form(d.drafts[-1], e)


def _name_form(draft: dict[str, Any], entry: Mapping[str, Any]) -> None:
    """A form tool's draft keeps its form's own heading (its title names the form:
    `tools.named_guarded_title`) and the pages the form was seen on (a clash between two
    forms with one heading is told apart by the page that holds each)."""
    if entry.get("heading"):
        draft["form_name"] = str(entry["heading"])
    draft["form_pages"] = list(entry.get("seen_on") or [])


def _coupon_tools(d: _Drafts) -> None:
    for e in d.of("coupon_box"):
        c = e["component"]
        tool: dict[str, Any] = {
            "id": "apply_coupon",
            **_guarded("apply_coupon"),
            "template": "apply_coupon",
            "available_on": [d.pt],
            "when": {"requires": [_ref(c["id"], "input")]},
            "args": [{"name": "code", "kind": "text", "max_length": 40, "required": True}],
            "steps": [
                {"type": "type_text", "target": _ref(c["id"], "input"), "arg": "code"},
                {"type": "click", "target": _ref(c["id"], "apply")},
                {"type": "wait_settled"},
            ],
            "read_back": [{"what": "item"}],
            "ends": "same_page",
        }
        d.add(tool, rank=3, why="the cart's coupon box", test=[{"code": "NOTACODE"}],
              words="coupon discount code promo")  # fmt: skip


def _switcher_tools(d: _Drafts) -> None:
    for e in d.of("switcher"):
        c = e["component"]
        labels = _labels(e)
        if len(labels) < 2:
            continue
        steps: list[dict[str, Any]] = [
            {"type": "choose_option", "group": _ref(c["id"], "control"), "value": "{args.choice}",
             "value_match": "label_casefold", "control": "select" if e.get("select") else "auto"},
        ]  # fmt: skip
        if "submit" in (c.get("parts") or {}):
            steps.append({"type": "click", "target": _ref(c["id"], "submit")})
        steps.append({"type": "wait_settled"})
        tool: dict[str, Any] = {
            "id": _tool_id("switch", [c["label"]]),
            **_guarded("switch_locale"),
            "template": "switch_locale",
            "available_on": [d.pt],
            "when": {"requires": [_ref(c["id"], "control")]},
            "args": [
                {
                    "name": "choice",
                    "kind": "enum",
                    "values": labels,
                    "from_component": c["id"],
                    "required": True,
                }
            ],
            "steps": steps,
            "read_back": [{"what": "state", "component": c["id"], "names": ["value"]}],
            "ends": "same_page",
        }
        d.add(tool, rank=3, why="a language, region or currency switcher",
              test=[{"choice": v} for v in labels[:2]], words=f"{c['label']} language currency")  # fmt: skip


def _show_one_section(d: _Drafts, c: Mapping[str, Any]) -> None:
    """show_section for a section that reveals a hidden grid of cards: open it (only when
    shut) and point at it, so the visitor reaches those cards."""
    open_read = c["state"]["open"]
    shut = (
        "vars.is_open != true"
        if open_read.get("read") == "aria_expanded"
        else "vars.is_open == null"
    )
    tool: dict[str, Any] = {
        "id": _tool_id("show", [c["label"]]),
        "title": _title(
            _show_title(c["label"], d.language), _w(d.language, "show_a_section"), [c["label"]]
        ),
        "description": _description(
            _w(d.language, "d_show_label", label=_phrase(c["label"])),
            _w(d.language, "d_show_any"),
            [c["label"]],
        ),
        "template": "show_section",
        "available_on": [d.pt],
        "when": {"requires": [_ref(c["id"], "toggle")], "dialog": "none_open"},
        "args": [],
        "steps": [
            {"type": "read_state", "of": "state", "component": c["id"], "state": "open",
             "save_as": "is_open"},
            {"type": "click", "target": _ref(c["id"], "toggle"), "when": shut},
            {"type": "wait_settled"},
            {"type": "highlight", "target": _ref(c["id"])},
        ],
        "read_back": [{"what": "state", "component": c["id"], "names": ["open"]}],
        "ends": "same_page",
    }  # fmt: skip
    d.add(tool, rank=2, why="a section that reveals the cards the visitor goes on to",
          test=[{}], words=c["label"])  # fmt: skip


def _section_tools(d: _Drafts) -> list[dict[str, Any]]:
    """show_section only for a section that reveals a hidden grid of cards (a tab of
    results: how the visitor reaches those cards). Every other section (an accordion, an
    FAQ toggle, a closed `<details>`) is look-only: returned for `not_offered`, never a
    tool."""
    out: list[dict[str, Any]] = []
    for e in d.of("section"):
        if e.get("reveals_grid"):
            _show_one_section(d, e["component"])
        else:
            out.append(_look_only(d, e["component"]["label"], "a section the visitor opens"))
    return out


#: Why a candidate is not offered as a custom tool, in the order they are checked.
NOT_OFFERED_GUARDED: Final = "over a guarded kind: the {template} template does it"
#: A one-shot act whose undo is not the visitor's to try (NEVER categories 4 and 9: a
#: vote, a report, a follow, a notify-me or a waiting list), on `refused.words(label)`.
#: Drafting only: it keeps such a control out of the custom drafts even when it toggles;
#: what NEVER refuses is sitekit's (`refused.never_signals`).
ONE_SHOT_WORDS: Final = re.compile(
    r"\b(?:helpful|unhelpful|not helpful|up ?vote|down ?vote|vote|like|dislike|report|flag"
    r"|follow|unfollow|notify me|remind me|alert me|wait ?list|waiting list)\b"
)
#: A cart line's quantity stepper or remove control: update_cart_line / remove_cart_line.
CART_LINE_WORDS: Final = re.compile(
    r"\b(?:quantity|qty|increase|decrease)\b|^(?:plus|minus|remove|remove item|[-+\u2212\u2013])$"
)
#: The only purposes a custom check may type (a delivery, store or date check): an order,
#: booking or account reference reads the visitor's own records (NEVER), anything else is
#: not offered.
CHECK_PURPOSES: Final = ("postcode", "city", "date")
SEARCH_FIELD: Final = re.compile(r"search|\bfind\b", re.I)


def _candidate_refusal(d: _Drafts, entry: Mapping[str, Any]) -> str | None:
    """Why an action candidate never becomes a custom tool (DS2), or None:
    a NEVER signal (sitekit's list: commit, payment, account, consent, opt-in words, a CMP
    banner); a one-shot act (a control inside a review, comment or question, or one whose
    words vote, report, follow or ask to be notified); a guarded kind (an add-to-cart
    label, a cart line or anything inside the cart, a coupon or search box); typing parts
    with a personal purpose; a LOOK-only or private page. A control inside a form is never
    a candidate (the inspector leaves it to the form's component)."""
    a: Mapping[str, Any] = entry.get("candidate") or {}
    if d.inv.get("private"):
        return "on a private page: point and explain only"
    if d.kind in tools.LOOK_ONLY_KINDS:
        return f"on a LOOK-only page ({d.kind}): only its guarded templates act there"
    label = entry["component"]["label"]
    said = [w for w in (label, (a.get("control") or {}).get("aria_label")) if w]
    control: dict[str, Any] = {
        "tag": (a.get("control") or {}).get("tag"),
        "role": a.get("role"),
        "type": a.get("type"),
        "words": said,
        "clickable": True,
        "inside_cmp": bool(a.get("in_cmp")),
    }
    if signals := refused.never_signals(control):  # pyright: ignore[reportArgumentType]
        return f"NEVER ({', '.join(signals)}): the visitor's own act"
    if a.get("in_review") or any(ONE_SHOT_WORDS.search(refused.words(w)) for w in said):
        return ("a one-shot act (a vote, a report, a follow or a notify-me): the visitor's own,"
                " never tried live")  # fmt: skip
    if refused.is_add_to_cart_label(label):
        return NOT_OFFERED_GUARDED.format(template="add_to_cart")
    if (
        a.get("in_cart")
        or refused.is_cart_clear_label(label)
        or any(CART_LINE_WORDS.search(refused.words(w) or w.strip()) for w in said)
    ):
        return NOT_OFFERED_GUARDED.format(template="update_cart_line / remove_cart_line")
    for t in a.get("typing") or []:
        ftype = FIELD_TYPES.get(str(t.get("type") or "text"), "text")
        said_t = " ".join(str(t.get(k) or "") for k in ("label", "placeholder", "name"))
        if COUPON_WORDS.search(said_t):
            return NOT_OFFERED_GUARDED.format(template="apply_coupon")
        if t.get("type") == "search" or SEARCH_FIELD.search(said_t):
            return NOT_OFFERED_GUARDED.format(template="type_search")
        if _is_secret(t) or purpose_of(t, ftype) in tools.PERSONAL_PURPOSES:
            return "a typing part with a personal purpose: an opt-in or personal details"
    return None


def _is_listing(inv: Mapping[str, Any]) -> bool:
    """A listing page type: its kind, else (no kind given) a visible grid of cards."""
    kind = inv.get("kind")
    if kind is not None:
        return kind == "listing"
    return any(e.get("kind") == "listing_grid" for e in inv.get("components") or [])


def _control_key(c: Mapping[str, Any]) -> str:
    """One control across page types: its label and its locator."""
    return json.dumps([c.get("label"), (c.get("parts") or {}).get("control")], sort_keys=True)


def _shared_controls(invs: Sequence[Mapping[str, Any]]) -> set[str]:
    """The action controls a page type other than a listing has (`_control_key`): the
    site's chrome (a header button, a carousel on every page), never a listing's own."""
    return {
        _control_key(e["component"])
        for inv in invs
        if not _is_listing(inv)
        for e in inv.get("components") or []
        if e.get("kind") == "action"
    }


def _custom_tools(d: _Drafts, shared: set[str] | None = None) -> list[dict[str, Any]]:
    """Custom tools from the action candidates (DS2). A candidate that passes
    `_candidate_refusal` is drafted. With structural evidence of its undo, a toggle
    (aria-pressed / aria-checked: two tools on the same control, each refused by its
    `when.state` once applied) or a paired control (two tools, one per control), it is a
    REVERSIBLE (unproven) pair: the kit's two-phase proof (dry run with every non-GET
    aborted first) decides. A candidate with a non-personal typing part (a delivery or
    postcode check) is drafted as a custom LOOK/NAVIGATE tool that the kit must dry-run
    first (`dry_run_first`). Any other is a one-way tool (`_custom_once_tool`; owner
    decision 0: no undo is needed to try a control) on a listing page type only, and not
    when a page type other than a listing has the same control (`shared`): elsewhere it is
    look-only (owner decision 2026-11-11), and so is a pair whose controls step through one
    region (the same `aria-controls`: a carousel's or slider's previous and next)."""
    not_offered: list[dict[str, Any]] = []
    for e in d.of("action"):
        c = e["component"]
        a: Mapping[str, Any] = e.get("candidate") or {}
        label = c["label"]
        if (why := _candidate_refusal(d, e)) is not None:
            not_offered.append({"candidate": label, "page_type": d.pt, "why": why})
            continue
        parts = c.get("parts") or {}
        base = _tool_id("", [label]).strip("_") or "action"
        toggle = (c.get("state") or {}).get("on")
        if toggle is not None:
            pair = [
                (f"{base}_on"[:41], "false", f"{base}_off"[:41]),
                (f"{base}_off"[:41], "true", f"{base}_on"[:41]),
            ]
            titles = (label, _w(d.language, "undo_label", label=_phrase(label)))
            for (tid, before, other), title in zip(pair, titles, strict=True):
                _custom_pair_tool(d, c, tid, other, "control", title,
                                  when_state={"component": c["id"], "state": "on", "equals": before},
                                  effect=[{"component": c["id"], "state": "on"}],
                                  evidence="toggle")  # fmt: skip
            continue
        if "undo" in parts and a.get("controls"):
            not_offered.append(_look_only(d, label, "controls that step through one region"))
            continue
        if "undo" in parts:
            undo_label = str(((a.get("pair") or {}).get("label")) or "Undo")
            ids = (base[:41], _tool_id("", [undo_label]).strip("_")[:41] or f"{base}_undo"[:41])
            if ids[0] == ids[1]:
                ids = (ids[0], f"{ids[1][:36]}_undo")
            _custom_pair_tool(d, c, ids[0], ids[1], "control", label,
                              effect=[{"component": c["id"], "state": "text"}], evidence="pair")  # fmt: skip
            _custom_pair_tool(d, c, ids[1], ids[0], "undo", undo_label,
                              effect=[{"component": c["id"], "state": "text"}], evidence="pair")  # fmt: skip
            continue
        typing = [t for t in a.get("typing") or [] if locator(t, "input") is not None]
        if len(typing) == 1:
            ftype = FIELD_TYPES.get(str(typing[0].get("type") or "text"), "text")
            if (purpose := purpose_of(typing[0], ftype)) in CHECK_PURPOSES:
                _custom_check_tool(d, e, typing[0])
            else:
                not_offered.append({
                    "candidate": label, "page_type": d.pt,
                    "why": f"a check that types a {purpose} value: only a"
                           f" {', '.join(CHECK_PURPOSES)} check is offered (an order, booking"
                           " or account reference reads the visitor's own records)",
                })  # fmt: skip
            continue
        # Owner decision 0 (2026-11-05): no undo is needed to try a control. A control
        # with neither a toggle state nor a paired control is a one-way tool the kit
        # tries once (a LOOK or NAVIGATE run: only a dangerous request fails it), and a
        # page, pop-up or tab it opens is followed and recorded by the kit. Only a
        # listing's own control is a next step (load more, clear all); anything else
        # pressed once to look (a slide, a tab, a "read more") is look-only.
        if not _is_listing(d.inv):
            not_offered.append(_look_only(d, label, "a control pressed once to look"))
        elif _control_key(c) in (shared or set()):
            not_offered.append(_look_only(d, label, "a control the whole site shares"))
        else:
            _custom_once_tool(d, c, label)
    return not_offered


def _custom_pair_tool(
    d: _Drafts,
    c: Mapping[str, Any],
    tid: str,
    undo: str,
    part: str,
    label: str,
    *,
    effect: list[dict[str, Any]],
    evidence: str,
    when_state: dict[str, Any] | None = None,
) -> None:
    when: dict[str, Any] = {"requires": [_ref(c["id"], part)], "dialog": "none_open"}
    if when_state is not None:
        when["state"] = [when_state]
    names = [effect[0]["state"]]
    tool: dict[str, Any] = {
        "id": tid,
        "title": _title(label, _w(d.language, "use_control", label=_phrase(c["label"])), [label]),
        "description": _description(
            _w(d.language, "d_press_label", label=_phrase(label)),
            _w(d.language, "d_press_any"),
            [label],
        ),
        "template": "custom",
        "available_on": [d.pt],
        "when": when,
        "args": [],
        "steps": [{"type": "click", "target": _ref(c["id"], part)}, {"type": "wait_settled"}],
        "read_back": [{"what": "state", "component": c["id"], "names": names}],
        "ends": "same_page",
        "undo": {"tool": undo},
        "effect": {"reads": effect},
    }
    d.add(tool, rank=4, why=f"an action on the page, REVERSIBLE (unproven): undo by {evidence}",
          test=[{}], words=label, pair=undo, reversibility=evidence)  # fmt: skip


def _custom_once_tool(d: _Drafts, c: Mapping[str, Any], label: str) -> None:
    """A one-way control (owner decision 0): press it once and read what it shows. No undo
    and no effect: the kit tries it in one run (`run_adapter_checks.mjs` runLook), where
    only a dangerous request fails it, and follows and records a page, pop-up or tab it
    opens (`run.opened`; a same-tab page makes the kit set `ends` to "navigates")."""
    tool: dict[str, Any] = {
        "id": _tool_id("", [label]).strip("_") or "action",
        "title": _title(label, _w(d.language, "use_control", label=_phrase(label)), [label]),
        "description": _description(
            _w(d.language, "d_open_label", label=_phrase(label)),
            _w(d.language, "d_open_any"),
            [label],
        ),
        "template": "custom",
        "available_on": [d.pt],
        "when": {"requires": [_ref(c["id"], "control")], "dialog": "none_open"},
        "args": [],
        "steps": [{"type": "click", "target": _ref(c["id"], "control")}, {"type": "wait_settled"}],
        "read_back": [{"what": "state", "component": c["id"], "names": ["text"]}],
        "ends": "same_page",
    }
    d.add(tool, rank=4, why="a one-way control on the page, tried once by the kit (no undo needed)",
          test=[{}], words=label)  # fmt: skip


def _custom_check_tool(d: _Drafts, e: Mapping[str, Any], typing: Mapping[str, Any]) -> None:
    """A check with one non-personal typing part (a postcode): type, press, read the box."""
    c = e["component"]
    label = c["label"]
    comp = dict(c)
    comp["parts"] = {**(c.get("parts") or {}), "input": locator(typing, "input")}
    comp["typing_parts"] = ["input"]
    comp["fields"] = {"input": {"label": _label(typing.get("label") or typing.get("placeholder"), "Value"),
                                "type": "text", "purpose": purpose_of(typing, "text"),
                                "required": True, "max_length": 20}}  # fmt: skip
    e["component"].update(comp)
    tool: dict[str, Any] = {
        "id": _tool_id("check", [label])
        if not label.lower().startswith("check")
        else _tool_id("", [label]).strip("_"),
        "title": _title(label, _w(d.language, "check_here"), [label]),
        "description": _description(
            _w(d.language, "d_check_label", label=_phrase(label)),
            _w(d.language, "d_check_any"),
            [label],
        ),
        "template": "custom",
        "available_on": [d.pt],
        "when": {"requires": [_ref(c["id"], "input")]},
        "args": [{"name": "value", "kind": "text", "max_length": 20, "required": True}],
        "steps": [
            {"type": "type_text", "target": _ref(c["id"], "input"), "arg": "value"},
            {"type": "click", "target": _ref(c["id"], "control")},
            {"type": "wait_settled", "target": _ref(c["id"])},
        ],
        "read_back": [{"what": "state", "component": c["id"], "names": ["text"]}],
        "ends": "same_page",
    }
    d.add(tool, rank=4, why="a check on the page (no undo needed if it sends GETs only)",
          test=[], words=label, dry_run_first=True)  # fmt: skip


def _skeleton(
    invs: Sequence[Mapping[str, Any]], discovery: Mapping[str, Any] | None
) -> dict[str, Any]:
    """A minimal adapter to lint the drafts in when P6 has none yet."""
    origins = [
        o
        for o in ((discovery or {}).get("site") or {}).get("origins") or []
        if str(o).startswith("https://")
    ] or ["https://site.example"]
    platform = str((discovery or {}).get("platform") or "custom")
    page_types: list[dict[str, Any]] = []
    for inv in invs:
        paths = sorted(
            {re.sub(r"[?#].*", "", str(p.get("url") or "/")) or "/" for p in inv["pages"]}
        )
        pt: dict[str, Any] = {
            "id": inv["page_type"],
            "label": inv.get("label") or inv["page_type"],
            "match": {"url_patterns": [f"^{re.escape(p)}$" for p in paths] or ["^/$"]},
        }
        if inv.get("kind"):
            pt["kind"] = inv["kind"]
        page_types.append(pt)
    return {
        "schema_version": limits.SCHEMA_VERSION,
        "site": {"origins": origins, "platform": platform},
        "navigation": {"router": "full_load", "settle_ms": 1200},
        "page_types": page_types,
        "pages": [],
    }


def _drafted_adapter(
    base: Mapping[str, Any], invs: Sequence[Mapping[str, Any]], tool_list: list[dict[str, Any]]
) -> dict[str, Any]:
    adapter = copy.deepcopy(dict(base))
    by_id = {pt["id"]: pt for pt in adapter.get("page_types") or []}
    for inv in invs:
        pt = by_id.get(inv["page_type"])
        if pt is None:
            pt = _skeleton([inv], None)["page_types"][0]
            adapter.setdefault("page_types", []).append(pt)
            by_id[pt["id"]] = pt
        pt["components"] = [e["component"] for e in inv["components"]][: limits.COMPONENTS_MAX]
        if inv.get("reads"):
            pt["reads"] = {**(pt.get("reads") or {}), **inv["reads"]}
        if inv.get("kind") and "kind" not in pt:
            pt["kind"] = inv["kind"]
    overlays = {o["id"]: o for inv in invs for o in inv.get("overlays") or []}
    if overlays:
        adapter["overlays"] = list(overlays.values())[: limits.OVERLAYS_MAX]
    adapter["tools"] = tool_list
    return adapter


def _tool_paths(issue_path: str) -> int | None:
    m = re.match(r"^\$\.tools\[(\d+)\]", issue_path)
    return int(m.group(1)) if m else None


def _issues_by_tool(
    adapter: dict[str, Any], tool_list: list[dict[str, Any]]
) -> tuple[dict[int, list[str]], list[str]]:
    """sitekit.lint over the drafted adapter: errors per tool index (a component part a tool
    clicks is reported where the part is declared, so it is mapped back to the tools that
    name that component), and the rest."""
    issues = [i for i in lint.lint_adapter_document(adapter) if i.severity == "error"]
    per: dict[int, list[str]] = {}
    for k, why in title_clashes(tool_list).items():
        per.setdefault(k, []).append(why)
    other: list[str] = []
    comp_paths: dict[str, str] = {}
    for i, pt in enumerate(adapter.get("page_types") or []):
        for j, comp in enumerate(pt.get("components") or []):
            comp_paths[f"$.page_types[{i}].components[{j}]"] = comp["id"]
    for issue in issues:
        text = f"{issue.code}: {issue.message} ({issue.path})"
        if (k := _tool_paths(issue.path)) is not None:
            per.setdefault(k, []).append(text)
            continue
        cid = next(
            (c for p, c in comp_paths.items() if issue.path.startswith(p + ".") or issue.path == p),
            None,
        )
        users = [k for k, t in enumerate(tool_list) if cid and cid in json.dumps(t)] if cid else []
        for k in users:
            per.setdefault(k, []).append(text)
        if not users:
            other.append(text)
    return per, other


def title_clashes(tool_list: Sequence[Mapping[str, Any]]) -> dict[int, str]:
    """The tools whose title another tool of the site already has (F2: the console lists
    tools by title, so no two may share one), by index, each after the first."""
    first: dict[str, str] = {}
    out: dict[int, str] = {}
    for k, tool in enumerate(tool_list):
        key = " ".join(str(tool.get("title") or "").casefold().split())
        if key in first:
            out[k] = (
                f"duplicate_title: {tool.get('title')!r} is already the title of"
                f" {first[key]!r}; no two tools in a site share a title"
            )
        else:
            first[key] = str(tool.get("id"))
    return out


def _form_title(template: str, name: object, language: str | None) -> str | None:
    """A form tool's title naming its form (`tools.named_guarded_title`), or None when the
    form has no name of its own or its name fails the wording rule (`form_name_refusal`):
    then the plain fixed title."""
    if template not in tools.NAMED_GUARDED_TEMPLATES or not isinstance(name, str):
        return None
    frame = tools.guarded_wording(template, language)[0]
    room = limits.TOOL_TITLE_MAX_CHARS - len(frame) - len(tools.NAMED_TITLE_SEPARATOR)
    text = " ".join(name.split()).strip(" :")
    if len(text) > room:
        text = text[: room + 1].rsplit(" ", 1)[0].strip(" :,")
    if tools.form_name_refusal(text, frame) is not None:
        return None
    return tools.named_guarded_title(template, text, language)


def _page_labels(adapter: Mapping[str, Any]) -> dict[str, str]:
    """The page map's labels by path (no trailing slash): the name of the page a form is on."""
    return {
        _bare_path(str(p.get("path") or "")): str(p.get("label") or "")
        for p in [*(adapter.get("pages") or []), *(adapter.get("listings") or [])]
        if isinstance(p, dict) and not p.get("origin")
    }


def _bare_path(url: str) -> str:
    return urlsplit(url).path.rstrip("/") or "/"


def _form_page_title(
    dr: Mapping[str, Any], page_labels: Mapping[str, str], language: str | None
) -> str | None:
    """A form tool whose form shares its heading with another form's is named after the one
    page-map page that holds it ("Completar un formulario: Seguro de Vida con APV"), or None."""
    pages = {_bare_path(str(u)) for u in dr.get("form_pages") or []}
    labels = {page_labels[p] for p in pages if page_labels.get(p)}
    if len(labels) != 1:
        return None
    return _form_title(str(dr["tool"].get("template")), labels.pop(), language)


def _distinct_titles(
    candidates: Sequence[dict[str, Any]],
    pt_labels: Mapping[str, str],
    language: str | None = None,
    *,
    page_labels: Mapping[str, str] | None = None,
) -> None:
    """A title a draft for another page type already has is told apart by its own page type
    ("Sort the listing on the search page"); a form tool's, first by the page-map page that
    holds its form; a clash on the same page types (two facets both labelled "Size") is left
    for `title_clashes` to refuse, never renamed into nonsense."""
    taken: dict[str, list[str]] = {}
    for dr in candidates:
        tool = dr["tool"]
        title = str(tool["title"])
        where = list(tool["available_on"])
        earlier = taken.get(title.casefold())
        if earlier is not None and dr.get("form_pages"):
            alt = _form_page_title(dr, page_labels or {}, language)
            if alt and alt.casefold() not in taken:
                title = tool["title"] = alt
                earlier = None
        if earlier is not None and earlier != where:
            label = _phrase(pt_labels.get(where[0]) or "") if len(where) == 1 else ""
            alt = _w(language, "on_page_type", title=title, page=label) if label else ""
            if alt and alt.casefold() not in taken and tools.title_refusal(alt) is None:
                title = tool["title"] = alt
        taken.setdefault(title.casefold(), where)


def _questions_for(words: str, questions: list[Mapping[str, Any]]) -> list[str]:
    mine = _words(words)
    return [str(q.get("id")) for q in questions if mine & _words(str(q.get("text") or ""))]


def _executor_version() -> str:
    path = Path(__file__).resolve().parents[2] / "site-test-kit" / "lib" / "EXECUTOR_VERSION"
    try:
        return path.read_text(encoding="utf-8").strip() or "unbuilt"
    except OSError:
        return "unbuilt"


def workflows(
    invs: Sequence[Mapping[str, Any]],
    *,
    adapter: Mapping[str, Any] | None = None,
    discovery: Mapping[str, Any] | None = None,
    questions: Mapping[str, Any] | None = None,
    executor_version: str | None = None,
    language: str | None = None,
) -> dict[str, Any]:
    """Tool drafts for every page type's inventory (see the module doc); a guarded
    template's wording is sitekit's in `language` (`tools.guarded_wording`)."""
    qs: list[Mapping[str, Any]] = list((questions or {}).get("questions") or [])
    executor_version = executor_version or _executor_version()
    private = [inv for inv in invs if inv.get("private")]
    invs = [inv for inv in invs if not inv.get("private")]
    base = dict(adapter) if adapter else _skeleton(invs, discovery)
    drafts: list[dict[str, Any]] = []
    refused_: list[dict[str, Any]] = []
    not_offered: list[dict[str, Any]] = [
        {"candidate": e["component"]["label"], "page_type": inv["page_type"],
         "why": "a private page: mapped read-only for point_account_section, never acted on"}
        for inv in private
        for e in inv["components"]
    ]  # fmt: skip
    shared = _shared_controls(invs)
    for inv in invs:
        d = _Drafts(inv, language)
        if d.kind in tools.LOOK_ONLY_KINDS:
            # A LOOK-only page (cart, checkout): only its guarded templates act there.
            _coupon_tools(d)
            not_offered += _custom_tools(d, shared)
            drafts += d.drafts
            continue
        _range_tools(d)
        _sort_tools(d)
        _page_tools(d)
        _more_tools(d)
        not_offered += _info_tools(d)
        not_offered += _section_tools(d)
        not_offered += _search_tools(d, base.get("page_types") or [])
        _form_tools(d)
        _switcher_tools(d)
        not_offered += _custom_tools(d, shared)
        others, d.drafts = d.drafts, []
        # The filters take what the page type's budget leaves (F2): its built-ins and every
        # other draft on it first, so a facet gets its own tool whenever there is room.
        _filter_tools(d, limits.CONTEXT_TOOLS_MAX - len(tools.BUILTIN_TOOLS) - len(others))
        drafts += d.drafts + others
        refused_ += d.refused
    for dr in drafts:  # sitekit's words, in the site's language
        template = str(dr["tool"].get("template") or "")
        if template in tools.GUARDED_WORDING:
            dr["tool"]["title"], dr["tool"]["description"] = tools.guarded_wording(
                template, language
            )
            if (title := _form_title(template, dr.get("form_name"), language)) is not None:
                dr["tool"]["title"] = title
    # The same steps on several page types: one tool with an available_on list. A
    # REVERSIBLE pair's tools never merge across page types: one half merged into another
    # page type's tool while its partner did not would leave two tools that do not name
    # each other back as their undo (lint refuses both).
    # A form tool merges only over the same form: two forms that share a component id
    # on two page types (one heading, another id) are two next steps, each proven alone.
    defs = {
        str(inv["page_type"]): {e["component"]["id"]: e["component"] for e in inv["components"]}
        for inv in invs
    }
    merged: dict[str, dict[str, Any]] = {}
    for dr in drafts:
        t = dr["tool"]
        forms = (
            {"forms": {c: defs.get(dr["page_type"], {}).get(c) for c in _components_named(t)}}
            if t.get("template") in tools.NAMED_GUARDED_TEMPLATES
            else {}
        )
        sig = json.dumps(
            {k: t.get(k) for k in ("steps", "args", "read_back", "when", "ends", "shortcut")}
            | ({"pair_on": dr["page_type"], "undo": dr["pair"]} if dr.get("pair") else {})
            | forms,
            sort_keys=True,
        )
        if sig in merged and t["available_on"][0] not in merged[sig]["tool"]["available_on"]:
            merged[sig]["tool"]["available_on"].append(t["available_on"][0])
            merged[sig]["page_types"].append(dr["page_type"])
            if dr.get("form_pages"):
                merged[sig]["form_pages"] = [*merged[sig].get("form_pages", []), *dr["form_pages"]]
            continue
        merged[sig] = {**dr, "page_types": [dr["page_type"]]}
    candidates = list(merged.values())
    # Unique ids (two page types may draft different tools with one name); a pair's undo
    # follows its partner's new id.
    seen: set[str] = set()
    renamed: dict[tuple[str, str], str] = {}
    for dr in candidates:
        tid, n = dr["tool"]["id"], 2
        while tid in seen:
            tid, n = _with_suffix(dr["tool"]["id"], n), n + 1
        renamed[(dr["page_type"], dr["tool"]["id"])] = tid
        dr["tool"]["id"] = tid
        seen.add(tid)
    for dr in candidates:
        if dr.get("pair"):
            dr["pair"] = renamed.get((dr["page_type"], dr["pair"]), dr["pair"])
            dr["tool"]["undo"] = {"tool": dr["pair"]}
        if dr.get("needs"):
            dr["needs"] = renamed.get((dr["page_type"], dr["needs"]), dr["needs"])
    _distinct_titles(
        candidates,
        {str(i["page_type"]): str(i.get("label") or "") for i in invs},
        language,
        page_labels=_page_labels(base),
    )
    plain = bundle.Adapter.model_validate(_drafted_adapter(base, invs, []))
    # Class and shape first: the model, then every step's class (rule 6).
    shaped: list[dict[str, Any]] = []
    for dr in candidates:
        why = _shape_refusal(dr["tool"], plain)
        if why:
            refused_.append({"tool": dr["tool"]["id"], "page_types": dr["page_types"], "why": why})
        else:
            shaped.append(dr)
    # Rank: listing controls, then the most P4 questions served, then the rest; the action
    # candidates last.
    for dr in shaped:
        dr["questions"] = _questions_for(dr.pop("words"), qs)
    shaped.sort(
        key=lambda dr: (dr["rank"] if dr["rank"] < 2 else 2, -len(dr["questions"]), dr["rank"])
    )
    # Lint the drafted adapter; a draft with a lint error is refused (with its pair), then
    # lint again.
    kept = _without_broken_pairs(shaped, refused_)
    for _ in range(4):
        doc = _drafted_adapter(base, invs, [dr["tool"] for dr in kept])
        per, _other = _issues_by_tool(doc, [dr["tool"] for dr in kept])
        if not per:
            break
        bad = set(per)
        # A pair's half lint refuses is tried again as a one-way tool (its partner follows
        # in `_without_broken_pairs`); a one-way draft lint refuses is refused.
        retry = {k for k in bad if kept[k].get("pair")}
        for k in sorted(bad - retry):
            refused_.append(
                {"tool": kept[k]["tool"]["id"], "page_types": kept[k]["page_types"], "why": per[k]}
            )
        kept = _without_broken_pairs(
            [
                _as_one_way(dr, f"its undo pair failed lint: {per[k]}"[:200]) if k in retry else dr
                for k, dr in enumerate(kept)
                if k not in bad - retry
            ],
            refused_,
        )
    final, over = allocate(base | {"tools": []}, kept)
    doc = _drafted_adapter(base, invs, [dr["tool"] for dr in final])
    model = bundle.Adapter.model_validate(doc)
    out_tools: list[dict[str, Any]] = []
    for dr, tool in zip(final, model.tools or [], strict=True):
        entry: dict[str, Any] = {
            "tool": dr["tool"],
            "why": dr["why"],
            "questions": dr["questions"],
            "class": "reversible (unproven)"
            if dr.get("reversibility")
            else tools.tool_class(tool, model, click_proven=True),
            "needs_request_proof": True,
            "test_args": dr["test_args"],
            "cache_inputs": tools.component_ids(tool),
            "cache_keys": [
                tools.tool_cache_key(model, tool, executor_version=executor_version, test_args=a)
                for a in dr["test_args"]
            ],
        }
        for key in ("pair", "needs", "viewports", "reversibility", "dry_run_first"):
            if dr.get(key):
                entry[key] = dr[key]
        out_tools.append(entry)
    return {
        "tools": out_tools,
        "refused": refused_,
        "not_offered": not_offered,
        "over_cap": over,
        "caps": {
            "site_tools_max": limits.SITE_TOOLS_MAX,
            "context_tools_max": limits.CONTEXT_TOOLS_MAX,
            "per_page_type": {
                pt.id: {
                    "builtins": len(tools.BUILTIN_TOOLS),
                    "site_tools": len(tools.tools_on(model, pt.id)),
                }
                for pt in model.page_types
            },
        },
        "executor_version": executor_version,
        "adapter_patch": {
            "page_types": {
                inv["page_type"]: {
                    "components": [e["component"] for e in inv["components"]],
                    **({"reads": inv["reads"]} if inv.get("reads") else {}),
                }
                for inv in invs
            },
            "overlays": doc.get("overlays") or [],
            "tools": [t["tool"] for t in out_tools],
        },
    }


def _without_broken_pairs(
    drafts: list[dict[str, Any]], refused_: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """`drafts` where a REVERSIBLE draft whose undo partner is not among them is a one-way
    tool instead (`_as_one_way`: a pair ships together or not at all, but no undo is needed
    to try a control), and without a draft whose `needs` was refused."""
    while True:
        ids = {dr["tool"]["id"] for dr in drafts}
        back = {dr["tool"]["id"]: dr.get("pair") for dr in drafts}
        lone = [dr for dr in drafts if dr.get("pair") and back.get(dr["pair"]) != dr["tool"]["id"]]
        if lone:
            drafts = [
                _as_one_way(
                    dr,
                    f"its undo {dr['pair']} was refused" if dr["pair"] not in ids
                    else f"its undo {dr['pair']} is not usable as an undo",
                ) if dr in lone else dr
                for dr in drafts
            ]  # fmt: skip
            continue
        broken = [dr for dr in drafts if dr.get("needs") and dr["needs"] not in ids]
        if not broken:
            return drafts
        for dr in broken:
            refused_.append({"tool": dr["tool"]["id"], "page_types": dr.get("page_types", []),
                             "why": f"{dr['needs']}, which it works after, was refused"})  # fmt: skip
        drafts = [dr for dr in drafts if dr not in broken]


#: Why a pair's half became a one-way tool (`_as_one_way`).
ONE_WAY_FALLBACK: Final = (
    "a one-way control on the page, tried once by the kit (no undo needed; {why})"
)


def _as_one_way(dr: dict[str, Any], why: str) -> dict[str, Any]:
    """A REVERSIBLE pair's half as a one-way tool: the same click without `undo` and
    `effect`, tried once by the kit (no undo is needed to try a control). A carousel's
    previous and next, a share button's open and close: never dropped for want of an undo."""
    tool = {k: v for k, v in dr["tool"].items() if k not in ("undo", "effect")}
    out = {k: v for k, v in dr.items() if k not in ("pair", "reversibility")}
    out["tool"] = tool
    out["why"] = ONE_WAY_FALLBACK.format(why=why)
    return out


def allocate(
    adapter: Mapping[str, Any], drafts: Sequence[Mapping[str, Any]]
) -> tuple[list[Mapping[str, Any]], list[dict[str, Any]]]:
    """Which drafts fit `adapter` (its own tools counted first), in the drafts' order:
    at most SITE_TOOLS_MAX tools in all and, with the built-ins, at most CONTEXT_TOOLS_MAX
    declarations on each page type (`tools.context_size`, the brain's own count). A pair is
    taken or left together. Deterministic: the same adapter and drafts give the same split.
    Returns (the drafts kept, the ones over a cap with the reason)."""
    have = [t for t in adapter.get("tools") or [] if isinstance(t, Mapping)]
    total = len(have)
    # tools.context_size, counted on the document (P6's adapter.json may not validate yet).
    per_pt = {
        str(pt.get("id")): len(tools.BUILTIN_TOOLS)
        + sum(1 for t in have if pt.get("id") in (t.get("available_on") or []))
        for pt in adapter.get("page_types") or []
        if isinstance(pt, Mapping)
    }
    by_id = {dr["tool"]["id"]: dr for dr in drafts}
    kept: list[Mapping[str, Any]] = []
    over: list[dict[str, Any]] = []
    done: set[str] = set()
    for dr in drafts:
        tid = dr["tool"]["id"]
        if tid in done:
            continue
        group = [dr] + ([by_id[dr["pair"]]] if dr.get("pair") in by_id else [])
        done.update(g["tool"]["id"] for g in group)
        if dr.get("needs") and dr["needs"] not in {k["tool"]["id"] for k in kept} | {
            str(t.get("id")) for t in have
        }:
            over.append({"tool": tid, "why": f"{dr['needs']}, which it works after, was not kept"})
            continue
        need: dict[str, int] = {}
        for g in group:
            for p in g["tool"]["available_on"]:
                need[p] = need.get(p, 0) + 1
        full = sorted(p for p, n in need.items() if per_pt.get(p, len(tools.BUILTIN_TOOLS)) + n
                      > limits.CONTEXT_TOOLS_MAX)  # fmt: skip
        if total + len(group) > limits.SITE_TOOLS_MAX:
            why = f"over SITE_TOOLS_MAX ({limits.SITE_TOOLS_MAX})"
        elif full:
            why = f"over CONTEXT_TOOLS_MAX ({limits.CONTEXT_TOOLS_MAX}) on {', '.join(full)}"
        else:
            total += len(group)
            for p, n in need.items():
                per_pt[p] = per_pt.get(p, len(tools.BUILTIN_TOOLS)) + n
            kept += group
            continue
        over += [{"tool": g["tool"]["id"], "why": why} for g in group]
    return kept, over


def _shape_refusal(tool: Mapping[str, Any], adapter: bundle.Adapter) -> list[str]:
    """Why a draft cannot be a site tool by its own shape, or []: the sitekit model, then
    each step's class (no script, no REVERSIBLE or COMMIT step), then the C3 wording."""
    try:
        model = bundle.Tool.model_validate(tool)
    except ValidationError as exc:
        return [f"schema: {'.'.join(map(str, e['loc']))} {e['msg']}" for e in exc.errors()[:3]]
    why = [
        f"{path}: {r}"
        for path, step in tools.tool_steps(model)
        if (r := tools.class_refusal(step, model, adapter))
    ]
    # CONFIRMED only in a template whose guard allows it (submit_form): each step's own
    # class_refusal says which.
    top = "confirmed" if tools.guard_of(model.template).confirmed_steps else tools.TOOL_CLASS_MAX
    if (
        tools.CLASS_RANK[tools.tool_class(model, adapter, click_proven=True)]
        > tools.CLASS_RANK[top]
    ):
        why.append(f"its class is above {top.upper()}")
    if model.template in tools.GUARDED_WORDING:
        # sitekit's own words, in one language (a Spanish "Enviar" is not the site's
        # send button: it names the guarded template).
        why += [f"{name} {r}" for name, r in tools.wording_refusals(model, adapter)]
        return why
    if (r := tools.title_refusal(model.title)) is not None:
        why.append(f"title {r}")
    if (r := tools.description_refusal(model.description)) is not None:
        why.append(f"description {r}")
    return why


# ─── shortcuts: only from what the test kit proved ───────────────────────────


def proven_shortcut(arg: str, start_path: str, landed: Mapping[str, str]) -> dict[str, Any] | None:
    """A tool's `shortcut` from the URLs its passing click runs landed on (`landed`:
    the value of `arg` -> the landed path and query), or None. Only a template the proofs
    show: two or more proven values whose URLs differ in ONE query slot, every other part
    equal; that slot becomes `{args.<arg>}` (with a `params_map` when the site's value is not
    the visitor's word), and a path equal to where the tool ran becomes
    `/{args.current_path}`. One proven value, or URLs that differ in more than one place,
    give none: no grammar is guessed. The test kit still proves the template equal to
    clicking on a fresh load before it ships (`shortcut_unproven`)."""
    if len(landed) < 2:
        return None
    parsed = {v: urlsplit(u) for v, u in landed.items()}
    paths = {p.path for p in parsed.values()}
    if len(paths) != 1:
        return None
    queries = {v: parse_qsl(p.query, keep_blank_values=True) for v, p in parsed.items()}
    keys = {tuple(k for k, _ in q) for q in queries.values()}
    if len(keys) != 1:
        return None
    order = next(iter(keys))
    slots = [i for i in range(len(order)) if len({q[i][1] for q in queries.values()}) > 1]
    if len(slots) != 1:
        return None
    slot = slots[0]
    path = next(iter(paths))
    first = next(iter(queries.values()))
    parts = [
        f"{k}={{args.{arg}}}" if i == slot else f"{k}={quote(v, safe='')}"
        for i, (k, v) in enumerate(first)
    ]
    base = "/{args.current_path}" if path.rstrip("/") == start_path.rstrip("/") else path
    out: dict[str, Any] = {"url_template": f"{base}?{'&'.join(parts)}"}
    table = {v: q[slot][1] for v, q in queries.items() if q[slot][1] != v}
    if table:
        out["params_map"] = {arg: {v: q[slot][1] for v, q in queries.items()}}
    return out


# ─── adopt: the P6 copy step ──────────────────────────────────────────────────

#: Where the drafts' test arguments go for the test kit (checks/, not a frozen file).
TOOL_TESTS: Final = "checks/tool-tests.json"


def adopt(
    adapter: Mapping[str, Any], drafts: Mapping[str, Any], only: Sequence[str] | None = None
) -> tuple[dict[str, Any], dict[str, Any], list[str]]:
    """P6: copy the drafts `workflows` wrote into adapter.json. Returns (the new adapter,
    checks/tool-tests.json, what was not copied and why).

    - every inventoried page type of `adapter_patch` gets its `components` (the inventory,
      replaced as a whole) and its `reads` (merged over the adapter's own); a page type
      adapter.json does not have is left out (named);
    - `overlays`: the inventory's, by id, over the adapter's own;
    - `tools`: each kept draft (all, or the ids in `only`; a REVERSIBLE draft brings its
      undo partner) replaces the adapter's tool of the same id; a tool P6 wrote itself
      (another id) stays and counts first;
    - the caps are allocated again against THIS adapter (`allocate`: the per-context and
      per-site caps, pairs together, deterministic): a draft that does not fit is not
      copied and is named under `over_cap` in checks/tool-tests.json;
    - checks/tool-tests.json: each copied tool's test arguments (C1), its undo partner and
      the reversibility evidence, and `dry_run_first` for a draft the kit must dry-run
      (every non-GET aborted) before any live run.
    Nothing is proven here: only what the test kit proves (P7) ships."""
    out = copy.deepcopy(dict(adapter))
    notes: list[str] = []
    patch: Mapping[str, Any] = drafts.get("adapter_patch") or {}
    by_id = {pt.get("id"): pt for pt in out.get("page_types") or [] if isinstance(pt, dict)}
    for pid, part in (patch.get("page_types") or {}).items():
        pt = by_id.get(pid)
        if pt is None:
            notes.append(f"page type {pid}: not in adapter.json; its components were not copied")
            continue
        pt["components"] = list(part.get("components") or [])[: limits.COMPONENTS_MAX]
        if part.get("reads"):
            pt["reads"] = {**(pt.get("reads") or {}), **part["reads"]}
    overlays = {o["id"]: o for o in out.get("overlays") or [] if isinstance(o, dict)}
    overlays |= {o["id"]: o for o in patch.get("overlays") or []}
    if overlays:
        out["overlays"] = list(overlays.values())[: limits.OVERLAYS_MAX]
    drafted = list(drafts.get("tools") or [])
    if only is not None:
        wanted = set(only)
        unknown = sorted(wanted - {d["tool"]["id"] for d in drafted})
        notes += [f"tool {t}: no such draft" for t in unknown]
        wanted |= {d["pair"] for d in drafted if d["tool"]["id"] in wanted and d.get("pair")}
        wanted |= {d["needs"] for d in drafted if d["tool"]["id"] in wanted and d.get("needs")}
        drafted = [d for d in drafted if d["tool"]["id"] in wanted]
    ids = {d["tool"]["id"] for d in drafted}
    own = [t for t in out.get("tools") or [] if isinstance(t, dict) and t.get("id") not in ids]
    out["tools"] = own
    kept, over = allocate(out, drafted)
    out["tools"] = [*own, *(copy.deepcopy(d["tool"]) for d in kept)]
    if not out["tools"]:
        out.pop("tools")
    notes += [f"tool {o['tool']}: {o['why']}; not copied" for o in over]
    tests: dict[str, Any] = {
        "schema_version": "1",
        "executor_version": drafts.get("executor_version"),
        "tools": {
            d["tool"]["id"]: {"test_args": d.get("test_args") or []}
            | {
                k: d[k]
                for k in ("pair", "needs", "viewports", "reversibility", "dry_run_first")
                if d.get(k)
            }
            for d in kept
        },
    }
    if over:
        tests["over_cap"] = over
    return out, tests, notes


# ─── CLI ──────────────────────────────────────────────────────────────────────


def _load(path: Path | None) -> dict[str, Any] | None:
    if path is None:
        return None
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) else None  # pyright: ignore[reportUnknownVariableType]


def _work() -> Path:
    return Path(os.environ.get("VQ_WORK") or DEFAULT_WORK)


def _site_language(outputs: Path) -> str | None:
    """The language the site's tools speak: the first message's `language_hint` (the
    language calls start in), else the manifest's first language."""
    first = _load(_work() / "input.json") or {}
    if isinstance(hint := first.get("language_hint"), str) and hint:
        return hint
    site = (_load(outputs / "manifest.json") or {}).get("site") or {}
    langs = site.get("languages") or []
    return str(langs[0]) if langs else None


def _kit_common() -> Any:
    """The test kit's kit_common.py (one definition of an orphan component)."""
    here = Path(__file__).resolve().parent
    places = [here.parent.parent / "site-test-kit" / "scripts"]
    if skills := os.environ.get("VQ_SKILLS"):
        places.insert(0, Path(skills) / "site-test-kit" / "scripts")
    for place in places:
        if (place / "kit_common.py").is_file():
            if str(place) not in sys.path:
                sys.path.insert(0, str(place))
            import kit_common  # pyright: ignore[reportMissingImports]

            return kit_common  # pyright: ignore[reportUnknownVariableType]
    raise SystemExit(
        "components.py: the test kit's scripts/kit_common.py is not next to the playbook"
    )


def prune(
    adapter: Mapping[str, Any], tool_ids: Sequence[str] = ()
) -> tuple[dict[str, Any], list[str], list[tuple[str, str]], list[str]]:
    """P7: adapter.json without the tools `tool_ids` and without every component no
    remaining tool uses. Returns (the adapter, the tools removed, the (page type, component)
    pairs removed, the ids asked for that are not tools)."""
    out = copy.deepcopy(dict(adapter))
    have = [t for t in out.get("tools") or [] if isinstance(t, dict)]
    wanted = set(tool_ids)
    removed = [str(t.get("id")) for t in have if t.get("id") in wanted]
    unknown = sorted(wanted - set(removed))
    if removed:
        rest = [t for t in have if t.get("id") not in wanted]
        if rest:
            out["tools"] = rest
        else:
            out.pop("tools", None)
    pruned, gone = _kit_common().prune_components(out)
    return dict(pruned), removed, list(gone), unknown


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="components.py", description=(__doc__ or "").split("\n\n")[0]
    )
    sub = parser.add_subparsers(dest="command", required=True)
    inv = sub.add_parser("inventory", help="inspect-components.js results -> components drafts")
    inv.add_argument("files", nargs="+", type=Path)
    inv.add_argument("--page-type", required=True)
    inv.add_argument("--kind", choices=sorted(bundle.PageKind.__args__))  # pyright: ignore[reportAttributeAccessIssue]
    inv.add_argument("--label", help="the page type's label (default from its id)")
    inv.add_argument(
        "--outputs", type=Path, default=Path(os.environ.get("VQ_OUTPUTS", "/mnt/session/outputs"))
    )
    inv.add_argument("--out", type=Path, help="default $VQ_WORK/components/<TYPE>.json")
    wf = sub.add_parser("workflows", help="inventories -> ranked, checked tool drafts")
    wf.add_argument("inventories", nargs="+", type=Path)
    wf.add_argument("--adapter", type=Path, help="P6's adapter.json so far (default: a skeleton)")
    wf.add_argument(
        "--questions", type=Path, help="P4's questions.json, to rank by what visitors ask"
    )
    wf.add_argument(
        "--outputs", type=Path, default=Path(os.environ.get("VQ_OUTPUTS", "/mnt/session/outputs"))
    )
    wf.add_argument("--out", type=Path, help="default $VQ_WORK/components/workflows.json")
    wf.add_argument(
        "--language",
        help="the guarded tools' language (default: input.json language_hint, else the"
        " manifest's first language)",
    )
    wo = sub.add_parser("wording", help="a guarded template's title and description, as JSON")
    wo.add_argument("template", choices=sorted(tools.GUARDED_WORDING))
    wo.add_argument("--language", help="default: as for workflows")
    wo.add_argument(
        "--name",
        help="fill_form / submit_form only: the form's own name from the site, after the"
        " fixed title (`tools.named_guarded_title`), so each form's tool has its own title",
    )
    wo.add_argument(
        "--outputs", type=Path, default=Path(os.environ.get("VQ_OUTPUTS", "/mnt/session/outputs"))
    )
    ad = sub.add_parser("adopt", help="P6: copy the drafts into adapter.json (+ the kit's args)")
    ad.add_argument(
        "workflows", nargs="?", type=Path, help="default $VQ_WORK/components/workflows.json"
    )
    ad.add_argument("--tools", help="only these draft ids (comma-separated; default every one)")
    ad.add_argument(
        "--outputs", type=Path, default=Path(os.environ.get("VQ_OUTPUTS", "/mnt/session/outputs"))
    )
    pr = sub.add_parser(
        "prune", help="P7: remove tools (--tools) and every component no remaining tool uses"
    )
    pr.add_argument("--tools", help="tool ids to remove (comma-separated; default none)")
    pr.add_argument(
        "--rca",
        type=Path,
        help="the root cause they are given up with: JSON {cause, evidence (the kit's words),"
        " workarounds: [{tried, result}], decision}",
    )
    pr.add_argument(
        "--outputs", type=Path, default=Path(os.environ.get("VQ_OUTPUTS", "/mnt/session/outputs"))
    )
    args = parser.parse_args(argv)
    if args.command == "adopt":
        return _adopt_cli(args)
    if args.command == "prune":
        return _prune_cli(args)
    if args.command == "wording":
        language = args.language or _site_language(args.outputs)
        title, description = tools.guarded_wording(args.template, language)
        if args.name is not None:
            if args.template not in tools.NAMED_GUARDED_TEMPLATES:
                parser.error(f"--name: a {args.template} tool's title is sitekit's fixed title")
            name = " ".join(args.name.split())
            if (why := tools.form_name_refusal(name, title)) is not None:
                parser.error(f"--name {name!r} {why}: use the form's own plain name")
            title = tools.named_guarded_title(args.template, name, language)
        print(json.dumps({"title": title, "description": description}, ensure_ascii=False))
        return 0
    discovery = _load(args.outputs / "discovery.json")
    if args.command == "inventory":
        if not ID_RE.match(args.page_type):
            parser.error(f"--page-type {args.page_type!r} is not a page type id")
        pages: list[dict[str, Any]] = []
        for f in args.files:
            doc = _load(f)
            if doc is None or "facets" not in doc:
                print(f"components.py: {f} is not an inspect-components.js result", file=sys.stderr)
                return 2
            pages.append(doc)
        platform = str((discovery or {}).get("platform") or "") or None
        result = inventory(
            pages, args.page_type, kind=args.kind, label=args.label, platform=platform
        )
        out: Path = args.out or _work() / "components" / f"{args.page_type}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        record_forms(args.outputs, result)
        kinds: dict[str, int] = {}
        for e in result["components"]:
            kinds[e["kind"]] = kinds.get(e["kind"], 0) + 1
        print(
            f"components ({args.page_type}): {len(result['components'])} from {len(pages)} page(s)"
            f" [{', '.join(f'{k} {n}' for k, n in kinds.items()) or 'none'}],"
            f" {len(result['overlays'])} popup(s), {len(result['left_out'])} left out -> {out}"
        )
        return 0
    invs = [doc for p in args.inventories if (doc := _load(p)) and "components" in doc]
    if not invs:
        parser.error("no inventory could be read")
    result = workflows(
        invs,
        adapter=_load(args.adapter),
        discovery=discovery,
        questions=_load(args.questions),
        language=args.language or _site_language(args.outputs),
    )
    out = args.out or _work() / "components" / "workflows.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"site tool drafts: {len(result['tools'])} kept ({', '.join(t['tool']['id'] for t in result['tools']) or '-'}),"
        f" {len(result['refused'])} refused, {len(result['not_offered'])} action(s) not offered,"
        f" {len(result['over_cap'])} over a cap -> {out}"
    )
    return 0


def _prune_cli(args: argparse.Namespace) -> int:
    outputs: Path = args.outputs
    adapter = _load(outputs / "adapter.json")
    if adapter is None:
        print(f"components.py prune: {outputs / 'adapter.json'} is missing", file=sys.stderr)
        return 2
    ids = [t.strip() for t in (args.tools or "").split(",") if t.strip()]
    # Never mass-delete (problem 18), never blindly (owner decision 2026-11-11): a tool goes
    # with its root cause confirmed (--rca), when lint refuses it before any kit run, or
    # when the origin it runs on was stopped as rate-limited (no rerun can run there);
    # anything else is refused with the reason. What goes is held for a person
    # (checks/held-tools.json), with its RCA.
    kc = _kit_common()
    rca: Any = None
    if args.rca is not None:
        rca = _load(args.rca)
        if problems := kc.rca_problems(outputs, ids, rca):
            print(f"components.py prune: the RCA in {args.rca} is not complete; nothing removed:")
            for problem in problems:
                print(f"- {problem}")
            return 2
    cache: Any = kc._load_json(outputs / "checks" / "action-results.json")  # pyright: ignore[reportPrivateUsage]
    cache = cache if isinstance(cache, dict) else {"entries": {}}
    by_id = {str(t.get("id")): t for t in adapter.get("tools") or [] if isinstance(t, dict)}
    stopped = kc.stopped_origins(outputs)
    halted = {t for t in ids if kc.tool_origin_stopped(adapter, by_id.get(t), stopped)}
    # A tool the kit never tried goes only when lint refuses its definition.
    tool_list = [t for t in adapter.get("tools") or [] if isinstance(t, dict)]
    per_tool, _ = _issues_by_tool(adapter, tool_list)
    lint_errors = {
        str(tool_list[k].get("id")): errs[0] for k, errs in per_tool.items() if errs
    }  # fmt: skip
    refusals = {
        t: why
        for t in ids
        if (
            why := kc.removal_refusal(
                cache,
                t,
                origin_stopped=t in halted,
                lint_error=lint_errors.get(t),
                rca=rca is not None,
            )
        )
        is not None
    }
    # Test run 2 fix 7 (WOM: one tool with a single failure blocked the batch, then 29 went
    # together): each tool is judged on its own. Those refused stay (kept for a rerun, with
    # the reason); the others go.
    for t, why in refusals.items():
        print(f"not removed: {t}: {why}")
    ids = [t for t in ids if t not in refusals]
    if refusals and not ids:
        print(f"components.py prune: nothing removed ({len(refusals)} tool(s) kept above)")
        return 1

    def held_why(t: str) -> str:
        seen = kc.last_tool_failure(outputs, t)
        if t in halted:
            return "its origin was stopped as rate-limited, so the kit could not run it" + (
                f"; last seen: {seen}" if seen else ""
            )
        if not seen and t in lint_errors:
            return kc.LINT_HELD_PREFIX + lint_errors[t]
        return seen or "left out before the kit tried it"

    at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    record = kc.rca_record(rca, ids, at) if isinstance(rca, dict) else None
    kc.hold_tools(
        outputs,
        [
            {"tool": by_id[t], "why": held_why(t), **({"rca": record} if record else {})}
            for t in ids
            if t in by_id
        ],
    )
    new, removed, gone, unknown = prune(adapter, ids)
    for t in unknown:
        print(f"not a tool in adapter.json: {t}")
    if removed or gone:
        (outputs / "adapter.json").write_text(
            json.dumps(new, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    tests_path = outputs / TOOL_TESTS
    tests = _load(tests_path)
    if tests is not None and isinstance(tests.get("tools"), dict):
        left = {str(t.get("id")) for t in new.get("tools") or [] if isinstance(t, dict)}
        kept = {k: v for k, v in tests["tools"].items() if k in left}
        if kept != tests["tools"]:
            tests["tools"] = kept
            tests_path.write_text(
                json.dumps(tests, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
    errors = [i for i in lint.lint_adapter_document(new) if i.severity == "error"]
    for issue in errors[:20]:
        print(f"lint: {issue.path}: {issue.code}: {issue.message}")
    print(
        f"removed {len(removed)} tool(s) ({', '.join(removed) or '-'}) and {len(gone)}"
        f" component(s) no remaining tool uses"
        f" ({', '.join(f'{pt}.{c}' for pt, c in gone) or '-'}); lint {len(errors)} error(s)."
        " Next: lint_adapter.py; the other tools' proofs stand (their keys name only their"
        " own components)."
        + (f" Kept {len(refusals)} tool(s) for a rerun: {', '.join(refusals)}." if refusals else "")
    )
    return 1 if errors or unknown else 0


def _adopt_cli(args: argparse.Namespace) -> int:
    source: Path = args.workflows or _work() / "components" / "workflows.json"
    drafts = _load(source)
    if drafts is None or "tools" not in drafts:
        print(f"components.py adopt: {source} is not a `workflows` result", file=sys.stderr)
        return 2
    outputs: Path = args.outputs
    adapter = _load(outputs / "adapter.json")
    if adapter is None:
        print(f"components.py adopt: {outputs / 'adapter.json'} is missing", file=sys.stderr)
        return 2
    only = [t.strip() for t in args.tools.split(",") if t.strip()] if args.tools else None
    new, tests, notes = adopt(adapter, drafts, only)
    (outputs / "adapter.json").write_text(
        json.dumps(new, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    path = outputs / TOOL_TESTS
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(tests, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    # Every drafted tool is recorded: only the kit's results remove one (finalize.py lists
    # one gone untested, or before its fix rounds, under `### Removed untested`).
    at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    _kit_common().record_drafted(outputs, list(tests["tools"]), at)
    errors = [i for i in lint.lint_adapter_document(new) if i.severity == "error"]
    for note in notes:
        print(f"not copied: {note}")
    for issue in errors[:20]:
        print(f"lint: {issue.path}: {issue.code}: {issue.message}")
    print(
        f"adopted {len(tests['tools'])} tool draft(s) into adapter.json"
        f" ({', '.join(tests['tools']) or '-'}); their test args -> {TOOL_TESTS};"
        f" lint {len(errors)} error(s). Next: lint_adapter.py, then the test kit (P7) proves"
        " each tool at desktop and phone width; only proven tools ship."
    )
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
