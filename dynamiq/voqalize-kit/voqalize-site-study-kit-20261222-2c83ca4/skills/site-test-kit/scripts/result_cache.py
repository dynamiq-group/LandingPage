"""The result cache (DECISIONS "Slow-study fixes" (b)): checks/action-results.json, and the keys.

Not a check itself. run_adapter_checks.mjs asks `plan` (`python3 result_cache.py plan BUNDLE`)
for every key of the adapter.json on disk, writes the cache after every run, and keeps each
proof row only while its key is the current one; finalize.py reads the same keys. One
implementation: the kit computes no key of its own.

Every proof the kit makes is a TARGET with a key:

- `tool:<id>`: a site tool (CURRENT RULES 21). Each run of it is keyed by sitekit's
  `tools.tool_cache_key` (the tool's definition without its wording, its template and undo,
  every component it names on each `available_on` page type and those the page's reads name,
  their `match` and `reads`, `navigation`, `dialog_roots`, the overlays, the executor version
  and that run's test args); the target's key is the sha256 of its runs' keys
  (`tool_entry_key`), so a new test argument re-tests the tool too;
- `component:<page_type>.<id>`: a component's declared states, read once
  (`tools.component_read_key`);
- `page:<id>` / `listing:<id>`: a page-map entry's navigate proof (`tools.page_map_key`: its
  path and kind, `navigation`, every page type's `match`, the executor version);
- `reads`: the page-type matches, the item and listing reads and `open_item` from a card
  (`reads_cache_key`: every page type's kind, match, item region and reads, the components
  the reads name, site, navigation, dialog_roots, the executor
  version, discovery.json's samples and one-off pages).

So a facet's locator edit re-tests only the tools that use that facet, a listing card edit
every tool on that page type and the reads, an executor rebuild everything; a row whose key
is unchanged is never run again (Suta v14 F5: re-runs reuse proven rows). The canonical JSON
(`canonical_json`) is sitekit's: sorted keys, no spaces, UTF-8, a whole float written as an
integer and every other number as JavaScript writes it.

The test args (`tool_test_args`) are the drafts' (`components.py adopt` writes them to
checks/tool-tests.json), checked against the tool's declared args and topped up to condition
C1: at least two distinct values of every enum argument that declares two, and every
`for_each` path once. `tool_issues` says, from sitekit's `validate.tool_proof_issues`
(validate_bundle's own rule), which tools are not proven on the definition on disk.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections.abc import Sequence
from decimal import Decimal
from pathlib import Path
from typing import Any, Final
from urllib.parse import urlsplit

#: Bumped whenever a key's inputs change: every cached result is then re-tested.
KEY_VERSION: Final = 2
CACHE_FILE: Final = "checks/action-results.json"
#: The drafts' test args for the kit (components.py adopt; not a frozen file).
TOOL_TESTS_FILE: Final = "checks/tool-tests.json"
#: Added to sitekit's desktop-run problem for a tool whose control shows only at phone width:
#: the kit proves it at phone width only, and the shared check has no phone-only case yet.
PHONE_ONLY_NOTE: Final = (
    "its control shows only at phone width, so the kit runs it at phone width only;"
    " sitekit's tool_proof_issues still asks for a desktop run: not a site or adapter fix"
)
TOOL_PREFIX: Final = "tool:"
COMPONENT_PREFIX: Final = "component:"
PAGE_PREFIX: Final = "page:"
LISTING_PREFIX: Final = "listing:"
READS_TARGET: Final = "reads"


# ─── Canonical JSON (sitekit's tools.tool_cache_key bytes) ──────────────────────


def js_number(value: float | int) -> str:
    """A number as JavaScript's JSON.stringify writes it (Number::toString): a whole
    number below 1e21 as an integer (500.0 -> 500), else the shortest round-trip digits
    with JavaScript's exponent rules (1e-7, 1e+21)."""
    if isinstance(value, bool):  # pyright: ignore[reportUnnecessaryIsInstance]
        raise TypeError("a bool is not a number here")
    if isinstance(value, int) and abs(value) < 10**21:
        return str(value)
    x = float(value)
    if x != x or x in (float("inf"), float("-inf")):
        return "null"  # as JSON.stringify writes NaN and Infinity
    if x == 0:
        return "0"
    sign = "-" if x < 0 else ""
    t = Decimal(repr(abs(x))).as_tuple()
    digits = "".join(str(d) for d in t.digits).rstrip("0") or "0"
    exp = int(t.exponent) + len(t.digits)  # value = 0.digits x 10^exp
    k, n = len(digits), exp
    if k <= n <= 21:
        out = digits + "0" * (n - k)
    elif 0 < n <= 21:
        out = digits[:n] + "." + digits[n:]
    elif -6 < n <= 0:
        out = "0." + "0" * (-n) + digits
    else:
        e = n - 1
        mant = digits if k == 1 else digits[0] + "." + digits[1:]
        out = f"{mant}e{'+' if e >= 0 else '-'}{abs(e)}"
    return sign + out


def canonical_json(value: Any) -> str:
    """Sorted keys (by UTF-16 code units, as JavaScript sorts), no spaces, strings as
    JSON.stringify writes them, numbers by `js_number`."""
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, (int, float)):
        return js_number(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, dict):
        items: dict[str, Any] = {str(k): v for k, v in value.items()}  # pyright: ignore[reportUnknownVariableType,reportUnknownArgumentType]
        keys = sorted(items, key=lambda k: k.encode("utf-16-be"))
        return "{" + ",".join(f"{json.dumps(k, ensure_ascii=False)}:{canonical_json(items[k])}"
                              for k in keys) + "}"  # fmt: skip
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(canonical_json(v) for v in value) + "]"  # pyright: ignore[reportUnknownVariableType]
    raise TypeError(f"not JSON: {type(value).__name__}")


