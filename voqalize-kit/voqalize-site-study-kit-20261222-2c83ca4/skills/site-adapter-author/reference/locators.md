# Locators: finding one element

A locator is `{ "any_of": [strategy, …], "within"?: locator, "nth"?: n, "justification"?: "…" }`
(shapes in step-types.md, *Locator*). The executor tries the strategies in the order you list
them. The first strategy that finds **exactly one visible element** wins (or its `nth`, 1-based).
Zero matches, or more than one without `nth`, is a failure with `target_not_found`. There is no
best guess and no retry, so a locator that is only usually right is wrong.

## The order (required)

1. **Pages come from the page map, actions from the real control.** A page, listing or item
   is opened by the built-in `navigate` over `pages`, `listings` and the cards' refs; a tool
   clicks the component the visitor would click (a URL is only a `shortcut` the test kit
   proved equal). Clicking a menu link to reach a page is the last resort.
2. **Stable attributes**, the parts of the markup a redesign rarely changes:
   - `data_attr`: `{"data_attr": {"name": "data-product-id"}}`, optionally with a `value`.
   - `test_id`: matches `data-testid`, `data-test` and `data-qa`.
   - `id`: only a human-written id (`product-grid`, `tab-description`). Lint rejects generated
     ids (`ui-3f9a2c`, React's `:r1:`).
   - `form_name`: the `name` of a form control or radio set (an option picker, a facet, a
     typing part; lint `form_name_outside_option_group` says where it is allowed).
   - `aria_label` and `role` + `name` (the accessible name), with `match: exact | casefold |
     prefix`.
3. **Visible labels**: `label_text` (the element's first line of text, optionally restricted to
   `element`: `button`, `a`, `summary`, `label`, `h1`-`h4`, `li`, `span`). Good for accordions
   (`summary`) and headings. Fragile across languages and copy edits.
4. **`css_stable`, last**: tag names and attribute selectors only (`ul[data-products] > li`,
   `a[href*='/products/']`, `div[id^='product-']`), at most 3 `>` steps. Lint rejects class
   selectors (`.price`), `:nth-child` / `:nth-of-type`, XPath and Tailwind-like utility tokens.

Put up to 4 strategies in `any_of`, most stable first. A second strategy is a fallback for
another template or theme version, never a guess.

## Making it exactly one

- **Scope with `within`.** Use `{"any_of": [{"role": "button", "name": "<label>"}],
  "within": {"any_of": [{"test_id": "<the item region's hook>"}]}}` instead of a page-wide match
  that also hits the sticky header or a recommendations carousel. A component's `parts` are
  found within its `root` already.
- **`nth` only with a reason.** `nth` without `justification` is a lint warning. Write why the
  order is stable ("<why the order is stable>").
- **Visible only.** Hidden duplicates (mobile/desktop copies) do not count. Radios drawn behind
  their labels still count as an option group.
- **Placeholders are fine.** Locators inside a tool may use its own arguments
  (`{"role": "tab", "name": "{args.tab}"}`). They are filled before finding the element.

## Option groups (an `option_picker` or `facet` root, `choose_option.group`)

The group locator finds the `<select>`, the set of radios sharing a name, or one container that
holds the option buttons. The executor then picks the option whose visible label matches the
value (`value_match`: `label_exact`, `label_casefold` or `value`). Typical patterns:

| Site pattern | Group locator |
|---|---|
| Native select or radios | `{"form_name": "<the control's name>"}` |
| ARIA radio group | `{"role": "radio", "name": "<group label>", "match": "prefix"}` |
| Button group with a label | `{"aria_label": "<group label>", "match": "casefold"}` with `control: "button"` |

## Several languages

Sites that serve more than one language change their labels, not their markup. Prefer
attributes (`data_attr`, `test_id`, `id`, `form_name`). When a label is the only handle, give one
strategy per language the site serves (at most 4) or use `prefix` on the shared part. Never
assume the site's language. Read it from the page.

## Matching pages (`page_types[].match.url_patterns`)

- Anchor with `^` (lint warns otherwise) and end with `/?$` where the site adds trailing slashes.
- JS regex syntax only: no `(?P<…>)`, no inline flags, no possessive quantifiers.
- Keep them simple: no nested quantifiers (`(a+)+`), no backreferences, at most 200 characters
  (lint `regex_unsafe`, `js_regex`).
- Allow a locale prefix only if the site uses one: `^(?:/[a-z]{2}(?:-[a-z]{2})?)?/<items>/[^/]+/?$`.
- The test kit checks every pattern against its sample URLs and against 5 URLs of other types.
  A false match fails.

## Field sources (`FieldSource`)

Read values in this order of preference: `jsonld` (dotted path into the page's schema.org
object), `meta` (`og:…`, `product:…`), `platform` (the fields step-types.md lists, on the
platform it names), a same-origin `json` endpoint plus a JSON Pointer, `attr` (`href`,
`aria-*`, `data-*`), and visible `text` last.
`url` takes a regex with one group over the pathname. Up to 3 `fallbacks`, tried in order.
The watcher never reads input values: a value that exists only in an `<input>` cannot be read.

## Checking a locator

Load the real executor into a page you already rendered and call
`window.voqalizeExecutor.locate(locator)` (it returns `{ok, el}` or `{ok: false, detail}` with
the count per strategy) or `locateAll(locator)` for listing cards. This only looks; nothing is
clicked. The test kit's `run_adapter_checks.mjs` then runs every tool for real.
