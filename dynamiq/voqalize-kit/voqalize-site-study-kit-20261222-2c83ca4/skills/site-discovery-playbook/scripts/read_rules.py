"""What DISCOVERY may read: the one rule pages.py, probe.py, check_facts.py and the test
kit's page reads share (CURRENT RULES 7, Abhishek 2026-10-15, K1).

Discovery runs logged out. It may OPEN the site's private-path pages (account, login,
register, order status / lookup, wishlist, addresses: sitekit `is_private_path`) READ-ONLY,
to map where they are, their labels and their sections, so the brain can point visitors
there. It never types into them, never submits, never logs in or registers: every helper
sends GET (HEAD, OPTIONS) only, and on a private page pages.py freezes the form controls
and refuses form submission before any --js / --inject code runs (`FREEZE_FORMS_JS`).

Still refused for reads: every other refused path (COMMIT: checkout, payment, cart
changes, logout of a session we never have ...; sitekit `is_refused_path` on a path that
is not private). A path that is both (a login form's path) is a private page: read-only.

The LIVE widget is unchanged: sitekit's `is_private_path` and the snippet's executor
(`refusedUrl`) still refuse a visitor's private pages at call time; this module is used by
the discovery helpers only, never by the runtime.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable, Iterable
from html.parser import HTMLParser
from pathlib import Path
from typing import Final
from urllib.parse import unquote, urljoin, urlsplit

#: Runs on a private page before any --js / --inject code: every form control read-only
#: and disabled, and every way to submit a form refused (logged out, read-only: K1).
FREEZE_FORMS_JS: Final = """() => {
  const refuse = () => { throw new Error("voqalize discovery: forms on private pages are never submitted"); };
  for (const el of document.querySelectorAll("input, textarea, select, button")) {
    el.setAttribute("readonly", "");
    el.setAttribute("disabled", "");
  }
  for (const f of document.querySelectorAll("form")) {
    f.addEventListener("submit", (e) => { e.preventDefault(); e.stopImmediatePropagation(); }, true);
  }
  HTMLFormElement.prototype.submit = refuse;
  HTMLFormElement.prototype.requestSubmit = refuse;
  return true;
}"""


def read_refusal(
    url: str,
    *,
    is_private: Callable[[str], bool],
    is_refused: Callable[[str], bool],
) -> str | None:
    """Why discovery may not READ `url`, or None. Private pages may be read (logged out,
    read-only); refused paths that are not private may not."""
    if is_private(url):
        return None
    if is_refused(url):
        return "a refused path (a COMMIT step: never opened)"
    return None


def is_private_read(url: str, *, is_private: Callable[[str], bool]) -> bool:
    """A private page discovery reads read-only (no typing, no submit)."""
    return is_private(url)


# ─── Never sampled: pages our scripts never pick to fetch (test run 2, #12) ────
#
# A SAMPLE is a page a script picks by itself to read: probe.py's JSON-LD samples, the
# inventory's page-type samples and one-off pages, the test kit's page-type reads and the
# page a tool or a component is proven on. It is never a checkout, login or account page
# (sitekit's `is_refused_path` / `is_private_path`, and the words below in the languages
# sitekit's labels read: en, es, pt, fr, de, it, nl, by whole words of one path segment),
# nor one the site's own refusals list (report.md `### Site-specific refusals`, P3's
# `$VQ_WORK/site-refusals.md`). A page the agent maps on purpose (a page-map entry) is not
# a sample: the executor's own refusals judge it.
#
# A payment page is judged by what the page does, never by a word in its URL (Confuturo
# study, 2026-11-10: `/atencion-al-cliente/pago-de-pension`, a public pension payment
# calendar with no form, went unread because "pago" was in its path). A page ABOUT paying
# (how, where and when to pay) is read and sampled like any other page. A page that TAKES
# a payment (`payment_page`: a payment provider's form or frame, card fields, a form that
# posts to a checkout or payment path) is sampled too (owner 2026-11-10: payment-page
# forms follow the form rule): its own form is mapped and proven like any form, its send
# never made by the study, and the payment provider never followed. sitekit's refused
# paths (`/checkout`, `/pay`, `/payments` ...) are never opened at all.

#: Path words (accents dropped, lower case, a segment cut at `-`, `_`, `.` and case
#: changes) that mark a page never sampled, with what it is. Phrases are space-joined.
NEVER_SAMPLE_WORDS: Final[dict[str, str]] = {
    **dict.fromkeys(
        ("checkout", "checkouts", "finalizar compra", "finalizar pedido", "kasse", "cassa"),
        "a checkout page",
    ),
    **dict.fromkeys(
        (
            "login", "log in", "logon", "signin", "sign in", "iniciar sesion",
            "inicia sesion", "iniciar sessao", "anmelden", "connexion", "se connecter",
            "accedi", "inloggen",
        ),
        "a login page",
    ),
    **dict.fromkeys(
        (
            "account", "my account", "myaccount", "mi cuenta", "micuenta", "minha conta",
            "mon compte", "mein konto", "il mio account", "mijn account", "area clientes",
            "area cliente", "espace client",
        ),
        "an account page",
    ),
}  # fmt: skip

_CAMEL: Final = re.compile(r"([a-z0-9])([A-Z])")
_NON_WORD: Final = re.compile(r"[^a-z0-9]+")


def _segment_words(segment: str) -> str:
    """A path segment as space-joined lower-case words: "Recarga-Fácil" -> "recarga facil"."""
    text = unicodedata.normalize("NFKD", unquote(segment))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = _CAMEL.sub(r"\1 \2", text).lower()
    return " ".join(w for w in _NON_WORD.split(text) if w)


def _route_paths(url: str) -> list[str]:
    """The path of `url`, and a hash-routed app's route (`/#/checkout`, `#!/pago`)."""
    parts = urlsplit(url)
    paths = [parts.path or "/"]
    frag = parts.fragment
    if frag.startswith(("/", "!")):
        paths.append(urlsplit(frag.lstrip("!")).path)
    return paths