def sha256_of(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


# ─── The reads key ────────────────────────────────────────────────────────────


def _page_types(adapter: Any) -> list[dict[str, Any]]:
    pts: Any = adapter.get("page_types") if isinstance(adapter, dict) else None  # pyright: ignore[reportUnknownMemberType]
    return [t for t in pts if isinstance(t, dict)] if isinstance(pts, list) else []  # pyright: ignore[reportUnknownVariableType]


def _reads_view(t: dict[str, Any]) -> dict[str, Any]:
    """What a page type's matches and reads depend on: its kind, match, item region and
    reads, and the components those reads name."""
    reads: Any = t.get("reads") or {}
    named: set[str] = set()
    if isinstance(reads, dict):
        for key, value in reads.items():  # pyright: ignore[reportUnknownVariableType]
            if key in ("item", "cart") and isinstance(value, str):
                named.add(value)
            elif key == "dialogs" and isinstance(value, list):
                named |= {str(v) for v in value}  # pyright: ignore[reportUnknownVariableType]
            elif isinstance(value, dict):
                named |= {str(c) for c in _component_names(value)}  # pyright: ignore[reportUnknownArgumentType]
    comps: Any = t.get("components") or []
    view = {f: t[f] for f in ("kind", "match", "item_region", "reads") if f in t}
    view["components"] = [c for c in comps if isinstance(c, dict) and c.get("id") in named]  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
    return view


def _component_names(node: Any) -> set[str]:
    found: set[str] = set()
    if isinstance(node, dict):
        for k, v in node.items():  # pyright: ignore[reportUnknownVariableType]
            if k == "component" and isinstance(v, str):
                found.add(v)
            else:
                found |= _component_names(v)
    elif isinstance(node, list):
        for v in node:  # pyright: ignore[reportUnknownVariableType]
            found |= _component_names(v)
    return found


def _get(node: Any, path: str) -> Any:
    for key in path.split("."):
        node = node.get(key) if isinstance(node, dict) else None  # pyright: ignore[reportUnknownMemberType]
    return node


def reads_cache_key(adapter: Any, discovery: Any, *, executor_version: str) -> str:
    """The `reads` target's key (see the module docstring)."""
    page_types = {str(t.get("id")): _reads_view(t) for t in _page_types(adapter)}
    a: Any = adapter if isinstance(adapter, dict) else {}
    return sha256_of({
        "kind": "reads",
        "key_version": KEY_VERSION,
        "page_types": page_types,
        "site": a.get("site"),
        "navigation": a.get("navigation"),
        "dialog_roots": a.get("dialog_roots"),
        "executor_version": executor_version,
        "test_args": {"samples": _get(discovery, "page_inventory.types"),
                      "one_off_pages": _get(discovery, "page_inventory.one_off_pages")},
    })  # fmt: skip


# ─── Reading the cache ────────────────────────────────────────────────────────


def load_cache(bundle: Path) -> dict[str, Any]:
    """checks/action-results.json, or an empty cache when it is missing or not one."""
    path = bundle / CACHE_FILE
    try:
        doc: Any = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"entries": {}}
    if not isinstance(doc, dict) or not isinstance(doc.get("entries"), dict):  # pyright: ignore[reportUnknownMemberType]
        return {"entries": {}}
    return doc  # pyright: ignore[reportUnknownVariableType]


def other_failures(bundle: Path) -> list[str] | None:
    """Why the test kit's last run failed besides the page map and the site tools (the
    cache's `other_failures`: page-type matches, reads, open_item, a refused navigation, a
    page left changed), or None when the cache does not record it (a kit before it did)."""
    found: Any = load_cache(bundle).get("other_failures")
    if not isinstance(found, list):
        return None
    return [str(f) for f in found if f]  # pyright: ignore[reportUnknownVariableType]


def removed_after_passing(cache: dict[str, Any], shipped: list[str]) -> list[dict[str, Any]]:
    """COMPONENT-PLAN R17 "removed after passing": every cached site tool (`tool:<id>`) that
    passed in some run, is not in `shipped` (the `tool:<id>` targets the shipped adapter
    declares: `tool_targets`), and whose latest try did not fail. A passing one may be
    removed only after a later try failed (the playbook's rule: never remove a passing tool
    to save time or pages), or with a safety reason quoted from checks/lint.json or its
    wiring (BC1; finalize.py checks the quote). A tool flaky on its last definition
    (kit_common.flaky_detail) is held for a person, never listed. Page-map entries and
    component reads are not shipped capabilities: never listed."""
    out: list[dict[str, Any]] = []
    entries: Any = cache.get("entries") or {}
    for eid, entry in sorted(entries.items()) if isinstance(entries, dict) else []:  # pyright: ignore[reportUnknownVariableType,reportUnknownArgumentType]
        if not isinstance(entry, dict) or eid in shipped:
            continue
        e: dict[str, Any] = entry  # pyright: ignore[reportUnknownVariableType]
        if e.get("kind") != "tool":
            continue
        history: Any = e.get("history")
        tries = [h for h in history if isinstance(h, dict)] if isinstance(history, list) else []  # pyright: ignore[reportUnknownVariableType]
        passes = [h for h in tries if h.get("status") == "passed"]  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
        if not passes:
            continue
        from kit_common import flaky_detail

        if flaky_detail(e, e.get("key")) is not None:
            continue  # flaky on its last definition: held for a person, never a pass removed
        last = tries[-1]  # pyright: ignore[reportUnknownVariableType]
        if last.get("status") == "failed":  # pyright: ignore[reportUnknownMemberType]
            continue
        out.append({"id": str(eid), "kind": "tool",
                    "passed_in": str(passes[-1].get("run")),  # pyright: ignore[reportUnknownMemberType,reportUnknownArgumentType]
                    "last_try": str(last.get("run")), "last_status": str(last.get("status"))})  # pyright: ignore[reportUnknownMemberType,reportUnknownArgumentType]  # fmt: skip
    return out


# ─── Site tools (CURRENT RULES 21): targets, test args, keys, issues ──────────


def tool_targets(adapter: Any) -> list[str]:
    """`tool:<id>` for every site tool adapter.json declares, in its order."""
    tl: Any = adapter.get("tools") if isinstance(adapter, dict) else None  # pyright: ignore[reportUnknownMemberType]
    return [
        f"{TOOL_PREFIX}{t['id']}"
        for t in tl or []  # pyright: ignore[reportUnknownVariableType]
        if isinstance(t, dict) and isinstance(t.get("id"), str)  # pyright: ignore[reportUnknownMemberType]
    ]


def component_targets(adapter: Any) -> list[str]:
    """`component:<page_type>.<id>` for every component that declares a state to read."""
    out: list[str] = []
    for pt in _page_types(adapter):
        for c in pt.get("components") or []:
            if isinstance(c, dict) and c.get("state") and isinstance(c.get("id"), str):  # pyright: ignore[reportUnknownMemberType]
                out.append(f"{COMPONENT_PREFIX}{pt.get('id')}.{c['id']}")
    return out


def _good_values(adapter: Any, tool: Any, arg: Any) -> list[str]:
    """An enum argument's values the kit tries first: positive counts first (a zero count
    proves nothing), never a sort component's first value (its default order: an order
    that does not change proves nothing), then the rest in the site's order."""
    values: list[str] = list(arg.values or ())
    counts: dict[str, int | None] = {}
    first_of_sort: str | None = None
    for pt in adapter.page_types:
        if pt.id not in tool.available_on:
            continue
        for c in pt.components or ():
            if c.id != arg.from_component:
                continue
            for v in c.values or ():
                counts.setdefault(v.label, v.count)
            if c.hint == "sort" and c.values:
                first_of_sort = c.values[0].label
    good = [
        v
        for v in values
        if v != first_of_sort and (counts.get(v) is None or (counts.get(v) or 0) > 0)
    ]
    return (
        good
        + [v for v in values if v not in good and v != first_of_sort]
        + ([first_of_sort] if first_of_sort is not None and first_of_sort in values else [])
    )


def _number_value(arg: Any) -> float:
    """A mid-range number (a range's min part a quarter in, its max part three quarters)."""
    lo = arg.min if arg.min is not None else 0
    hi = arg.max if arg.max is not None else (lo + 100)
    name = arg.name.casefold()
    at = (
        0.25
        if re.search(r"min|from|low", name)
        else 0.75
        if re.search(r"max|to\b|high", name)
        else 0.5
    )
    return float(round(lo + (hi - lo) * at))


