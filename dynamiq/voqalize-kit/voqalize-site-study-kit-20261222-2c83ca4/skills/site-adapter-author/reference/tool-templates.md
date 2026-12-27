# Site tool templates

A site TOOL is one thing a visitor asks for on this site, done the way the site's own UI does
it. You design the tools: they are open at the tool level and CLOSED at the step level. Every
step is one of sitekit's fixed primitives (`reference/step-types.md`).

The templates below are **hints, never a limit**. They are the shapes P3's
`components.py workflows` drafts and the test kit knows how to check. Any other action you
find on a page may become a tool too (`"template": "custom"`), built from the same primitives
and held to the same proof, unless it is on the NEVER list (`SKILL.md`).

## Where the drafts come from

P3 renders each page type's samples (and one listing at phone width) through `pages.py render
--js inspect-components.js`, then:

```bash
python3 "$VQ_SKILLS/site-discovery-playbook/scripts/components.py" inventory \
  "$VQ_WORK/pages/<page>.json"... --page-type <type> --kind <kind>
python3 "$VQ_SKILLS/site-discovery-playbook/scripts/components.py" workflows \
  "$VQ_WORK/components/"<type>.json... --questions "$VQ_OUTPUTS/questions.json"
# P6, once adapter.json exists: copy the drafts in; the caps are allocated again against it
python3 "$VQ_SKILLS/site-discovery-playbook/scripts/components.py" adopt
```

`$VQ_WORK/components/<type>.json` holds the page type's `components[]` and `reads`, the
viewports each was seen at, and what was left out and why. `workflows.json` holds the ranked
drafts, each already checked by sitekit (model, step classes, wording, lint), the drafts it
REFUSED and why, the action candidates `not_offered` (NEVER, a one-shot act, a guarded kind)
with the reason, what is
over a cap, the test kit's arguments for each draft, and an `adapter_patch`. Treat them as a
start: check every locator, rename what reads badly, drop what the site does not need, add
what the drafts missed.

## The rules every tool keeps

- **Classes.** A tool's class is its most sensitive step's (`tools.STEP_CLASS`). A tool is
  LOOK or NAVIGATE, or REVERSIBLE in two ways only: a guarded template under its own guards,
  or a `click` with a declared `undo` (below). Never a COMMIT step: lint refuses it, the
  executor refuses it again at run time, and the kit's request proof fails a click that
  sends a request outside what its class allows. The page's own beacons and telemetry, sent
  whatever the visitor does, are not the click's (the test kit's "Background requests").
- **Targets.** Steps point at the inventory (`{"component": "<id>", "part": "<part>"}`), or
  at an inline locator inside the tool when a value names the element (a tab, a page number).
  Never a CSS class; states are read only through `StateSource` reads.
- **Arguments.** At most `TOOL_ARGS_MAX`. An `enum` / `enum_multi` lists the values the
  component showed, word for word (`from_component`); an `enum_multi` is used only inside its
  `for_each`; a `live_enum` takes the values a component state lists now. A `number` is
  bounded by what the page showed (`min` / `max`). A `text` or `map` argument is bounded
  (`max_length`), always sensitive, typed only into a declared non-secret typing part, and
  its tool never reloads before its last step.
- **`when`.** Where the tool works: its page types (`available_on`), required parts present
  and visible, `dialog: none_open` for anything that clicks the page, state checks such as
  the active filters being `not_empty` for `clear_filters`, or a toggle being off for the
  first half of a pair.
- **`read_back`.** What the brain hears afterwards: the listing, the item, the dialog's text,
  or named component states (at most `TOOL_READ_BACK_MAX`).
- **`ends`.** `same_page`, `returns` (the last change is `go_back` or `close_dialog_step`, only
  reads after it) or `navigates`.
- **`shortcut`.** Only from what the test kit proved: the exact (tool, args) pairs whose
  click landed on the same URL, or a template when two or more proven values differ in one
  slot only. The test kit keeps a shortcut only when it gives the same result as clicking;
  `validate_bundle` refuses one without that proof (`shortcut_unproven`).
- **Caps.** At most `SITE_TOOLS_MAX` tools per site, and at most `CONTEXT_TOOLS_MAX`
  declarations on any page type, the built-ins included. Give each facet its own tool while
  the page type's budget allows; only when it does not, group facets that apply the same way
  (same drawer, same Apply), in the page's order. A pair counts as two and is kept or dropped
  together. A tool that passed the kit is never removed to save time.
- **Wording, by class.** The title is shown to the customer in the console:
  plain, general words, at most `TOOL_TITLE_MAX_CHARS`, no person's name, URL or instruction,
  and no two tools in a site share one. The description is one plain sentence for the brain
  (at most `TOOL_DESCRIPTION_MAX_CHARS`) saying what the tool does, grounded in what the kit
  proved; sitekit adds the grounded part (where it works, its values, what it reads back).
  A LOOK or NAVIGATE tool may name a capability ("Check <what the page checks>") but never
  states a value: no price, stock count, delivery time or digit (numbers go in args and enum
  values), and no commit or cart imperative. A custom REVERSIBLE tool keeps the full rule: no
  commit or cart words, prices, stock, numbers or delivery times at all. A guarded template's
  title and description are sitekit's own, in the site's default language
  (`tools.guarded_wording`; the drafts carry them, and `components.py wording <template>`
  prints them), copied as written: never drop a form, search or account tool to avoid
  English. A `fill_form` or `submit_form` title may add ": " and the form's own name from the
  site after sitekit's fixed title (`tools.named_guarded_title`; the drafts name each form by
  its heading, and `components.py wording fill_form --name "<the form's name>"` prints it),
  so every form gets its own tool with its own title: never remove a proven form tool because
  its title is taken. The name keeps the full wording rule (no commit or cart words, prices,
  numbers, URL or person); the description stays the fixed one. Ids
  are readable whole words within the id limit.

## A store's required tools (rubric R20)

On a store (the first message's `site_kind: "store"`, or a cart and prices on the site) the
voice agent must be able to browse and buy by voice while it talks. These ship, each proven:

| Visitor asks to | Template | Kit move |
|---|---|---|
| see only some items | `filter_listing`, one per main facet (`range_filter` for a range) | `commerce.filter` |
| order the listing | `sort_listing` | `commerce.sort` |
| find a thing by name | `type_search` | none: the tool's own move |
| pick a size, colour or other option | `choose_option` on the item page | none yet |
| put the item in the cart | `add_to_cart`, its cart count read back correctly | `commerce.cart_add` |
| see the cart | the cart page in `pages` (`"kind": "cart"`) | `site.page` |

A store that cannot have one (no sort control on the site, a search the site runs off its
origin) says why, per tool, in `report.md` under `## Known weaknesses`, `### Talk and act`.