def never_sample_word(url: str) -> str | None:
    """What kind of page a path word of `url` names (`NEVER_SAMPLE_WORDS`), or None.
    Whole words of one segment only ("/blog/paying-it-forward" is no payment page); the
    query is never read."""
    for path in _route_paths(url):
        for segment in path.split("/"):
            padded = f" {_segment_words(segment)} "
            if not padded.strip():
                continue
            for word, kind in NEVER_SAMPLE_WORDS.items():
                if f" {word} " in padded:
                    return f"{kind} ({word!r} in its path)"
    return None


#: A backticked url_pattern or path in a refusals table row: `^/...` (a regex on the
#: path), `/...` (that page and everything under it) or `https://host/...`.
_TICKED: Final = re.compile(r"`([^`]+)`")
_REFUSALS_HEADING: Final = re.compile(r"^#{2,4}\s+site-specific refusals\b", re.I)


def _first_cell(line: str) -> str:
    """A table row's first cell: up to the first `|` outside backticks (a url_pattern's
    alternation, `^/(a|b)$`, stays whole), or ``\\|``."""
    body = line.strip()[1:]
    ticked = False
    for i, ch in enumerate(body):
        if ch == "`":
            ticked = not ticked
        elif ch == "|" and not ticked and (i == 0 or body[i - 1] != "\\"):
            return body[:i]
    return body


def site_refusal_patterns(text: str, *, whole: bool = False) -> list[str]:
    """The url_patterns and paths a `### Site-specific refusals` table names in its first
    column (`whole`: the whole text is that list, as `$VQ_WORK/site-refusals.md`). A
    locator (`{"role": ...}`) is not a URL and is left out."""
    out: list[str] = []
    inside = whole
    for line in text.splitlines():
        if not whole and line.startswith("#"):
            inside = bool(_REFUSALS_HEADING.match(line))
            continue
        if not inside or not line.lstrip().startswith("|"):
            continue
        for token in _TICKED.findall(_first_cell(line)):
            token = token.strip()
            if token.startswith(("^", "/", "https://", "http://")) and not token.startswith("//"):
                out.append(token)
    return list(dict.fromkeys(out))