#: A search word as a visitor types it: one to three words of letters (and digits), no
#: address, number or code (TARGETGRID problem 15: "test" finds nothing on most sites, so a
#: search proof showed no result card).
SEARCH_WORD: Final = re.compile(r"^(?=.{2,40}$)[^\W_]+(?:[ '-][^\W_]+){0,2}$")
#: Path segments that say where a page sits, never what it is about.
_URL_WORDS: Final = frozenset({
    "products", "product", "collections", "collection", "category", "categories", "catalog",
    "catalogue", "shop", "store", "tienda", "producto", "productos", "categoria", "categorias",
    "page", "pages", "index", "html", "item", "items", "detail", "details", "view", "www",
})  # fmt: skip


def search_word_ok(value: Any) -> bool:
    """`value` reads as a search word (`SEARCH_WORD`): letters, at most three words, never
    an email, a phone or a long number."""
    return (isinstance(value, str) and SEARCH_WORD.match(value) is not None
            and sum(ch.isdigit() for ch in value) <= 4)  # fmt: skip


def site_words(discovery: Any) -> list[str]:
    """Words from the site itself for a search proof: the words of its item, then its other
    sample pages' last path segments (a product's slug names the product), in order."""
    inv = discovery.get("page_inventory") if isinstance(discovery, dict) else None
    types = inv.get("types") if isinstance(inv, dict) else None
    if not isinstance(types, dict):
        return []
    out: list[str] = []
    for urls in types.values():  # pyright: ignore[reportUnknownVariableType]
        for u in urls if isinstance(urls, list) else ():  # pyright: ignore[reportUnknownVariableType]
            seg = urlsplit(str(u)).path.rstrip("/").rsplit("/", 1)[-1]  # pyright: ignore[reportUnknownArgumentType]
            for w in re.split(r"[-_.+%\d]+", seg.lower()):
                if len(w) >= 4 and w.isalpha() and w not in _URL_WORDS and w not in out:
                    out.append(w)
    return out


def search_word(tool: Any, provided: list[Any] | None, words: Sequence[str] = ()) -> str:
    """The text a `type_search` tool's proof types: the draft's own search word when it
    reads as one (`search_word_ok`; the author took it from the site), else the first of
    the site's own `words` (`site_words`), else "test". Other tools' text stays "test"."""
    if tool.template != "type_search":
        return "test"
    names = {a.name for a in tool.args if a.kind == "text"}
    for raw in provided or ():
        if isinstance(raw, dict):
            for k, v in raw.items():  # pyright: ignore[reportUnknownVariableType]
                if k in names and search_word_ok(v):
                    return str(v)  # pyright: ignore[reportUnknownArgumentType]
    return next((w for w in words if search_word_ok(w)), "test")


def _arg_ok(arg: Any, value: Any, fields: dict[str, Any], word: str = "test") -> bool:
    if arg.kind == "enum":
        return isinstance(value, str) and value in (arg.values or ())
    if arg.kind == "enum_multi":
        return (isinstance(value, list) and bool(value)  # pyright: ignore[reportUnknownArgumentType]
                and all(isinstance(v, str) and v in (arg.values or ()) for v in value))  # pyright: ignore[reportUnknownVariableType]  # fmt: skip
    if arg.kind == "number":
        return (isinstance(value, (int, float)) and not isinstance(value, bool)
                and (arg.min is None or value >= arg.min) and (arg.max is None or value <= arg.max))  # fmt: skip
    if arg.kind == "map":
        return (isinstance(value, dict) and bool(value)  # pyright: ignore[reportUnknownArgumentType]
                and all(k in (arg.keys or ()) and v == test_value(fields.get(k)) for k, v in value.items()))  # pyright: ignore[reportUnknownVariableType,reportUnknownArgumentType]  # fmt: skip
    return arg.kind == "text" and value == word


#: The harmless value a form field takes, by its type (`FieldMeta.type`), then its
#: meaning (`FieldMeta.purpose`): one the field accepts, so the browser's own checks
#: (an email field's syntax, a required pattern) never keep the submit control from
#: submitting, and obviously not a visitor's (`example.invalid` is reserved, RFC 2606).
TEST_VALUE_BY_TYPE: Final = {
    "email": "test@example.invalid",
    "tel": "9999999999",
    "number": "1",
    "date": "2030-01-01",
}
TEST_VALUE_BY_PURPOSE: Final = {
    "email": "test@example.invalid",
    "phone": "9999999999",
    "postcode": "110001",
    "quantity": "1",
}


def test_value(meta: Any) -> str:
    """The harmless value the kit types into a form field (`FieldMeta`, None when the
    field declares none): a select's first choice, else by type, then by meaning, else
    the word "test"; never longer than the field takes."""
    if meta is None:
        return "test"
    if meta.type == "select" and meta.options:
        value = meta.options[0]
    else:
        value = (
            TEST_VALUE_BY_TYPE.get(meta.type) or TEST_VALUE_BY_PURPOSE.get(meta.purpose) or "test"
        )
    return value[: meta.max_length]


def _field_metas(tool: Any, components: dict[str, Any]) -> dict[str, Any]:
    """What each typing part a tool types into takes (`FieldMeta`), by part name: the
    `fields` of the components its steps type into."""
    out: dict[str, Any] = {}
    for step in tool.steps:
        target = getattr(step, "target", None)
        part = getattr(target, "part", None)
        comp = components.get(getattr(target, "component", None) or "")
        if part and comp is not None and comp.fields and part in comp.fields and part not in out:
            out[part] = comp.fields[part]
    return out


def _harmless(arg: Any, value: Any, fields: dict[str, Any], word: str = "test") -> Any:
    """A text argument as `word` (`search_word`: a search's word from the site, else the
    word "test"); a map's values as each field's harmless value (`test_value`: a form's
    fields, the kit never types visitor-like data)."""
    if arg.kind == "text":
        return word
    if arg.kind == "map" and isinstance(value, dict):
        return {str(k): test_value(fields.get(str(k))) for k in value}  # pyright: ignore[reportUnknownVariableType]
    return value