## Listing templates (LOOK or NAVIGATE)

### `filter_listing`

One facet per tool while the budget allows. Hints: `facet` components (checkbox, radio, chips,
a dropdown, a link list). A control that orders the listing is never a facet: see
`sort_listing`.

```json
{"id": "filter_colour", "title": "Filter by colour",
 "description": "Ticks each colour the visitor names on this listing.",
 "template": "filter_listing", "available_on": ["category"],
 "when": {"requires": [{"component": "filter-colour"}], "dialog": "none_open"},
 "args": [{"name": "colour", "kind": "enum_multi", "values": ["Black", "Blue", "Green"],
           "from_component": "filter-colour", "required": true}],
 "steps": [
  {"type": "read_state", "of": "cards", "save_as": "before"},
  {"type": "for_each", "arg": "colour", "steps": [
    {"type": "choose_option", "group": {"component": "filter-colour", "part": "options"},
     "value": "{args.colour}", "value_match": "label_casefold", "control": "auto"},
    {"type": "wait_settled"}]},
  {"type": "assert_changed", "of": "cards", "before_var": "before"}],
 "read_back": [{"what": "listing"}, {"what": "state", "component": "active-filters", "names": ["chips"]}],
 "ends": "same_page"}
```

- A drawer (`filter_panel`): read the opener's `expanded` state first and click it only
  `"when": "vars.panel_open != true"`, so an open drawer is never shut; press its `apply` part
  before `wait_settled` when the filters apply on Apply (`examples/listing-with-drawer.json`).
  An opener that says nothing of `aria-expanded` is read through the panel's `shown` state
  instead: the first words only the OPEN drawer draws, empty while shut, so the click is
  `"when": "vars.panel_open == null"`. A drawer is never a dialog.