def load_site_refusals(paths: Iterable[Path]) -> list[str]:
    """The site's own refused url_patterns from these files (report.md, or a refusals
    list such as site-refusals.md); a missing or unreadable file gives none."""
    found: list[str] = []
    for p in paths:
        try:
            text = p.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        found += site_refusal_patterns(text, whole=p.name != "report.md")
    return list(dict.fromkeys(found))


def _norm_path(path: str) -> str:
    return "/" + "/".join(s for s in (path or "/").split("/") if s)


def site_refusal_match(url: str, patterns: Iterable[str]) -> str | None:
    """The first of the site's refused `patterns` that `url` matches, or None: a `^...`
    regex on the path (and on the path with its query, as url_patterns read), a path for
    that page and everything under it (trailing slash aside), an absolute URL on its own
    host only."""
    parts = urlsplit(url)
    path = parts.path or "/"
    with_query = path + (f"?{parts.query}" if parts.query else "")
    for pat in patterns:
        if pat.startswith("^"):
            try:
                if re.search(pat, path) or re.search(pat, with_query):
                    return pat
            except re.error:
                pass
            continue
        want = urlsplit(pat)
        if want.netloc and parts.netloc and want.netloc.lower() != parts.netloc.lower():
            continue
        base, here = _norm_path(want.path), _norm_path(path)
        if here == base or (base != "/" and here.startswith(base + "/")):
            return pat
    return None


def never_sample(
    url: str,
    *,
    is_private: Callable[[str], bool],
    is_refused: Callable[[str], bool],
    site_patterns: Iterable[str] = (),
) -> str | None:
    """Why our scripts never pick `url` as a sample to fetch on their own (a refused
    checkout or payment path, checkout, login and account pages, the site's own
    refusals), or None. A page that takes a payment is judged once read
    (`payment_page`), never by its URL's words."""
    if is_refused(url):
        return "a refused path (checkout, payment or a state change)"
    if is_private(url):
        return "a private page (account, login, orders)"
    if (kind := never_sample_word(url)) is not None:
        return kind
    if (pat := site_refusal_match(url, site_patterns)) is not None:
        return f"the site's own refusals list it ({pat})"
    return None


# ─── A page that takes a payment: judged by what it does ─────────────────────
#
# On the page's own served HTML (what its server sent, before any script ran: a payment
# provider's script that injects a hidden frame or an express button on a product page is
# not a payment page, as sitekit's `danger` does not count a GET of its script). Each
# signal is sitekit's own classification: a payment provider is `danger.request_dangers`'
# `payment_host` (a page load or a POST there, `refused.PAYMENT_HOST` without its
# telemetry), a checkout or payment path `refused.is_refused_path`, a card field an
# `autocomplete` card token or a field name `refused.is_secret_name` reads as a card's.

#: The `autocomplete` tokens of a card's own fields (the HTML standard's `cc-*`): the
#: number, the security code and the expiry. `cc-name` alone (a name) is not one.
CARD_AUTOCOMPLETE: Final = frozenset(
    {"cc-number", "cc-csc", "cc-exp", "cc-exp-month", "cc-exp-year", "cc-type"}
)
#: A word of a secret field's name (`refused.is_secret_name`) that makes it a card's.
_CARD_WORD: Final = re.compile(r"\b(?:card|cc|cvv|cvc|csc|exp[a-z]*)\b")
_HIDDEN_STYLE: Final = re.compile(r"display\s*:\s*none|visibility\s*:\s*hidden", re.I)


