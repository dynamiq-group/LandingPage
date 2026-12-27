# Refused targets, the NEVER list and private pages

One rule decides everything here: **the NEVER list (`SKILL.md`) is the visitor's own, and
nothing else is fixed.** LOOK and NAVIGATE are allowed; a change that can be fully undone is
allowed once its undo is proven (a guarded template's guards, or a custom tool's pair). No undo
is needed to try a control: a one-way control (no undo) is tried once by the test kit and
ships when its run sent nothing dangerous; a request on the NEVER list is a COMMIT, whatever
its label.

The patterns live in one place, sitekit's `refused` module (and `reserved` for the requests
only a guarded template may send). Lint applies them to your adapter, and the executor applies
the same patterns (generated to TypeScript) on the live page. This file explains them in words
and does not copy them. To see the exact current pattern, ask the installed sitekit:

```bash
python -c "from sitekit import refused; print(refused.COMMIT_LABEL.pattern)"
python -c "from sitekit import refused; print(refused.is_commit_label('<a label>'), refused.is_private_path('<a path>'))"
```

## What is refused everywhere (executor and lint)

| Kind | What it covers | Where |
|---|---|---|
| Secret fields | password, card, one-time code, PIN and national-id fields (`SECRET_FIELD`) | never clicked, focused, typed into or read |
| Typing outside a declaration | any field that is not a declared typing part of a component | typed only by a tool, into its component's declared `typing_parts` |
| Consent controls | a checkbox, switch or choice worded as consent or marketing (`CONSENT_LABEL`), a consent banner's buttons (`CONSENT_CHOICE_LABEL`) | never ticked, chosen or pressed; declared as `consent_parts` |
| COMMIT labels (`COMMIT_LABEL`, `PAYMENT_LABEL`, `ACCOUNT_LABEL`, `OPT_IN_LABEL`) | the NEVER list's words on buttons and links | never clicked; headings and plain text are fine |
| Form submits | the submit of a form that posts, whatever its label (a guarded template's own form aside) | never clicked; pressed only by a `submit_form` step, after the visitor's confirmed read-back, and never one that books, registers, logs in, subscribes, consents or pays |
| Refused and COMMIT paths (`REFUSED_PATH`, `COMMIT_PATH`, `COMMIT_QUERY`, `NEVER_POST_PATH`, `OPT_IN_PATH`) | checkout, payment, order, login, register, subscribe and consent paths, discount-code links | never a `navigate_url`, `open_item`, `fetch_json`, link click or request |
| Cart-changing URLs (`CART_ADD_PATH`, `CART_EDIT_PATH`, `CART_CLEAR_QUERY`) | adding to, editing or emptying the cart | adding only in `add_to_cart`, a line edit only in the cart line templates, emptying the cart always refused |
| Add-to-cart controls (`ADD_TO_CART_LABEL`) | the item's add button and the add form's submit | clicked only in `add_to_cart` |
| Private pages (`PRIVATE_PATH`, `PRIVATE_QUERY`) | the visitor's own pages (below) | never a page-map entry or a page a tool goes to |

Pointing is LOOK. `highlight`, `scroll_to` and `read_text` on a booking button or on the
account link are allowed: that is how the brain shows the visitor where to act for themselves.
Lint checks the COMMIT words on clicks only.

A custom tool that changes something is refused, besides, when its control sits in a form that
holds personal fields, or when a request it sends is dangerous (`danger.request_dangers`, the
one classification the test kit and the executor share): an endpoint a guarded template
reserves or a multiplexed one, the visitor's details, or a payment, checkout, order, login,
consent or opt-in endpoint. Third-party analytics, pixels and app beacons and the page's own
idle requests are not dangerous.

## Private pages

<!-- private-pages -->
Private pages are the visitor's own: account, orders and order status, addresses, profile,
wishlist, user settings, and the site's own or translated names for them. Discovery is never
logged in: it may open them logged out and READ-ONLY, only to map them (where each is, its
labels and sections). Never type into them, submit, log in or register. They are never a
page-map entry or a page a tool goes to; the one tool there is `point_account_section`, which
points at a declared account section without reading it. The live voice agent never reads a
visitor's private pages: no titles, values or content leave the page, and it may only point
at a declared account section and say what it is for. Knowledge may say where they are, never
what they hold.
<!-- /private-pages -->

Sites name these pages in their own words and languages (`/mon-compte`, `/mein-konto`,
`/mi-cuenta`, a page id in the query that is the account page, a members' portal). The
generic patterns do not know those. Find them while you take the inventory and record them.

## What the generic rules miss: record it, never wire it

The patterns are generic on purpose. Each site has its own committing words (`Book a trial
lesson`, `Claim my spot`, translated booking buttons), its own state-changing links and its
own private slugs. Lint may pass them. You still must not click or open them: make them
point-only parts.

Record every one in `report.md` under `## Known weaknesses`, in a `### Site-specific refusals`
list, one row each:

| locator or url_pattern | reason |
|---|---|
| `{"role": "button", "name": "Book a trial lesson"}` | books a lesson (COMMIT); a point-only part of the `book-link` component |
| `^/(?:fr/)?mon-compte(?:/|$)` | translated account page (private) |
| `{"label_text": "Claim my spot", "element": "a"}` | reserves a place at an event (COMMIT) |

The adapter has no field for these; the report is where they go.

## What lint reports

Rules from these areas (codes in step-types.md, *What `sitekit.lint` checks*):
`refused_target`, `add_to_cart_outside_action`, `refused_path`, `private_path`,
`step_placement`, `form_name_outside_option_group`, `cross_origin_template`. Each one is an
error: fix the adapter. Never work around a rule with another strategy. If a rule
looks wrong for this site, leave the tool out and explain it in report.md.
