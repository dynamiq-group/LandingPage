"""Render reference/step-types.md from sitekit (spec §4.6.4, §4.6.5, §5.5).

GENERATED reference, never hand-written: every field, type, enum, limit, argument,
error code and lint rule below is read from the installed sitekit (bundle models,
vocabulary, limits, lint). The only text written here is one plain-words summary
per step type, and the renderer refuses to run when sitekit gains or drops a step
type, so the summaries cannot fall behind the models.

    python render_step_types.py            # writes ../reference/step-types.md
    python render_step_types.py --check    # exit 1 if the file is out of date
    python render_step_types.py --out FILE

build.sh runs it before every `ant apply`; tests/test_adapter_author.py fails when
the committed file differs from a fresh render.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any, Final, get_args

from pydantic import BaseModel

from sitekit import bundle, limits, lint, tools, vocabulary

DEFAULT_OUT: Final = Path(__file__).resolve().parents[1] / "reference" / "step-types.md"

# What each step does, in plain words, and the codes it can fail with. Shapes,
# limits and placement rules are NOT written here: they are rendered from sitekit.
SUMMARIES: Final[Mapping[str, tuple[str, tuple[str, ...]]]] = {
    "navigate_url": (
        "Builds a same-origin URL from `url_template` and opens it. `{args.*}` values are"
        " URL-encoded, except the executor's path args (see *Executor arguments*); a query"
        " parameter whose value comes out empty is dropped; `params_map` turns a generic value"
        " (`price_low_high`) into the site's (`price-ascending`). `router` navigates through"
        " `adapter.navigation.router`, `full_load` sets `location`. Cross-origin, refused,"
        " COMMIT and private paths are refused; leaving a cart or checkout page needs"
        " `confirmed_leave`. Waits for the page to settle.",
        ("navigation_failed", "refused_target", "timeout"),
    ),
    "open_item": (
        "Opens one item from the tool's `item_ref`: `by: url` opens `item_ref.url`"
        " (same-origin only); `by: handle` / `by: id` fill `url_template`"
        " (`/products/{args.item_ref.handle}`).",
        ("navigation_failed", "refused_target", "timeout"),
    ),
    "click": (
        "Finds exactly one visible element, applies the refused-target rules (payment,"
        " account, secret fields, the NEVER list, a guarded control outside its template),"
        " scrolls it into view and dispatches a real click. Its class comes from the requests"
        " the test kit saw it send (see *Class*).",
        ("target_not_found", "refused_target"),
    ),
    "choose_option": (
        "Finds the option group, then the option whose visible label (or value) matches"
        " `{args.value}`; sets a `<select>` (dispatching input/change) or clicks the radio or"
        " button; waits `settle_ms`. Follow it with `emit_read: item` so the brain sees the"
        " new price and availability. In a site tool the value is the step's own `value`"
        " (`{args.<name>}`), the group may be a component part (a facet's checkboxes count as"
        " options), and a ticked checkbox is never unticked by choosing it again.",
        ("option_not_found", "target_not_found", "refused_target"),
    ),
    "scroll_to": (
        "Smooth-scrolls one element into view.",
        ("target_not_found",),
    ),
    "highlight": (
        "Draws the assistant's ring around `target`, or around listing card `card`"
        " (1-based, usually `{args.card}`); exactly one of the two. Pointing is LOOK: it is"
        " how a booking, enquiry or account link is shown to the visitor, never clicked.",
        ("target_not_found", "not_on_page_type"),
    ),
    "wait_for": (
        "Polls every 100 ms until `target` is present, the path matches `url_matches`, or a"
        " dialog is `open` / `closed`; exactly one condition.",
        ("timeout",),
    ),
    "press_key": (
        "Presses Escape, to close a dialog, or Enter in a search box's typing part"
        " (`target`), which only a `type_search` tool may do.",
        ("unsupported_action",),
    ),
    "type_text": (
        "Types one of the tool's number, text or map arguments (`arg`) into a component's"
        " declared typing part (`{component, part}` in its `typing_parts`), never a secret,"
        " consent or cookie-banner field. A part with a personal purpose only in `fill_form`"
        " / `run_booking`.",
        ("target_not_found", "refused_target"),
    ),
    "submit_form": (
        "Presses the form's own submit control (`target`: the submit part of a form a"
        " `fill_form` tool fills) to send it. CONFIRMED: only in a `submit_form` tool, run only"
        " after the visitor heard what is filled read back and said it is correct and to send"
        " it, the fields unchanged since. Never a submit that books, registers, subscribes or"
        " pays. The test kit proves it and stops the send.",
        ("target_not_found", "refused_target"),
    ),
    "read_text": (
        "Reads the visible text of one non-input element, at most `max_chars`. Inputs and"
        " refused targets are never read. Give it `save_as`.",
        ("target_not_found", "refused_target"),
    ),
    "read_field": (
        "Reads one value through a `FieldSource` (with its fallbacks) into `save_as`.",
        ("target_not_found", "refused_target"),
    ),
    "fetch_json": (
        "Same-origin GET (the visitor's cookies, never a write) of `path_template`, then the"
        " JSON Pointer `pointer`, into `save_as`. Cart-changing and private URLs are refused.",
        ("navigation_failed", "refused_target", "timeout"),
    ),
    "cart_add_endpoint": (
        "Adds to the cart through the platform's endpoint: `shopify_ajax` posts"
        " `/cart/add.js`; `woocommerce_store` posts the Store API `cart/add-item` with the"
        " nonce from `GET /wp-json/wc/store/v1/cart`; `custom_form_post` (any platform)"
        " presses the visible add button of the site's own product form, the form that"
        ' holds the variant field `variant_from` reads (`from: "attr"`, `name: "value"`,'
        " a `target`), as a visitor would; the form is never posted in the background."
        " `button` is that exact add button, a locator inside the form: the one you chose"
        " by reading the site in its own language and the kit proved raises the cart"
        " count; the executor presses exactly it (lint requires it). A `button` not found"
        " in the form, or not one of its submit controls, fails the step and nothing is"
        " sent; so does a form with no visible add button; one whose"
        " press would not POST, posts elsewhere, to checkout, a cart edit, an order,"
        " login, contact or newsletter path, or holds personal, secret or file fields is"
        " refused before the press. Follow it with `assert_cart_increased`. `variant_from`"
        " reads the variant id; the quantity comes from the tool's arguments (typed into"
        " the form's one number field before the press).",
        (
            "cart_unchanged",
            "navigation_failed",
            "refused_target",
            "target_not_found",
            "unsupported_action",
        ),
    ),
    "add_to_cart_platform": (
        "Shopify's own add: the theme's add button first, then `/cart/add.js` (shopify-common).",
        ("cart_unchanged", "refused_target", "unsupported_action"),
    ),
    "assert_cart_increased": (
        "Re-reads the cart count until it is above `vars.<before_var>`. The last step of"
        " `add_to_cart` tool, after a `read_field` / `fetch_json` that saved the count before."
        " A count before that is not shown (many stores draw no badge on an empty cart) is"
        " read again until the page is 3 s old, then saved as 0, so point `read_field` at"
        " the cart link or badge even when it is empty. With no count to read after the add"
        " at all, the add's own answer stands in: a request the add sent to the site that"
        " answered 2xx with JSON naming a cart line (an id or sku and a quantity, or an"
        " items count). Anything else fails `cart_unchanged`.",
        ("cart_unchanged",),
    ),
    "emit_read": (
        "Re-reads the page and sends `ItemViewed`, `ListingViewed` or `PageViewed` to the"
        " brain (after `choose_option`, or after a dialog changes what the page shows).",
        (),
    ),
    "go_back": (
        "History back to the URL the site tool started on, then the URL is checked. Refused"
        " when that would leave the site or land on a refused or private page. Ends a tool"
        " that `returns` after it navigated. Already there: nothing to do.",
        ("navigation_failed", "refused_target", "timeout", "unsupported_action"),
    ),
    "scroll_more": (
        "Infinite scroll: brings the listing grid's end into view, up to `times` times, until"
        " the card count grows or `end_marker` shows. Nothing new is not a failure here: an"
        " `assert_changed` of the `count` after it says whether more loaded.",
        ("not_on_page_type", "refused_target", "unsupported_action"),
    ),
    "read_dialog": (
        "Reads the top open dialog's text into the read-back, at most `max_chars` (capped as"
        " the watcher's `DialogOpened.text`). Never on a private page, a cart or checkout page,"
        " or from a cookie banner; no dialog open fails `target_not_found`.",
        ("target_not_found", "refused_target", "unsupported_action"),
    ),
    "close_dialog_step": (
        "Closes the top dialog by its `close` part (else Escape), then checks it closed. No"
        " dialog open: nothing to do. Never touches a cookie banner.",
        ("target_not_found", "refused_target", "timeout", "unsupported_action"),
    ),
    "read_state": (
        "Reads one thing into `{vars.<save_as>}` (`save_as` required): `of: state` reads a"
        " component's declared state (`component` + `state`); `cards`, `count` and `url` read"
        " the listing's card refs, its card count or the page URL. A page with no listing, or"
        " a state the page type does not declare, fails `not_on_page_type`.",
        ("not_on_page_type", "refused_target", "unsupported_action"),
    ),
    "assert_changed": (
        "Reads the same thing again (same `of`, `component`, `state`) and compares it with"
        " `vars.<before_var>`, saved by an earlier `read_state`. Nothing changed fails"
        " `not_applied`: how a filter, sort or page tool proves it worked. A saved value that"
        " held typed input is not kept across a page load, so comparing it after one fails"
        " `unsupported_action`.",
        ("not_applied", "not_on_page_type", "refused_target", "unsupported_action"),
    ),
    "for_each": (
        f"Runs its `steps` once per chosen value of the `enum_multi` argument `arg` (at most"
        f" {limits.FOR_EACH_MAX} values), with `{{args.<arg>}}` the current value; that"
        " argument is used only inside its `for_each`. Its class is the highest class of its"
        " children. Never nested (a child cannot be a `for_each`), and its children count"
        " toward `STEPS_MAX`. It fails with its children's codes, and the tool is refused"
        " before it runs when the loop is too long or holds a step above NAVIGATE.",
        ("limit_reached", "refused_target", "unsupported_action"),
    ),
    "wait_settled": (
        "Waits until the grid (`target`, default the page type's listing) stops changing for"
        " `settle_ms` (default `navigation.settle_ms`), the URL changes, or the step's"
        " deadline passes. Put it before an `assert_changed` on an AJAX grid. A `target` that"
        " is not on the page fails `target_not_found`.",
        ("target_not_found", "refused_target", "unsupported_action"),
    ),
}

# What a `STEP_CLASS` entry that is not a plain class means (rule 6; tools.STEP_CLASS).
CLASS_WORDS: Final[Mapping[str, str]] = {
    "conditional": "NAVIGATE once lint passed and the test kit proved it sends no non-GET"
    " request, else COMMIT",
    "by_target": "by what it presses or types into (`press_key`: Escape LOOK, Enter NAVIGATE"
    " only in a `type_search` tool; `type_text`: NAVIGATE into a non-personal typing part,"
    " REVERSIBLE into a personal one, COMMIT into anything undeclared)",
    "children": "the highest class of its child steps",
}

# Limits worth knowing while writing an adapter; values come from sitekit.limits.
LIMITS: Final = (
    "STEPS_MAX",
    "STEP_TIMEOUT_DEFAULT_MS",
    "STEP_TIMEOUT_MIN_MS",
    "STEP_TIMEOUT_MAX_MS",
    "SETTLE_DEFAULT_MS",
    "SETTLE_MAX_MS",
    "HIGHLIGHT_MAX_MS",
    "READ_TEXT_MAX_CHARS",
    "LISTING_CARDS_MAX",
    "LOCATOR_STRATEGIES_MAX",
    "LOCATOR_JUSTIFICATION_MAX_CHARS",
    "CSS_STABLE_MAX_CHAIN_DEPTH",
    "FIELD_FALLBACKS_MAX",
    "ADAPTER_REGEX_MAX_CHARS",
    "ID_PATTERN",
    # Site tools (CURRENT RULES 21).
    "SITE_TOOLS_MAX",
    "CONTEXT_TOOLS_MAX",
    "TOOL_ARGS_MAX",
    "TOOL_TITLE_MAX_CHARS",
    "TOOL_DESCRIPTION_MAX_CHARS",
    "TOOL_TEXT_ARG_MAX_CHARS",
    "TOOL_READ_BACK_MAX",
    "TOOL_REQUIRES_MAX",
    "TOOL_STATE_CHECKS_MAX",
    "TOOL_TIMEOUT_MS",
    "COMPONENTS_MAX",
    "COMPONENT_PARTS_MAX",
    "COMPONENT_STATES_MAX",
    "COMPONENT_VALUES_MAX",
    "COMPONENT_LABEL_MAX_CHARS",
    "FOR_EACH_MAX",
    "FOR_EACH_STEPS_MAX",
    "SCROLL_MORE_MAX",
    "DIALOG_TEXT_MAX_CHARS",
    "OVERLAYS_MAX",
    "GOALS_MAX",
    "GOAL_NEXT_STEP_MAX_CHARS",
)


# The adapter's own objects, top-down (titles are headings, shapes come from sitekit).
ADAPTER_MODELS: Final[tuple[tuple[str, type[BaseModel]], ...]] = (
    ("Top level", bundle.Adapter),
    ("`site`", bundle.AdapterSite),
    ("`navigation`", bundle.Navigation),
    ("`page_types[]`", bundle.PageType),
    ("`page_types[].match`", bundle.PageMatch),
    ("`page_types[].reads`", bundle.PageReads),
    ("`page_types[].reads.listing`", bundle.ListingRead),
    ("`pages[]` and `listings[]`", bundle.Page),
    # Components and site tools (CURRENT RULES 21, 23; reference/tool-templates.md).
    ("`page_types[].components[]`", bundle.Component),
    ("`page_types[].components[].values[]`", bundle.ComponentValue),
    ("`page_types[].components[].range`", bundle.ComponentRange),
    ("`page_types[].components[].rows`", bundle.Rows),
    ("`page_types[].components[].fields.<part>`", bundle.FieldMeta),
    ("`page_types[].components[].consent_parts[]`", bundle.ConsentPart),
    ("`page_types[].components[].point_only_parts[]`", bundle.PointOnlyPart),
    ("`page_types[].components[].opener`", bundle.Opener),
    ("`page_types[].components[].actions[]`", bundle.ComponentAction),
    ("`StateSource` (a component's `state.<name>`)", bundle.StateSource),
    ("`StateRef` (a component state the page's reads name)", bundle.StateRef),
    ("`overlays[]`", bundle.Overlay),
    ("`tools[]`", bundle.Tool),
    ("`tools[].undo`", bundle.ToolUndo),
    ("`tools[].effect`", bundle.ToolEffect),
    ("`tools[].when`", bundle.ToolWhen),
    ("`tools[].when.state[]`", bundle.StateCheck),
    ("`tools[].args[]`", bundle.ToolArg),
    ("`tools[].read_back[]`", bundle.ReadBack),
    ("`tools[].shortcut`", bundle.Shortcut),
    # The site's calls to action (schema_version 2; plan 6.5).
    ("`goals[]`", bundle.Goal),
)


def step_classes() -> list[type[BaseModel]]:
    """The step models in sitekit's `ToolStep` union, in `STEP_TYPES` order (the order the
    reference lists them in; the union's own order may differ)."""
    union = get_args(bundle.ToolStep.__value__)[0]
    by_type: dict[str, type[BaseModel]] = {_step_type(c): c for c in get_args(union)}
    if set(by_type) != set(bundle.STEP_TYPES) or len(by_type) != len(bundle.STEP_TYPES):
        raise SystemExit(
            f"sitekit ToolStep union {sorted(by_type)} != STEP_TYPES {sorted(bundle.STEP_TYPES)}"
        )
    return [by_type[t] for t in bundle.STEP_TYPES]