class _PaymentSignals(HTMLParser):
    """What in a page's served HTML takes a payment (`payment_page`)."""

    def __init__(self, url: str) -> None:
        super().__init__(convert_charrefs=True)
        self.url = url
        self.host = (urlsplit(url).hostname or "").lower()
        self.found: list[str] = []
        self._inert = 0  # inside <template> / <noscript>: never shown as markup

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("template", "noscript"):
            self._inert += 1
            return
        if self._inert:
            return
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "form":
            method = "POST" if a.get("method", "").lower() == "post" else "GET"
            self._target(a.get("action", ""), method, "a form")
        elif tag in ("button", "input") and a.get("formaction"):
            self._target(a["formaction"], (a.get("formmethod") or "POST").upper(), "a button")
        field = _card_field(a) if tag in ("input", "select") else None
        if field is not None and a.get("type", "").lower() != "hidden":
            self.found.append(f"card fields ({field})")
        if tag == "iframe" and (src := a.get("src", "").strip()) and not _hidden(a):
            frame = urljoin(self.url, src)
            if _payment_host(frame, self.host, document=True):
                self.found.append(f"a payment provider's frame ({urlsplit(frame).hostname})")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("template", "noscript") and self._inert:
            self._inert -= 1

    def _target(self, action: str, method: str, what: str) -> None:
        target = urljoin(self.url, action.strip()) if action.strip() else self.url
        if not target.lower().startswith(("http://", "https://")):
            return
        from sitekit.refused import is_refused_path

        # A form's send loads a page (a document). A product's add-to-cart form and the
        # cart's own form are not payment forms: only a checkout, payment or state path is.
        if _payment_host(target, self.host, method=method, document=True):
            self.found.append(
                f"{what} that posts to a payment provider ({urlsplit(target).hostname})"
            )
        elif target != self.url and is_refused_path(
            target, inside_add_to_cart=True, inside_cart_edit=True, cart_form=True
        ):
            self.found.append(
                f"{what} that posts to a checkout or payment path ({urlsplit(target).path})"
            )


def _payment_host(url: str, page_host: str, *, method: str = "GET", document: bool) -> bool:
    from sitekit.danger import request_dangers

    return "payment_host" in request_dangers(
        {"method": method, "url": url, "document": document, "page_host": page_host}
    )


def _card_field(attrs: dict[str, str]) -> str | None:
    """The card part a form field holds (its autocomplete token or its name), or None."""
    from sitekit.refused import is_secret_name, words

    for token in attrs.get("autocomplete", "").lower().split():
        if token in CARD_AUTOCOMPLETE:
            return token
    for key in ("name", "id", "aria-label"):
        name = attrs.get(key, "")
        if name and is_secret_name(name) and _CARD_WORD.search(words(name)):
            return name[:40]
    return None


def _hidden(attrs: dict[str, str]) -> bool:
    if "hidden" in attrs or attrs.get("aria-hidden", "").lower() == "true":
        return True
    if _HIDDEN_STYLE.search(attrs.get("style", "")):
        return True
    return attrs.get("width", "").strip() in ("0", "1") or attrs.get("height", "").strip() in (
        "0",
        "1",
    )


def payment_page(html: str, url: str) -> str | None:
    """Why the page at `url` TAKES a payment, from its served `html`, or None: a form (or
    a button's `formaction`) that posts to a payment provider or to a checkout or payment
    path, card fields, a payment provider's visible frame. A page that only tells how,
    where or when to pay (a payment calendar, "ways to pay") is no payment page: it is
    read, sampled and quoted like any other page. A payment page is sampled too (owner
    2026-11-10): its own form follows the form rule; its send is never made by the study."""
    parser = _PaymentSignals(url)
    try:
        parser.feed(html)
        parser.close()
    except Exception:  # a malformed page: what was read so far counts
        pass
    if not parser.found:
        return None
    return f"a page that takes a payment: {parser.found[0]}"