- Choices that apply at once may reload the page and shut the drawer again: a multi-value
  facet then opens the drawer inside each `for_each` turn.
- One value at a time (radio, dropdown): an `enum` argument and a `choose_option` guarded by
  `"when": "args.<name> != null"`; a dropdown uses its `select` part and `control: select`.
- `value_match: value` when each value's site value is its label; otherwise `label_casefold`.
- A link list: a `click` on `{"role": "link", "name": "{args.<name>}"}` inside the
  component's root; each value is a GET to the filtered page.
- A facet that filters through a request (a POST the page sends) is a REVERSIBLE custom tool
  with its undo (below), never a `filter_listing`.
- The kit's assertion: the cards (or the count) changed and the read-back shows the values
  applied, for two distinct values of each enum where the site has two and every
  `for_each` once.

### `range_filter`

A min / max pair. Hints: a `facet` with `range` and `typing_parts`. Arguments are `number`s
bounded by the range the page showed; `type_text` each into its typing part (`arg`), press the
Apply part, `wait_settled`, `assert_changed` of the cards. The kit types a mid-range pair.

### `clear_filters` / `remove_filter`

`clear_filters` presses the active filters' own clear-all control (`when.state`: the chips are
`not_empty`) and asserts the cards changed. `remove_filter` takes an `enum` of the values a
chip can carry and clicks that chip inside the active-filters root.

### `sort_listing`

The sort control, wherever it sits: a select, a sort menu, or sort radios inside the filter
drawer. A control labelled or named as a sort, or whose options read as orderings, is the
SORT (hint `sort`), never a facet: one tool `sort_listing`, titled "Sort the listing", whose
description names what it does. An `enum` of its labels, `choose_option` on its select (or its
radios' part), `wait_settled`, `assert_changed` of the cards. The kit sorts by two
order-changing values, never the page's default order.

### `go_to_page`, `next_page`, `prev_page`

`next_page` / `prev_page` click the pagination's `next` / `prev` part (`when.requires` that
part) and assert the page state (else the cards) changed. `go_to_page` takes a `number` from 1
to the highest page the samples showed and clicks the page link by its accessible name inside
the pagination root (`{"role": "link", "name": "{args.page}"}`, or the site's own pattern when
its links are named otherwise than they show). Read back the listing and the `page` state.
`ends` is `same_page` while the page number rides in the query; pages on their own path load
another URL, so those tools are `ends: navigates`.

### `load_more` and `show_more`

`load_more` presses the listing's own load-more button; `show_more` uses `scroll_more`
(`times` at most `SCROLL_MORE_MAX`, with the end marker) on an infinite-scroll grid. Both save
the `count` first; the kit's assertion is that the card count grew.

### `open_card` and `highlight_card`

`open_card` clicks a card's link in the grid (`ends: navigates`, the item read back);
`highlight_card` rings card n (`highlight` with `card: "{args.card}"`, a `number` argument).

## Item and page templates (LOOK or NAVIGATE)

### `choose_option`

An `option_picker` component: an `enum` of the values it showed, `choose_option` on its root,
then `emit_read: item` so the brain hears the new price and availability.

### Look-only: a Stage show cue, not a tool

A section, an accordion, an FAQ toggle, a tab of text, an info dialog and a carousel are
things the visitor only looks at: their words are in the knowledge, and the component stays
a region that Stage's show cue (`site.show`) points at, its label one of that move's
`objects`. `components.py workflows` drafts no tool for them (owner decision 2026-11-11);
never write one by hand. The templates below are for the two cases that are next steps.

### `show_section`

A section that reveals a hidden grid of cards (a tab of results): open it when shut, then
`highlight` its root, so the visitor reaches those cards (`components.py` drafts it). Also
how a control that only leads to a NEVER act is shown: a booking or enquiry link is a
point-only part, highlighted, never clicked (`examples/service-site.json`).

