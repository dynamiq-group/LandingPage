#!/usr/bin/env python3
"""The widget's look, chosen from the site (LIFECYCLE v2 Part 4): measure in P3, propose in P8.

    python3 settings_pick.py measure [URL]        # P3: 2 renders of the home page (desktop, phone)
    python3 settings_pick.py propose [--write]    # P8: no page; drafts (or writes) settings.json

`measure` renders one page (default: the site's home page) twice through pages.py's own
loader and rules (robots.txt, refused and private paths, the pacing, one counted render
each): at 1280x800 and at 390x844, waiting WAIT_MS after load so late chat widgets are
there. A read-only script records, per width, the fixed or sticky elements in each bottom
corner (chat launchers, WhatsApp buttons, cookie banners, back-to-top, other), the colours
(`<meta name="theme-color">`, the most used button background, the link colour, the page's
background and text) and the languages (`<html lang>`, hreflang). It writes
`$VQ_WORK/settings/measure.json`.

`propose` (no page) reads that, `manifest.json` (the site's name), `adapter.json` (declared
language switchers) and picks the explorer-owned settings only (never a `voice` key: the
site's languages are the customer's, chosen when the site was added, and its voice is
its character's):

- position: the free bottom corner (bottom-right when both are free); both busy ->
  bottom-right, with a note finalize.py puts into report.md;
- colours: accent from the first COLOURED one of theme-color, the buttons' backgrounds and
  the link colour (sitekit look.brand_accent: a white, grey or black one only when none
  has a hue, and a light one never, so a white theme-color is not turned into grey);
  background and text from the page. Text on background must reach 4.5:1, else both are
  left out; the accent must reach 3:1 against the background it is drawn on (the test
  kit's kit_common rule): on the page's own background one that does not (the widget's
  own included) is moved towards white or black until it does (sitekit
  look.settled_accent); on the widget's white it is left out and the widget's own used;
- the language the name and greeting are in: `--language`, else the run input's
  `language_hint` (the language calls start in), else the page's own (`<html lang>`,
  hreflang and declared language switchers, mapped to the voice language names sitekit
  knows, limits.LANGUAGE_NAMES; recorded in the evidence, never written to settings.json);
- assistant_name: sitekit's words in that language (look.ASSISTANT_WORDS: "<site name>
  assistant", "Asistente de <site name>", "Assistente <site name>") when it fits in 40
  characters, else the plain word; English for a language sitekit has no words for;
- greeting: sitekit's in that language ("Hi! I'm the <name> assistant. How can I help you
  today?", "¡Hola! Soy el asistente de <name>. ...", no claim about the business); for a
  language sitekit has no words for none is proposed: write one sentence in that language
  from L1 `## Identity` (at most 160 characters, no prices) or leave it out;

No `avatar` and no `voice` key (DECISIONS W6-C; owner decision 2026-11-02): the study's
starter already picked the widget's character and its voice for this site, and the
customer chose its languages; a published study must not overwrite them, so the explorer
never writes any of them.

It prints the draft and keeps it in `$VQ_WORK/settings/proposal.json`; `--write` validates
it against sitekit's SiteSettings (the bundle registry's `settings.json` entry) and the
explorer-keys and contrast rules, then writes `settings.json` and the evidence
`checks/settings-pick.json` into the bundle (finalize.py writes report.md's
`### Widget settings` from both). Edit the greeting or name in the draft first with
`--greeting TEXT` / `--name TEXT` when L1 says it better.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Final

sys.dont_write_bytecode = True  # no __pycache__ in the skill dir (ant apply uploads it)
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import phase  # noqa: E402  (sibling script)

VIEWPORTS: Final = {"desktop": (1280, 800), "phone": (390, 844)}
#: Settle time after load: chat widgets load late (after idle).
WAIT_MS: Final = 4_000
#: The launcher zone measured in each bottom corner (CSS pixels from the corner).
CORNER_PX: Final = 200
#: sitekit's (look.ASSISTANT_NAME_MAX_CHARS, look.GREETING_MAX_CHARS).
ASSISTANT_NAME_MAX: Final = 40
GREETING_MAX: Final = 160
DEFAULT_WORK: Final = Path.home() / "vq-work"
#: The order corners are preferred in when both are free.
CORNERS: Final = ("bottom-right", "bottom-left")

#: The read-only inspection (pages.py runs it with every site request blocked meanwhile).
INSPECT_JS: Final = r"""() => {
  const W = innerWidth, H = innerHeight, Z = __CORNER_PX__;
  const kindOf = (el) => {
    const bits = [el.id, el.className && el.className.baseVal !== undefined ? el.className.baseVal : el.className,
      el.getAttribute('aria-label'), el.getAttribute('title'), el.getAttribute('src'), el.getAttribute('href'),
      el.tagName].join(' ').toLowerCase();
    const inner = [...el.querySelectorAll('iframe,a,button')].slice(0, 6)
      .map((c) => [c.id, String(c.className || ''), c.getAttribute('src'), c.getAttribute('href'), c.getAttribute('title'), c.getAttribute('aria-label')].join(' ')).join(' ').toLowerCase();
    const all = bits + ' ' + inner;
    if (/whatsapp|wa\.me/.test(all)) return 'whatsapp';
    if (/intercom|zendesk|zopim|tawk|crisp|drift|hubspot|livechat|freshchat|freshworks|tidio|gorgias|olark|messenger|chat/.test(all)) return 'chat';
    if (/cookie|consent|gdpr|onetrust|cookiebot|cc-banner|cc-window|privacy/.test(all)) return 'cookie';
    if (/back-?to-?top|scroll-?top|to-?top|scrolltop/.test(all)) return 'back_to_top';
    return 'other';
  };
  const hint = (el) => (el.id ? '#' + el.id : '') + (typeof el.className === 'string' && el.className ? '.' + el.className.trim().split(/\s+/).slice(0, 2).join('.') : '') || el.tagName.toLowerCase();
  const corners = { 'bottom-left': [], 'bottom-right': [] };
  const seen = [];
  for (const el of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(el);
    if (cs.position !== 'fixed' && cs.position !== 'sticky') continue;
    if (seen.some((s) => s.contains(el))) continue;
    if (cs.display === 'none' || cs.visibility === 'hidden' || Number(cs.opacity) === 0) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 8 || r.height < 8) continue;
    if (r.bottom < H - Z || r.top > H) continue;
    seen.push(el);
    const rec = { kind: kindOf(el), hint: hint(el).slice(0, 60), width: Math.round(r.width), height: Math.round(r.height) };
    if (r.left < Z) corners['bottom-left'].push(rec);
    if (r.right > W - Z) corners['bottom-right'].push(rec);
  }
  for (const k of Object.keys(corners)) corners[k] = corners[k].slice(0, 8);
  const visible = (el) => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el); return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none'; };
  const transparent = (c) => !c || c === 'transparent' || /rgba\([^)]*,\s*0\)$/.test(c);
  const counts = {};
  for (const b of [...document.querySelectorAll('button, a.button, a.btn, .btn, [class*="button"], input[type=submit]')].filter(visible).slice(0, 40)) {
    const c = getComputedStyle(b).backgroundColor;
    if (!transparent(c)) counts[c] = (counts[c] || 0) + 1;
  }
  const button = Object.entries(counts).sort((a, b) => b[1] - a[1]).map((e) => e[0]);
  const link = [...document.querySelectorAll('main a, article a, a')].filter(visible).slice(0, 1).map((a) => getComputedStyle(a).color)[0] || null;
  let bg = getComputedStyle(document.body).backgroundColor;
  if (transparent(bg)) bg = getComputedStyle(document.documentElement).backgroundColor;
  const meta = document.querySelector('meta[name="theme-color"]');
  return {
    viewport: { w: W, h: H },
    corners,
    colours: { theme_color: meta ? meta.getAttribute('content') : null, buttons: button.slice(0, 3), link,
               background: transparent(bg) ? null : bg, text: getComputedStyle(document.body).color },
    lang: document.documentElement.getAttribute('lang') || null,
    hreflang: [...document.querySelectorAll('link[rel="alternate"][hreflang]')].map((l) => l.getAttribute('hreflang')).slice(0, 20),
  };
}""".replace("__CORNER_PX__", str(CORNER_PX))


# ─── Colours ──────────────────────────────────────────────────────────────────

_HEX: Final = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
_RGB: Final = re.compile(r"^rgba?\(\s*(\d+)[,\s]+(\d+)[,\s]+(\d+)(?:[,\s/]+([\d.]+%?))?\s*\)$")


def to_hex(value: Any) -> str | None:
    """`#rgb`, `#rrggbb` or an opaque `rgb()/rgba()` as `#rrggbb`; None otherwise (a
    transparent colour, a name, a gradient)."""
    if not isinstance(value, str):
        return None
    v = value.strip()
    if _HEX.match(v):
        return ("#" + "".join(ch * 2 for ch in v[1:]) if len(v) == 4 else v).lower()
    m = _RGB.match(v)
    if not m:
        return None
    alpha = m.group(4)
    if alpha is not None:
        a = float(alpha[:-1]) / 100 if alpha.endswith("%") else float(alpha)
        if a < 1:
            return None
    r, g, b = (min(int(x), 255) for x in m.group(1, 2, 3))
    return f"#{r:02x}{g:02x}{b:02x}"


def pick_colours(measured: list[dict[str, Any]], kc: Any) -> tuple[dict[str, str], str]:
    """(colours, why): accent from the first COLOURED one of theme-color, the most used
    buttons and the link colour (a white, grey or black one only when none has a hue:
    sitekit look.brand_accent); background and text from the page; each pair checked for contrast
    (kit_common's rule): text that does not read is left out with its background, and an
    accent that does not read on the page's background is made readable on it."""
    from sitekit.look import brand_accent

    c: dict[str, Any] = measured[0].get("colours") or {} if measured else {}
    # The brand's hue first (sitekit look.brand_accent): a white or grey theme-color is no
    # brand colour, and made readable on a white page it became a grey #808080.
    accent, found = brand_accent(
        [
            ("theme-color", to_hex(c.get("theme_color"))),
            *(("the site's buttons", to_hex(b)) for b in c.get("buttons") or []),
            ("the site's links", to_hex(c.get("link"))),
        ]
    )
    source = found or "the page"
    background, text = to_hex(c.get("background")), to_hex(c.get("text"))
    out: dict[str, str] = {}
    notes: list[str] = []
    if background and text:
        if kc.contrast_ratio(background, text) >= kc.TEXT_CONTRAST_MIN:
            out |= {"background": background, "text": text}
        else:
            notes.append("the page's text and background were left out (low contrast)")
    if "background" in out:
        # On the page's own background, an accent that does not read (the widget's own
        # included) is moved until it does: never left out, since ours may not read either.
        from sitekit.look import settled_accent

        settled = settled_accent(accent, out["background"])
        if settled is not None:
            out["accent"] = settled
        if accent and settled == accent:
            notes.insert(0, f"accent from {source}")
        elif accent:
            notes.insert(0, f"the accent from {source} ({accent}) made readable on the"
                            f" page's background: {settled}")  # fmt: skip
        elif settled is not None:
            notes.insert(0, f"the widget's own accent made readable on the page's background:"
                            f" {settled}")  # fmt: skip
    elif accent:
        from sitekit.limits import ACCENT_CONTRAST_MIN, WIDGET_BACKGROUND
        from sitekit.look import contrast_ratio

        if contrast_ratio(accent, WIDGET_BACKGROUND) >= ACCENT_CONTRAST_MIN:
            out["accent"] = accent
            notes.insert(0, f"accent from {source}")
        else:
            notes.insert(0, f"the accent from {source} ({accent}) was left out (low contrast)")
    elif not out:
        notes.append("no usable colour on the page: the widget's own")
    if "background" in out:
        notes.append("background and text from the page")
    return out, "; ".join(notes)


# ─── Position ─────────────────────────────────────────────────────────────────


def pick_position(measured: list[dict[str, Any]]) -> tuple[str, str, str | None]:
    """(position, why, note): the free bottom corner at both widths; both busy at either
    width -> bottom-right and a note for the report (J4.4 A)."""
    busy: dict[str, list[str]] = {k: [] for k in CORNERS}
    for m in measured:
        width = "phone" if (m.get("viewport") or {}).get("w", 1280) < 800 else "desktop"
        for corner in CORNERS:
            for rec in (m.get("corners") or {}).get(corner) or []:
                what = f"{rec.get('kind', 'other')} ({width})"
                if what not in busy[corner]:
                    busy[corner].append(what)
    free = [k for k in CORNERS if not busy[k]]
    said = "; ".join(f"{k}: {', '.join(v)}" for k, v in busy.items() if v)
    if free:
        why = f"free at desktop and phone widths{f' ({said})' if said else ''}"
        return free[0], why, None
    note = (
        "Both bottom corners are taken on this site "
        f"({said}): the widget sits bottom-right and may cover the element there; the"
        " business can move it in Settings."
    )
    return "bottom-right", f"both corners busy ({said})", note


# ─── Languages ────────────────────────────────────────────────────────────────


def language_names() -> dict[str, str]:
    """code -> the first voice language name sitekit maps to it (limits.LANGUAGE_NAMES)."""
    from sitekit import limits

    out: dict[str, str] = {}
    for name, code in limits.LANGUAGE_NAMES.items():
        out.setdefault(code, name)
    return out


def pick_languages(measured: list[dict[str, Any]], adapter: Any) -> tuple[str, list[str], str]:
    by_code = language_names()
    names = set(by_code.values())
    tags: list[tuple[str, str]] = []
    for m in measured[:1]:
        if m.get("lang"):
            tags.append((str(m["lang"]), "html lang"))
        tags += [(str(h), "hreflang") for h in m.get("hreflang") or [] if h]
    switchers: Any = adapter.get("switchers") if isinstance(adapter, dict) else None  # pyright: ignore[reportUnknownMemberType]
    for sw in switchers if isinstance(switchers, list) else []:  # pyright: ignore[reportUnknownVariableType]
        if isinstance(sw, dict) and sw.get("kind") == "language":  # pyright: ignore[reportUnknownMemberType]
            for opt in sw.get("options") or []:  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
                if isinstance(opt, dict):
                    for v in (opt.get("value"), opt.get("label")):  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
                        if isinstance(v, str):
                            tags.append((v, "language switcher"))
    found: list[str] = []
    sources: list[str] = []
    for tag, source in tags:
        t = tag.strip().lower()
        name = t if t in names else by_code.get(t.replace("_", "-").split("-", 1)[0])
        if name and name not in found:
            found.append(name)
            if source not in sources:
                sources.append(source)
    if not found:
        return "english", ["english"], "nothing on the page maps to a voice language: english"
    return found[0], found, f"from {', '.join(sources)}; the default is the page's own"


# ─── The proposal ─────────────────────────────────────────────────────────────


def _json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _kit_common() -> Any:
    places = [HERE.parent.parent / "site-test-kit" / "scripts"]
    if skills := os.environ.get("VQ_SKILLS"):
        places.insert(0, Path(skills) / "site-test-kit" / "scripts")
    for place in places:
        if (place / "kit_common.py").is_file():
            if str(place) not in sys.path:
                sys.path.insert(0, str(place))
            import kit_common  # pyright: ignore[reportMissingImports]

            return kit_common  # pyright: ignore[reportUnknownVariableType]
    raise SystemExit(
        "settings_pick.py: the test kit's scripts/kit_common.py is not next to the playbook"
    )


def propose(
    measure: Any,
    outputs: Path,
    *,
    name: str | None = None,
    greeting: str | None = None,
    language: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """(settings, evidence): the explorer-owned settings.json and why each value. The
    assistant's name and greeting are said and shown to visitors, so they are in
    `language` (the language calls start in: the run input's `language_hint`), else the
    page's own, in sitekit's words (`look.ASSISTANT_WORDS`)."""
    from sitekit.look import ASSISTANT_WORDS, assistant_greeting, assistant_name, language_code

    kc = _kit_common()
    measured: list[dict[str, Any]] = [
        m
        for m in (measure.get("pages") if isinstance(measure, dict) else None) or []
        if isinstance(m, dict)
    ]
    manifest: Any = _json(outputs / "manifest.json") or {}
    site_name = (
        name
        or str(
            ((manifest.get("site") or {}) if isinstance(manifest, dict) else {}).get("name") or ""
        ).strip()
    )
    # The site's languages are the customer's (chosen when the site was added), so no
    # `voice` key is written, and no avatar: the starter's character and its voice stand
    # (W6-C).
    default, _languages, lang_why = pick_languages(measured, _json(outputs / "adapter.json"))
    spoken = (language or "").strip() or default
    code = (language_code(spoken) or spoken.casefold()).replace("_", "-").split("-", 1)[0]
    worded = code in ASSISTANT_WORDS  # sitekit words the assistant in this language
    assistant = assistant_name(site_name, spoken)
    settings: dict[str, Any] = {"assistant_name": assistant}
    in_words = spoken if worded else f"english (sitekit has no wording for {spoken})"
    why: dict[str, str] = {
        "assistant_name": (
            f"the site's name, in {in_words}" if site_name else "no site name: the generic name"
        ),
        "page_language": f"{default} ({lang_why})",
    }
    if language:
        why["language"] = f"{spoken} (the language calls start in)"
    note: str | None = None
    if measured:
        position, why["position"], note = pick_position(measured)
        settings["position"] = position
        colours, why["colours"] = pick_colours(measured, kc)
        if colours:
            settings["colours"] = colours
    else:
        why["position"] = "not measured (settings_pick.py measure did not run): the default"
    if greeting is not None:
        text = " ".join(greeting.split())
        if text:
            settings["greeting"] = text
            why["greeting"] = "written from L1 Identity"
    elif worded:
        settings["greeting"] = assistant_greeting(site_name, spoken)
        why["greeting"] = f"a greeting in {spoken} that claims nothing about the business"
    evidence: dict[str, Any] = {"schema_version": "1", "why": why, "measured": measured}
    if note:
        evidence["note"] = note
    return settings, evidence


def problems(settings: dict[str, Any]) -> list[str]:
    """sitekit's SiteSettings (schema and model, the registry's `settings.json` entry) and
    the test kit's explorer-keys and contrast rules."""
    from sitekit.bundle import BUNDLE_FILE_SCHEMAS
    from sitekit.validate import validate_json, validate_model

    kc = _kit_common()
    kind = BUNDLE_FILE_SCHEMAS[kc.SETTINGS_FILE]
    out = list(validate_json(kind, settings) or validate_model(kind, settings))
    greeting = settings.get("greeting")
    if isinstance(greeting, str) and len(greeting) > GREETING_MAX:
        out.append(f"greeting is {len(greeting)} characters (at most {GREETING_MAX})")
    return [*out, *kc.settings_key_problems(settings), *kc.settings_contrast_problems(settings)]


# ─── measure: two renders through pages.py ────────────────────────────────────


def measure(url: str | None, outputs: Path, work: Path, origin: str | None = None) -> int:
    import pages  # sibling; needs sitekit and playwright (setup.sh)

    from sitekit import limits

    strict = phase.session_outputs() is not None
    origins = pages.site_origins(outputs)
    if strict and not origins:
        origins = pages.site_origins(phase.counting_outputs(outputs))
    if origin:
        origins = [origin, *[o for o in origins if o != origin]]
    if not origins and not (url and "://" in url):
        print("settings_pick.py: no site origin is known (discovery.json)", file=sys.stderr)
        return 2
    target = (
        url if url and "://" in url else (origins[0].rstrip("/") + "/" + (url or "").lstrip("/"))
    )
    robots = pages.RobotsRule(work, origins or [target], strict=strict)
    out_dir = work / "settings"
    results: list[dict[str, Any]] = []
    for label, size in VIEWPORTS.items():
        try:
            browser = pages.ChromiumLoader(limits.DISCOVERY_USER_AGENT, wait_ms=WAIT_MS, text=False,
                                           js=INSPECT_JS, robots=robots, viewport=size)  # fmt: skip
        except Exception as e:  # missing playwright or browser
            print(
                f"settings_pick.py: Chromium unavailable ({str(e)[:160]}); run setup.sh",
                file=sys.stderr,
            )
            return 2
        try:
            code = pages.read_pages("render", [target], outputs=outputs, out=out_dir / label,
                                    robots=robots, load=browser)  # fmt: skip
        finally:
            browser.close()
        if code != 0:
            return code
        found = sorted((out_dir / label).glob("*.json"))
        data = _json(found[-1]) if found else None
        if isinstance(data, dict):
            results.append({"width": label, **data})  # pyright: ignore[reportUnknownArgumentType]
    doc = {"url": target, "pages": results}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "measure.json").write_text(
        json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    busy = {
        corner: sorted(
            {
                r.get("kind", "other")
                for m in results
                for r in (m.get("corners") or {}).get(corner) or []
            }
        )
        for corner in CORNERS
    }
    print(f"measured {target} at {', '.join(m['width'] for m in results) or 'no width'}: "
          + "; ".join(f"{k} {', '.join(v) or 'free'}" for k, v in busy.items())
          + f" -> {out_dir / 'measure.json'}")  # fmt: skip
    return 0 if results else 1


def _language_hint(work: Path) -> str | None:
    """The run input's `language_hint` (the language calls start in), or None."""
    first = _json(work / "input.json")
    hint = first.get("language_hint") if isinstance(first, dict) else None  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
    return hint if isinstance(hint, str) and hint.strip() else None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="settings_pick.py", description=(__doc__ or "").split("\n\n")[0]
    )
    parser.add_argument("command", choices=("measure", "propose"))
    parser.add_argument("url", nargs="?", help="measure: the page (default the home page)")
    parser.add_argument(
        "--outputs", help="bundle dir (default $VQ_OUTPUTS or /mnt/session/outputs)"
    )
    parser.add_argument("--work", help="scratch dir (default $VQ_WORK or ~/vq-work)")
    parser.add_argument(
        "--origin", help="measure: the site origin (default discovery.json's first)"
    )
    parser.add_argument("--write", action="store_true", help="propose: write settings.json")
    parser.add_argument("--name", help="propose: the site's name, when the manifest's is not it")
    parser.add_argument("--greeting", help="propose: one sentence from L1 Identity (<= 160 chars)")
    parser.add_argument(
        "--language",
        help="propose: the language calls start in (default: input.json language_hint, else"
        " the page's)",
    )
    args = parser.parse_args(argv)
    outputs = phase.outputs_dir(args.outputs)
    work = Path(args.work or os.environ.get("VQ_WORK") or DEFAULT_WORK)
    if args.command == "measure":
        return measure(args.url, outputs, work, args.origin)
    settings, evidence = propose(_json(work / "settings" / "measure.json"), outputs,
                                 name=args.name, greeting=args.greeting,
                                 language=args.language or _language_hint(work))  # fmt: skip
    (work / "settings").mkdir(parents=True, exist_ok=True)
    (work / "settings" / "proposal.json").write_text(json.dumps(settings, indent=2, ensure_ascii=False) + "\n",
                                                     encoding="utf-8")  # fmt: skip
    print(json.dumps(settings, indent=2, ensure_ascii=False))
    for key, reason in evidence["why"].items():
        print(f"  {key}: {reason}")
    if evidence.get("note"):
        print(f"note: {evidence['note']}")
    found = problems(settings)
    if found:
        print("settings_pick.py: not valid: " + "; ".join(found[:5]), file=sys.stderr)
        return 1
    if args.write:
        kc = _kit_common()
        kc.write_json(outputs / kc.SETTINGS_FILE, settings)
        kc.write_json(outputs / "checks" / "settings-pick.json", evidence)
        print(f"wrote {outputs / kc.SETTINGS_FILE} and checks/settings-pick.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