def _step_type(cls: type[BaseModel]) -> str:
    annotation = cls.model_fields["type"].annotation
    (value,) = get_args(annotation)
    return str(value)


def _schema(cls: type[BaseModel]) -> tuple[dict[str, Any], dict[str, Any]]:
    """The model's own JSON schema object and its $defs (resolving a top-level $ref)."""
    schema = cls.model_json_schema(by_alias=True)
    defs: dict[str, Any] = schema.get("$defs", {})
    if "$ref" in schema:
        schema = defs[schema["$ref"].rsplit("/", 1)[-1]]
    return schema, defs


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def _type(s: Mapping[str, Any]) -> str:
    if "$ref" in s:
        return f"`{s['$ref'].rsplit('/', 1)[-1]}`"
    if "const" in s:
        return f'`"{s["const"]}"`'
    if "enum" in s:
        return " \\| ".join(f'`"{v}"`' for v in s["enum"])
    if "anyOf" in s:
        parts = [_type(v) for v in s["anyOf"] if v.get("type") != "null"]
        nullable = any(v.get("type") == "null" for v in s["anyOf"])
        return " \\| ".join(parts) + (" \\| `null`" if nullable else "")
    kind = s.get("type")
    if kind == "array":
        return f"list[{_type(s.get('items', {}))}]"
    if kind == "object":
        values = s.get("additionalProperties")
        if isinstance(values, dict) and values:
            return f"dict[str, {_type(values)}]"
        patterns = s.get("patternProperties")
        if isinstance(patterns, dict) and len(patterns) == 1:
            ((key, values),) = patterns.items()
            return f"dict[id `{key}`, {_type(values)}]"
        return "object"
    return f"`{kind}`" if kind else "any"