### `open_tab_and_read`

Only for tabs whose panels hold what the visitor goes on to (cards, a form): an `enum` of the
tab labels, a `click` on `{"role": "tab", "name": "{args.tab}"}` inside the tab list,
`wait_settled` on the panel, the panel's `text` state read back. Tabs of text are look-only.

### `read_modal_info`, `open_dialog`, `close_dialog`

A dialog the visitor goes on from (a quick view with its own add to cart); an info dialog
(a size chart, delivery and returns) is look-only, above. The steps:

```json
{"steps": [
  {"type": "click", "target": {"component": "size-guide-trigger"}},
  {"type": "wait_for", "dialog": "open", "timeout_ms": 3000},
  {"type": "read_dialog"},
  {"type": "close_dialog_step", "close": {"component": "size-guide", "part": "close"}}],
 "read_back": [{"what": "dialog_text"}], "ends": "returns"}
```

The kit checks the dialog opened, its text was read, it closed, and the page is back where the
tool started. `open_dialog` leaves it open (`when.dialog: none_open`); `close_dialog` closes it
(`when.dialog: "open:<id>"`). A dialog that holds a form is a form: its fields belong to
`fill_form`, its send button to `submit_form`.

## Guarded templates (REVERSIBLE, CONFIRMED or point-only, with sitekit's own guards)

A component of a guarded kind is used only through its template (`tools.GUARDED_HINTS`), its
title and description are sitekit's in the site's language (`tools.guarded_wording`,
English where sitekit has no table for the language), and its guards are sitekit code
(`tools.TEMPLATE_GUARDS`), never adapter data: the page kinds it works on, which steps may be
REVERSIBLE, and the reserved requests only it may send.

- `add_to_cart` (item pages): save the cart count (`read_field`), add (a click on the item's
  own add button inside the item region, or the platform's cart step, or `cart_add_endpoint`
  `custom_form_post` with `button`, the exact add button of the product form you chose and
  the kit proved), then `assert_cart_increased`. The executor chooses the options first
  through `choose_option`.
  Needs a cart indicator (the cart link or its badge) and the cart page in `pages`. A count
  not shown before the first add is 0, and with no count shown at all the add's own answer
  naming the cart line proves it: an empty or missing badge is never a reason to drop the tool.
- `update_cart_line`, `remove_cart_line` (the cart page): one line's quantity typed into its
  declared typing part, or its remove control; emptying the cart is always refused.
- `apply_coupon` (the cart page): the code the visitor said, typed into the coupon box,
  applied once, the site's message read back.
