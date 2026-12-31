// P3: the UI components a rendered page offers, read-only, for `pages.py render URL --js
// inspect-components.js` (the result lands in a .json beside the page; `components.py
// inventory` turns it into components[] and reads; `workflows` drafts the tools).
//
// It only looks: no click, no focus, no scroll, no typing, no request, and it never reads what
// a field holds (a visitor's value is never read; option texts, labels, counts and the
// markup's own attributes are the site's words). Whether a toggle is checked or pressed is the
// page's own state and is read. For each candidate it reports the elements as plain
// descriptors (tag, id, name, type, role, aria-label, data-testid, a few data-* hooks, its
// words, visible or not); components.py builds the locators from them with sitekit's rules.
//
// Structure decides first (a form's submit and reset, aria-pressed / aria-checked,
// aria-expanded + aria-controls, details/summary, role=tab); the words in LEXICONS (English
// plus the page's declared language when there is a table for it) only rank what structure
// leaves open. What it reports (hints, never a limit): the visible listing grid and where a
// card's name is read, filter controls (checkboxes, radios, chips, dropdowns, link lists,
// price ranges), the sort, pagination, load more, an infinite-scroll end marker, active
// filters with clear, filter drawers and their openers (a role-less div or span the theme's
// script makes clickable counts as an opener), dialog triggers with their dialogs,
// tabs, sections a visitor opens, site-wide popups, every form (search box, coupon box,
// switchers, enquiry forms: controls and submits), and every other visible control that does
// not navigate (`actions`: its words, toggle state, the form it would submit, its paired undo
// control), and each hidden grid with the opener that shows it. Output caps keep the JSON
// small; they never limit which pages are read.
() => {
  const MAX_GROUPS = 60;
  const MAX_VALUES = 200;
  // The most of a panel's, tab's, slide's or dialog's words kept: a reveal's summary is cut from it.
  const TEXT_MAX = 400;
  const clean = (s, n = 160) => String(s ?? "").replace(/\s+/g, " ").trim().slice(0, n);
  const HIDDEN_CLASS = /(^|\s)(visually-hidden|sr-only|screen-reader-text)(\s|$)/;
  const shown = (el) => {
    if (!el || !el.getBoundingClientRect) return false;
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && cs.visibility !== "hidden" && cs.display !== "none";
  };
  // Words as a sighted visitor reads them: screen-reader-only copies left out.
  const words = (el, n = 160) => {
    if (!el) return "";
    let out = "";
    const walk = (node) => {
      if (node.nodeType === Node.TEXT_NODE) {
        out += " " + node.textContent;
        return;
      }
      if (node.nodeType !== Node.ELEMENT_NODE) return;
      const tag = node.tagName;
      if (["SCRIPT", "STYLE", "TEMPLATE", "NOSCRIPT", "INPUT", "TEXTAREA", "SELECT"].includes(tag)) return;
      if (HIDDEN_CLASS.test(node.getAttribute("class") || "")) return;
      for (const c of node.childNodes) walk(c);
    };
    walk(el);
    return clean(out, n);
  };
  const byIds = (ids) =>
    clean(String(ids || "").split(/\s+/).map((id) => (id ? words(document.getElementById(id)) : "")).join(" "));
  // A theme often writes one word twice for two widths ("Filter" for phone, "Filter" for
  // desktop, one of them hidden by CSS): read as once.
  const once = (s) => {
    const w = clean(s).split(" ");
    const h = w.length / 2;
    return w.length >= 2 && w.length % 2 === 0 && w.slice(0, h).join(" ").toLowerCase() === w.slice(h).join(" ").toLowerCase() ? w.slice(0, h).join(" ") : clean(s);
  };
  // What the visitor sees at this width (CSS-hidden copies left out), never a typed value.
  const seenText = (el) => once(clean((el && el.innerText) || ""));
  // A choice with no name of its own (Superzoo's weight radios: `<label for="attrValue">`
  // names nothing): the executor's choiceName (site-snippet src/executor/dom.ts), so the
  // values the kit records are the labels choose_option matches and the brain is offered.
  const choiceName = (el) => {
    const box = el.parentElement;
    if (el.tagName === "INPUT" && box && box.querySelectorAll("input").length < 2) {
      const lab = box.querySelector("label");
      const near = clean((lab && !lab.control ? lab : box).textContent);
      if (near && near.length <= 40) return near;
    }
    for (const a of el.attributes) if (/^data-(?:[\w-]*-)?(?:label|value)$/.test(a.name) && clean(a.value)) return clean(a.value);
    const v = clean(el.getAttribute("value"));
    return /^on$|[/:?=]/i.test(v) ? "" : v;
  };
  const labelOf = (el) => {
    const aria = el.getAttribute("aria-label");
    if (aria) return clean(aria);
    const by = byIds(el.getAttribute("aria-labelledby"));
    if (by) return by;
    if (el.id) {
      const lab = document.querySelector(`label[for="${CSS.escape(el.id)}"]`);
      if (lab) return words(lab);
    }
    const wrap = el.closest("label");
    if (wrap) return words(wrap);
    if (["INPUT", "SELECT", "TEXTAREA"].includes(el.tagName)) {
      const own = clean(el.getAttribute("title") || el.getAttribute("placeholder") || "");
      return own || (el.type === "radio" || el.type === "checkbox" ? choiceName(el) : "");
    }
    return once(words(el, 120));
  };
  // How many elements carry this exact attribute value: a hook must name ONE element (a
  // duplicated id, or a data-* value every section carries, finds nothing for sure).
  const countAttr = (name, value) => {
    try {
      return document.querySelectorAll(value === "" ? `[${name}]` : `[${name}="${CSS.escape(value)}"]`).length;
    } catch {
      return 0;
    }
  };
  const path = (href) => {
    try {
      const u = new URL(href, location.href);
      return u.origin === location.origin ? u.pathname + u.search : null;
    } catch {
      return null;
    }
  };
  // An element as components.py needs it to build a lint-safe locator.
  const desc = (el) => {
    if (!el) return null;
    const data = {};
    const uniqueData = [];
    // data-* hooks that name this element alone first, so they are the ones kept.
    const attrs = [...el.attributes].filter((a) => a.name.startsWith("data-") && a.name !== "data-testid" && a.value.length <= 60);
    const unique = new Set(attrs.filter((a) => countAttr(a.name, a.value) === 1).map((a) => a.name));
    for (const a of [...attrs.filter((x) => unique.has(x.name)), ...attrs.filter((x) => !unique.has(x.name))]) {
      if (Object.keys(data).length >= 4) break;
      data[a.name] = a.value;
      if (unique.has(a.name)) uniqueData.push(a.name);
    }
    const d = {
      tag: el.tagName.toLowerCase(),
      id: el.id || null,
      // false when another element has the same id (getElementById finds only the first).
      unique_id: el.id ? countAttr("id", el.id) === 1 : null,
      unique_data: uniqueData,
      name: el.getAttribute("name"),
      type: el.getAttribute("type"),
      role: el.getAttribute("role"),
      aria_label: el.getAttribute("aria-label"),
      testid: el.getAttribute("data-testid"),
      data,
      text: labelOf(el).slice(0, 120),
      visible: shown(el),
      // A toggle's own open state ("true" / "false"), so a tool opens a drawer only when shut.
      expanded: el.getAttribute("aria-expanded"),
    };
    if (el.tagName === "A") d.href = path(el.getAttribute("href") || "");
    // A role-less opener (a div or span the theme's script makes clickable): why it counts,
    // its words (an icon's title or alt when it has none), and the one element inside it
    // that carries those words (a click there reaches it), for a locator without a role.
    const signs = ROLELESS.get(el);
    if (signs) {
      d.roleless = signs;
      d.text = rolelessLabel(el).slice(0, 120);
      const inner = labelElOf(el, d.text);
      d.label_el = inner ? { tag: inner.tagName.toLowerCase(), text: d.text } : null;
    }
    return d;
  };
  // The words that RANK candidates (never decide them): English plus the page's declared
  // language when a table exists for it. Structure (a submit, a reset, aria-pressed,
  // aria-expanded, details/summary, role=tab) decides first.
  const LEXICONS = {
    en: { apply: "apply|show results|view results|see results|show \\d+|view \\d+|done|update results|filter", clear: "clear( all| filters)?|reset( all| filters)?|remove all", undo: "remove|un\\w+|hide|disable|turn off|stop|delete|exclude", panel: "filters?|filter and sort|filter & sort|filters and sort|refine|show filters", badge: "new|sale|sold out|bestseller|best seller|top rated|limited|exclusive|trending|hot|popular|\\d+% off|b\\d+g\\d+|buy \\d+ get \\d+" },
    es: { apply: "aplicar|ver resultados|filtrar", clear: "borrar( todo| filtros)?|limpiar( todo)?|restablecer", undo: "quitar|eliminar|ocultar|desactivar", panel: "filtros?|filtrar|refinar", badge: "nuevo|oferta|agotado|más vendido" },
    fr: { apply: "appliquer|voir les résultats|filtrer", clear: "effacer( tout)?|réinitialiser|tout supprimer", undo: "retirer|supprimer|masquer|désactiver", panel: "filtres?|filtrer|affiner", badge: "nouveau|promo|épuisé|meilleure vente" },
    de: { apply: "anwenden|ergebnisse anzeigen|filtern", clear: "zurücksetzen|alle löschen|filter löschen", undo: "entfernen|ausblenden|deaktivieren", panel: "filter|filtern|verfeinern", badge: "neu|sale|ausverkauft|bestseller" },
    hi: { apply: "लागू करें|परिणाम देखें|फ़िल्टर करें", clear: "साफ़ करें|सभी हटाएं|रीसेट", undo: "हटाएं|छिपाएं|बंद करें", panel: "फ़िल्टर", badge: "नया|सेल|बेस्टसेलर" },
  };
  const pageLang = String(document.documentElement.getAttribute("lang") || "en").toLowerCase().split("-")[0];
  const lexOf = (key) => [LEXICONS.en[key], LEXICONS[pageLang]?.[key]].filter(Boolean).join("|");
  const LEX = Object.fromEntries(["apply", "clear", "undo", "panel", "badge"].map((k) => [k, new RegExp(`^(?:${lexOf(k)})$`, "iu")]));
  const textMatch = (el, re) => re.test(labelOf(el)) || re.test(clean(el.getAttribute("title") || ""));
  const notOurs = (el) => !el.closest("#voqalize-site, [data-voqalize]");
  const inChrome = (el) => !!el.closest("header, footer, nav[aria-label*=main i], [role=banner], [role=contentinfo]");
  const FILTERISH = /filter|facet|refine|narrow/i;
  const hookText = (el) =>
    [el.id, el.getAttribute("class"), el.getAttribute("aria-label"), el.tagName, ...[...el.attributes].filter((a) => a.name.startsWith("data-")).map((a) => `${a.name} ${a.value}`)]
      .filter(Boolean)
      .join(" ");
  const filterArea = (el) => {
    for (let a = el; a && a !== document.body; a = a.parentElement) if (FILTERISH.test(hookText(a))) return a;
    return null;
  };
  const productForm = (el) => {
    const f = el.closest("form");
    if (!f) return null;
    const action = f.getAttribute("action") || "";
    if (/\/cart\/add|add-to-cart|add_to_cart/i.test(action)) return f;
    if (f.querySelector("[name=add], [name=add-to-cart], button[name=add]")) return f;
    return null;
  };

  // ── Role-less openers ───────────────────────────────────────────────────
  // A plain div / span / li with no control role that the theme's script makes clickable:
  // a click handler attribute, a tabindex, aria-expanded / aria-controls / aria-haspopup, a
  // data-toggle / data-target, or its own pointer cursor (not inherited from its parent).
  // Only a short-worded one that holds no link, button or field (a card or a link list is
  // never an opener); the outermost of a nested pair, unless only the inner one carries the
  // aria state. It joins the button candidates below (drawer openers, dialog triggers,
  // sections, actions, the opener of a hidden grid).
  const NATIVE = "a[href], button, input, select, textarea, summary, label, option, details, iframe, video, audio";
  const CONTROL_ROLE = /^(button|link|tab|menuitem\w*|switch|checkbox|radio|option|combobox|textbox|searchbox|slider|spinbutton|treeitem|gridcell)$/;
  const TOGGLE_ATTRS = ["data-toggle", "data-bs-toggle", "data-target", "data-bs-target"];
  const SEARCHISH = /search|find|buscar|recherche|suche|खोज/i;
  // The word "search" itself, without "find" (a store finder, a size finder).
  const SEARCH_WORD = /search|buscar|recherche|suche|खोज/i;
  const LABEL_TAGS = ["span", "li", "h1", "h2", "h3", "h4", "label", "a"];
  const firstLine = (s) => clean(String(s || "").split("\n").find((l) => l.trim()) || "");
  const rolelessLabel = (el) =>
    labelOf(el) || clean(el.getAttribute("title") || "") || clean(el.querySelector("img[alt]")?.getAttribute("alt") || "") || clean(el.querySelector("svg title")?.textContent || "");
  // The element (itself or inside it) whose first line is `text`, and the only one of its
  // tag on the page that says it: what a label_text locator finds.
  const labelElOf = (el, text) => {
    if (!text) return null;
    const same = (x) => firstLine(x.innerText || x.textContent).toLowerCase() === text.toLowerCase();
    for (const x of [el, ...el.querySelectorAll(LABEL_TAGS.join(","))]) {
      const tag = x.tagName.toLowerCase();
      if (!LABEL_TAGS.includes(tag) || !same(x)) continue;
      if ([...document.getElementsByTagName(tag)].filter(same).length === 1) return x;
    }
    return null;
  };
  const clickSigns = (el) => {
    const out = [];
    if (el.hasAttribute("onclick")) out.push("onclick");
    const ti = el.getAttribute("tabindex");
    if (ti !== null && ti.trim() !== "" && Number(ti) >= 0) out.push("tabindex");
    for (const a of ["aria-expanded", "aria-controls", "aria-haspopup"]) if (el.hasAttribute(a)) out.push(a.replace("-", "_"));
    if (TOGGLE_ATTRS.some((a) => el.hasAttribute(a))) out.push("data_toggle");
    if (getComputedStyle(el).cursor === "pointer" && !(el.parentElement && getComputedStyle(el.parentElement).cursor === "pointer")) out.push("pointer");
    return out;
  };
  const ROLELESS = new Map();
  {
    const found = [];
    for (const el of document.body.getElementsByTagName("*")) {
      if (el.matches(NATIVE) || el.closest("a[href], button, label, summary, svg")) continue;
      if (CONTROL_ROLE.test(String(el.getAttribute("role") || "").trim())) continue;
      if (["HTML", "BODY", "MAIN", "HEADER", "FOOTER", "NAV", "FORM", "UL", "OL", "TABLE", "SCRIPT", "STYLE", "IMG", "PICTURE", "SOURCE"].includes(el.tagName)) continue;
      if (!notOurs(el) || !shown(el)) continue;
      const signs = clickSigns(el);
      if (!signs.length) continue;
      if (el.querySelector("a[href], button, input:not([type=hidden]), select, textarea, [role=button], [role=link]")) continue;
      if (el.getElementsByTagName("*").length > 30) continue;
      const label = rolelessLabel(el);
      if (!label || label.length > 60) continue;
      found.push({ el, signs });
    }
    const aria = (s) => s.signs.some((x) => x.startsWith("aria_"));
    for (const f of found) {
      const outer = found.find((o) => o !== f && o.el.contains(f.el));
      const inner = found.find((o) => o !== f && f.el.contains(o.el));
      if (outer && !(aria(f) && !aria(outer))) continue;
      if (inner && aria(inner) && !aria(f)) continue;
      ROLELESS.set(f.el, f.signs);
    }
  }
  const rolelessEls = [...ROLELESS.keys()];
  // The element a control names as what it opens: aria-controls, a data-target, or a
  // same-page #id link.
  const targetOf = (el) => {
    for (const attr of ["aria-controls", "data-target", "data-bs-target"]) {
      const v = (el.getAttribute(attr) || "").trim();
      if (!v) continue;
      try {
        const t = document.getElementById(v.replace(/^#/, "")) || document.querySelector(v);
        if (t) return t;
      } catch {
        /* not an id or a selector */
      }
    }
    const h = el.tagName === "A" ? el.getAttribute("href") || "" : "";
    return /^#[\w-]+$/.test(h) ? document.getElementById(h.slice(1)) : null;
  };

  // ── The listing grid ────────────────────────────────────────────────────
  // Repeated PRODUCT CARDS: siblings of one tag, each with its own link and a price or an
  // image. A menu, a breadcrumb or a link list (nav, role=navigation / menu, "breadcrumb")
  // is never the grid, however many links it has.
  //
  // The grid is the one a visitor SEES (W8-D): a third-party search app may hide the theme's
  // whole <main> with an inline rule (visibility hidden, opacity 0, height 0 with overflow
  // hidden) and draw its own result cards elsewhere. A card counts only when it is drawn, by
  // the executor's visible() rules and the ones that hide it without a style of its own: no
  // ancestor with display none, visibility hidden / collapse (its own computed value), opacity
  // 0 on the grid or an ancestor covering it (a card fading in as it scrolls into view is
  // only waiting), a zero height or width that clips (overflow not visible), `hidden`,
  // `inert` or aria-hidden="true"; a closed <details> hides all but its summary; its own box
  // is not empty. A card below the fold or in content-visibility:auto counts (scrolling draws it).
  // A grid with fewer than two drawn cards is skipped and reported in `hidden_grids` (why);
  // among the rest the most drawn cards win, within the price / picture tiers.
  let grid = null;
  const hiddenGrids = [];
  // Why the card `el` of `grid` is not drawn, or "" when it is.
  const cardHidden = (el, gridEl) => {
    if (!el.isConnected) return "not on the page";
    const own = getComputedStyle(el);
    if (own.visibility === "hidden" || own.visibility === "collapse") {
      // Inherited: name the ancestor it comes from.
      let from = el;
      while (from.parentElement && from.parentElement !== document.documentElement && getComputedStyle(from.parentElement).visibility === own.visibility) from = from.parentElement;
      return `visibility ${own.visibility} on ${what(from)}`;
    }
    let covering = false; // at the grid or above it
    for (let a = el; a && a !== document.documentElement; a = a.parentElement) {
      covering ||= a === gridEl;
      const cs = getComputedStyle(a);
      if (cs.display === "none") return `display none on ${what(a)}`;
      if (a.hasAttribute("hidden")) return `the hidden attribute on ${what(a)}`;
      if (a.hasAttribute("inert")) return `inert ${what(a)}`;
      if (a.getAttribute("aria-hidden") === "true") return `aria-hidden on ${what(a)}`;
      if (covering && parseFloat(cs.opacity) === 0) return `opacity 0 on ${what(a)}`;
      if (a !== el && cs.display !== "contents" && /hidden|clip|scroll|auto/.test(`${cs.overflowX} ${cs.overflowY}`)) {
        const r = a.getBoundingClientRect();
        if (r.height === 0 || r.width === 0) return `${r.height === 0 ? "height" : "width"} 0 with overflow ${cs.overflowY} on ${what(a)}`;
      }
      const p = a.parentElement;
      if (p && p.tagName === "DETAILS" && !p.open && a !== [...p.children].find((c) => c.tagName === "SUMMARY")) return `inside a closed ${what(p)}`;
    }
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0 ? "" : "an empty box";
  };
  // An element in a few words for a note: its tag, id and test id (never a class).
  function what(el) {
    const tag = el.tagName.toLowerCase();
    const id = el.id ? `#${el.id}` : "";
    const tid = el.getAttribute("data-testid") ? `[data-testid=${el.getAttribute("data-testid")}]` : "";
    return `<${tag}${id}${tid}>`;
  }
  {
    const PRICE = /\p{Sc}\s?\d|\d[\d,.]*\s?\p{Sc}|\b(?:USD|EUR|GBP|CAD|AUD)\s?\d/u;
    const MENU = "nav, [role=navigation], [role=menu], [role=menubar], [role=tree], [aria-label*=breadcrumb i]";
    const priced = (k) => PRICE.test(String(k.textContent || "").slice(0, 2000));
    const pictured = (k) => !!k.querySelector("img, picture, [role=img]");
    const custom = [...document.body.getElementsByTagName("*")].filter((e) => e.tagName.includes("-"));
    let best = null;
    for (const el of [...document.querySelectorAll("ul, ol, div, section, [role=list]"), ...custom]) {
      if (!notOurs(el) || inChrome(el) || el.closest(MENU) || /breadcrumb/i.test(hookText(el))) continue;
      const kids = [...el.children];
      if (kids.length < 2) continue;
      const tag = kids[0].tagName;
      const linked = kids.filter((k) => k.tagName === tag && [...k.querySelectorAll("a[href]")].some((a) => path(a.getAttribute("href")) && !a.getAttribute("href").startsWith("#")));
      if (linked.length < 2 || linked.length < kids.length * 0.6) continue;
      const hrefs = linked.map((k) => path(k.querySelector("a[href]").getAttribute("href")));
      if (new Set(hrefs).size < linked.length * 0.8) continue;
      // A price on most cards is the strongest sign (a row of category tiles has pictures
      // and links but no prices), then a picture on most.
      const withPrice = linked.filter(priced).length >= linked.length * 0.6;
      const cards = withPrice || linked.filter(pictured).length >= linked.length * 0.6;
      if (!cards && linked.length < 3) continue;
      const hookBonus = /product|grid|result|item|listing|collection/i.test(hookText(el)) ? 100 : 0;
      const tier = withPrice ? 400 : cards ? 200 : 0;
      const drawn = linked.filter((k) => !cardHidden(k, el));
      if (drawn.length < 2) {
        // Hidden from the visitor (W8-D): skipped, and said why.
        const why = cardHidden(linked.find((k) => cardHidden(k, el)) ?? linked[0], el);
        hiddenGrids.push({ el, root: desc(el), cards: linked.length, drawn: drawn.length, why, score: linked.length + tier + hookBonus });
        continue;
      }
      const score = drawn.length + tier + hookBonus;
      if (!best || score > best.score) best = { el, tag, linked, hrefs, score, cards, drawn: drawn.length };
    }
    if (best) {
      // A hook every card carries (data-testid="product-card-123", data-product-id): the
      // attribute and the prefix its values share, so the card is found without the grid.
      let cardHook = null;
      const first = best.linked[0];
      for (const a of [...first.attributes].filter((x) => x.name === "data-testid" || x.name.startsWith("data-"))) {
        const values = best.linked.map((k) => k.getAttribute(a.name));
        if (values.some((v) => v === null)) continue;
        let prefix = values[0];
        for (const v of values) while (prefix && !v.startsWith(prefix)) prefix = prefix.slice(0, -1);
        prefix = prefix.replace(/\d+$/, ""); // "product-card-10" of 101 and 102: the words only
        if (!/product|card|item/i.test(a.name + " " + prefix)) continue;
        if (cardHook && a.name !== "data-testid") continue; // the first one, a test id before it
        cardHook = { name: a.name, prefix: prefix.length >= 3 && !/\d/.test(prefix) ? prefix : "" };
      }
      // Where a card's NAME is read (F3): never a badge or a label drawn on the card
      // ("Bestseller", "B1G1", "Sale"), but its heading, else the attribute of its title link,
      // else its picture's alt text. Each choice must hold on most cards.
      const isBadge = (el) => {
        const t = words(el, 60);
        return !t || LEX.badge.test(t) || /badge|label|tag|ribbon|sticker|flag/i.test(hookText(el)) || (t.length <= 12 && t === t.toUpperCase() && /[A-Z]/.test(t));
      };
      const most = (fn) => best.linked.filter((k) => fn(k)).length >= best.linked.length * 0.6;
      // The card's TITLE among its headings: never a collection, brand or category line
      // drawn beside it. First the heading the link's title / aria-label or the picture's
      // alt names, then the one inside the card's link, then one hooked as a title or name,
      // then the longest.
      const SIDE_LINE = /brand|vendor|collection|categor|series|eyebrow|kicker|subtitle|sub-title|overline|tagline/i;
      const headsOf = (k) => [...k.querySelectorAll("h1, h2, h3, h4, h5, h6, [role=heading]")].filter((h) => shown(h) && !isBadge(h));
      const headingOf = (k) => {
        const hs = headsOf(k);
        if (hs.length <= 1) return hs[0];
        const named = [...k.querySelectorAll("a[href][title], a[href][aria-label], img[alt]")]
          .map((e) => clean(e.getAttribute("title") || e.getAttribute("aria-label") || e.getAttribute("alt")).toLowerCase())
          .filter(Boolean);
        const score = (h) => {
          const t = words(h, 160).toLowerCase();
          const hook = hookText(h);
          return (named.some((n) => n.includes(t) && t.length * 2 >= n.length) ? 8 : 0) +
            (h.closest("a[href]") && k.contains(h.closest("a[href]")) ? 4 : 0) +
            (SIDE_LINE.test(hook) ? -6 : /title|name/i.test(hook) ? 2 : 0) +
            Math.min(t.length, 80) / 100;
        };
        return hs.reduce((a, b) => (score(b) > score(a) ? b : a));
      };
      // A css_stable (tags and attributes, no class) that finds exactly that title on the card.
      const titleCss = (h) => {
        const tag = /^h[1-6]$/i.test(h.tagName) ? h.tagName.toLowerCase() : "[role=heading]";
        const out = [tag];
        for (const a of [...h.attributes].filter((x) => x.name.startsWith("data-") && !SIDE_LINE.test(x.name))) {
          out.push(/^[a-z_-]{1,30}$/i.test(a.value) ? `${tag}[${a.name}="${a.value}"]` : `${tag}[${a.name}]`);
        }
        out.push(`a[href] ${tag}`);
        return out;
      };
      const heads = best.linked.map(headingOf);
      let cardName = null;
      if (most((k) => headingOf(k))) {
        const h0 = heads.find(Boolean);
        const tag = h0.tagName.toLowerCase();
        const only = (k, css) => {
          const hits = [...k.querySelectorAll(css)].filter(shown);
          return hits.length === 1 && hits[0] === headingOf(k);
        };
        const css = titleCss(h0).find((c) => most((k) => only(k, c))) ?? null;
        cardName = css
          ? { from: "text", css, tag: /^h[1-6]$/.test(tag) ? tag : null, role_heading: !/^h[1-6]$/.test(tag) }
          : null;
      }
      if (!cardName && most((k) => [...k.querySelectorAll("a[href][title], a[href][aria-label]")].some((a) => !isBadge(a) && (a.getAttribute("title") || a.getAttribute("aria-label"))))) {
        const attr = best.linked[0].querySelector("a[href][title]") ? "title" : "aria-label";
        cardName = { from: "attr", attr };
      } else if (!cardName && most((k) => k.querySelector("img[alt]") && k.querySelector("img[alt]").getAttribute("alt").trim())) {
        cardName = { from: "alt" };
      }
      // No hook on the grid nor on its cards (a plain <ul> of <li> cards): a structural
      // locator inside the page's one main landmark, `<grid tag> > <card tag>` (with its
      // parent's tag when that alone is ambiguous), kept only when it finds exactly the
      // grid's own cards there. Tags, a role and `>` only: what css_stable allows.
      const structural = (() => {
        const lm = best.el.closest("main, [role=main]");
        if (!lm) return null;
        const lmCss = lm.tagName === "MAIN" ? "main" : "[role='main']";
        if (document.querySelectorAll(lmCss === "main" ? "main" : "[role=main]").length !== 1) return null;
        const TAG = /^[a-z][a-z0-9-]*$/;
        const card = best.tag.toLowerCase();
        const g = best.el.tagName.toLowerCase();
        if (!TAG.test(card) || !TAG.test(g)) return null;
        const own = [...best.el.children].filter((k) => k.tagName === best.tag);
        const up = best.el.parentElement;
        const upTag = up && up !== lm ? up.tagName.toLowerCase() : "";
        const options = [
          `${g} > ${card}`,
          ...(best.el.getAttribute("role") === "list" ? [`${g}[role='list'] > ${card}`] : []),
          ...(TAG.test(upTag) ? [`${upTag} > ${g} > ${card}`] : []),
        ];
        for (const css of options) {
          const hits = [...lm.querySelectorAll(css)];
          if (hits.length === own.length && hits.every((h) => h.parentElement === best.el)) return { landmark: lmCss, rows: css };
        }
        return null;
      })();
      grid = {
        name: cardName,
        structural,
        root: desc(best.el),
        card_tag: best.tag.toLowerCase(),
        card_hook: cardHook,
        // A custom element's tag names the grid on its own (when it is the only one).
        root_tag_unique: best.el.tagName.includes("-") && document.getElementsByTagName(best.el.tagName).length === 1,
        product_cards: best.cards,
        cards: best.linked.length,
        visible_cards: best.drawn,
        sample: best.hrefs.slice(0, 12),
      };
    }
  }
  // The opener that shows a hidden grid, and how it is tied to it (null when nothing is):
  // - "controls": a visible control whose aria-controls / data-target / #id link names the
  //   grid or a box holding it (a tab names its tabpanel; a panel's aria-labelledby names
  //   its tab);
  // - "details": the summary of the closed <details> holding it;
  // - "near": the last visible opener before the box that hides it (the outermost hidden
  //   one), inside the same section a few levels up: a role-less opener, an aria-expanded
  //   toggle, a tab or a plain type=button button; never in the header or footer, a form
  //   or a link.
  const OPENER_SEL = "button, [role=button], [role=tab], summary, a[href^='#']";
  const openerOfHidden = (gridEl) => {
    const ups = [];
    for (let a = gridEl; a && a !== document.body; a = a.parentElement) ups.push(a);
    const visible = (c) => notOurs(c) && shown(c);
    for (const c of [...document.querySelectorAll(OPENER_SEL), ...rolelessEls]) {
      if (!visible(c) || gridEl.contains(c)) continue;
      const t = targetOf(c);
      if (t && ups.includes(t)) return { opener: c, how: "controls" };
    }
    for (const a of ups) {
      const by = a.getAttribute("role") === "tabpanel" && document.getElementById(String(a.getAttribute("aria-labelledby") || "").split(/\s+/)[0]);
      if (by && visible(by)) return { opener: by, how: "controls" };
      if (a.tagName === "DETAILS" && !a.open) {
        const sum = a.querySelector(":scope > summary");
        if (sum && visible(sum)) return { opener: sum, how: "details" };
      }
    }
    let hid = gridEl;
    while (hid.parentElement && hid.parentElement !== document.body && !shown(hid.parentElement)) hid = hid.parentElement;
    const openerish = (c) =>
      ROLELESS.has(c) || c.hasAttribute("aria-expanded") || c.getAttribute("role") === "tab" || (c.tagName === "BUTTON" && (c.getAttribute("type") || "").toLowerCase() === "button");
    for (let box = hid.parentElement, up = 0; box && box !== document.body && up < 3; box = box.parentElement, up++) {
      const before = [...box.querySelectorAll(OPENER_SEL), ...rolelessEls.filter((r) => box.contains(r))].filter(
        (c) => visible(c) && !hid.contains(c) && openerish(c) && !inChrome(c) && !c.closest("form") && c.compareDocumentPosition(hid) & Node.DOCUMENT_POSITION_FOLLOWING,
      );
      const last = before.sort((x, y) => (x.compareDocumentPosition(y) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1)).at(-1);
      if (last) return { opener: last, how: "near" };
    }
    return null;
  };
  // The hidden grids, once each (an element and the wrapper holding only it are one grid):
  // the outermost of a nested pair, the best-scored first, a few at most; each with the
  // opener that shows it (a grid only a search app hides has none).
  const gridOpeners = []; // claimed below: the grid's section, never an action of its own
  const hidden_grids = hiddenGrids
    .filter((h) => !hiddenGrids.some((o) => o !== h && o.el.contains(h.el) && o.cards === h.cards))
    .sort((a, b) => b.score - a.score)
    .slice(0, 5)
    .map(({ el, root, cards, drawn, why }) => {
      const found = openerOfHidden(el);
      if (found) gridOpeners.push(found.opener);
      const label = found ? (ROLELESS.has(found.opener) ? rolelessLabel(found.opener) : labelOf(found.opener)) : "";
      return { root, cards, visible_cards: drawn, why, opener: found ? { ...desc(found.opener), text: label } : null, opener_how: found ? found.how : null };
    });

  // ── Filter controls ─────────────────────────────────────────────────────
  const GROUP = "details, fieldset, [role=group], [role=radiogroup], li.filter, [data-facet], [data-filter]";
  // The facet GROUP: the box holding every option of one control (never one option's own
  // input or label): its details / fieldset / role=group when that holds them all, else the
  // smallest element that does. `members` are this instance's options (one form).
  const groupBox = (el, members = [el]) => {
    const sem = el.closest(GROUP);
    if (sem && members.every((m) => sem.contains(m))) return sem;
    let a = el.parentElement;
    while (a && a !== document.body && !members.every((m) => a.contains(m))) a = a.parentElement;
    if (a && (a.tagName === "LABEL" || a.tagName === "LI") && members.length === 1) a = a.parentElement;
    return a || el.parentElement;
  };
  // The group's heading as the visitor sees it, when the box itself says nothing: a heading
  // or legend just before it, or a tab in the same form tied to it by one data-* value (a
  // sidebar of filter names, each showing its own list of options).
  const headingNear = (box) => {
    const form = box.closest("form") || document.body;
    for (let a = box, up = 0; a && a !== form && up < 4; a = a.parentElement, up++) {
      for (let s = a.previousElementSibling, n = 0; s && n < 3; s = s.previousElementSibling, n++) {
        if (s.matches("h1, h2, h3, h4, h5, h6, [role=heading], legend") && words(s, 60)) return words(s, 60);
        if (s.querySelector("input, select, textarea")) break;
      }
      for (const at of [...a.attributes].filter((x) => x.name.startsWith("data-") && x.value && x.value.length <= 40)) {
        let tabs = [];
        try {
          tabs = [...form.querySelectorAll(`[${at.name}="${CSS.escape(at.value)}"]`)].filter((t) => t !== a && !a.contains(t) && !t.contains(a) && t.matches("button, a, [role=tab], [role=button], li"));
        } catch {
          tabs = [];
        }
        const w = tabs.length === 1 ? words(tabs[0], 60) : "";
        if (w && w.split(" ").length <= 5) return w;
      }
    }
    return "";
  };
  const groupLabel = (el, members = [el]) => {
    const box = el.closest("details, fieldset, [role=group], [role=radiogroup], [data-facet], [data-filter]");
    if (box && members.every((m) => box.contains(m))) {
      if (box.tagName === "DETAILS") {
        const s = box.querySelector(":scope > summary");
        if (s) return { label: once(words(s)), expand: desc(s), box };
      }
      if (box.tagName === "FIELDSET") {
        const lg = box.querySelector(":scope > legend");
        if (lg) return { label: clean(lg.textContent), expand: null, box };
      }
      const own = box.getAttribute("aria-label") || byIds(box.getAttribute("aria-labelledby"));
      if (own) return { label: clean(own), expand: null, box };
      const h = box.querySelector("h2, h3, h4, legend, summary");
      if (h) return { label: once(words(h)), expand: h.tagName === "SUMMARY" ? desc(h) : null, box };
    }
    // A details/summary further up (Dawn draws its facets this way).
    const det = el.closest("details");
    if (det && members.every((m) => det.contains(m))) {
      const s = det.querySelector(":scope > summary");
      if (s) return { label: once(words(s)), expand: desc(s), box: det };
    }
    const g = groupBox(el, members);
    const own = g.getAttribute("aria-label") || byIds(g.getAttribute("aria-labelledby"));
    return { label: own ? clean(own) : headingNear(g), expand: null, box: g };
  };
  // The options of one control in one instance (its form, else the page): a theme often
  // draws a facet twice (a phone drawer and a desktop bar); each copy is one instance.
  const instanceOf = (el, name) => {
    const scope = el.closest("form") || document;
    return [...scope.querySelectorAll(`input[name="${CSS.escape(name)}"]`)].slice(0, MAX_VALUES);
  };
  const shownToggle = (i) => shown(i) || (i.labels && [...i.labels].some(shown)) || shown(i.closest("label"));
  // Structure first: a form's own submit is its Apply and its reset (or a link back to the
  // same path with no query) its Clear, in any language. The lexicon only ranks what the
  // structure leaves open (a drawer's plain button, a script-driven "clear").
  const submitIn = (root) =>
    [...root.querySelectorAll("button, input[type=submit]")].find(
      (b) => b.closest("form") && (b.tagName === "INPUT" || (b.getAttribute("type") || "submit").toLowerCase() === "submit") && !productForm(b),
    ) || null;
  const resetIn = (root) =>
    [...root.querySelectorAll("button[type=reset], input[type=reset]")][0] ||
    [...root.querySelectorAll("a[href]")].find((a) => {
      const p = path(a.getAttribute("href") || "");
      return p !== null && p.split("?")[0] === location.pathname && !p.includes("?") && location.search;
    }) ||
    null;
  const applyNear = (root) => {
    if (!root) return null;
    const ranked = [...root.querySelectorAll("button, input[type=submit], [role=button]")].find((b) => LEX.apply.test(labelOf(b) || b.getAttribute("value") || ""));
    return submitIn(root) || ranked || null;
  };
  const clearNear = (root) => {
    if (!root) return null;
    return resetIn(root) || [...root.querySelectorAll("a[href], button, [role=button]")].find((b) => LEX.clear.test(labelOf(b))) || null;
  };
  const formInfo = (el) => {
    const f = el.closest("form");
    // The filter area AROUND the control (an option's own id "Filter-size-8" is no area).
    const area = filterArea(el.parentElement);
    const scope = f || area;
    const apply = applyNear(scope);
    return {
      form: f ? desc(f) : null,
      method: f ? (f.getAttribute("method") || "get").toLowerCase() : null,
      area: area ? desc(area) : null,
      apply: apply ? desc(apply) : null,
      clear: clearNear(scope) ? desc(clearNear(scope)) : null,
      // A wrapper that is a custom element or an inline change handler: the page applies on change.
      autosubmit: !!(f && (f.getAttribute("onchange") || (f.parentElement && f.parentElement.tagName.includes("-")))),
    };
  };
  // Elements a component above already owns: never an action candidate of their own.
  const claimed = [...gridOpeners];
  const facets = [];
  const facetEls = [];
  const seenNames = new Set();
  const sortNames = new Set();
  // A sort control: its input name, its own or its group's words ("Sort by", "Order by"),
  // or option words that read as orderings ("Price, low to high", "Newest", "Best selling").
  const SORT_NAME = /^(sort_by|sort-by|sortby|orderby|order_by|order-by|sort|order|sort_order)$/i;
  const SORT_WORDS = /^\s*(sort|order)( by| order)?\b/i;
  const ORDERING = /\b(low to high|high to low|lowest|highest|ascending|descending|newest|oldest|new to old|old to new|latest|best[- ]?sell(ing|ers?)|featured|alphabetical(ly)?|a ?[-–] ?z|z ?[-–] ?a|relevance|most popular|popularity|top rated|recommended)\b/i;
  const readsAsOrders = (labels) => {
    const words = labels.filter(Boolean);
    return words.length >= 2 && words.filter((w) => ORDERING.test(w)).length * 2 >= words.length;
  };
  const isSort = (el) => SORT_NAME.test(el.getAttribute("name") || "") || /sort/i.test(labelOf(el));
  const sorts = [];
  const sortEls = [];
  for (const first of document.querySelectorAll("input[type=checkbox], input[type=radio]")) {
    if (facets.length >= MAX_GROUPS || !notOurs(first)) continue;
    const name = first.getAttribute("name");
    if (!name || seenNames.has(name) || productForm(first) || inChrome(first)) continue;
    // The copy the visitor sees at this width (a desktop bar and a phone drawer may both
    // carry it): its options, its group, its form; the label from any copy that has one.
    const copies = [...document.querySelectorAll(`input[name="${CSS.escape(name)}"]`)].filter((i) => notOurs(i) && !productForm(i));
    const el = copies.find(shownToggle) || first;
    const all = instanceOf(el, name);
    let g = groupLabel(el, all);
    if (!g.label) {
      for (const other of copies.filter((c) => !all.includes(c))) {
        const lab = groupLabel(other, instanceOf(other, name)).label;
        if (lab) {
          g = { ...g, label: lab };
          break;
        }
      }
    }
    // Sort radios (often inside the filter drawer): the sort, never a filter.
    if (el.type === "radio" && (SORT_NAME.test(name) || SORT_WORDS.test(g.label) || readsAsOrders(all.map(labelOf)))) {
      seenNames.add(name);
      sortNames.add(name);
      const f = el.closest("form");
      sortEls.push(el);
      sorts.push({
        kind: "radios",
        name,
        control: desc(el),
        label: g.label,
        box: desc(g.box),
        expand: g.expand,
        options: all.map((i) => ({ label: labelOf(i), value: i.getAttribute("value") || "", selected: i.checked })),
        visible: all.some(shown) || shown(g.box),
        method: f ? (f.getAttribute("method") || "get").toLowerCase() : null,
        ...formInfo(el),
      });
      continue;
    }
    if (!filterArea(el) && !/^filter|^pa_|^min_|^max_/i.test(name)) continue;
    seenNames.add(name);
    facetEls.push(el);
    facets.push({
      kind: el.type === "radio" ? "radio" : "checkbox",
      name,
      label: g.label,
      box: desc(g.box),
      expand: g.expand,
      // One value once (a copy of the same option elsewhere in this instance is dropped).
      values: all
        .map((i) => ({ label: labelOf(i), value: i.getAttribute("value") || "", checked: i.checked, disabled: i.disabled }))
        .filter((v, i, xs) => xs.findIndex((x) => x.label === v.label && String(x.value) === String(v.value)) === i),
      visible: all.some(shown) || shown(g.box),
      ...formInfo(el),
    });
  }
  for (const el of document.querySelectorAll("select")) {
    if (facets.length >= MAX_GROUPS || !notOurs(el) || productForm(el) || inChrome(el) || isSort(el)) continue;
    if (readsAsOrders([...el.options].map((o) => clean(o.textContent)))) continue; // the sort, below
    const name = el.getAttribute("name");
    if (!name || seenNames.has(name)) continue;
    if (!filterArea(el) && !/^filter|^pa_/i.test(name)) continue;
    seenNames.add(name);
    const g = groupLabel(el);
    facetEls.push(el);
    facets.push({
      kind: "select",
      name,
      label: g.label || labelOf(el),
      box: desc(g.box),
      control: desc(el),
      expand: g.expand,
      values: [...el.options].slice(0, MAX_VALUES).map((o) => ({ label: clean(o.textContent), value: o.getAttribute("value") ?? "", checked: o.selected, disabled: o.disabled })),
      visible: shown(el),
      ...formInfo(el),
    });
  }
  // Chips: a group of toggle buttons (aria-pressed / aria-checked) in a filter area.
  for (const box of document.querySelectorAll("[role=group], [role=toolbar], ul, div")) {
    if (facets.length >= MAX_GROUPS || !notOurs(box) || !filterArea(box)) continue;
    const kids = [...box.querySelectorAll(":scope > button[aria-pressed], :scope > [role=button][aria-pressed], :scope > li > button[aria-pressed], :scope > [role=checkbox]")];
    if (kids.length < 2) continue;
    if (facets.some((f) => f.kind === "chips" && f.boxEl && (f.boxEl.contains(box) || box.contains(f.boxEl)))) continue;
    const g = groupLabel(kids[0]);
    facetEls.push(box);
    facets.push({
      kind: "chips",
      name: null,
      label: g.label || clean(box.getAttribute("aria-label") || ""),
      box: desc(box),
      boxEl: box,
      expand: g.expand,
      values: kids.slice(0, MAX_VALUES).map((b) => ({ label: labelOf(b), value: b.getAttribute("value") || b.getAttribute("data-value") || "", checked: b.getAttribute("aria-pressed") === "true" || b.getAttribute("aria-checked") === "true", disabled: b.disabled === true || b.getAttribute("aria-disabled") === "true" })),
      visible: kids.some(shown),
      ...formInfo(box),
    });
  }
  // Link lists: a filter area whose links each set one filter parameter (layered navigation).
  const linkGroups = new Map();
  for (const a of document.querySelectorAll("a[href]")) {
    if (!notOurs(a) || !filterArea(a) || inChrome(a)) continue;
    const p = path(a.getAttribute("href") || "");
    if (!p) continue;
    const q = new URL(p, location.href).searchParams;
    const params = [...q.keys()].filter((k) => /^filter|^pa_|^rating_filter$|^stock_status$/i.test(k));
    if (params.length !== 1) continue;
    const box = a.closest("ul, ol, [role=list], div");
    if (!box) continue;
    const key = params[0];
    if (!linkGroups.has(key)) linkGroups.set(key, { box, links: [] });
    linkGroups.get(key).links.push(a);
  }
  for (const [param, { box, links }] of linkGroups) {
    if (facets.length >= MAX_GROUPS || seenNames.has(param)) continue;
    const g = groupLabel(box);
    facetEls.push(box);
    facets.push({
      kind: "links",
      name: param,
      label: g.label,
      box: desc(g.box || box),
      expand: g.expand,
      values: links.slice(0, MAX_VALUES).map((a) => {
        const v = new URL(path(a.getAttribute("href")), location.href).searchParams.get(param) || "";
        const chosen = !!a.closest(".chosen, [aria-current], [aria-pressed=true]");
        return { label: words(a, 120), value: v, checked: chosen, disabled: false, link: desc(a) };
      }),
      visible: links.some(shown),
      ...formInfo(box),
    });
  }
  for (const f of facets) delete f.boxEl;
  // Facets in the order the page shows them (the inputs above were read by kind).
  const before = (a, b) => (a === b ? 0 : a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1);
  {
    const order = facets.map((f, i) => i).sort((i, j) => before(facetEls[i], facetEls[j]));
    const fs = order.map((i) => facets[i]);
    const es = order.map((i) => facetEls[i]);
    facets.splice(0, facets.length, ...fs);
    facetEls.splice(0, facetEls.length, ...es);
  }

  // Price (or any number) ranges: a min and a max number input side by side.
  const ranges = [];
  const rangeEls = [];
  const numbers = [...document.querySelectorAll("input[type=number], input[inputmode=numeric], input[inputmode=decimal]")].filter((i) => notOurs(i) && !productForm(i) && filterArea(i) && i.getAttribute("name"));
  const used = new Set();
  for (const a of numbers) {
    if (used.has(a)) continue;
    const name = a.getAttribute("name") || "";
    if (!/gte|min|from|low/i.test(name + " " + labelOf(a))) continue;
    const box = groupLabel(a).box;
    const b = numbers.find((x) => x !== a && !used.has(x) && (box?.contains(x) || x.closest("form") === a.closest("form")) && /lte|max|to|high/i.test((x.getAttribute("name") || "") + " " + labelOf(x)));
    if (!b) continue;
    used.add(a);
    used.add(b);
    const num = (v) => (v === null || v === "" || Number.isNaN(Number(v)) ? null : Number(v));
    const g = groupLabel(a);
    rangeEls.push(a);
    ranges.push({
      label: g.label,
      box: desc(g.box),
      min_input: desc(a),
      max_input: desc(b),
      // Its own summary, and the min field's <label>: drawn only while the range is shown
      // (a theme may keep a facet's panel hidden after a silent open, until its summary is
      // clicked), so a tool clicks the summary only when that label is not drawn.
      expand: g.expand,
      min_label: (a.labels && a.labels[0] && words(a.labels[0], 40) ? desc(a.labels[0]) : null),
      min: num(a.getAttribute("min")) ?? num(b.getAttribute("min")),
      max: num(b.getAttribute("max")) ?? num(a.getAttribute("max")),
      unit_text: clean((a.parentElement && a.parentElement.querySelector("span")?.textContent) || "", 8),
      visible: shown(a) || shown(b),
      ...formInfo(a),
    });
  }

  // ── Sort ────────────────────────────────────────────────────────────────
  for (const el of document.querySelectorAll("select")) {
    if (!notOurs(el) || productForm(el) || !(isSort(el) || readsAsOrders([...el.options].map((o) => clean(o.textContent))))) continue;
    // A sort select beside sort radios of the same name (a desktop bar and a drawer) is
    // read too; a name a filter already uses is not.
    const sname = el.getAttribute("name") || "";
    if (seenNames.has(sname) && !sortNames.has(sname)) continue;
    sortEls.push(el);
    sorts.push({
      kind: "select",
      control: desc(el),
      label: labelOf(el),
      box: desc(el.closest("[data-testid], [id], [aria-label]") || el.parentElement),
      options: [...el.options].slice(0, MAX_VALUES).map((o) => ({ label: clean(o.textContent), value: o.getAttribute("value") ?? "", selected: o.selected })),
      visible: shown(el),
      method: el.closest("form") ? (el.closest("form").getAttribute("method") || "get").toLowerCase() : null,
    });
  }
  for (const box of document.querySelectorAll("[role=listbox], [role=radiogroup], [role=menu]")) {
    if (!notOurs(box) || !/sort/i.test(labelOf(box) + " " + hookText(box))) continue;
    if (sortEls.some((e) => box.contains(e))) continue; // its radios were read above
    const opts = [...box.querySelectorAll("[role=option], [role=radio], [role=menuitemradio]")];
    if (opts.length < 2) continue;
    sortEls.push(box);
    sorts.push({
      kind: "buttons",
      control: desc(box),
      label: labelOf(box),
      box: desc(box),
      options: opts.slice(0, MAX_VALUES).map((o) => ({ label: labelOf(o), value: o.getAttribute("data-value") || o.getAttribute("value") || "", selected: o.getAttribute("aria-selected") === "true" || o.getAttribute("aria-checked") === "true" })),
      visible: shown(box),
      method: null,
    });
  }

  // The sort the visitor sees at this width first (a sort bar and the drawer's radios share a
  // name; the inventory keeps the first one per name).
  {
    const order = sorts.map((x, i) => i).sort((i, j) => Number(!!sorts[j].visible) - Number(!!sorts[i].visible) || i - j);
    const ss = order.map((i) => sorts[i]);
    const es = order.map((i) => sortEls[i]);
    sorts.splice(0, sorts.length, ...ss);
    sortEls.splice(0, sortEls.length, ...es);
  }

  // ── Pagination ──────────────────────────────────────────────────────────
  const pagination = [];
  {
    const NEXT = /^(next( page)?|›|»|→|>)$/i;
    const PREV = /^(prev(ious)?( page)?|‹|«|←|<)$/i;
    const navs = new Set(document.querySelectorAll("nav[aria-label*=pag i], [role=navigation][aria-label*=pag i], ul.pagination, nav.pagination, .pagination, [data-pagination]"));
    for (const a of document.querySelectorAll("a[rel=next], link[rel=next]")) {
      if (a.tagName === "A") navs.add(a.closest("nav, ul, ol, div") || a.parentElement);
    }
    for (const root of navs) {
      if (!root || !notOurs(root) || [...navs].some((o) => o !== root && o && o.contains(root))) continue;
      const clickables = [...root.querySelectorAll("a[href], button, [role=button], [role=link]")];
      const next = clickables.find((c) => c.getAttribute("rel") === "next" || textMatch(c, NEXT) || /next/i.test(c.getAttribute("aria-label") || ""));
      const prev = clickables.find((c) => c.getAttribute("rel") === "prev" || textMatch(c, PREV) || /prev/i.test(c.getAttribute("aria-label") || ""));
      const numbered = clickables.filter((c) => /^\d{1,4}$/.test(words(c)));
      const current = root.querySelector("[aria-current=page], [aria-current=true]") || [...root.querySelectorAll("span, li, strong, em")].find((s) => /^\d{1,4}$/.test(words(s)) && !s.closest("a, button"));
      const pages = [...new Set([...numbered, ...(current ? [current] : [])].map((c) => Number(words(c))).filter((n) => n > 0))].sort((x, y) => x - y);
      if (!next && !prev && pages.length < 2) continue;
      // How a page link is NAMED for assistive tech ("Page 2" where the link shows "2"): the
      // pattern, the number as {n}, when every numbered link follows it.
      const named = numbered.map((c) => ({ n: words(c), name: clean(c.getAttribute("aria-label") || "") || words(c) }));
      const patterns = new Set(named.map(({ n, name }) => (name.includes(n) ? name.replace(n, "{n}") : null)));
      const namePattern = patterns.size === 1 && !patterns.has(null) ? [...patterns][0] : null;
      // A page link that changes the PATH (/shop/page/2/) loads another URL of the listing.
      const pathOf = (c) => {
        const h = c && c.tagName === "A" ? path(c.getAttribute("href") || "") : null;
        return h ? h.split("?")[0] : null;
      };
      const paths = [next, ...numbered].map(pathOf).filter(Boolean);
      claimed.push(root);
      pagination.push({
        name_pattern: namePattern,
        path_based: paths.some((p) => p !== location.pathname),
        root: desc(root),
        next: next ? desc(next) : null,
        prev: prev ? desc(prev) : null,
        numbered: numbered.length > 0,
        numbered_role: numbered.length ? (numbered[0].tagName === "A" ? "link" : "button") : null,
        pages,
        current: current ? desc(current) : null,
        current_label: current ? words(current) : null,
        visible: shown(root),
      });
    }
  }

  // ── Load more and infinite scroll ───────────────────────────────────────
  const loadMore = [];
  for (const b of document.querySelectorAll("button, a[href], [role=button]")) {
    if (!notOurs(b) || inChrome(b)) continue;
    if (!/^(load|show|view|see) more( (products|items|results))?$/i.test(labelOf(b))) continue;
    claimed.push(b);
    loadMore.push({ button: desc(b), box: desc(b.closest("[data-testid], [id], [aria-label]") || b.parentElement), visible: shown(b) });
  }
  const infinite = [];
  for (const el of document.querySelectorAll("[data-infinite], [data-infinite-scroll], [data-sentinel], [data-grid-end], [id*=sentinel i], [id*=infinite i], [data-testid*=sentinel i], [data-testid*=grid-end i], [data-testid*=infinite i]")) {
    if (!notOurs(el)) continue;
    infinite.push({ marker: desc(el) });
  }

  // ── Active filters, filter panels ───────────────────────────────────────
  const active = [];
  for (const box of document.querySelectorAll("[aria-label], [role=region], [role=list], ul, div")) {
    if (!notOurs(box)) continue;
    const own = clean(box.getAttribute("aria-label") || byIds(box.getAttribute("aria-labelledby")) || "");
    if (!/^(active|applied|selected|current) filters?$|^filtered by$|^your selections?$/i.test(own)) continue;
    if (active.some((x) => x.el.contains(box))) continue;
    const chips = [...box.querySelectorAll("a[href], button, [role=button]")].filter((c) => !/^(clear|reset|remove all)/i.test(labelOf(c)));
    const clear = clearNear(box) || clearNear(box.parentElement);
    active.push({ el: box, root: desc(box), label: own, chips: chips.slice(0, 40).map((c) => labelOf(c)), clear: clear ? desc(clear) : null, visible: shown(box) });
  }
  for (const a of active) delete a.el;
  // One entry per drawer: every button that opens it (a desktop "Filter and sort" and a
  // phone-only "Filter" often open the same one) is listed in `openers`, in page order, so
  // the opener component finds whichever the visitor's width shows. `open` is the first.
  // A <details> drawer (Dawn's "Filter" summary) is one too: its summary opens it, a LOOK.
  const PANEL_WORDS = LEX.panel;
  const COUNT_TAIL = /\s*\(\s*\d[^)]*\)\s*$/;
  const openerName = (o) => {
    const name = [labelOf(o), seenText(o).replace(COUNT_TAIL, "")].find((w) => PANEL_WORDS.test(w));
    if (!name) return null;
    // The site's own casing (a CSS text-transform shows "FILTER"; the markup says "Filter").
    const raw = words(o);
    return raw.toLowerCase().startsWith(name.toLowerCase()) ? raw.slice(0, name.length) : name;
  };
  // The opener as it is NAMED on screen: "Filter", with `name_prefix` when the button also
  // shows a count that changes with every filter ("Filter (2 products)").
  const openerDesc = (o, name) => ({ ...desc(o), text: name, name_prefix: !PANEL_WORDS.test(labelOf(o)) && COUNT_TAIL.test(seenText(o)) });
  // What only an OPEN details drawer draws (its summary is drawn either way): the first
  // element inside it with a hook and some words, read to tell open from shut.
  const bodyOf = (panel) => {
    const own = panel.querySelector(":scope > summary");
    for (const el of panel.querySelectorAll("[id], [data-testid], [aria-label], form")) {
      if (own && own.contains(el)) continue;
      const hooked = (el.id && countAttr("id", el.id) === 1) || el.getAttribute("data-testid") || el.getAttribute("aria-label");
      if (hooked && words(el, 40)) return desc(el);
    }
    return null;
  };
  // No link in the markup (the theme's script shows the panel): the nearest HIDDEN filter
  // form that follows the opener, found from the opener's own ancestors outwards.
  const FILTER_INPUT = "input[type=checkbox], input[type=radio], select";
  const hiddenPanelAfter = (opener) => {
    for (let a = opener.parentElement, up = 0; a && a !== document.body && up < 6; a = a.parentElement, up++) {
      const found = [...a.querySelectorAll("form")].find(
        (f) =>
          !f.contains(opener) &&
          opener.compareDocumentPosition(f) & Node.DOCUMENT_POSITION_FOLLOWING &&
          !shown(f) &&
          [...f.querySelectorAll(FILTER_INPUT)].some((i) => /^filter|^pa_|^sort/i.test(i.getAttribute("name") || "") || filterArea(i)),
      );
      if (found) return found;
    }
    return null;
  };
  const panels = [];
  for (const opener of [...document.querySelectorAll("button, [role=button], summary"), ...rolelessEls]) {
    const name = notOurs(opener) ? openerName(opener) : null;
    if (!name) continue;
    const controls = opener.getAttribute("aria-controls");
    const panel = (controls && document.getElementById(controls)) || (ROLELESS.has(opener) ? targetOf(opener) : null) || (opener.tagName === "SUMMARY" ? opener.parentElement : null) || hiddenPanelAfter(opener);
    if (!panel) continue;
    const seen = panels.find((p) => p.el === panel);
    if (seen) {
      claimed.push(opener);
      if (seen.openers.length < 3) seen.openers.push(openerDesc(opener, name));
      seen.visible = seen.visible || shown(opener);
      continue;
    }
    const close = [...panel.querySelectorAll("button, [role=button]")].find((b) => /^(close|×|✕|done)$/i.test(labelOf(b)) || /close/i.test(b.getAttribute("aria-label") || ""));
    claimed.push(opener, panel);
    panels.push({
      el: panel,
      label: name,
      root: desc(panel),
      details: panel.tagName === "DETAILS",
      body: panel.tagName === "DETAILS" ? bodyOf(panel) : null,
      open: openerDesc(opener, name),
      openers: [openerDesc(opener, name)],
      apply: applyNear(panel) ? desc(applyNear(panel)) : null,
      clear: clearNear(panel) ? desc(clearNear(panel)) : null,
      close: close ? desc(close) : null,
      visible: shown(opener),
    });
  }
  // Which panel (drawer) each filter control sits in, by index; null when none.
  facets.forEach((f, i) => (f.panel = panels.findIndex((p) => p.el.contains(facetEls[i])) >= 0 ? panels.findIndex((p) => p.el.contains(facetEls[i])) : null));
  ranges.forEach((r, i) => (r.panel = panels.findIndex((p) => p.el.contains(rangeEls[i])) >= 0 ? panels.findIndex((p) => p.el.contains(rangeEls[i])) : null));
  sorts.forEach((s, i) => (s.panel = panels.findIndex((p) => p.el.contains(sortEls[i])) >= 0 ? panels.findIndex((p) => p.el.contains(sortEls[i])) : null));
  // A filter drawer is not a dialog (even when it says role=dialog): never a dialog tool,
  // never a site-wide popup.
  const panelEls = panels.map((p) => p.el);
  const isPanel = (el) => !!el && panelEls.some((p) => p === el || p.contains(el) || el.contains(p));
  for (const p of panels) delete p.el;

  // ── Dialogs and their triggers ──────────────────────────────────────────
  const DIALOG = "[role=dialog], [role=alertdialog], dialog, [aria-modal=true]";
  const dialogs = [];
  const closeIn = (d) => [...d.querySelectorAll("button, [role=button], a[href='#']")].find((b) => /close|dismiss/i.test(b.getAttribute("aria-label") || "") || /^(close|×|✕|x)$/i.test(words(b)));
  const triggers = [...document.querySelectorAll("button, a[href], [role=button], summary"), ...rolelessEls].filter(notOurs);
  for (const t of triggers) {
    const popup = t.getAttribute("aria-haspopup");
    let target = null;
    for (const attr of ["aria-controls", "data-target", "data-bs-target", "data-modal", "data-modal-target", "data-dialog"]) {
      const v = t.getAttribute(attr);
      if (!v) continue;
      try {
        target = document.getElementById(v.replace(/^#/, "")) || document.querySelector(v);
      } catch {
        target = null;
      }
      if (target) break;
    }
    if (!target && t.tagName === "A") {
      const h = t.getAttribute("href") || "";
      if (/^#[\w-]+$/.test(h)) target = document.getElementById(h.slice(1));
    }
    const isDialog = (el) => !!el && (el.matches(DIALOG) || !!el.querySelector(DIALOG));
    if (!(popup === "dialog" || popup === "true" || isDialog(target))) continue;
    if (isPanel(target) || (!target && openerName(t))) continue; // a filter drawer, above
    const d = target && (target.matches(DIALOG) ? target : target.querySelector(DIALOG));
    const close = d ? closeIn(d) : null;
    claimed.push(t);
    dialogs.push({
      label: labelOf(t),
      trigger: desc(t),
      dialog: d ? desc(d) : null,
      dialog_label: d ? clean(d.getAttribute("aria-label") || byIds(d.getAttribute("aria-labelledby")) || "") : "",
      close: close ? desc(close) : null,
      // A dialog that holds a form or a field is the visitor's to fill: never a site tool.
      has_form: !!(d && d.querySelector("form, input:not([type=hidden]), textarea, select")),
      in_product_form: !!productForm(t),
      // What it shows, in its own words (a reveal's summary is made from it in components.py).
      text: d ? words(d, TEXT_MAX) : "",
      visible: shown(t),
    });
  }

  // ── Site-wide popups: newsletter, promo, region, cookie ─────────────────
  const overlays = [];
  for (const el of document.querySelectorAll(`${DIALOG}, [id*=cookie i], [id*=consent i], [class*=cookie i], [data-testid*=cookie i], [id*=newsletter i], [id*=popup i]`)) {
    if (!notOurs(el) || isPanel(el) || overlays.some((o) => o.el.contains(el) || el.contains(o.el))) continue;
    if (dialogs.some((d) => d.dialog && el.id && d.dialog.id === el.id)) continue;
    const text = `${hookText(el)} ${words(el, 300)}`;
    const kind = /cookie|consent|gdpr|privacy choices/i.test(text) ? "cookie"
      : /newsletter|subscribe|sign ?up|join (our|the) (list|club)/i.test(text) ? "newsletter"
      : /country|region|ship(ping)? to|choose your location|currency/i.test(text) ? "region"
      : /offer|discount|promo|% off|sale/i.test(text) ? "promo" : null;
    if (!kind) continue;
    const close = closeIn(el);
    claimed.push(el);
    overlays.push({ el, kind, root: desc(el), close: kind === "cookie" ? null : close ? desc(close) : null, label: clean(el.getAttribute("aria-label") || byIds(el.getAttribute("aria-labelledby")) || words(el, 60), 60), visible: shown(el) });
  }
  for (const o of overlays) delete o.el;

  // ── Tabs ────────────────────────────────────────────────────────────────
  const tabs = [];
  for (const list of document.querySelectorAll("[role=tablist]")) {
    if (!notOurs(list)) continue;
    const items = [...list.querySelectorAll("[role=tab]")];
    if (items.length < 2) continue;
    const panel = [...document.querySelectorAll("[role=tabpanel]")].find(shown);
    claimed.push(list);
    // Each tab's panel words (aria-controls; drawn or not): what that tab shows.
    const texts = items.map((t) => {
      const id = (t.getAttribute("aria-controls") || "").split(/\s+/)[0];
      const p = id ? document.getElementById(id) : null;
      return p ? words(p, TEXT_MAX) : "";
    });
    tabs.push({ root: desc(list), label: labelOf(list), tabs: items.map((t) => labelOf(t)), texts, panel: panel ? desc(panel) : null, visible: shown(list) });
  }

  // ── Carousels: one region its own controls step through ────────────────
  // By structure only: controls that name the same track by aria-controls (a previous and
  // a next), or slides marked aria-roledescription="slide"; its slides are the track's
  // element children, each with its words. Nothing is clicked here. A slide is found again
  // by a lint-safe selector: its aria-roledescription, a data-* attribute every slide
  // has, or the track's and slides' tags.
  const carousels = [];
  const PREV = /prev|previous|anterior|atr[aá]s|back|‹|«|←|❮/i;
  const NEXT = /next|siguiente|pr[oó]xim|forward|›|»|→|❯/i;
  const trackCtls = new Map();
  for (const b of document.querySelectorAll("button, [role=button]")) {
    const id = (b.getAttribute("aria-controls") || "").split(/\s+/)[0];
    const track = id && notOurs(b) ? document.getElementById(id) : null;
    if (!track || track.matches(DIALOG)) continue;
    if (!trackCtls.has(track)) trackCtls.set(track, []);
    trackCtls.get(track).push(b);
  }
  for (const sl of document.querySelectorAll("[aria-roledescription=slide]")) {
    if (sl.parentElement && notOurs(sl) && !trackCtls.has(sl.parentElement)) trackCtls.set(sl.parentElement, []);
  }
  const ctlWords = (b) => `${b.getAttribute("aria-label") || ""} ${words(b, 40)} ${b.getAttribute("class") || ""}`;
  for (const [track, found] of trackCtls) {
    if (carousels.length >= 8 || inChrome(track) || claimed.some((c) => c === track || c.contains(track) || track.contains(c))) continue;
    const slides = [...track.children].filter((c) => !["SCRIPT", "STYLE", "TEMPLATE"].includes(c.tagName));
    if (slides.length < 2) continue;
    let root = track;
    for (let up = 0; up < 4 && found.some((b) => !root.contains(b)) && root.parentElement; up++) root = root.parentElement;
    if (found.some((b) => !root.contains(b))) continue;
    const ctls = found.length ? found : [...root.querySelectorAll("button, [role=button]")].filter((b) => !track.contains(b));
    let prev = ctls.find((b) => PREV.test(ctlWords(b)));
    let next = ctls.find((b) => b !== prev && NEXT.test(ctlWords(b)));
    if (!prev && !next && ctls.length === 2) [prev, next] = ctls;
    if (!prev && !next) continue;
    const marked = slides.every((c) => c.getAttribute("aria-roledescription") === "slide");
    const shared = [...slides[0].attributes].map((a) => a.name).find((n) => n.startsWith("data-") && n !== "data-testid" && slides.every((c) => c.hasAttribute(n)));
    const sameTag = slides.every((c) => c.tagName === slides[0].tagName);
    const slide = marked ? "[aria-roledescription='slide']" : shared ? `[${shared}]` : sameTag ? `${track.tagName.toLowerCase()} > ${slides[0].tagName.toLowerCase()}` : null;
    if (!slide) continue;
    claimed.push(track, ...[prev, next].filter(Boolean));
    const slideLabel = (c) => clean(c.querySelector("h1, h2, h3, h4, h5")?.textContent || c.querySelector("img[alt]")?.getAttribute("alt") || "", 80);
    carousels.push({
      root: desc(root),
      label: clean(root.getAttribute("aria-label") || byIds(root.getAttribute("aria-labelledby")) || track.getAttribute("aria-label") || "", 80),
      slide,
      slides: slides.slice(0, 12).map((c) => ({ label: slideLabel(c), text: words(c, TEXT_MAX) })),
      previous: prev ? desc(prev) : null,
      next: next ? desc(next) : null,
      visible: shown(root),
    });
  }

  // ── Forms (search box, coupon box, switchers, enquiry and booking forms) ──
  // Every <form> (and role=search / role=form outside one): its method and action as
  // written, a heading, each control (its label, type, name, purpose words, a choice
  // control's option texts and values; never what a field holds) and its submit controls'
  // words. Consent, secret and personal fields are decided by sitekit's rules in
  // components.py, not here.
  const MAX_FORMS = 25;
  const MAX_CONTROLS = 60;
  const MAX_OPTIONS = 100;
  const legendOf = (el) => {
    const group = el.closest("fieldset, [role=radiogroup], [role=group]");
    if (!group) return "";
    const legend = group.querySelector("legend");
    return clean(legend?.textContent || group.getAttribute("aria-label") || byIds(group.getAttribute("aria-labelledby")), 200);
  };
  const formHeading = (form) => {
    const own = form.getAttribute("aria-label") || byIds(form.getAttribute("aria-labelledby"));
    if (own) return clean(own);
    const inside = form.querySelector("h1, h2, h3, h4, legend");
    if (inside) return clean(inside.textContent);
    const all = [...document.querySelectorAll("h1, h2, h3, h4")];
    const before = all.filter((h) => h.compareDocumentPosition(form) & Node.DOCUMENT_POSITION_FOLLOWING);
    return clean(before.at(-1)?.textContent ?? "");
  };
  const CUSTOM_CONTROL = "[role=combobox], [role=listbox], [role=switch], [role=checkbox], [role=radiogroup], [role=textbox], [role=searchbox], [role=spinbutton]";
  const controlsOf = (root) => {
    const out = [];
    const radios = new Map();
    for (const el of root.querySelectorAll("input, select, textarea, " + CUSTOM_CONTROL)) {
      if (out.length >= MAX_CONTROLS) break;
      const tag = el.tagName.toLowerCase();
      const type = tag === "input" ? (el.getAttribute("type") || "text").toLowerCase() : null;
      if (["hidden", "submit", "button", "image", "reset"].includes(type)) continue;
      if (!["input", "select", "textarea"].includes(tag) && el.querySelector("input, select, textarea")) continue;
      const base = {
        ...desc(el),
        tag,
        type,
        label: labelOf(el),
        placeholder: clean(el.getAttribute("placeholder") || "", 140) || null,
        required: el.required === true || el.getAttribute("aria-required") === "true",
        max_length: Number(el.getAttribute("maxlength")) > 0 ? Number(el.getAttribute("maxlength")) : null,
        autocomplete: el.getAttribute("autocomplete"),
      };
      if (type === "radio") {
        const key = base.name || legendOf(el) || "radio";
        if (!radios.has(key)) {
          const box = el.closest("fieldset, [role=radiogroup]");
          const group = { ...base, label: legendOf(el) || base.label, options: [], values: [], group: box ? desc(box) : null };
          radios.set(key, group);
          out.push(group);
        }
        const g = radios.get(key);
        if (g.options.length < MAX_OPTIONS) {
          g.options.push(labelOf(el));
          g.values.push(clean(el.getAttribute("value") || "", 64));
        }
        continue;
      }
      if (tag === "select") {
        const opts = [...el.options].slice(0, MAX_OPTIONS);
        base.options = opts.map((o) => clean(o.textContent));
        base.values = opts.map((o) => clean(o.getAttribute("value") ?? o.textContent, 64));
      } else if (["listbox", "combobox", "radiogroup"].includes(base.role)) {
        base.options = [...el.querySelectorAll("[role=option], [role=radio]")].slice(0, MAX_OPTIONS).map((o) => clean(o.getAttribute("aria-label") || o.textContent));
      }
      out.push(base);
    }
    return out;
  };
  const submitsOf = (root, form) => {
    const found = [...root.querySelectorAll("button, input[type=submit], input[type=image], input[type=reset], [role=button]")];
    if (form?.id) found.push(...document.querySelectorAll(`[form="${CSS.escape(form.id)}"]`));
    return [...new Set(found)].slice(0, 8).map((b) => ({
      ...desc(b),
      type: (b.getAttribute("type") || (b.tagName === "BUTTON" && form ? "submit" : "")).toLowerCase(),
      words: clean(b.getAttribute("aria-label") || b.textContent || b.getAttribute("value") || b.getAttribute("title") || "", 80),
      formmethod: b.getAttribute("formmethod"),
      formaction: b.getAttribute("formaction"),
    }));
  };
  // A search box hidden until its opener is used (a magnifier in the header, a "Search"
  // toggle): the opener, so the search tool opens the box before it types. Tied by
  // structure first (aria-controls / data-target naming the box or one holding it, the
  // summary of the closed <details> holding it), else the one shown control on the page
  // whose own words or hooks say search. Claimed, so it is never a section or an action.
  const searchOpenerOf = (box) => {
    const ups = [];
    for (let a = box; a && a !== document.body; a = a.parentElement) ups.push(a);
    const det = box.closest("details");
    const sum = det && !det.open ? det.querySelector(":scope > summary") : null;
    if (sum && shown(sum)) return { el: sum, how: "details" };
    const cands = [...document.querySelectorAll("button, [role=button], a[href^='#']"), ...rolelessEls].filter((c) => notOurs(c) && shown(c) && !box.contains(c) && !c.closest("form"));
    const tied = cands.find((c) => ups.includes(targetOf(c)));
    if (tied) return { el: tied, how: "controls" };
    const said = (c) => `${hookText(c)} ${ROLELESS.has(c) ? rolelessLabel(c) : labelOf(c)} ${c.getAttribute("title") || ""}`;
    // By its words alone: "search" itself, or any SEARCHISH word ("Find") only on a
    // control in the box's own header or nav, so a lone "Find a store" call to action
    // elsewhere is never taken for the opener of an unrelated hidden form.
    const chrome = box.closest("header, [role=banner], nav");
    const named = cands.filter((c) => SEARCH_WORD.test(said(c)) || (chrome && chrome.contains(c) && SEARCHISH.test(said(c))));
    return named.length === 1 ? { el: named[0], how: "named" } : null;
  };
  const inClosedDetails = (el) => {
    const det = el.closest("details");
    const sum = det ? det.querySelector(":scope > summary") : null;
    return !!det && !det.open && !(sum && sum.contains(el));
  };
  const searchLike = (root) =>
    root.getAttribute("role") === "search" || !!root.querySelector("input[type=search], [role=searchbox]") || SEARCHISH.test(`${root.getAttribute("action") || ""} ${hookText(root)}`);
  const formRoots = [...document.querySelectorAll("form")].filter(notOurs);
  for (const extra of document.querySelectorAll("[role=search], [role=form]")) {
    if (notOurs(extra) && !extra.closest("form") && !extra.querySelector("form")) formRoots.push(extra);
  }
  // A form with no id of its own: the nearest wrapper with a unique id that holds this
  // form alone (`#formRRVV > form`), so components.py can still find it.
  const holderOf = (root) => {
    if (root.id) return null;
    let el = root.parentElement;
    for (let up = 0; el && el !== document.body && up < 6; up += 1, el = el.parentElement) {
      if (el.querySelectorAll("form, [role=form]").length > 1) return null;
      if (el.id && countAttr("id", el.id) === 1) return el;
    }
    return null;
  };
  const forms = formRoots
    .filter((root) => !facetEls.some((f) => root.contains(f)) && !sortEls.some((f) => root.contains(f)))
    .slice(0, MAX_FORMS)
    .map((root, n) => {
      const isForm = root.tagName === "FORM";
      let actionPath = null;
      if (isForm) {
        try {
          const u = new URL(root.getAttribute("action") || location.href, location.href);
          actionPath = u.origin === location.origin ? u.pathname : `${u.origin}${u.pathname}`;
        } catch {
          actionPath = null;
        }
      }
      // A search box inside a closed <details> is not drawn, though Chromium gives it a box.
      const drawn = shown(root) && !(searchLike(root) && inClosedDetails(root));
      const opener = !drawn && searchLike(root) ? searchOpenerOf(root) : null;
      if (opener) claimed.push(opener.el);
      return {
        n: n + 1,
        el: root,
        root: desc(root),
        holder: desc(holderOf(root)),
        method: isForm ? (root.getAttribute("method") || "get").toLowerCase() : null,
        action: isForm ? root.getAttribute("action") : null,
        action_path: actionPath,
        heading: formHeading(root),
        in_header: Boolean(root.closest("header, [role=banner], nav")),
        in_product_form: !!productForm(root.querySelector("input, button, select") || root),
        visible: drawn,
        opener: opener ? { ...desc(opener.el), how: opener.how } : null,
        controls: controlsOf(root),
        submits: submitsOf(root, isForm ? root : null),
      };
    });

  // ── Sections: disclosures a visitor opens (details/summary, aria-expanded) ──
  // By structure only: a closed or open <details> with its summary, or a button whose
  // aria-controls names the panel it shows. Filter and sort drawers and dialogs are above.
  const sections = [];
  for (const det of document.querySelectorAll("details")) {
    const sum = det.querySelector(":scope > summary");
    // A drawer of filter, range or sort controls is how those tools reach them, never a section.
    // A summary claimed above (a search box's opener) is that box's, never a section.
    if (!notOurs(det) || !sum || claimed.includes(sum) || isPanel(det) || [...facetEls, ...sortEls, ...rangeEls].some((f) => det.contains(f)) || inChrome(det)) continue;
    const label = once(words(sum, 80));
    if (!label) continue;
    claimed.push(sum);
    sections.push({ label, toggle: desc(sum), panel: desc(det), how: "details", open: det.open, visible: shown(sum), text: words(det, TEXT_MAX + 80).slice(label.length).trim() });
  }
  for (const b of document.querySelectorAll("button[aria-expanded][aria-controls], [role=button][aria-expanded][aria-controls]")) {
    if (!notOurs(b) || claimed.includes(b) || inChrome(b)) continue;
    const panel = document.getElementById(b.getAttribute("aria-controls"));
    if (!panel || isPanel(panel) || panel.matches(DIALOG)) continue;
    const label = labelOf(b);
    if (!label) continue;
    claimed.push(b);
    sections.push({ label, toggle: desc(b), panel: desc(panel), how: "aria_expanded", open: b.getAttribute("aria-expanded") === "true", visible: shown(b), text: words(panel, TEXT_MAX) });
  }
  // A role-less toggle that names the panel it shows (aria-controls or a data-target).
  for (const b of rolelessEls) {
    if (claimed.includes(b) || inChrome(b)) continue;
    const panel = targetOf(b);
    if (!panel || panel.contains(b) || isPanel(panel) || panel.matches(DIALOG)) continue;
    const label = rolelessLabel(b);
    const expanded = b.getAttribute("aria-expanded");
    claimed.push(b);
    sections.push({ label, toggle: desc(b), panel: desc(panel), how: expanded ? "aria_expanded" : "roleless", open: expanded ? expanded === "true" : shown(panel), visible: true, text: words(panel, TEXT_MAX) });
  }

  // ── Action candidates: every other visible control that does not navigate ──
  // Its label, role, toggle state (aria-pressed / aria-checked / a switch), and its paired
  // control: another control in the same box that undoes it (the same aria-controls, or
  // words the lexicon ranks as its undo: "Add to compare" / "Remove from compare"). A
  // control inside a form (or a role=search / role=form box) is that form's, never a
  // candidate of its own: the form is one component (a search box, a coupon box, a
  // switcher, a form). Where it sits is reported by structure: inside the cart (a cart
  // drawer, a mini cart, a cart form) or inside a review, comment or question (its vote,
  // report or reply). Nothing is clicked here; whether a candidate may become a tool is
  // components.py's (sitekit's NEVER list, guarded kinds, structural evidence of an undo).
  const CMP = "[id*=cookie i], [id*=consent i], [class*=cookie i], [class*=consent i], [id^=onetrust], [id*=didomi i], [id*=usercentrics i]";
  // Whole hook tokens (`cart-drawer`, `mini_cart`, `review-1`; never `preview`).
  const hookTokens = (a) => [a.tagName, a.id, a.getAttribute("class"), a.getAttribute("data-testid"), a.getAttribute("itemprop"), a.getAttribute("itemtype")].filter(Boolean).join(" ").toLowerCase().split(/[^a-z0-9]+/);
  const insideHook = (el, re) => {
    for (let a = el.parentElement; a && a !== document.body; a = a.parentElement) {
      if (hookTokens(a).some((t) => re.test(t))) return true;
    }
    return false;
  };
  const CART_HOOK = /^(?:cart|basket|minicart)$/;
  const REVIEW_HOOK = /^(?:reviews?|comments?|ratings?|questions?|answers?|qa)$/;
  const ACTION = "button, [role=button], [role=switch], [aria-pressed], input[type=button], input[type=submit], input[type=reset]";
  const boxOf = (el) => {
    for (let a = el.parentElement, up = 0; a && a !== document.body && up < 5; a = a.parentElement, up++) {
      const hooked = (a.id && countAttr("id", a.id) === 1) || a.getAttribute("data-testid") || a.getAttribute("aria-label") || [...a.attributes].some((x) => x.name.startsWith("data-") && countAttr(x.name, x.value) === 1);
      if (hooked && a.querySelectorAll(ACTION).length <= 6) return a;
    }
    return el.parentElement;
  };
  const objectWords = (label) => label.toLowerCase().replace(/^\S+\s+(?:(?:to|from|in|on|off|the|this|my|your)\s+)*/u, "").trim();
  const actionsOut = [];
  const actionEls = [];
  // A role-less opener in the header or footer only when it opens the search (a site-wide
  // menu toggle there is the site's chrome).
  const searchish = (el) => SEARCHISH.test(`${hookText(el)} ${rolelessLabel(el)}`);
  for (const el of [...document.querySelectorAll(ACTION), ...rolelessEls]) {
    if (actionsOut.length >= MAX_GROUPS || !notOurs(el) || !shown(el) || (inChrome(el) && !(ROLELESS.has(el) && searchish(el)))) continue;
    if (el.closest("a[href]") || claimed.some((c) => c === el || c.contains(el))) continue;
    if (productForm(el)) continue; // the item's add form: the add_to_cart template's
    if (facetEls.some((f) => f.contains(el)) || sortEls.some((f) => f.contains(el)) || rangeEls.some((f) => f.parentElement && f.parentElement.contains(el))) continue;
    if (el.closest("form") || el.getAttribute("form") || formRoots.some((r) => r.contains(el))) continue; // the form's
    const label = ROLELESS.has(el) ? rolelessLabel(el) : labelOf(el) || clean(el.getAttribute("value") || "");
    if (!label) continue;
    const type = (el.getAttribute("type") || (el.tagName === "INPUT" ? "button" : "")).toLowerCase();
    const box = boxOf(el);
    const typing = [...(box ? box.querySelectorAll("input:not([type=hidden]):not([type=checkbox]):not([type=radio]), textarea") : [])].filter((i) => !i.closest("[hidden]")).slice(0, 4);
    actionsOut.push({
      label,
      control: desc(el),
      role: el.getAttribute("role") || (el.tagName === "BUTTON" || el.tagName === "INPUT" ? "button" : null),
      pressed: el.getAttribute("aria-pressed"),
      checked: el.getAttribute("aria-checked"),
      controls: el.getAttribute("aria-controls"),
      type,
      in_cmp: !!el.closest(CMP),
      in_cart: insideHook(el, CART_HOOK),
      in_review: insideHook(el, REVIEW_HOOK),
      typing: typing.map((i) => ({ ...desc(i), type: (i.getAttribute("type") || "text").toLowerCase(), label: labelOf(i), autocomplete: i.getAttribute("autocomplete"), placeholder: clean(i.getAttribute("placeholder") || "", 80) || null })),
      box: box ? desc(box) : null,
      pair: null,
    });
    actionEls.push({ el, box });
  }
  // Pairs: within one box, a control whose words undo this one's, or one that names the
  // same aria-controls. The partner may be hidden until the first is pressed.
  actionsOut.forEach((a, i) => {
    const { el, box } = actionEls[i];
    if (!box) return;
    const mine = objectWords(a.label);
    const partner = [...box.querySelectorAll(ACTION)].find((o) => {
      if (o === el) return false;
      const w = labelOf(o) || clean(o.getAttribute("value") || "");
      if (!w) return false;
      if (a.controls && o.getAttribute("aria-controls") === a.controls) return true;
      const verb = w.split(/\s+/)[0];
      return LEX.undo.test(verb) && objectWords(w) === mine && mine.length > 0 && !LEX.undo.test(a.label.split(/\s+/)[0]);
    });
    if (partner) a.pair = { ...desc(partner), label: labelOf(partner) || clean(partner.getAttribute("value") || ""), visible: shown(partner) };
  });
  for (const f of forms) delete f.el;

  // ── The built-ins' controls (reported, never drafted as site tools) ─────
  const builtins = [];
  for (const el of document.querySelectorAll("input[type=search], [role=searchbox], form[role=search] input")) {
    if (notOurs(el)) builtins.push({ hint: "search_box", el: desc(el), note: "drafted from its form as a type_search tool" });
  }
  for (const el of document.querySelectorAll("fieldset, select, [role=radiogroup]")) {
    if (!notOurs(el) || !productForm(el)) continue;
    const legend = el.tagName === "FIELDSET" ? el.querySelector(":scope > legend") : null;
    builtins.push({ hint: "option_picker", el: desc(el), label: legend ? clean(legend.textContent) : labelOf(el), note: "the item's option picker: the choose_option and add_to_cart templates" });
  }
  for (const b of document.querySelectorAll("button, input[type=submit], [role=button]")) {
    if (!notOurs(b)) continue;
    const w = labelOf(b) || b.getAttribute("value") || "";
    if (/^add to (cart|bag|basket)$/i.test(w) || b.getAttribute("name") === "add") {
      builtins.push({ hint: "add_to_cart", el: desc(b), note: "the add_to_cart template only, never a custom tool" });
    }
  }

  return {
    url: location.pathname + location.search,
    title: clean(document.title),
    viewport: { w: window.innerWidth, h: window.innerHeight },
    grid,
    hidden_grids,
    facets,
    ranges,
    sorts,
    pagination,
    load_more: loadMore,
    infinite,
    active_filters: active,
    panels,
    dialogs,
    overlays,
    tabs,
    carousels,
    forms,
    sections,
    actions: actionsOut,
    builtins,
  };
}