def _constraints(s: Mapping[str, Any]) -> list[str]:
    out: list[str] = []
    for variant in [s, *s.get("anyOf", [])]:
        for key, fmt in (
            ("minimum", "≥ {}"),
            ("maximum", "≤ {}"),
            ("minLength", "≥ {} chars"),
            ("maxLength", "≤ {} chars"),
            ("minItems", "≥ {} items"),
            ("maxItems", "≤ {} items"),
            ("pattern", "pattern `{}`"),
        ):
            if key in variant:
                out.append(fmt.format(variant[key]))
    if "default" in s and s["default"] is not None:
        out.append(f"default `{s['default']}`")
    return out


def _field_table(cls: type[BaseModel], skip: Iterable[str] = ()) -> list[str]:
    schema, _ = _schema(cls)
    required = set(schema.get("required", []))
    rows = ["| Key | Type | Required | Notes |", "|---|---|---|---|"]
    for name, prop in schema.get("properties", {}).items():
        if name in skip:
            continue
        notes = _constraints(prop)
        if prop.get("description"):
            notes.append(prop["description"])
        rows.append(
            f"| `{name}` | {_type(prop)} | {'yes' if name in required else 'no'} |"
            f" {_cell('; '.join(notes))} |"
        )
    return rows


def _limit(name: str) -> str:
    value = getattr(limits, name)
    return f"`{value}`" if isinstance(value, str) else f"{value:,}"