def tool_test_args(
    adapter: Any, tool: Any, provided: list[Any] | None = None, words: Sequence[str] = ()
) -> list[dict[str, Any]]:
    """The argument sets the kit runs `tool` with (models: sitekit Adapter and Tool). The
    drafts' sets first (checks/tool-tests.json), each value checked against the tool's
    declared args (a set naming another argument or value is dropped; a text argument is
    `search_word` (a search tool's word from the site: the draft's, else one of the site's
    own `words`; any other text the harmless word "test") and each field of a map argument the harmless value
    the field accepts, `test_value`, never visitor-like data); then, condition C1: sets added
    until every enum argument that declares two values was tried with two distinct values and
    every `for_each` argument once (two values in one run). Required arguments are in every
    set. A tool without arguments runs once with none."""
    by_name = {a.name: a for a in tool.args}
    fields = _field_metas(
        tool, {c.id: c for pt in adapter.page_types or () for c in pt.components or ()}
    )
    word = search_word(tool, provided, words)
    sets: list[dict[str, Any]] = []
    for raw in provided or []:
        if not isinstance(raw, dict):
            continue
        given: dict[str, Any] = {str(k): v for k, v in raw.items()}  # pyright: ignore[reportUnknownVariableType,reportUnknownArgumentType]
        if any(k not in by_name for k in given):
            continue
        given = {k: _harmless(by_name[k], v, fields, word) for k, v in given.items()}
        if (
            all(_arg_ok(by_name[k], v, fields, word) for k, v in given.items())
            and given not in sets
        ):
            sets.append(given)
    good = {
        a.name: _good_values(adapter, tool, a)
        for a in tool.args
        if a.kind in ("enum", "enum_multi")
    }
    loops = {s.arg for s in tool.steps if s.type == "for_each"}

    def base() -> dict[str, Any]:
        out: dict[str, Any] = {}
        for a in tool.args:
            if a.kind == "enum" and good.get(a.name):
                out[a.name] = good[a.name][0]
            elif a.kind == "enum_multi" and good.get(a.name):
                out[a.name] = good[a.name][:2]
            elif a.kind == "number":
                out[a.name] = _number_value(a)
            elif a.kind == "text":
                out[a.name] = word
        return out

    def seen(name: str) -> set[str]:
        out: set[str] = set()
        for st in sets:
            v = st.get(name)
            out |= set(v) if isinstance(v, list) else {v} if isinstance(v, str) else set()  # pyright: ignore[reportUnknownArgumentType]
        return out

    if not sets:
        sets.append(base())
    for a in tool.args:  # required arguments in every set
        if a.required:
            for st in sets:
                if a.name not in st and (v := base().get(a.name)) is not None:
                    st[a.name] = v
    for name in sorted(loops):  # every for_each path once: a run with two values
        if name in by_name and not any(isinstance(st.get(name), list) and st[name] for st in sets):
            sets.append({**base(), name: good.get(name, [])[:2]})
    for a in tool.args:  # C1: two distinct values of every enum that declares two
        values = good.get(a.name) or []
        if len(set(a.values or ())) < 2:
            continue
        for v in values:
            if len(seen(a.name)) >= 2:
                break
            if v in seen(a.name):
                continue
            sets.append({**base(), a.name: [v] if a.kind == "enum_multi" else v})
    out: list[dict[str, Any]] = []
    for st in sets:
        if st not in out:
            out.append(st)
    return out


def tool_entry_key(tool_id: str, run_keys: list[str]) -> str:
    """The `tool:<id>` cache entry's key: its runs' keys, sorted."""
    return sha256_of({"kind": "tool", "id": tool_id, "key_version": KEY_VERSION,
                      "runs": sorted(set(run_keys))})  # fmt: skip


