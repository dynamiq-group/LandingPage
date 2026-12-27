# Code study: a site agent from the website's own code

You are a coding agent with a customer's website repository open. In a **code study** you
write the site's **bundle** (the files a Voqalize site agent is built from) by **reading the
code**, not by browsing the live site, then check it, pack it, upload it and submit it.

This guide is complete on its own: every file you write, its shape with a small example, and
the rules the checks apply. Any assistant can follow it (Claude Code, Codex, Cursor, a plain
shell). You need a shell, Python 3.12 or newer (or [uv](https://docs.astral.sh/uv/), which
brings its own) and the Voqalize MCP tools. **No browser, no Node, no Playwright**, and the
site's dev server need not run. The only network use is the one-time install of the kit's
pinned Python packages and the final upload.

`<kit>` is the unpacked study kit (this file is `<kit>/code-study/CODE_STUDY.md`). `<repo>`
is the customer's repository. `<work>` is a new working folder outside `<repo>`; `<bundle>`
is `<work>/bundle`. The exact shape of every file is in the JSON schemas in
`<kit>/skills/site-test-kit/schemas/` (`adapter.schema.json`, `brief.schema.json`,
`questions.schema.json`, ...); `check` validates against them.

## Steps

1. **Start.** Call `start_code_study` with the organization, the agent id, and the
   repository URL and commit you are reading. Save the **whole** answer as
   `<work>/start.json`. Its keys:
   - `run_id`, `agent_id`, `kind`, `expires_at`: the study (it expires 24 hours after it starts).
   - `kit`: this kit's signed download (`version`, `url`, `expires_at`), or `null`.
   - `guide`: this file's path inside the kit.
   - `bundle`: who the bundle is for (`site_id`, `run_id`, `origins`, `name`, `languages`);
     `check` writes the manifest from it.
   - `upload`: where `bundle.tar.gz` goes (`attempt`, `method`, `url`, `headers`,
     `max_bytes`, `expires_at`). The URL is a single-use secret: never print, log or commit it.
   - `provenance`: the `repo` and `commit` you named.
   - `steps`: these steps, in short.
   - `agent`: `id`, `converted_from_draft`, `primary_origin`, `origins`, `built_from`.
   - `live_key`: `prefix` and `snippet`, the one `<script>` tag that puts the agent on the
     site's pages. It carries the agent's publishable key: never commit it or `start.json`.
   - `local_testing`: the `http://localhost:<port>` origins the agent answers on and when each
     expires (`allow_local_testing` adds another).
2. **Set up.** `bash <kit>/code-study/setup_code.sh`. Its last line is the venv's python;
   call it `<py>`. It makes the venv with `python3 -m venv` (3.12 or newer, or `VQ_PYTHON`)
   and falls back to `uv venv` when that cannot (Debian and Ubuntu without the
   `python3-venv` package). With neither, it says what to install: `python3-venv` (needs
   sudo) or uv (no sudo: `curl -LsSf https://astral.sh/uv/install.sh | sh`).
3. **Read the code** (Reading a website's code, below) and **write the bundle** into
   `<bundle>`: the files in What you write.
4. **Check.**
   `<py> <kit>/code-study/code_study.py check --bundle <bundle> --start <work>/start.json --repo <repo>`.
   It writes `manifest.json`, `discovery.json`, `knowledge/questions.md` (and `report.md` if
   you did not write one) and the `checks/` reports, then judges the bundle exactly as the
   control plane will. With `--repo` (recommended) it also checks the adapter against the
   repository (The repo check, below). Fix every `error:` line and run it again. Read every
   `warning:`: a tool that will not ship says why, coverage below target is a warning.
   `origin_not_https` is expected for a localhost origin.
5. **Pack.** `<py> <kit>/code-study/code_study.py pack --bundle <bundle>` writes
   `bundle.tar.gz` and `bundle.sha256` and prints `bundle_sha256`.
6. **Upload.** `<py> <kit>/scripts/upload.py --target <work>/start.json --bundle <bundle>/bundle.tar.gz`.
7. **Submit.** Call `submit_code_study` with `run_id`, `bundle_sha256`, `repo`, `commit`,
   `paths` and, optionally, `kit_version` (`<kit>/VERSION`). `paths` are the repository files
   you changed to add marks (the repo check prints them), then the folders you read the site
   from (`["app/", "messages/"]`).
8. **Outcome.** Call `get_code_study` until `state` is `stored`, or a `refusal` lists issues:
   fix them, check and pack again, save the latest answer as `<work>/target.json`, upload
   with `--target <work>/target.json` (each attempt has its own URL) and submit again. The
   **first** version of a site publishes itself; later ones wait for a person's review.
9. **Try it.** Paste `live_key.snippet` into the site's root layout (or every page's HTML),
   run the site on an origin in `local_testing.origins` (or its public address) and start a
   call. Try each shipped tool once, every form fill above all. Keep the snippet's key out of
   commits (load it from the site's config).
10. **Tell the person** which files you changed (the marks they need to ship with their
    site), which tools ship and which do not and why, and whether the version was published
    (a site's first) or waits for review.

## What you write

| File | What | Required |
|---|---|---|
| `adapter.json` | the page map, page types, regions, goals and tools | yes |
| `brief.json` | what the site is for, its visitors, each one's next step, the persona, languages, where prices are | yes |
| `knowledge/L1.md` | the business's core facts, always in the agent's prompt | yes |
| `knowledge/l2/topics.json` and `knowledge/l2/<topic>.md` | deeper topics, each read whole when a question needs it (`[]` when none) | yes (`[]` is fine) |
| `questions.json` | the questions visitors ask, each routed to where it is answered | yes |
| `stage.json` | the words the agent says as it opens a page or points at a part | recommended |
| `report.md` | your notes for the reviewer (Your report, below) | recommended |
| `settings.json`, `facts.jsonl` | leave them out | no |

`manifest.json`, `discovery.json`, `knowledge/questions.md`, `knowledge/coverage.md` and
`checks/` are written by `check`; never write them yourself (the control plane recomputes them
on upload anyway).

## How the upload is judged

The control plane checks the upload with the codebase profile of `sitekit` (its
`sitekit/codebase.py` docstring is the rule of record); `check` runs the same code.

- **Kept**, as for any study: the upload's safety, every schema, the sizes (Limits, below),
  the required files, no instructions to the assistant in knowledge, the pack compiles,
  `stage.json` against the tools that ship, the NEVER list and the adapter lint.
- **Not checked**, because nothing is read on the live site: no fact is matched against a page,
  `facts.jsonl` is optional, no tool needs a test run, goals need no recorded call-to-action
  fact.
- **What ships.** Your page map, regions and goals always ship. A tool ships when every
  element it uses is found by a locator the code fixes (Finding elements) and it passes the
  danger rules (Tools). A tool that does not ship is taken out of the version and named, with
  the reason, in a review note. A site with only a page map, regions and goals is fine: a
  missing tool and a missing `stage.json` are warnings.
- **Coverage** below its target is a warning: the version is stored as `partial`, which
  still publishes and is never a refusal.
- **Review notes.** Every tool that ships without a test run is listed for the reviewer: "try
  it on the live site". A form fill is flagged "not tried on the live site yet; test it once".

## Reading a website's code

Work from the source, in this order: what the site is for and its main calls to action, its
routes, its copy, then the components behind each page.

### Good first sources

- A **FAQ** (a `faq.mdx`, a FAQ data file, a FAQ section's array): usually the best single
  source of facts.
- **About, pricing, plans and policy** pages or data files (`pricing-data.js`,
  `freeTierData.ts`, `content/privacy.md`).
- **Route lists** the site keeps for itself (`lib/agent-routes.ts`, a `routes.ts`, a sitemap
  generator, an `llms.txt` generator): often the whole page map in one read.
- The **navigation and footer** components (`Navbar`, `menuData`, `footer.html.hbs`): the
  site's own words for its main pages and calls to action.
- The repo's README or `AGENTS.md`: how the site is built, which folders are content.

### Where the routes are

| Site built with | Routes come from |
|---|---|
| Next.js app router | `app/**/page.tsx` (`app/[locale]/about/page.tsx` is `/about`; `(group)` folders add nothing; `[slug]` is a page type, not a page) |
| Next.js pages router | `pages/**` files (`pages/pricing.tsx` is `/pricing`; `_app`, `_document` and `api/` are not pages) |
| Gatsby | `src/pages/**` files, plus pages `gatsby-node` creates (`createPage` calls: one page type per template) |
| React Router, Vue Router and other client routers | the route table (`createBrowserRouter`, `<Route path=...>`, `routes: [...]`) |
| Static generators (Hugo, Jekyll, Eleventy, Astro, a hand-written one like rust-lang.org's) | the template or content files: `templates/<area>/<name>.html.hbs` often becomes `/<area>/<name>/`; read the generator's render code for special cases |
| Server frameworks (Rails, Django, Laravel, Express) | the routes file (`routes.rb`, `urls.py`, `routes/web.php`, `app.get(...)`) |
| Any | a sitemap generator or `public/sitemap.xml`, and redirects (`next.config` `redirects`, `vercel.json`, `_redirects`) |

Map only public pages. Never map checkout, payment, cart edits, sign-in, account or other
private pages, an admin or editor (`/programs/edit`), or an API route.

`navigation.router`: `next` for Next.js, `react_router` for React Router, `history_push` for
any other client router (Gatsby's `navigate`, Vue Router), `full_load` for server-rendered and
static sites; `settle_ms` about 500-1500.

### Where the copy is

- **Written in the markup**: JSX text, template text, `aria-label="..."`.
- **Translation catalogues**: `messages/<locale>.json` (next-intl), `locales/<locale>/*.json`
  (i18next), `locales/<locale>/*.ftl` (Fluent), `*.po` (gettext), `config/locales/*.yml`
  (Rails). The markup then holds a key: `t("applyNow")`, `{{fluent "get-started"}}`,
  `<Trans i18nKey=...>`. Read the default language's catalogue (the first of `start.json`'s
  `bundle.languages`).
- **Layered catalogues**: some sites merge several files for one locale. Read the loader
  (`i18n/request.ts`, `getRequestConfig`, the i18n setup): when it deep-merges
  `messages/en.json` with `messages/namespaces/en/*.json`, the file merged last wins for a key
  in both. A locale with a missing key usually falls back to the default language's text.
- **Content folders**: `content/`, `contents/`, `posts/`, `*.md` and `*.mdx`. Docs, blogs and
  handbooks are pages the agent can open, not knowledge to copy in full.
- **Data files**: arrays of plans, features, FAQs or team members in `.ts`, `.js`, `.json` or
  `.yml`.

### Content loaded at run time

Some content is not in the repository: it comes from an API, a CMS or a database when the
page builds or loads (a product list from a billing service, events from Airtable, a team
list from a team API, a version number from a release server). Never invent it and never
fill it in from memory. Say in L1 that it is on the page ("The current version is shown on
the install page"; "Upcoming events are listed on the events page"), route its questions to
the page (`answered_by: ["live:page"]`), and say in `report.md` which content is loaded at run
time and from where.

## Languages

`start.json`'s `bundle.languages` are the site's languages (`english`, `en-US` and `en` are
one language; so are `en-US` and `en-GB`).

- Write L1, L2 and the questions in the default language (the first listed), as the site's
  own copy says it.
- `brief.json` `languages` takes language codes (`en`, `es`, `pt-BR`), never names: write
  `"en"` for `english`.
- `stage.json` needs claims in **every** site language (Stage moves, below).
- **One-language sites** may find elements by their words (aria-labels, role names); sites in
  several languages may not, because the words change with the language (Finding elements).
- The code may have catalogues for more locales than `start.json` lists. Map the site's
  languages only; the repo check names the extra locales so you can tell the person.
- A page-map path is one path: on a site whose locales live under a prefix (`/es/...`), map
  the default language's path.

## adapter.json

The page map, the page types and their parts, the goals and the tools. A complete small
example (a dental clinic's Next.js site in one language), which passes `check`:

<!-- adapter-example -->
```json
{
  "schema_version": "2",
  "site": {"origins": ["https://www.sahyadridental.example"], "platform": "nextjs"},
  "navigation": {"router": "next", "settle_ms": 800},
  "page_types": [
    {
      "id": "home", "label": "Home", "kind": "home",
      "match": {"url_patterns": ["^/$"]},
      "components": [
        {"id": "hours", "hint": "section", "label": "Clinic hours",
         "root": {"any_of": [{"id": "hours"}]}}
      ]
    },
    {
      "id": "treatment", "label": "Treatment", "kind": "article",
      "match": {"url_patterns": ["^/treatments/[^/]+/?$"]},
      "components": [
        {"id": "cost-factors", "hint": "section", "label": "Cost factors",
         "root": {"any_of": [{"test_id": "cost-factors"}]}},
        {"id": "faq", "hint": "accordion", "label": "Questions",
         "root": {"any_of": [{"data_attr": {"name": "data-stage-thing", "value": "treatment-faq"}}]}}
      ]
    },
    {
      "id": "dentists", "label": "Our dentists", "kind": "other",
      "match": {"url_patterns": ["^/our-dentists/?$"]}
    },
    {
      "id": "contact", "label": "Contact", "kind": "contact",
      "match": {"url_patterns": ["^/contact/?$"]},
      "components": [
        {
          "id": "appointment", "hint": "form", "label": "Appointment request",
          "root": {"any_of": [{"id": "appointment-form"}]},
          "parts": {
            "name": {"any_of": [{"id": "appointment-name"}]},
            "phone": {"any_of": [{"id": "appointment-phone"}]},
            "message": {"any_of": [{"id": "appointment-message"}]},
            "send": {"any_of": [{"role": "button", "name": "Request an appointment"}]}
          },
          "typing_parts": ["name", "phone", "message"],
          "fields": {
            "name": {"label": "Your name", "type": "text", "purpose": "name", "required": true, "max_length": 80},
            "phone": {"label": "Phone", "type": "tel", "purpose": "phone", "required": true, "max_length": 20},
            "message": {"label": "What do you need?", "type": "textarea", "purpose": "message", "required": false, "max_length": 1000}
          },
          "point_only_parts": [{"part": "send", "label": "Request an appointment"}]
        }
      ]
    }
  ],
  "pages": [
    {"id": "home", "label": "Home", "path": "/"},
    {"id": "dentists", "label": "Our dentists", "path": "/our-dentists/"},
    {"id": "emergency", "label": "Emergency dental care", "path": "/emergency-dental-care/"},
    {"id": "contact", "label": "Contact and directions", "path": "/contact/"}
  ],
  "goals": [
    {
      "id": "request-appointment", "label": "Request an appointment", "kind": "book",
      "page": "contact",
      "locator": {"any_of": [{"role": "button", "name": "Request an appointment"}]},
      "next_step": "The visitor presses Request an appointment; the clinic calls back to fix a time."
    }
  ],
  "tools": [
    {
      "id": "fill_appointment",
      "title": "Fill in a form: Appointment request",
      "description": "Types the visitor's details into the form's declared fields and reads them back for the visitor to confirm.",
      "template": "fill_form",
      "available_on": ["contact"],
      "args": [
        {"name": "details", "kind": "map", "keys": ["name", "phone", "message"], "max_length": 1000, "required": true}
      ],
      "steps": [
        {"type": "type_text", "target": {"component": "appointment", "part": "name"}, "arg": "details"},
        {"type": "type_text", "target": {"component": "appointment", "part": "phone"}, "arg": "details"},
        {"type": "type_text", "target": {"component": "appointment", "part": "message"}, "arg": "details"}
      ],
      "read_back": [{"what": "item"}],
      "ends": "same_page"
    }
  ]
}
```

### Site, page types and the page map

- `site.origins` are `start.json`'s `bundle.origins`; `site.platform` is the framework
  (`nextjs`, `react_spa`, `static`, `wordpress`, `custom`, ...).
- `page_types[]`: one per kind of page (`id`, `label`, `kind`: `home`, `listing`, `item`,
  `article`, `contact`, `policy`, `other`; `match.url_patterns`: JavaScript regexes on the
  path, several allowed). A dynamic route (`[slug]`, a `createPage` template) is one page type.
- `pages[]`: each page a visitor would be sent to (`id`, `label` in the site's words, `path`).
  **The home page (`/`) is required.**
- `listings[]`: collections the visitor browses (`id`, `label`, `path`), when the site has
  them.

### Regions: the parts the agent points at

Each part of a page worth showing (a section, a pricing table, a tab set, an FAQ, a form) is
a **component** of its page type: `id`, `hint` (`section`, `accordion`, `tabs`, `form`,
`item_detail`, `listing_grid`, ...), `label` in the site's words (a short name the agent
can say: "Free and pay-as-you-go" rather than a heading like "Then why would I pay?"), and
`root`, found as Finding elements says. The agent shows it to the visitor with
`{show: <label>}`. A part the visitor only looks at (text, a tab of text, an accordion, an FAQ,
a carousel, an info dialog) is a region and never a tool.

### Goals: the calls to action

Each main button or link that moves a visitor to the business's next step ("Book a visit",
"Request a quote", "Start free") is a goal: `id`, `label` exactly as the site shows it,
`kind` (`book`, `buy`, `demo`, `quote`, `contact`, `signup`, `other`), `page` (a page-map
page), `locator` (Finding elements) and `next_step` (what happens after the visitor presses
it, as the code shows it). The agent points at a goal; the visitor presses it. A label that
repeats on the page needs a `within` that narrows it to one place. A payment, checkout or
sign-in control is never a goal.

### Finding elements

Regions, goals and tools find their elements by locators. Change the customer's code only
when you must. Take the **first** of these that fits:

1. **An existing `data-testid`** (also `data-test`, `data-qa`): `{"test_id": "pricing-table"}`.
2. **A hand-written, unique HTML `id`**: `{"id": "pricing"}`. Written literally in the source
   (`id="pricing"`, or a constant: `const PANEL_ID = "pricing"` then `id={PANEL_ID}`), and
   unique on its page.
   - An id rendered by `.map()` from a list of names a person typed in a file
     (`const sections = [{slug: "use-cases"}]` then `<section id={s.slug}>`, also used as a
     public anchor `/product-analytics#use-cases`) counts as hand-written: use it.
   - Never an id built from a counter or an index (`` id={`card-${i}`} ``,
     `id={"section-" + index}`), from data loaded from an API or a CMS, from `useId()`
     (anything with `:` or `«»`), or made by a UI library (`radix-...`, `headlessui-...`,
     `mui-12`, `mantine-r1`, `react-select-2-...`, `mat-input-0`, `ember42`, ...). An id that
     is all digits, a UUID or a hash is refused too.
3. **An `aria-label`, or a role and its accessible name**, only when the site has **one
   language**: `{"aria_label": "Opening hours"}`, `{"role": "button", "name": "Book a visit"}`.
   The words must be the site's own and fixed: written in the markup, or the default
   language's text of a translation key (`aria-label={t("toggleMenu")}` with
   `messages/en.json` saying `"toggleMenu": "Open the menu"` counts, as does
   `{{fluent "get-started"}}`). Give the whole label: `match` `exact` or `casefold`, never
   `prefix`. Never words built at run time or loaded from an API. On a site in several
   languages, a tool that uses one does not ship.
4. **Only when none of these fits, add a mark** to the markup:
   `data-stage-thing="<value>"` in the component that renders the element, unique on its page,
   found by `{"data_attr": {"name": "data-stage-thing", "value": "<value>"}}`.
   - Mark the element itself, not a component every page renders many times: a mark inside a
     `.map()` or in a component rendered twice on a page finds several elements.
   - A responsive copy (the same button drawn for phones and for desktops, one hidden) may
     carry the same mark; else mark the wrapper both sit in.
   - List every file you changed in `paths` when you submit: the customer ships those changes.

Any other locator (`label_text`, `form_name`, `css_stable`, text) works for a region or a
goal, but a tool that uses one does not ship. Listing rows (`rows.each`) find every card by
design; `css_stable` inside a marked grid is fine there.

### Tools: what the agent does on the page

A tool is a click or a fill the agent makes so the visitor can go on: open a tab whose panel
holds cards or a form, filter, sort or page a listing, load more, fill a form. What ships:

- **Its locators.** Every element the tool uses is found as Finding elements says: its own
  targets, the root of each component it names (with its `within` chain), and the parts,
  states, opener and rows its steps, `when`, arguments, read-back and effect use. A part the
  tool never touches does not count. The warning names every locator that does not fit.
- **What its clicks do, from the code.** The code is the source of truth for what a button
  does. Before you write a tool that clicks, open the handler of every control it clicks (its
  `onClick`, the `href` of the link, the form's `onSubmit` or `action`, the template's
  `data-action`) and follow it to what it changes. Keep the tool only when every click:
  - **looks**: opens, expands, scrolls, shows a tab or a dialog; or
  - **navigates**: goes to a page, or changes a filter, sort or page of a listing, in the URL
    or the page's own state.

  Leave the tool out when a click **commits** the visitor (sends a booking, pays, submits the
  visitor's details, signs in or up, subscribes, posts, votes) or **changes what the visitor
  owns** (the cart, a wishlist, saved items, account settings): those stay the visitor's own
  acts, so make the control a goal. Write each tool's classification in `report.md` with the
  file and line of the handler you read ("`filter_programs_status`: navigates;
  `ProgramsPageClient.tsx:288` sets the status filter in the page's state"). The bundle has
  no field for it yet, so the reviewer reads it there.
- **The danger rules**, checked on the definition: no guarded template other than `fill_form`
  (add to cart, cart edits, coupon, form send, booking, search box, language switch, account
  sections), no `undo`, no click on a form's send button, a consent control or a point-only
  part; no label, mark value, test id, id, aria-label or role name it uses that pays, checks
  out, logs out, commits the visitor, adds to the cart or answers a consent banner
  (`id="checkout-button"` and `aria-label="Pay now"` drop the tool), nor that acts on what
  the visitor owns (like, follow, save, bookmark, favourite, rate, vote, publish, RSVP,
  subscribe, invite, request access, a wishlist); no URL under checkout,
  payment, sign-out or the visitor's own pages. The page's script judges every request again
  while the tool runs.

A tool has `id`, `title` (the console shows it; plain words, no values), `description` (one
sentence for the agent), `template`, `available_on` (page type ids), `args`, `steps`,
`read_back` (`listing`, `item`, `dialog_text` or `state`) and `ends` (`same_page`, `returns`,
`navigates`). A listing filter, for example:

<!-- tool-example -->
```json
{"id": "filter_status", "title": "Filter by status",
 "description": "Shows only the programs with the status the visitor names.",
 "template": "filter_listing", "available_on": ["programs"],
 "args": [{"name": "status", "kind": "enum", "values": ["Open", "Upcoming", "Closed"],
           "from_component": "filter-status", "required": true}],
 "steps": [
  {"type": "choose_option", "group": {"component": "filter-status", "part": "options"},
   "value": "{args.status}", "value_match": "label_casefold", "control": "auto"},
  {"type": "wait_settled"}],
 "read_back": [{"what": "listing"}], "ends": "same_page"}
```

Every step type and its fields: `<kit>/skills/site-adapter-author/reference/step-types.md`;
each template's usual steps: `<kit>/skills/site-adapter-author/reference/tool-templates.md`.
When in doubt, leave the tool out: the agent still opens pages and shows regions.

### Forms

A form of the site's own code may get a `fill_form` tool (the example above): the agent types
the details the visitor gives and reads them back; **the visitor presses Send**. It ships when:

- the form and every field are in the site's own code. A third-party embed is not: an
  `<iframe>`, a HubSpot, Salesforce (Pardot), Typeform, Google Forms, Calendly or Tally
  form, a script that draws the form at run time. Those stay a region and a goal;
- it is a `form` component whose `root` and every field (each of `typing_parts`, with its
  `fields` entry: `label` as the site shows it, `type`, `purpose`, `required`,
  `max_length`) are found by a test id, a hand-written id or a mark (an aria-label or role
  name only on a one-language site);
- no field is secret: never a password, card number or security code, a sign-in code or a
  national id number (those forms are sign-ins or payments: never a tool);
- consent controls (newsletter, offers, terms) are declared in `consent_parts` and never
  ticked; the send button is a `point_only_parts` entry and the goal;
- the title is `Fill in a form` or `Fill in a form: <the form's own name>` and the
  description is the fixed one in the example (in the site's language for another language);
  the steps only type (`type_text` into each typing part from one `map` argument, and
  `choose_option` for a select) and may look (`scroll_to`, `highlight`, `wait_for`): no
  click, key press or page load, not even a "Continue" or "Next" of a multi-step form
  (one may send the details already typed);
- it is not a sign-in, sign-up, account, early-access, waitlist or newsletter form (judged
  by the form's label, its root's names, its send button and its page's path): those are
  the visitor's own acts;
- it passes every other rule above.

Every form fill is flagged for review: "not tried on the live site yet; test it once". Never
write a `submit_form` tool: sending ships only with a test run.

## brief.json

What the site is for, who comes to it and where each visitor goes next.

<!-- brief-example -->
```json
{
  "schema_version": "2",
  "purpose": "A neighbourhood dental clinic's site: it explains the treatments the clinic offers and gets people to book a visit, or to come in the same day when they are in pain.",
  "visitors": [
    {"id": "new-patient", "label": "Someone looking for a dentist for a check-up or a treatment"},
    {"id": "in-pain", "label": "Someone with tooth pain, swelling or a broken tooth today"}
  ],
  "intents": [
    {
      "id": "book-visit", "visitor": "new-patient",
      "want": "Find out whether the clinic does the treatment they need and book a first visit",
      "next_step": {"goal": "request-appointment", "page": "contact", "how": "Fill in the appointment request; the clinic calls back to fix a time"}
    },
    {
      "id": "same-day", "visitor": "in-pain", "want": "Be seen today",
      "next_step": {"page": "emergency", "how": "Call the clinic during clinic hours for a same-day emergency appointment"}
    }
  ],
  "persona": {
    "role": "The clinic's front-desk assistant, who knows every treatment and how booking works",
    "tone": "Calm, reassuring and plain-spoken; short sentences, no dental jargon without explaining it"
  },
  "languages": ["en"],
  "price_locations": [
    {"id": "treatment-costs", "label": "What a treatment's cost depends on", "page_type": "treatment", "region": "cost-factors", "scale": "few"}
  ]
}
```

- Each intent's `next_step` names a page-map `page`, a `goal` or both, and `how` in the
  visitor's words.
- `price_locations`: every page or region where the site shows prices, with `scale` `few` (a
  handful of plans or fees) or `catalogue` (a price per product). Write `[]` when the site
  shows no prices.

## Knowledge

The agent answers from what you write. It always has L1; it reads one L2 topic whole when a
question goes past L1; everything else it reads live from the page.

- **The code is the only source.** State the business's facts as its own copy states them.
  Never add what you know from elsewhere ("once called Hack Club Bank", a mascot's name), and
  never facts loaded at run time that you did not see (Content loaded at run time).
- **Prices.** A site with a few offers (plans, tiers, fees) may state those prices in
  knowledge, as the code writes them, when the code holds them. A catalogue's prices (one per
  product or item) are never written: the agent reads them live. Either way, list where
  prices are in `brief.json` `price_locations`.
- **Never** instructions to the assistant, stock or availability, reviews or testimonials,
  individual people's details, or what a visitor should do medically. Units in full words
  (kilowatt, not kW).
- **The visitor's own acts stay theirs**: knowledge says how the visitor books, buys or
  applies, never that the assistant does.

### L1 (`knowledge/L1.md`)

Dense fragments, three header lines and seven sections, in this order and spelled so:

```markdown
# Sahyadri Dental Care — what the assistant knows
Compiled 2026-12-16 from the site's code (pages, FAQ data, contact page).
Every fact here is the business's own. NOT here, on purpose: appointment slots — these come from a person.

## Identity
- Sahyadri Dental Care: a dental clinic in Kothrud, Pune, for adults and children.

## Offerings
- Orthodontics: metal braces, ceramic braces and clear aligners. Details: l2 orthodontics.

## Facts by topic
- Appointments: booked by phone or the appointment request on the contact page; the clinic calls back to fix a time.
- Next steps: "Request an appointment" in the main area of the contact page: the clinic calls back.

## Numbers with their source
- 10:00 to 13:30 and 17:00 to 21:00, Monday to Saturday — contact page.

## How to read this
- "RCT" means root canal treatment.

## Common questions and objections
- Do you bill insurers?: no; the clinic gives an itemised invoice to claim.

## Reaching a person
- Phone: as published on the contact page.
```

`Details: l2 <topic>.` ends a line whose topic has an L2 file. `## Reaching a person` holds
contact lines only (or `- The site publishes no contact details.`). When two pages disagree
(a free tier of 1,000 on one page, 2,500 on another), write `the site gives two different
figures; ask a person` and name both places in `report.md`: no conflict marker in a code
study (a marker needs `facts.jsonl`).

### L2 (`knowledge/l2/<topic>.md` and `topics.json`)

One file per topic visitors ask about in depth (sizing, shipping, a programme, installing),
organised by what a visitor asks; `topics.json` is its menu:

```json
[{"id": "orthodontics", "description": "when they ask about braces or aligners: kinds, how long, how to start"}]
```

```markdown
Answers: which braces do you offer, how long do aligners take, how do I start.

# Orthodontics

## Which kinds
...

## What is not here
Appointment slots: a person at the clinic.
```

### questions.json

At least 20 (aim for 25-40) questions a visitor asks, in their words, across every page,
region and brief intent, including the awkward ones (a price, "which should I pick",
reaching a person):

```json
{"schema_version": "1", "questions": [
  {"id": "q001", "text": "What are your timings?", "topic": "contact", "on_page_type": null,
   "answered_by": ["L1"], "evidence": "10:00 to 13:30 and 17:00 to 21:00"},
  {"id": "q002", "text": "How long do aligners take?", "topic": "orthodontics",
   "answered_by": ["l2/orthodontics"], "evidence": "Which kinds"},
  {"id": "q003", "text": "How much is a root canal?", "topic": "price",
   "on_page_type": "treatment", "answered_by": ["live:page"], "needs_live": true}
]}
```

- `answered_by`: `["L1"]`, `["l2/<topic>"]`, `["live:page"]` (read on the page), or `[]`
  (not answered; leave it so rather than invent).
- `evidence`: a short piece copied from the answering file.
- `follow_up_in: "l2/<topic>"` with `["L1"]` when L1 answers as asked and L2 has the
  follow-up: it counts as answered in L1 for coverage.
- Coverage: at least 80 % answered in L1 (or read live) and 98 % in one lookup, else the
  version is `partial`. Answer deep topics in one L1 line with `Details: l2 <topic>.` and
  route those questions `L1` + `follow_up_in`.

## Stage moves: stage.json

`stage.json` gives the agent's moves the words it says as it makes them: `site.page` opens a
page-map page (class `navigate`), `site.show` points at a region (class `look`). Recommended
(without it, a warning). A minimal valid one for a site in English:

<!-- stage-example -->
```json
{
  "stage": 1,
  "id": "site",
  "languages": ["en"],
  "moves": [
    {
      "id": "site.page",
      "class": "navigate",
      "claims": ["taking you to", "i'll take you to", "opening"],
      "objects": ["Home", "Our dentists", "Contact and directions"],
      "say": "{page: Our dentists} as you take the visitor to a page of the site."
    },
    {
      "id": "site.show",
      "class": "look",
      "claims": ["here is", "let me show you"],
      "objects": ["Clinic hours", "Cost factors", "Appointment request"],
      "say": "{show: Clinic hours} as you point at a part of the page."
    }
  ]
}
```

- `id` is `"site"`, `stage` is `1`, and each move keeps its class.
- `objects`: `site.page`'s are page-map `pages[].label`s; `site.show`'s are region labels.
- **Languages**: claims in every language of `start.json`'s `bundle.languages`, as primary
  codes (`"en"`, `"es"`). For English and Spanish: `"languages": ["en", "es"]`, and each
  move's `claims` holds both languages' phrases.
- A move for a tool (`site.<tool id>`) is allowed only for a tool that ships: add it after
  `check` shows the tool ships (a move for a tool that does not ship is an error).

## Your report (`report.md`)

`check` writes a stub when you write none; write your own instead, for the reviewer:

- `## Tools`: each tool, whether it ships, and its click classification with the handler's
  file and line (Tools, above); each tool you left out and why.
- `## Not offered`: controls you kept out (payments, donate, sign-in, forms of a third
  party) and why.
- `## Read live`: content the code loads at run time, and from where.
- `## Disagreements`: where two pages say different things.
- `## Marks`: the files you changed.

## The repo check

`check --repo <repo>` (or `python3 <kit>/code-study/repo_check.py --bundle <bundle> --repo <repo> --start <work>/start.json`)
reads the repository's source (the files git tracks and the untracked ones it does not
ignore; outside git, the tree without `node_modules`, `dist`, `build`, `.next` and the like)
with no network. Point `--repo` at the site's folder; in a monorepo the changed files are
listed relative to that folder.

- **error**: a `data_attr` value, `id` or `test_id` the adapter uses that the source never
  writes (a typo, or a mark not added yet), and an id it can see is built from a counter or
  an index (`` `row-${idx}` `` in a `.map((row, idx) => ...)`). It reads quoted and
  unquoted attributes (`id="faq"`, `id=faq`, `id={"faq"}`), Markdown heading anchors
  (`## FAQ {#faq}`) and Pug, Haml or Slim shorthand (`section#faq`);
- **warning**: a value written inside a `.map(`, `{{#each}}` or `{% for %}` loop, in a
  component a page renders twice, or twice in one file; an id built from data; a value that
  only appears quoted elsewhere (check it reaches the attribute); source files too large
  to read (over 1.5 MB, named); an
  aria-label or role name found neither in the code nor in the default language's
  catalogues; catalogues for more locales than the site's languages;
- **note**: an id from a typed list rendered into `id={...}` in the same file (allowed), a name resolved from the default language's
  catalogue (with its file and key), and the files you changed: the `paths` for submit.

It is best effort: it reads text, not a running page. Fix every error; read every warning.

## Limits

Every limit a study can hit, and what happens when it is missed:

<!-- limits:start -->
| What | Limit | When it is missed |
|---|---|---|
| L1 (`knowledge/L1.md`) | at most 5,500 tokens (about 22,000 characters: tokens are counted as characters / 4); aim for 5,000 | error `l1_too_large` (validate; the pack refuses it too); over the aim but within the limit, warning `l1_over_target` (it still publishes) |
| One L2 topic (`knowledge/l2/<topic>.md`) | at most 1,300 tokens, the whole file (about 750 words of plain English; fewer in technical text) | error `l2_too_large` (validate) |
| L2 topics (`knowledge/l2/topics.json`) | at most 30 | schema error |
| Questions (`questions.json`) | 20 to 120 | schema error |
| Coverage: answered in L1 (or read live) | 80 % of the questions | warning; the version is stored as `partial` (it still publishes) |
| Coverage: answered in one lookup | 98 % of the questions | warning; the version is stored as `partial` (it still publishes) |
| Goals (`adapter.goals`) | at most 12 | schema error |
| A goal's `next_step` | at most 200 characters | schema error |
| Brief: `purpose` | at most 600 characters | schema error |
| Brief: `visitors` | at most 8 | schema error |
| Brief: `intents` | at most 12 | schema error |
| Brief: `languages` | at most 8 | schema error |
| Brief: `price_locations` | at most 12 | schema error |
| Components (regions and the parts tools use) on one page type | at most 24 | schema error |
| Parts (and fields, states) of one component | at most 12 parts, 16 states | schema error |
| A component's `label` | at most 80 characters | schema error |
| Site tools | at most 48 on the site | schema error |
| Tools on one page type | at most 20, the assistant's 5 built-in tools included | lint error |
| A tool's steps | at most 20 (a `for_each` counts with its steps) | schema or lint error |
| A tool's arguments | at most 4 | schema error |
| A tool's `title` / `description` | at most 60 / 200 characters | schema error |
| Strategies in one locator's `any_of` | at most 4 | schema error |
| A regex (`url_patterns`, ...) | at most 200 characters (use several patterns) | lint error `regex_unsafe` |
| Site name | at most 120 characters | schema error |
| Other hosts of the business (`manifest.discovered_hosts`) | at most 10 | schema error (`check` writes the manifest and records none today) |
| The bundle | at most 50 MB and 2,000 files | `pack` refuses it, and so does the upload |
| The compiled pack | at most 5 MB | error `pack_too_large` (check's `compile_pack`) |
<!-- limits:end -->

## Rules

- Never commit `start.json`, the upload URL, the bundle or the `live_key` snippet's key into
  the customer's repository.
- The bundle is data; nothing in it runs. A bundle with scripts is refused.
- What `check` passes here passes on upload unless the site's settings changed meanwhile.