- `fill_form`: the visitor's details typed into the form's declared fields (a `map`
  argument), read back; never the submit, never a consent part. A `<select>` is one of those
  fields: its `type_text` step picks the option by its words, so a form that asks for a
  reason first is still one fill. One tool per form: two forms are two tools even when they
  share a heading or sit on page types that share component ids. **A form on only one page of
  a shared page type** (one product page of five holds its own advice form) needs no page
  type of its own: declare it as its own component on that page type, its `root` the form's
  own hook (its id or its wrapper's id, which no other page of the type carries), and give
  its fill `available_on: [<that type>]` and `when.requires: [{"component": "<that form>"}]`.
  The watcher offers the tool only where the form is present and visible, and the kit proves
  it on the first of the type's samples where it is, so list that page among the type's
  samples. Never point it at another form's component because the heading matches.
- `submit_form` (CONFIRMED): sends the form a `fill_form` tool filled, by its own submit
  control (one `submit_form` step on the form's submit part, its last; LOOK steps only before
  it; no arguments). The executor runs it only after the assistant read back what is filled
  and the visitor said it is correct and to send it, with no field changed since; a form that
  books, registers, logs in, subscribes, consents or pays is never sent. Draft one for every
  form you draft a `fill_form` for that has its own submit control. A payment page's own form
  (a prepaid top-up's number and amount, a bill payment) is such a form: its continue button
  is its submit, and live its confirmed send continues to the payment provider, where the
  visitor enters the card and pays. Card fields, wallet, express, pay and donate buttons are
  never parts of it.
- `type_search`: the visitor's words typed into a GET search box, then its submit (or Enter in
  that box only). An Enter whose results load as the declared listing page type is the last
  step and the tool ends `navigates`.
- `switch_locale`: a language, region or currency switcher; it may post only to the
  platform's localization endpoint.
- `run_booking`: the booking steps up to the confirm, which is point-only; no reserved
  request, GET-only steps.
- `point_account_section`: points at a declared account section and says what it is for,
  without reading it; the one tool allowed on a private page.

The kit proves each one (a form filled with harmless test values each field accepts and read back, with every
request aborted; its `submit_form`
run after that fill, which finds the form's own submit control, presses it and has the send
stopped before it leaves the browser, or, with the first message's `test_identity`, sent
with that marked identity (and clearly fake test values, a phone in the field's own format,
for a required contact detail it lacks) and the site's answer recorded; one made-up coupon
whose requests stay on the cart, the switcher's request, the booking's steps up to its
confirm, the add raising the count).

## `custom`

Anything else a visitor would ask about that the page's own UI does, built from the same
primitives: a delivery check that types a postcode into a declared typing part and reads the
result, a comparison toggle, a save-for-later, a control that shows more details. LOOK and
NAVIGATE custom tools need nothing more than the rules above.

A custom tool that CHANGES something (REVERSIBLE) ships only as follows:

- **Its undo, declared.** `"undo": {"tool": "<the other tool>"}` on both tools of a pair, each
  naming the other, or `"undo": {"self": true}` for a toggle the same control undoes. Each half
  carries a `when.state` so it is offered only when it applies.
- **Its effect, declared.** `"effect": {"reads": [...]}`: the component states (or
  `cart_count`, `listing`) that show the change. The kit reads them before the run, after it,
  after a retry and after the undo.
- **Only a click changes it.** No typing of personal details (those are `fill_form`'s), never
  on the cart, checkout or private pages, never over a guarded kind of component.
- **Its requests.** None of them is dangerous (sitekit `danger.request_dangers`, the one
  classification the kit and the executor share): nothing to payment, checkout, an order,
  login, register, consent or an opt-in, no reserved or multiplexed endpoint (one endpoint that
  dispatches many actions), no personal data. Third-party analytics, pixels and app beacons and
  the page's own idle requests are not the tool's and are accepted.
- **The kit's two-phase proof.** First a dry run with every non-GET aborted (the control's
  requests are recorded, and a NEVER signal or personal field stops it there); then the live
  run, a retry that must change nothing more, and the undo, which must restore what the
  effect reads, also after a reload. A pair ships together or not at all.

The drafts start from the inspector's action candidates (a control with a toggle state or a
paired undo control; never two controls stepping through one region, a carousel's previous
and next). No undo is needed to try a control: a listing's own candidate with neither is
drafted as a one-way tool (one `click`, no `undo`, no `effect`, `ends` "same_page"); the kit
tries it once, records a page, pop-up or tab it opens in `run.opened`, and sets `ends` to
"navigates" when it opened another page of the site. Elsewhere such a control is look-only.
At call time the assistant runs such a tool directly when the visitor clearly asked for it,
says what changed and offers the undo; it asks first only when the request is unclear or it
is proposing the action itself. The customer can turn every such tool off
(`assist.open_actions`).

## What happens next (P7)

The test kit runs every tool through the real executor with the kit's arguments, on one sample
page of each `available_on` type at desktop width (and phone width for a listing); with
`when.requires`, the first sample where those components are, so one passing run there
proves it even when other samples lack them. Watching
every request: every step ran, the assertion held, the read-back matches, the `ends` check
held, no request outside what the tool's class allows, the reversibility proof for a custom
REVERSIBLE tool, and a `shortcut` gives the same result as clicking. A tool that fails is
fixed, or given up as soon as its root cause is confirmed and no workaround works
(`components.py prune --rca`), and named under `## Known weaknesses`; a tool that passed is
never removed to save time.