def _tool_tests(bundle: Path) -> dict[str, list[Any]]:
    try:
        doc: Any = json.loads((bundle / TOOL_TESTS_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    tl: Any = doc.get("tools") if isinstance(doc, dict) else None  # pyright: ignore[reportUnknownMemberType]
    if not isinstance(tl, dict):
        return {}
    out: dict[str, list[Any]] = {}
    for tid, entry in tl.items():  # pyright: ignore[reportUnknownVariableType]
        args: Any = entry.get("test_args") if isinstance(entry, dict) else None  # pyright: ignore[reportUnknownMemberType]
        if isinstance(args, list):
            out[str(tid)] = args  # pyright: ignore[reportUnknownArgumentType]
    return out


def _effect(tool: Any) -> list[Any]:
    """What a REVERSIBLE tool's proof compares (its `effect`, else its read-back's states
    and listing, as the executor reads it): `cart_count`, `listing` or {component, state}."""
    if tool.effect is not None:
        return [r if isinstance(r, str) else r.dump_json_dict() for r in tool.effect.reads]
    out: list[Any] = []
    for rb in tool.read_back:
        if rb.what == "listing":
            out.append("listing")
        if rb.what == "state" and rb.component:
            out += [{"component": rb.component, "state": n} for n in rb.names or ()]
    return out


def _tool_widths(bundle: Path) -> dict[str, list[str]]:
    """tool id -> the widths the explorer saw its controls at, when only at phone width
    (`viewports` in the tool tests file, components.py): such a tool is proven at phone
    width only (addendum item 8; desktop does not show its control)."""
    try:
        doc: Any = json.loads((bundle / TOOL_TESTS_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    tl: Any = doc.get("tools") if isinstance(doc, dict) else None  # pyright: ignore[reportUnknownMemberType]
    if not isinstance(tl, dict):
        return {}
    return {
        str(tid): [str(w) for w in entry["viewports"]]  # pyright: ignore[reportUnknownVariableType]
        for tid, entry in tl.items()  # pyright: ignore[reportUnknownVariableType]
        if isinstance(entry, dict) and isinstance(entry.get("viewports"), list)  # pyright: ignore[reportUnknownMemberType]
    }


def study_test_identity() -> dict[str, Any] | None:
    """The study's test identity (owner decision 0; sitekit `study.StudyTestIdentity`), from
    the first message the playbook saved (`$VQ_WORK/input.json`, key `test_identity`; in a
    session `~/vq-work/input.json`), or None: no saved input, no identity, or one that is not
    a valid marked identity (the kit then never sends a form)."""
    import os

    from pydantic import ValidationError

    from sitekit.study import RUN_INPUT_KEY, StudyTestIdentity, run_input_value

    work = os.environ.get("VQ_WORK")
    path = (Path(work) if work else Path.home() / "vq-work") / "input.json"
    try:
        data: Any = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    raw: Any = data.get(RUN_INPUT_KEY) if isinstance(data, dict) else None  # pyright: ignore[reportUnknownMemberType]
    if not isinstance(raw, dict):
        return None
    try:
        return run_input_value(StudyTestIdentity.model_validate(raw))
    except ValidationError:
        return None


#: What the study types into a field of each meaning when it sends a form with the test
#: identity (`send_value`): the marked name and message and the owner's own email and phone.
IDENTITY_BY_PURPOSE: Final = {"name": "name", "company": "name", "email": "email",
                              "phone": "phone", "message": "message"}  # fmt: skip
IDENTITY_BY_TYPE: Final = {"email": "email", "tel": "phone", "textarea": "message"}

#: The marked test contact details the study types where its test identity has none (owner,
#: 2026-11-09, fix.md Part 3 decision 10): clearly fake, valid in format, never a real
#: person's. `example.com` is reserved (RFC 2606), so no mail is ever delivered.
TEST_EMAIL: Final = "voqalize-test@example.com"
#: A neutral international test phone, for a field whose own format says nothing: North
#: American 555-0100..0199 numbers are reserved for fiction, so it rings no one.
TEST_PHONE: Final = "+15555550100"
#: A free-text address, marked as test data.
TEST_ADDRESS: Final = "Voqalize test (not a real address)"
#: A date of birth, only into a date input (a text field's date format is unknown).
TEST_DOB: Final = "2000-01-01"
#: The digits a generated phone is made of after the site's own prefix (555-0100...).
TEST_DIGITS: Final = "5550100123456789"

#: A field asking for a national or tax id (RUT, DNI, CPF, Aadhaar, PAN, a passport...): no
#: valid-format value can be made up without risking a real person's, so a required one is
#: filled with the kit's harmless value and its form is not sent (reported); an optional
#: one is left empty in the send. Whole words of the field's label, accents dropped.
NATIONAL_ID_LABEL: Final = re.compile(
    r"\b(rut|run|dni|nie|nif|cif|cpf|cnpj|curp|rfc|cuit|cuil|nit|ssn|aadhaa?r|pan|passport"
    r"|pasaporte|passaporte|cedula|national id|id number|tax id|social security)\b"
)

#: Why a form is filled but not sent when the run has no test identity (our own
#: experiments on sites we do not own: fix.md Part 3 decision 10).
NO_IDENTITY_SKIP: Final = "fill proven, send not attempted (no test identity)"


def is_national_id(meta: Any) -> bool:
    """Whether a field (`FieldMeta`) asks for a national or tax id, by its label."""
    import unicodedata

    if meta is None:
        return False
    label = unicodedata.normalize("NFKD", str(meta.label))
    plain = "".join(c for c in label if not unicodedata.combining(c)).lower()
    return bool(NATIONAL_ID_LABEL.search(plain))


def send_value(meta: Any, identity: dict[str, Any]) -> tuple[str | None, str | None]:
    """(the value the study's send types into a field, `generated`) for a field
    (`FieldMeta`; None: undeclared): the identity's for a name, email, phone, company or
    message field; where the identity has none, a marked fake one (`TEST_EMAIL`,
    `TEST_PHONE`, `TEST_ADDRESS`, `TEST_DOB`), with `generated` its kind ("phone": the
    browser shapes it to the page's own input with `test_phone`); else the field's harmless
    test value (`test_value`). None: no valid test value exists (a national id, a date of
    birth in a text field, an email longer than the field takes)."""
    if meta is None:
        return str(identity["name"]), None
    if is_national_id(meta):
        # First, whatever its input type: a cédula or RUT is often a `tel` input (a
        # numeric keypad), and must never take a phone, fake or the owner's own.
        return None, None
    key = IDENTITY_BY_TYPE.get(meta.type) or IDENTITY_BY_PURPOSE.get(meta.purpose)
    value = identity.get(key) if key is not None else None
    if value is not None:
        return str(value)[: meta.max_length], None
    if key == "phone":
        return TEST_PHONE, "phone"
    if key == "email":
        return (TEST_EMAIL, "email") if len(TEST_EMAIL) <= meta.max_length else (None, None)
    if meta.purpose == "address":
        return TEST_ADDRESS[: meta.max_length], "address"
    if meta.purpose == "dob":
        return (TEST_DOB, "dob") if meta.type == "date" else (None, None)
    return test_value(meta), None


def _html_pattern(pattern: str) -> re.Pattern[str] | None:
    """An input's `pattern` as the browser applies it (the whole value), or None when it
    is not one Python reads (a JS-only construct)."""
    try:
        return re.compile(f"^(?:{pattern})$")
    except re.error:
        return None


#: Characters a negated or wildcard class may take, in the order a phone prefers them.
_PHONE_CHARS: Final = "0123456789 +-()."


def _escape(c: str) -> set[str] | None:
    """The characters an escape in a pattern stands for; None for one not read here (a
    complement, a boundary, a property, a code point)."""
    if c in "dw":
        return set("0123456789")
    if c == "s":
        return {" "}
    if c.isalnum():
        return None
    return {c}


class _PatternValue:
    """A value an input's `pattern` admits, made of `TEST_DIGITS` where it takes digits: a
    small generator for the patterns phone fields use (literals, escapes, classes with
    ranges, groups and alternatives (the first), `? * + {n} {n,} {n,m}`), each repeat at
    its least count. `value` is None for anything else."""

    def __init__(self, pattern: str) -> None:
        self.p = pattern
        self.pos = 0
        self.digit = 0
        top = self.alternatives()
        self.value = self.make(top[0]) if top is not None and self.pos == len(pattern) else None

    def cls(self) -> set[str] | None:
        p = self.p
        self.pos += 1  # [
        negate = self.pos < len(p) and p[self.pos] == "^"
        self.pos += negate
        chars: set[str] = set()
        first = True
        while self.pos < len(p) and (p[self.pos] != "]" or first):
            first = False
            c = p[self.pos]
            if c == "\\":
                esc = _escape(p[self.pos + 1]) if self.pos + 1 < len(p) else None
                if esc is None:
                    return None
                chars |= esc
                self.pos += 2
            elif self.pos + 2 < len(p) and p[self.pos + 1] == "-" and p[self.pos + 2] != "]":
                lo, hi = ord(c), ord(p[self.pos + 2])
                if lo > hi:
                    return None
                chars |= {chr(o) for o in range(lo, hi + 1)}
                self.pos += 3
            else:
                chars.add(c)
                self.pos += 1
        if self.pos >= len(p):
            return None
        self.pos += 1  # ]
        return set(_PHONE_CHARS) - chars if negate else chars

    def atom(self) -> tuple[str, Any] | None:
        p = self.p
        c = p[self.pos]
        if c == "(":
            self.pos += 1
            if p.startswith("?:", self.pos):
                self.pos += 2
            elif p.startswith("?", self.pos):
                return None  # lookarounds, named groups: not read here
            branches = self.alternatives()
            if branches is None or self.pos >= len(p) or p[self.pos] != ")":
                return None
            self.pos += 1
            return ("grp", branches)
        if c == "[":
            chars = self.cls()
            return ("cls", chars) if chars else None
        if c == "\\":
            esc = _escape(p[self.pos + 1]) if self.pos + 1 < len(p) else None
            self.pos += 2
            return ("cls", esc) if esc else None
        if c == ".":
            self.pos += 1
            return ("cls", set(_PHONE_CHARS))
        if c in "^$":
            self.pos += 1
            return ("lit", "")
        if c in "*+?{|)]}":
            return None
        self.pos += 1
        return ("lit", c)

    def count(self) -> int | None:
        p = self.p
        if self.pos >= len(p):
            return 1
        c = p[self.pos]
        least = 1
        if c in "?*":
            self.pos, least = self.pos + 1, 0
        elif c == "+":
            self.pos += 1
        elif c == "{":
            m = re.match(r"\{(\d+)(,\d*)?\}", p[self.pos :])
            if m is None:
                return None
            self.pos, least = self.pos + m.end(), int(m.group(1))
        if c in "?*+{" and self.pos < len(p) and p[self.pos] == "?":
            self.pos += 1  # lazy
        return least

    def sequence(self) -> list[tuple[tuple[str, Any], int]] | None:
        items: list[tuple[tuple[str, Any], int]] = []
        while self.pos < len(self.p) and self.p[self.pos] not in "|)":
            a = self.atom()
            times = self.count() if a is not None else None
            if a is None or times is None:
                return None
            items.append((a, times))
        return items

    def alternatives(self) -> list[list[tuple[tuple[str, Any], int]]] | None:
        out: list[list[tuple[tuple[str, Any], int]]] = []
        while True:
            s = self.sequence()
            if s is None:
                return None
            out.append(s)
            if self.pos < len(self.p) and self.p[self.pos] == "|":
                self.pos += 1
                continue
            return out

    def pick(self, chars: set[str]) -> str:
        want = TEST_DIGITS[self.digit % len(TEST_DIGITS)]
        if want in chars:
            self.digit += 1
            return want
        c = next((c for c in _PHONE_CHARS if c in chars), None) or sorted(chars)[0]
        self.digit += c.isdigit()
        return c

    def make(self, items: list[tuple[tuple[str, Any], int]]) -> str:
        out = ""
        for (kind, data), times in items:
            for _ in range(times):
                if kind == "lit":
                    out += data
                elif kind == "cls":
                    out += self.pick(data)
                else:
                    out += self.make(data[0])
        return out


def _placeholder_value(placeholder: str) -> str | None:
    """A test phone in the shape of the input's own placeholder (its separators, its
    `+<country code>` and its first national digit kept, the rest `TEST_DIGITS`); None
    when the placeholder is not a phone (fewer than six digits, or words around them)."""
    text = placeholder.strip()
    if sum(c.isdigit() for c in text) < 6 or any(c not in "0123456789+-(). " for c in text):
        return None
    m = re.match(r"\+\s*(\d+)", text)
    keep = (len(m.group(1)) if m else 0) + 1  # the country code and a mobile or area prefix
    out, seen = "", 0
    for c in text:
        if c.isdigit():
            out += c if seen < keep else TEST_DIGITS[(seen - keep) % len(TEST_DIGITS)]
            seen += 1
        else:
            out += c
    return out


def _int_attr(v: Any) -> int | None:
    try:
        x = int(v)
    except (TypeError, ValueError):
        return None
    return x if x > 0 else None


def test_phone(attrs: dict[str, Any]) -> str | None:
    """The fake but valid-format phone the study types into a phone field its test
    identity has none for, from the page's own input (`attrs`: `pattern`, `placeholder`,
    `maxlength`, `minlength`, and the adapter's `max_length`): the placeholder's shape,
    else what the pattern admits, else the neutral `TEST_PHONE` (or its digits, or a
    national-length run of `TEST_DIGITS`), the first that fits the input's pattern and
    lengths. None: no test number fits, or the pattern is not one Python reads (never a
    guessed format): the form is then filled with the kit's harmless value, not sent."""
    longest = [x for x in (_int_attr(attrs.get("maxlength")), _int_attr(attrs.get("max_length"))) if x]  # fmt: skip
    most = min(longest) if longest else None
    least = _int_attr(attrs.get("minlength")) or 0
    pattern = str(attrs.get("pattern") or "")
    rx = _html_pattern(pattern) if pattern else None
    if pattern and rx is None:
        return None
    candidates = [
        _placeholder_value(str(attrs.get("placeholder") or "")),
        _PatternValue(pattern).value if pattern else None,
        TEST_PHONE,
        TEST_PHONE.lstrip("+"),
        *([TEST_DIGITS[:most]] if most and 7 <= most <= len(TEST_DIGITS) else []),
        *(TEST_DIGITS[:k] for k in (10, 9, 8, 11, 7, 12, 13, 14, 15)),
    ]
    for value in candidates:
        if not value or len(value) < least or (most is not None and len(value) > most):
            continue
        if sum(c.isdigit() for c in value) < 7:
            continue  # what a pattern admits is not always a phone
        if rx is None or rx.match(value):
            return value
    return None


def _field_components(tool: Any, components: dict[str, Any]) -> dict[str, str]:
    """part name -> the component a tool types that typing part in."""
    out: dict[str, str] = {}
    for step in tool.steps:
        target = getattr(step, "target", None)
        part = getattr(target, "part", None)
        comp = getattr(target, "component", None)
        if part and comp in components and part not in out:
            out[part] = str(comp)
    return out


def _send_args(
    adapter: Any, fill: Any, args: dict[str, Any], identity: dict[str, Any]
) -> tuple[dict[str, Any] | None, str | None, list[dict[str, Any]], list[str]]:
    """(the fill's arguments for the study's send, why not, the generated phones, the names
    of the fields given a marked fake value (never the values)): each map
    argument's fields filled with `send_value`; a field it cannot fill is left out when
    optional and stops the send when required. A generated phone is listed by its argument,
    key, component and the adapter's `max_length` (`{arg, key, component, kind,
    max_length}`), so the browser shapes it to the page's own input (`test_phone`)."""
    components = {c.id: c for pt in adapter.page_types or () for c in pt.components or ()}
    fields = _field_metas(fill, components)
    owners = _field_components(fill, components)
    out: dict[str, Any] = {}
    generated: list[dict[str, Any]] = []
    faked: list[str] = []
    for name, value in args.items():
        if not isinstance(value, dict):
            out[name] = value
            continue
        filled: dict[str, str] = {}
        for raw in value:  # pyright: ignore[reportUnknownVariableType]
            key = str(raw)  # pyright: ignore[reportUnknownArgumentType]
            meta = fields.get(key)
            typed, kind = send_value(meta, identity)
            if typed is not None:
                filled[key] = typed
                if kind is not None:
                    faked.append(key)
                if kind == "phone" and meta is not None:
                    generated.append({"arg": name, "key": key, "component": owners.get(key),
                                      "kind": kind, "max_length": meta.max_length})  # fmt: skip
            elif meta is not None and meta.required:
                what = "national or tax id" if is_national_id(meta) else meta.purpose
                return (
                    None,
                    (
                        f"its required {what} field {meta.label!r} has no valid test value (never"
                        " made up from real data): filled, not sent"
                    ),
                    [],
                    [],
                )
        out[name] = filled
    return out, None, generated, sorted(set(faked))


def _fill_of(
    adapter: Any,
    tool: Any,
    sets: dict[str, list[dict[str, Any]]],
    identity: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """The `fill_form` tool that fills the form a `submit_form` tool sends, and the first
    argument set its proof fills it with; None when no fill_form tool fills it. With the
    study's test identity (owner decision 0), also `send_args`: what the study's real send
    fills the form with (`_send_args`: the identity's details, marked fake ones where it has
    none, fix.md decision 10), `generated` (the fake phones the browser shapes to the
    page's own input first) and `faked` (the names of the fields given a fake value), or
    `send_skipped`: why the form is not sent. Without one, `send_skipped` is
    `NO_IDENTITY_SKIP`."""
    from sitekit import tools as sk_tools
    from sitekit.bundle import SubmitFormStep

    target = next((s.target.component for s in tool.steps if isinstance(s, SubmitFormStep)), None)
    for other in adapter.tools or ():
        if other.template != "fill_form":
            continue
        if any(ref.component == target for _, ref in sk_tools.component_refs(other)):
            args = (sets.get(other.id) or [{}])[0]
            out: dict[str, Any] = {"id": other.id, "args": args}
            if identity is None:
                out["send_skipped"] = NO_IDENTITY_SKIP
                return out
            send, why, generated, faked = _send_args(adapter, other, args, identity)
            if send is not None:
                out["send_args"] = send
                if generated:
                    out["generated"] = generated
                if faked:
                    out["faked"] = faked
            else:
                out["send_skipped"] = why
            return out
    return None


def tool_viewports(kind: str | None, widths: Sequence[str]) -> list[str]:
    """The widths a tool is proven at on one page type: phone only for a control the
    explorer saw only at phone width (`widths` == ["phone"]), desktop and phone on a
    listing (Call 5 A), else desktop."""
    if list(widths) == ["phone"]:
        return ["phone"]
    return ["desktop", "phone"] if kind == "listing" or "phone" in widths else ["desktop"]


def needs_cart_line(adapter: Any, tool: Any) -> bool:
    """Whether `tool` edits or reads a cart line, so its proof needs one in the cart: a
    template sitekit reserves for the `cart_lines` component (`GUARDED_HINTS`:
    `update_cart_line`, `remove_cart_line`), or a tool that names a `cart_lines`
    component on one of its page types (in its steps or its `when.requires`). A fresh
    browser context has an empty cart, where such a control is not drawn at all (Adagio
    2026-11-12)."""
    from sitekit import tools as sk_tools

    if tool.template in sk_tools.GUARDED_HINTS["cart_lines"]:
        return True
    named = set(sk_tools.component_ids(tool))
    return any(
        c.hint == "cart_lines" and c.id in named
        for pt in adapter.page_types
        if pt.id in tool.available_on
        for c in pt.components or ()
    )


def plan(bundle: Path, executor_version: str, rows: list[Any] | None = None) -> dict[str, Any]:
    """Every target of the adapter.json on disk and its key, in one answer (see the module
    docstring): per tool its index, template, page types (a listing is proven at desktop AND
    phone width, Call 5 A), argument sets and each set's run key, its entry key, whether it
    may change something (`reversible`: lint.request_proofs), its undo and effect reads, and
    whether it has a shortcut, and the cart navigation it may make (the executor's
    refusedUrl `insideAddToCart` / `insideCartEdit`); a `submit_form` tool's `fill` (the
    `fill_form` tool that fills its form and the arguments its proof fills it with); whether
    it needs a line in the cart before its proof (`cart_line`, `needs_cart_line`: the kit
    seeds one through the proven add path, run_adapter_checks.mjs `seedCartLine`); the
    widths it is proven at (`tool_viewports`: phone only for a tool drafted on a control seen
    only at phone width, `viewports` in the tool tests); per
    component with a state its states and key; per page-map
    entry its navigate action, path and key; the reads key; `keys` (target -> key); and the
    key of each of `rows` ({tool_id, args}: earlier tool_results rows) on today's
    definition, so a row whose definition did not change stands and the rest go (None for a
    row at a width its page type is no longer proven at: a desktop run of a phone-only tool)."""
    from sitekit import bundle as models
    from sitekit import tools as sk_tools
    from sitekit.lint import request_proofs as needed_proofs
    from sitekit.refused import ADD_TO_CART_TEMPLATES, CART_FORM_TEMPLATES

    raw: Any = json.loads((bundle / "adapter.json").read_text(encoding="utf-8"))
    adapter = models.Adapter.model_validate(raw)
    try:
        discovery: Any = json.loads((bundle / "discovery.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        discovery = {}
    tests = _tool_tests(bundle)
    widths = _tool_widths(bundle)
    kinds = {pt.id: pt.kind for pt in adapter.page_types}
    reversible = [p.reversible for p in needed_proofs(adapter)]
    words = site_words(discovery)
    identity = study_test_identity()
    all_sets = {
        t.id: tool_test_args(adapter, t, tests.get(t.id), words) for t in adapter.tools or ()
    }
    out_tools: list[dict[str, Any]] = []
    for i, tool in enumerate(adapter.tools or ()):
        sets = all_sets[tool.id]
        keys = [sk_tools.tool_cache_key(adapter, tool, executor_version=executor_version, test_args=a)
                for a in sets]  # fmt: skip
        undo = tool.undo.dump_json_dict() if tool.undo is not None else None
        out_tools.append({
            "id": tool.id, "target": f"{TOOL_PREFIX}{tool.id}", "index": i,
            "template": tool.template, "available_on": list(tool.available_on),
            "kinds": {p: kinds.get(p) for p in tool.available_on},
            "viewports": {p: tool_viewports(kinds.get(p), widths.get(tool.id, ()))
                          for p in tool.available_on},
            "args": sets, "keys": keys, "entry_key": tool_entry_key(tool.id, keys),
            "reversible": reversible[i], "guarded": sk_tools.is_guarded(tool.template),
            "undo": undo, "effect": _effect(tool) if reversible[i] else [],
            "inside_add_to_cart": tool.template in ADD_TO_CART_TEMPLATES,
            "inside_cart_edit": tool.template in CART_FORM_TEMPLATES,
            "shortcut": tool.shortcut is not None, "components": sk_tools.component_ids(tool),
            "from_drafts": tool.id in tests,
            "cart_line": needs_cart_line(adapter, tool),
            **({"fill": _fill_of(adapter, tool, all_sets, identity)} if tool.template == "submit_form" else {}),
        })  # fmt: skip
    comps: list[dict[str, Any]] = []
    for pt in adapter.page_types:
        for c in pt.components or ():
            if not c.state:
                continue
            comps.append({
                "target": f"{COMPONENT_PREFIX}{pt.id}.{c.id}", "page_type": pt.id, "id": c.id,
                "states": list(c.state),
                "key": sk_tools.component_read_key(adapter, pt.id, c.id, executor_version=executor_version),
            })  # fmt: skip
    pages: list[dict[str, Any]] = []
    for prefix, action, arg, entries in (
        (PAGE_PREFIX, "open_page", "page_id", adapter.pages),
        (LISTING_PREFIX, "open_listing", "listing_id", adapter.listings or ()),
    ):
        for entry in entries:
            pages.append({
                "target": f"{prefix}{entry.id}", "action": action, "args": {arg: entry.id},
                "path": entry.path, "kind": entry.kind,
                # Another host of the site (decision 6): proven at its own origin.
                **({"origin": entry.origin} if entry.origin else {}),
                "key": sk_tools.page_map_key(adapter, entry, executor_version=executor_version),
            })  # fmt: skip
    reads_key = reads_cache_key(raw, discovery, executor_version=executor_version)
    by_id = {t.id: t for t in adapter.tools or ()}
    row_keys: list[str | None] = []
    planned = {t["id"]: t["viewports"] for t in out_tools}
    for row in rows or []:
        tool = by_id.get(str(row.get("tool_id"))) if isinstance(row, dict) else None  # pyright: ignore[reportUnknownMemberType]
        args: Any = row.get("args") if isinstance(row, dict) else None  # pyright: ignore[reportUnknownMemberType]
        width: Any = row.get("viewport") if isinstance(row, dict) else None  # pyright: ignore[reportUnknownMemberType]
        page_type: Any = row.get("page_type") if isinstance(row, dict) else None  # pyright: ignore[reportUnknownMemberType]
        widths_now = planned[tool.id].get(page_type) if tool is not None else None
        if widths_now is not None and width is not None and width not in widths_now:
            tool = None  # a run at a width this page type is no longer proven at
        row_keys.append(
            sk_tools.tool_cache_key(adapter, tool, executor_version=executor_version, test_args=args)
            if tool is not None and isinstance(args, dict) else None
        )  # fmt: skip
    keys = {
        READS_TARGET: reads_key,
        **{p["target"]: p["key"] for p in pages},
        **{t["target"]: t["entry_key"] for t in out_tools},
        **{c["target"]: c["key"] for c in comps},
    }
    from kit_common import flaky_tools

    return {"tools": out_tools, "components": comps, "pages": pages, "reads_key": reads_key,
            "keys": keys, "row_keys": row_keys,
            "flaky": flaky_tools(load_cache(bundle), keys)}  # fmt: skip


def current_keys(bundle: Path) -> dict[str, str]:
    """target -> key on the adapter.json on disk, with the executor version of the kit's
    last run (checks/adapter-test.json); {} when there is no valid adapter.json."""
    try:
        test: Any = json.loads(
            (bundle / "checks" / "adapter-test.json").read_text(encoding="utf-8")
        )
    except (OSError, ValueError):
        test = {}
    executor = str(test.get("executor_version") or "") if isinstance(test, dict) else ""  # pyright: ignore[reportUnknownMemberType,reportUnknownArgumentType]
    try:
        return plan(bundle, executor)["keys"]
    except (OSError, ValueError):
        return {}


def _stable(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


#: A two-phase proof's phases, in order (RequestProofResult.phase).
PHASES: Final = ("dry", "live", "undo")


def request_proofs(tool_ids: list[str], rows: list[Any]) -> list[dict[str, Any]]:
    """The tools' request proofs (`AdapterTest.request_proofs`, `$.tools[i]` by the tool's
    place in `tool_ids`), rebuilt from the tool rows that stand, one per argument set and,
    for a tool proven in two phases, per phase. Each row's `run` holds what the kit saw:
    `non_get_requests` (a LOOK or NAVIGATE run: every non-GET it sent, as RequestSeen), or
    `phases` ([{phase, ok, non_get_requests, proven}]: the dry run with every non-GET
    aborted, the live run and the undo). A proof passes when no row of it failed that phase
    and a click run passed (a LOOK run fails on a dangerous request only: what is not
    dangerous is recorded, DECISIONS 2026-10-19); `proven` is every request template a
    passing live or undo run sent."""
    index = {tid: i for i, tid in enumerate(tool_ids)}
    groups: dict[str, list[Any]] = {}
    for r in rows:
        if isinstance(r, dict) and r.get("tool_id") in index:  # pyright: ignore[reportUnknownMemberType]
            groups.setdefault(f"{r['tool_id']}|{_stable(r.get('args') or {})}", []).append(r)  # pyright: ignore[reportUnknownMemberType]
    out: list[dict[str, Any]] = []
    for group in groups.values():
        base = {
            "path": f"$.tools[{index[group[0]['tool_id']]}]",
            "args": group[0].get("args") or {},
        }
        clicked = any(r.get("via") == "click" and r.get("ok") for r in group)
        runs = [(r.get("run") or {}) for r in group]
        if any(isinstance(run.get("phases"), list) for run in runs):
            for phase in PHASES:
                entries = [
                    e
                    for run in runs
                    for e in run.get("phases") or []
                    if isinstance(e, dict) and e.get("phase") == phase
                ]
                if not entries:
                    continue
                seen: dict[str, Any] = {}
                proven: dict[str, Any] = {}
                for e in entries:
                    for q in e.get("non_get_requests") or []:
                        seen[_stable(q)] = q
                    for q in e.get("proven") or []:
                        proven[_stable(q)] = q
                proof = {**base, "ok": clicked and all(e.get("ok") is True for e in entries),
                         "non_get_requests": list(seen.values()), "phase": phase}  # fmt: skip
                if phase != "dry" and proof["ok"]:
                    proof["proven"] = list(proven.values())
                out.append(proof)
            continue
        seen = {}
        for run in runs:
            for q in run.get("non_get_requests") or []:
                seen[_stable(q)] = q
        out.append({**base, "ok": clicked, "non_get_requests": list(seen.values())})
    return sorted(
        out,
        key=lambda p: (
            int(p["path"][8:-1]),
            _stable(p["args"]),
            PHASES.index(p["phase"]) if "phase" in p else -1,
        ),
    )


def tool_issues(bundle: Path) -> dict[str, list[str]]:
    """tool id -> why it is not proven on the definition on disk (sitekit's
    validate.tool_proof_issues over adapter.json and checks/adapter-test.json:
    validate_bundle's own rule); a proven tool is not listed."""
    from sitekit import bundle as models
    from sitekit.validate import tool_proof_issues

    adapter = models.Adapter.model_validate(
        json.loads((bundle / "adapter.json").read_text(encoding="utf-8"))
    )
    if not adapter.tools:
        return {}
    test_path = bundle / "checks" / "adapter-test.json"
    test = (models.AdapterTest.model_validate(json.loads(test_path.read_text(encoding="utf-8")))
            if test_path.is_file() else None)  # fmt: skip
    out: dict[str, list[str]] = {}
    phone_only = {t for t, w in _tool_widths(bundle).items() if w == ["phone"]}
    # Test run 2 fix 4: a tool flaky on its current definition is not proven, whatever
    # its rows say (a pass after reruns; kit_common.flaky_detail).
    from kit_common import flaky_tools

    declared = {t.id for t in adapter.tools}
    for tid, why in flaky_tools(load_cache(bundle), current_keys(bundle)).items():
        if tid in declared:
            out.setdefault(tid, []).append(why)
    for path, problem in tool_proof_issues(adapter, test):
        m = re.match(r"^\$\.tools\[(\d+)\]", path)
        if m and int(m.group(1)) < len(adapter.tools):
            tid = adapter.tools[int(m.group(1))].id
            if tid in phone_only and problem.startswith("no passing desktop run"):
                problem += f" ({PHONE_ONLY_NOTE})"
            out.setdefault(tid, []).append(problem)
    return out


def main(argv: list[str] | None = None) -> int:
    """`plan BUNDLE --executor-version V` (stdin: {"rows": [...]}), `proofs BUNDLE` (stdin:
    {"rows": [...]}: the request proofs of those tool rows), `lasting BUNDLE` (stdin:
    {"rows": [...]}: this run's navigate rows, each kit error repeated run after run
    rewritten as a failure, kit_common.mark_lasting, against the cache on disk),
    `tool-issues BUNDLE` and `flaky BUNDLE` (tool id -> why it is flaky on its current
    definition, kit_common.flaky_tools, against the cache on disk): JSON on stdout, for
    run_adapter_checks.mjs."""
    import argparse

    parser = argparse.ArgumentParser(prog="result_cache.py")
    parser.add_argument("command", choices=("plan", "proofs", "tool-issues", "lasting", "flaky"))
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--executor-version", default="")
    args = parser.parse_args(argv)
    if args.command == "tool-issues":
        print(json.dumps(tool_issues(args.bundle)))
        return 0
    if args.command == "flaky":
        from kit_common import flaky_tools

        print(json.dumps(flaky_tools(load_cache(args.bundle), current_keys(args.bundle))))
        return 0
    stdin = sys.stdin.read() if not sys.stdin.isatty() else ""
    rows: Any = (json.loads(stdin) if stdin.strip() else {}).get("rows") or []
    if args.command == "lasting":
        from kit_common import mark_lasting

        print(json.dumps({"rows": mark_lasting(rows, load_cache(args.bundle))}))
        return 0
    if args.command == "proofs":
        adapter: Any = json.loads((args.bundle / "adapter.json").read_text(encoding="utf-8"))
        ids = [str(t.get("id")) for t in adapter.get("tools") or [] if isinstance(t, dict)]
        print(json.dumps(request_proofs(ids, rows)))
        return 0
    print(json.dumps(plan(args.bundle, args.executor_version, rows)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