def render() -> str:
    classes = step_classes()
    if set(SUMMARIES) != set(bundle.STEP_TYPES):
        raise SystemExit(
            "render_step_types.py SUMMARIES do not match sitekit STEP_TYPES:"
            f" missing {sorted(set(bundle.STEP_TYPES) - set(SUMMARIES))},"
            f" extra {sorted(set(SUMMARIES) - set(bundle.STEP_TYPES))}"
        )
    for step, (_, codes) in SUMMARIES.items():
        unknown = set(codes) - set(vocabulary.ERROR_CODES)
        if unknown:
            raise SystemExit(f"{step}: {sorted(unknown)} are not sitekit error codes")

    guarded_only = {
        step: sorted(t for t, g in tools.TEMPLATE_GUARDS.items() if step in g.reversible_steps)
        for step, entry in tools.STEP_CLASS.items()
        if entry == "reversible"
    }
    implied = {_step_type(c): var for c, var in lint._STEP_SAVES.items()}
    common = ("type", "timeout_ms", "optional", "when", "save_as")
    save_as_required = [
        _step_type(c)
        for c in classes
        if "save_as" in c.model_fields and c.model_fields["save_as"].is_required()
    ]
    save_as_refused = [_step_type(c) for c in classes if "save_as" not in c.model_fields]

    out: list[str] = [
        "<!-- GENERATED by scripts/render_step_types.py from sitekit (bundle, vocabulary,"
        " limits, lint). Do not edit; run ./build.sh. -->",
        "",
        "# Step types and the shapes they use",
        "",
        "Every site tool (`adapter.tools[]`) is a list of steps; steps live only"
        " in tools. Steps run in order; the first non-optional failure stops the tool with its"
        " error code. The executor never retries"
        " silently and never reloads the page. Shapes, limits and rules below are sitekit's: the"
        " test kit's `lint_adapter.py` (sitekit.lint) and the control plane check exactly these.",
        "",
        "## Keys every step accepts",
        "",
        "| Key | Meaning |",
        "|---|---|",
        f"| `type` | one of {', '.join(f'`{t}`' for t in bundle.STEP_TYPES)} |",
        f"| `timeout_ms` | {limits.STEP_TIMEOUT_MIN_MS:,}-{limits.STEP_TIMEOUT_MAX_MS:,};"
        f" default {limits.STEP_TIMEOUT_DEFAULT_MS:,} |",
        "| `optional` | `true`: a failure does not stop the tool |",
        "| `when` | guard: `page_type == <page type id>`, `args.x != null`, `vars.x == value`"
        " (`==` or `!=`; `null`, `true`, `false`, a word or a quoted string) |",
        "| `save_as` | keep the step's result as `{vars.<name>}` for later steps of the same list"
        f" (required on {', '.join(f'`{t}`' for t in save_as_required)};"
        f" not accepted on {', '.join(f'`{t}`' for t in save_as_refused)}) |",
        "",
        f"A step list holds 1-{limits.STEPS_MAX} steps. `{{args.x}}` is filled from the tool's"
        " own `args` (and the executor's own arguments, see *Executor arguments*), `{vars.x}`"
        " from an earlier step's `save_as` in the same list.",
        "",
        "## adapter.json",
        "",
        "`Steps` is a list of steps (below); `Locator` and `FieldSource` are described after"
        " the step types. Every object is closed: an unknown key is a schema error.",
        "",
    ]
    for title, model in ADAPTER_MODELS:
        out += [f"### {title}", "", *_field_table(model), ""]
    out += ["## Step types", ""]
    for cls in classes:
        step = _step_type(cls)
        summary, codes = SUMMARIES[step]
        out += [f"### `{step}`", "", summary, ""]
        entry = tools.STEP_CLASS[step]
        rules: list[str] = [
            f"Class (rule 6, `tools.STEP_CLASS`): `{entry}`"
            + (f", {CLASS_WORDS[entry]}." if entry in CLASS_WORDS else ".")
        ]
        if step in guarded_only:
            names = ", ".join(f"`{t}`" for t in guarded_only[step]) or "no template"
            rules.append(f"Only in a tool of template {names} (lint `step_placement`).")
        if step in implied:
            rules.append(f"Saves `{{vars.{implied[step]}}}` on its own.")
        if codes:
            rules.append("Fails with: " + ", ".join(f"`{c}`" for c in codes) + ".")
        out += [" ".join(rules), ""]
        table = _field_table(cls, skip=common)
        if len(table) > 2:
            out += [*table, ""]
        else:
            out += ["No keys of its own.", ""]

    path_args = ", ".join(f"`{{args.{a}}}`" for a in sorted(vocabulary.EXECUTOR_PATH_ARGS))
    out += [
        "## Executor arguments",
        "",
        f"{path_args}: filled by the executor, never by the brain; it holds the current page's"
        " path WITHOUT its leading `/` and goes into the URL unencoded: write the template as"
        " `/{args.current_path}` (lint `executor_path_arg`). Every other `{args.x}` is"
        " URL-encoded.",
        "",
        "## Locator",
        "",
        "Strategies are tried in order; the first that finds exactly one visible element wins"
        " (or its `nth`). Zero or more than one without `nth` fails: there is no best guess.",
        "",
        *_field_table(bundle.Locator),
        "",
        "Strategies (one key each):",
        "",
    ]
    strategy_classes = get_args(get_args(bundle.Strategy.__value__)[0])
    for annotated in strategy_classes:
        cls = get_args(annotated)[0]
        out += [f"### `{cls.TAG}`", "", *_field_table(cls), ""]
    out += ["`data_attr` object:", "", *_field_table(bundle.DataAttr), ""]
    out += [
        "## ComponentRef",
        "",
        "A `Target` is a `Locator` or a `ComponentRef`: a step's target may name a part of a"
        " declared UI component (`page_types[].components[]`) instead of a `Locator`; the"
        " executor finds the component on the current page type, then the part within its"
        " root.",
        "",
        *_field_table(bundle.ComponentRef),
        "",
    ]

    out += [
        "## FieldSource",
        "",
        "Where one value is read from (`read_field`, `cart_add_endpoint.variant_from`,"
        " `assert_cart_increased.count`).",
        "",
        *_field_table(bundle.FieldSource),
        "",
        "| `from` | Needs |",
        "|---|---|",
    ]
    for kind, needs in lint._FIELD_NEEDS.items():
        out.append(f"| `{kind}` | {', '.join(f'`{n}`' for n in needs) or 'nothing more'} |")
    out += [
        "",
        f"`from: platform` reads one of {', '.join(f'`{f}`' for f in vocabulary.PLATFORM_FIELDS)}"
        f" and only on {', '.join(f'`{p}`' for p in vocabulary.PLATFORM_FIELD_PLATFORMS)}"
        " (lint `platform_field`).",
        "",
        "## Error codes",
        "",
        ", ".join(f"`{c}`" for c in vocabulary.ERROR_CODES),
        "",
        "## Limits (sitekit.limits)",
        "",
        "| Name | Value |",
        "|---|---|",
        *(f"| `{name}` | {_limit(name)} |" for name in LIMITS),
        "",
        "## What `sitekit.lint` checks",
        "",
        "Errors fail `checks/lint.json` (the grader needs zero); warnings are reported.",
        "",
        "| Rule | Severity |",
        "|---|---|",
        *(f"| `{rule.code}` | {rule.severity} |" for rule in lint.RULES),
        "",
    ]
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--check", action="store_true", help="exit 1 if --out is out of date")
    args = parser.parse_args(argv)
    out: Path = args.out
    text = render()
    if args.check:
        current = out.read_text(encoding="utf-8") if out.is_file() else None
        if current != text:
            print(f"{out} is out of date: run ./build.sh", file=sys.stderr)
            return 1
        return 0
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
