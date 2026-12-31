"""P7 check 5: which tier answers each visitor question -> checks/coverage.json + knowledge/coverage.md.

    python coverage.py [BUNDLE]                 # default /mnt/session/outputs

The tiers and numbers are sitekit's (`sitekit.coverage`, spec §1.6):

    answered_by     follow_up_in   tier
    ["L1"]          -              L1
    ["L1"]          "l2/<topic>"   L1 thin   (L1 answers as asked; the follow-up is in one L2)
    ["l2/<topic>"]  -              L2:<topic>
    ["page_note"] / ["live:search"] / ["live:page"]      live
    []              -              unanswered

`l1_or_live_pct` counts L1, L1 thin and live; `one_lookup_pct` every answered
question (`answered_by` holds at most one target, so no question needs two L2
files). Below 80 % / 98 % the report is `warn` (exit 0; the grader penalises).
It fails (exit 1) when a question points at a topic the L2 menu lacks, or its
`evidence` is not a substring of the file said to answer it.

Two more kit rules (H4, a shop eval run of 2026-10-14):

- `topic_without_question` (error, exit 1): every L1 topic (a labelled bullet under L1's
  `## Facts by topic`, `- Payments: ...`) and every L2 topic in
  `knowledge/l2/topics.json` has at least one question. An L1 topic counts as asked when a
  question's evidence is on its line, its `topic` shares a keyword with the label, or its
  text does (the keyword matching below). An L2 topic counts when a question is answered
  by it or follows up in it.
- `evidence_misses_key_term` (warning; the answer still counts): an L1 answer quotes an L1
  topic line whose label shares no key term with the question (its text or `topic`) while
  another topic line's label does, and the quoted line leaves a question
  keyword unanswered (q048 "Do you sell gift cards?" answered with "Final sale: gift cards,
  insoles ... cannot be returned" next to a "Gift card cash back" line: the quote names gift
  cards but is about final sale).

The kit adds three rules on top of sitekit (each REJECTS the answer: the question
is counted as unanswered and a warning names it and says why; exit stays 0):

1. `evidence_off_question`: the evidence must address the question. The test is
   keyword overlap. Both sides are lowercased (NFKC, casefold), split into words,
   cleared of STOP_WORDS (English function words and question words) and lightly
   stemmed (`returns`/`returned` -> `return`, `colour` -> `color`). The evidence
   is read with what introduces it in its file: its `##` section heading and the
   start of its line up to the evidence (a bullet's label such as `- Returns:`),
   never the text after it. Two words match when equal, when the shorter (4+
   letters) is inside the longer (`worn` in `unworn`), when they start with the same
   COMMON_PREFIX_LEN (7) letters (`subscribing` / `subscription`), or when both sit in one
   CONCEPTS group (`talk` and `email` are both ways of reaching a person; `where`
   asks for a location and an `Address:` line gives one).
   THRESHOLD: at least MIN_SHARED_KEYWORDS (1) matched keyword on the evidence's
   own line (its label included), or 2 when the section heading has to supply one:
   a heading alone ("Shipping and returns") says what the section is about, not
   that this line answers the question. Evidence is short (at most 300 chars), so
   one shared keyword or concept on the line is the lowest bar that still catches a
   quote taken from an unrelated line; a higher bar rejects good short answers
   ("Address: ..." for "Where is the clinic?"). It is a heuristic: evidence that
   shares a word but answers something else ("we ship to the US" for "Do you ship
   to Brazil?") passes here and is the grader's (R7) to judge. A question with no
   keywords left after the stop words (rare) is not judged. The lexicon is
   English; other languages are still matched word for word.
2. `not_said_without_route`: an answer whose evidence says the site does not say
   ("not described on the pages read", "not stated here", "not specified",
   "unknown", "no info", "the pages are silent", "<anyone> doesn't say", "the site
   does not name ...", "gives no ...") is unanswered unless the evidence itself
   points to a contact route: a named form, live chat, WhatsApp, a helpline, "by
   email / by phone", or an email address or phone number that L1 lists in its
   contact section (a `#` heading about contact, help, support or customer
   service; never a press, careers or investor line). "Ask a person" alone is not
   a route. Quote the route in the evidence ("...; email help@shop.example").
   The route must also be one the site gives for this question's topic: unless the
   question asks to reach a person (a word of the CONCEPTS `contact` group: talk,
   email, phone, someone ...), the route counts only when the site pairs it with the
   topic, that is when it sits on another knowledge line (L1 or an L2 file) whose
   label, or whose section heading (never the contact section's), shares a keyword or
   concept with the question, or in a `facts.jsonl` quote that does (its topic or its
   words), or when a named route's own words do ("booking form" for a booking
   question). A route from a generic contact line (`- Email:`, `- Phone:`,
   `- Contact:`, `- Enquiries:`, `- General:`) counts for reach-a-person questions
   only: the site's general email added to a pricing question is unanswered. The
   evidence's own line never pairs it (that is the line under judgement).
3. `not_said_page_unread` (checked first): an answer whose evidence says the site does
   not say is unanswered, route or not, when the site has a page about the question that
   no load read. The pages are the page map (`adapter.json` `pages` and `listings`, with
   their labels), discovery's inventory (`page_inventory` samples and `one_off_pages`) and
   probe.py's inventory of the sitemaps (`$VQ_WORK/probe/inventory.json` `kept`,
   `one_off_pages`, `navigation`; never its `never_sampled` or `private_pages`); read means
   a line of `checks/pages.jsonl` loaded that path. A page is about the question when the
   words of its last path segment and its label (4+ letters, function words left out)
   match at least two of the question's keywords (its text and `topic`), or the page's one word itself
   when it has only one (Confuturo 2026-11-10: "Cuota mortuoria: sus
   requisitos no están en las páginas leídas" while `/atencion-al-cliente/solicitud-cuota-
   mortuaria` was in the sitemap and never read). The warning names the page to read.
   Without `checks/pages.jsonl` the rule is skipped. For this rule the "does not say"
   phrases are English plus the common Spanish, Portuguese and French ones ("no están en
   las páginas leídas", "no publicado", "não informado", "ne ... pas sur le site"), read
   with accents folded; rules 1 and 2 read English only (their contact lexicon is).

Writes `knowledge/coverage.md` (the table, then the result paragraph, then the
rejected answers). A blocked bundle has no questions: the report is `skipped`
and nothing is written there. `kit_coverage(bundle)` is the same computation
for other scripts (finalize).
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import os
import re
import sys
import unicodedata
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final
from urllib.parse import urlsplit

# The skill directory is uploaded as is: never leave __pycache__ in it.
sys.dont_write_bytecode = True

from kit_common import bundle_arg, is_blocked, require_sitekit, write_text  # noqa: E402

require_sitekit()

from pydantic import ValidationError  # noqa: E402

from sitekit import limits  # noqa: E402
from sitekit.base import parse_json  # noqa: E402
from sitekit.bundle import L2Menu, Question, Questions  # noqa: E402
from sitekit.checks import (  # noqa: E402
    CheckIssue,
    CoverageCheck,
    CoverageMetrics,
    CoverageTiers,
    render_check_report,
)
from sitekit.coverage import (  # noqa: E402
    L2_PREFIX,
    CoverageResult,
    coverage_report,
    coverage_tiers,
    render_coverage_md,
)

# ─── Evidence must address the question ──────────────────────────────────────

#: At least this many question keywords must match the evidence (see the module doc).
MIN_SHARED_KEYWORDS: Final = 1
#: The shorter word must be this long to match inside a longer one (`worn` in `unworn`).
MIN_CONTAINED_LEN: Final = 4
# Two words of one family past the stemmer (subscribing / subscription) share this many
# leading letters.
COMMON_PREFIX_LEN: Final = 7

STOP_WORDS: Final = frozenset(
    """
    a an the and or but if then so than to of in on at by for from with without about as into
    up down out over off any some all more most much many also just not no yes too either
    please want wanted need needs like would could should can will may might must shall
    do does did done doing is are was were be been being am have has had having get gets got
    i me my mine myself we us our ours you your yours yourself it its itself they them their
    this that these those there here what which who whom whose when where why how
    anyone anything something one ones thing things know tell let find give make
    im ive dont don doesn didn isn aren won can't t s m ve ll re d
    ok okay hi hello thanks thank sure really very still even ever
    """.split()  # noqa: SIM905  (a word list reads better as words)
)

#: Words that mean the same kind of thing in visitor questions and knowledge. A
#: question word and an evidence word in one group match. General retail and
#: service vocabulary only; never one site's terms.
CONCEPTS: Final[dict[str, tuple[str, ...]]] = {
    "contact": (
        "contact",
        "talk",
        "speak",
        "reach",
        "call",
        "phone",
        "telephone",
        "email",
        "mail",
        "human",
        "person",
        "someone",
        "agent",
        "chat",
        "whatsapp",
        "complain",
        "complaint",
        "support",
        "helpline",
        "representative",
        "staff",
        "team",
    ),
    "location": (
        "where",
        "locate",
        "location",
        "address",
        "based",
        "situated",
        "direction",
        "identity",
        "operate",
        "branch",
        "city",
        "country",
        "region",
    ),
    "time": (
        "when",
        "timing",
        "time",
        "hour",
        "open",
        "close",
        "schedule",
        "today",
        "day",
        "week",
        "month",
        "year",
        "long",
        "fast",
        "quick",
        "soon",
        "wait",
        "next",
        "available",
        "earliest",
        "date",
    ),
    "store": ("shop", "store", "outlet", "showroom", "branch", "walk", "visit", "online"),
    "appointment": (
        "appointment",
        "visit",
        "sitting",
        "session",
        "consultation",
        "booking",
        "book",
        "slot",
    ),
    "offer": (
        "sell",
        "sold",
        "offer",
        "offering",
        "carry",
        "range",
        "kind",
        "type",
        "product",
        "category",
        "collection",
        "service",
        "speciality",
        "specialty",
        "department",
        "clothes",
        "clothing",
        "apparel",
        "garment",
    ),
    "money": (
        "money",
        "refund",
        "reimburse",
        "card",
        "pay",
        "payment",
        "paid",
        "charge",
        "fee",
        "cost",
        "price",
        "cash",
        "cod",
        "insurance",
        "insurer",
        "bill",
        "excess",
    ),
    "damage": (
        "torn",
        "damage",
        "damaged",
        "broken",
        "defect",
        "defective",
        "faulty",
        "wrong",
        "crack",
        "cracked",
        "ripped",
    ),
    "custom": (
        "alter",
        "alteration",
        "custom",
        "tailor",
        "measure",
        "embroider",
        "monogram",
        "personalise",
        "personalize",
        "engrave",
    ),
    "privacy": ("privacy", "personal", "information", "data"),
    "sustainability": (
        "sustainability",
        "sustainable",
        "environment",
        "environmental",
        "eco",
        "recycled",
        "natural",
        "carbon",
        "planet",
        "climate",
    ),
    "origin": ("made", "manufacture", "factory", "produce", "source", "origin"),
    "health": (
        "pain",
        "hurt",
        "ache",
        "toothache",
        "headache",
        "rash",
        "serious",
        "symptom",
        "recover",
        "recovery",
        "surgery",
        "sick",
        "ill",
        "injury",
        "emergency",
        "urgent",
        "health",
        "medical",
        "problem",
        "condition",
        "treatment",
        "diagnosis",
    ),
    "clinician": (
        "doctor",
        "specialist",
        "surgeon",
        "consultant",
        "physician",
        "dentist",
        "clinician",
        "speciality",
        "specialty",
    ),
    "hygiene": ("hygiene", "hygienic", "clean", "sterile", "sterilise", "sterilize", "disinfect"),
}

#: Question words that are stop words yet ask for a concept ("where" -> location).
QUESTION_CUES: Final = {"where": "location", "when": "time"}

_WORD: Final = re.compile(r"\w+")


def _stem(word: str) -> str:
    """A light, symmetric English stem: plural and verb endings, British spellings."""
    if len(word) >= 5 and word.endswith("our"):
        word = word[:-3] + "or"  # colour -> color
    if len(word) >= 5 and word.endswith("re") and word[-3] not in "aeiouy":
        word = word[:-2] + "er"  # fibre -> fiber, centre -> center (never store, sure)
    for _ in range(2):  # offerings -> offering -> offer
        if word.endswith(("ss", "us", "is")):
            break  # access, status, analysis
        for suffix, repl in (("ies", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("s", "")):
            if word.endswith(suffix) and len(word) - len(suffix) + len(repl) >= 3:
                word = word[: -len(suffix)] + repl
                break
    if word.endswith("e") and len(word) >= 4:
        word = word[:-1]
    return word


def _words(text: str) -> list[str]:
    return _WORD.findall(unicodedata.normalize("NFKC", text).casefold())


def keywords(text: str) -> set[str]:
    """`text`'s content words, stemmed (stop words and one-letter ASCII words dropped)."""
    return {
        _stem(w) for w in _words(text) if w not in STOP_WORDS and not (len(w) == 1 and w.isascii())
    }


def _same_word(a: str, b: str) -> bool:
    if a == b:
        return True
    short, long_ = sorted((a, b), key=len)
    if len(short) >= MIN_CONTAINED_LEN and short in long_:
        return True
    return len(short) >= COMMON_PREFIX_LEN and long_.startswith(short[:COMMON_PREFIX_LEN])


_CONCEPT_STEMS: Final = tuple(
    (name, frozenset(_stem(m) for m in members)) for name, members in CONCEPTS.items()
)


def _concepts(word: str) -> frozenset[str]:
    """The CONCEPTS groups `word` (a stem) belongs to, matching as `_same_word` does."""
    return frozenset(
        name for name, stems in _CONCEPT_STEMS if any(_same_word(word, s) for s in stems)
    )


def question_terms(text: str) -> tuple[set[str], set[str]]:
    """(keywords, concepts asked by stop-word cues such as `where`)."""
    cues = {QUESTION_CUES[w] for w in _words(text) if w in QUESTION_CUES}
    return keywords(text), cues


def shared_keywords(question: str, context: str) -> list[str]:
    """The question's keywords (and cue concepts, as `<concept>`) that `context` addresses."""
    q_words, cues = question_terms(question)
    c_words = keywords(context)
    c_concepts: set[str] = set().union(*(_concepts(w) for w in c_words)) if c_words else set()
    hits = [
        w
        for w in sorted(q_words)
        if any(_same_word(w, c) for c in c_words) or _concepts(w) & c_concepts
    ]
    hits += [f"<{c}>" for c in sorted(cues) if c in c_concepts]
    return hits


def evidence_parts(text: str, evidence: str) -> tuple[str, str]:
    """(its `#` heading, its line up to the end of the evidence) where `evidence` sits."""
    at = text.find(evidence)
    if at < 0:
        return "", evidence
    line_start = text.rfind("\n", 0, at) + 1
    heading = next(
        (ln for ln in reversed(text[:line_start].splitlines()) if ln.lstrip().startswith("#")),
        "",
    )
    return heading.lstrip("# "), text[line_start : at + len(evidence)]


def evidence_context(text: str, evidence: str) -> str:
    """The evidence with what introduces it: its `#` heading and its line up to the evidence."""
    heading, line = evidence_parts(text, evidence)
    return f"{heading}\n{line}" if heading or line != evidence else evidence


# ─── "The pages don't say" counts only with a contact route ───────────────────

_SAY: Final = (
    r"(?:described|stated|listed|published|mentioned|given|shown|covered|named|specified"
    r"|answered|explained|provided)"
)
_SAY_VERB: Final = r"(?:say|state|describe|list|mention|give|name|cover|show|specify|publish)"
NOT_SAID: Final = re.compile(
    rf"\bnot\s+(?:\w+\s+){{0,2}}?{_SAY}\b(?:\s+\w+){{0,3}}?\s+(?:on|in|by|from)\s+the\s+"
    r"(?:pages?|site|website)\b"
    rf"|\bnot\s+{_SAY}\s+here\b"
    rf"|\b(?:pages?|site|website)\s+(?:\w+\s+){{0,2}}?(?:does|do)\s*(?:not|n't|n\u2019t)\s+{_SAY_VERB}\b"
    r"|\b(?:pages?|site|website)\s+(?:\w+\s+){0,2}?(?:says|states|gives|lists|names|shows)"
    r"\s+nothing\b"
    r"|\b(?:gives|names|lists|states|publishes|shows)\s+no\b"
    r"|\bno\s+(?:information|details?|mention)\s+(?:of|about|on)\b"
    r"|\bnot\s+(?:specified|stated|known)\b"
    rf"|\b(?:is|are)\s*(?:not|n't|n\u2019t)\s+(?:\w+\s+)?{_SAY}\b"
    r"|\bunknown\b"
    r"|\bno\s+info(?:rmation)?\b"
    r"|\b(?:is|are)\s+silent\b"
    r"|\b(?:does|do|did)\s*(?:not|n't|n\u2019t)\s+say\b",
    re.IGNORECASE,
)
#: The same in Spanish, Portuguese and French, matched on the folded text (`_fold`:
#: lower case, accents dropped): "no est\u00e1n en las p\u00e1ginas le\u00eddas", "las p\u00e1ginas no lo
#: explican", "no publicado", "n\u00e3o informado", "ne figure pas sur le site".
_SAY_ES_PT: Final = (
    r"(?:dicen?|indican?|explican?|describen?|mencionan?|publican?|detallan?|especifican?"
    r"|informan?|dizem?|explicam?|descrevem?|mencionam?|informam?)"
)
_SAID_ES_PT_FR: Final = r"(?:publicad|indicad|especificad|informad|detallad|descrit|mencionad)"
NOT_SAID_OTHER: Final = re.compile(
    r"\bno\s+(?:\w+\s+){0,3}?(?:esta|estan|aparece|aparecen|figura|figuran|consta|constan)\s+"
    r"(?:\w+\s+){0,2}?en\s+(?:las?|los?|el|este|esta)\s+(?:paginas?|sitio|web)\b"
    rf"|\b(?:paginas?|sitio|site|web)\s+(?:\w+\s+){{0,2}}?n(?:o|ao)\s+(?:\w+\s+)?{_SAY_ES_PT}\b"
    rf"|\bn(?:o|ao)\s+(?:(?:esta|estan|estao|fue|foi)\s+)?{_SAID_ES_PT_FR}[oa]s?\b"
    r"|\bno\s+se\s+(?:indica|especifica|publica|menciona|detalla|informa|explica|describe)n?\b"
    r"|\bnao\s+(?:esta|estao|aparece|aparecem|consta|constam)\s+(?:\w+\s+){0,2}?n[ao]s?\s+"
    r"(?:paginas?|site)\b"
    r"|\bne\s+(?:\w+\s+){0,3}?(?:pas|rien)\b(?:\s+\w+){0,3}?\s+(?:sur|dans)\s+(?:les?|la|ce)\s+"
    r"(?:pages?|site)\b"
    r"|\bnon\s+(?:precise|indique|publie|mentionne|communique)e?s?\b"
)


def _fold(text: str) -> str:
    """Lower case with accents dropped (NFKD, combining marks removed)."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def not_said(text: str) -> re.Match[str] | None:
    """Where `text` says the site does not say: NOT_SAID on the text as written, else
    NOT_SAID_OTHER on its folded form (the match then quotes the folded words)."""
    return NOT_SAID.search(text) or NOT_SAID_OTHER.search(_fold(text))


_EMAIL: Final = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_PHONE: Final = re.compile(r"\+?\d[\d\s().\-\u2011\u2013]{5,}\d")
CONTACT_WORDS: Final = re.compile(
    r"\b(?:contact|enquiry|inquiry|request|booking|appointment|support|callback|call-back"
    r"|feedback|complaints?)\s+form\b"
    r"|\bcontact\s+(?:page|us)\b"
    r"|\blive\s+chat\b|\bchat\s+(?:widget|window|button|box|with)\b"
    r"|\bwhats\s?app\b|\bhelp\s?line\b|\bhotline\b|\bhelp\s?desk\b"
    r"|\bcall\s+(?:us|the)\b"
    r"|\b(?:by|via|through|use|send\s+an?|write\s+an?)\s+(?:e-?mail|phone|telephone)\b",
    re.IGNORECASE,
)


# A `#` heading for the section where L1 lists how to reach the site.
CONTACT_HEADING: Final = re.compile(
    r"contact|reach|support|help|customer\s+(?:care|service)|get\s+in\s+touch|talk\s+to",
    re.IGNORECASE,
)
# Lines (or text just before an address) that are not a visitor's route.
NOT_A_ROUTE: Final = re.compile(
    r"\b(?:press|media|careers?|jobs?|recruit\w*|investors?|wholesale|partner\w*|affiliates?"
    r"|sponsor\w*)\b",
    re.IGNORECASE,
)


def _digits(text: str) -> str:
    return "".join(ch for ch in text if ch.isdigit())


def site_contacts(l1: str) -> set[str]:
    """Emails (lowercased) and phone numbers (digits) L1 lists in its contact section(s),
    leaving out press, careers, investor and similar lines."""
    out: set[str] = set()
    in_contact = False
    for line in l1.splitlines():
        if line.lstrip().startswith("#"):
            in_contact = bool(CONTACT_HEADING.search(line))
            continue
        if not in_contact or NOT_A_ROUTE.search(line):
            continue
        out |= {m.group(0).lower() for m in _EMAIL.finditer(line)}
        out |= {d for m in _PHONE.finditer(line) if len(d := _digits(m.group(0))) >= 7}
    return out


def has_contact_route(text: str, contacts: set[str] | None = None) -> bool:
    """A named route (form, chat, helpline, "by email" ...), or an email address / phone
    number (7+ digits). With `contacts` (site_contacts of L1), the address or number must be
    one of the site's own contacts, not introduced as a press / careers / ... contact."""
    if CONTACT_WORDS.search(text):
        return True

    def ok(found: str, start: int) -> bool:
        if NOT_A_ROUTE.search(text[max(0, start - 40) : start]):
            return False
        return contacts is None or found in contacts

    for m in _EMAIL.finditer(text):
        if ok(m.group(0).lower(), m.start()):
            return True
    for m in _PHONE.finditer(text):
        digits = _digits(m.group(0))
        if len(digits) < 7:
            continue
        if contacts is None:
            if ok(digits, m.start()):
                return True
        elif not NOT_A_ROUTE.search(text[max(0, m.start() - 40) : m.start()]) and any(
            c.isdigit() and (c.endswith(digits[-7:]) or digits.endswith(c[-7:])) for c in contacts
        ):
            return True
    return False


# ─── A route counts only for the topic the site gives it for ─────────────────

#: A contact line's label that names a way of reaching the site, not a topic: its route
#: is the site's general contact, for reach-a-person questions only.
GENERIC_CONTACT_LABEL: Final = re.compile(
    r"^(?:general\s+)?(?:e-?mails?|phones?|telephones?|tel|mobile|contact(?:\s+us|\s+details)?"
    r"|enquir(?:y|ies)|inquir(?:y|ies)|general|info(?:rmation)?|customer\s+(?:service|care)"
    r"|support|help|whats\s?app|chat|call(?:\s+us)?|office|head\s+office|address)$",
    re.IGNORECASE,
)


def asks_for_a_person(question: str) -> bool:
    """Whether the question asks to reach a person: a word of the CONCEPTS `contact`
    group (talk, speak, email, phone, someone, human, ...)."""
    return any("contact" in _concepts(w) for w in keywords(question))


def _route_tokens(evidence: str) -> list[tuple[str, str]]:
    """The routes the evidence names: ("email", address), ("phone", last 7 digits) and
    ("named", the words of a named route such as "booking form" or "live chat")."""
    out: list[tuple[str, str]] = [("email", m.group(0).lower()) for m in _EMAIL.finditer(evidence)]
    out += [
        ("phone", d[-7:]) for m in _PHONE.finditer(evidence) if len(d := _digits(m.group(0))) >= 7
    ]
    out += [("named", m.group(0)) for m in CONTACT_WORDS.finditer(evidence)]
    return out


def _holds(text: str, kind: str, value: str) -> bool:
    if kind == "email":
        return value in text.lower()
    if kind == "phone":
        return any(_digits(m.group(0)).endswith(value) for m in _PHONE.finditer(text))
    return value.casefold() in text.casefold()


def _without_routes(text: str) -> str:
    return CONTACT_WORDS.sub(" ", _PHONE.sub(" ", _EMAIL.sub(" ", text)))


def _plain_topic(topic: str) -> str:
    return topic.replace("_", " ").replace("-", " ").strip()


def paired_route(
    question: str,
    evidence: str,
    knowledge: Mapping[str, str],
    facts: Sequence[tuple[str, str]] = (),
) -> bool:
    """Whether a route the evidence names is one the site gives for the question's topic
    (see the module doc): a named route whose own words share a keyword with the question;
    or the route on another knowledge line whose label (not a generic contact label) or
    section heading (not the contact section) shares one; or in a fact quote whose topic
    or words do."""
    routes = _route_tokens(evidence)
    if any(kind == "named" and shared_keywords(question, v) for kind, v in routes):
        return True
    for text in knowledge.values():
        heading = ""
        for line in text.splitlines():
            if line.lstrip().startswith("#"):
                heading = line.lstrip("# ").strip()
                continue
            if evidence in line or not any(_holds(line, k, v) for k, v in routes):
                continue
            label = line_label(line)
            about = label if label is not None else _without_routes(line)
            if not (label and GENERIC_CONTACT_LABEL.match(label)) and shared_keywords(
                question, about
            ):
                return True
            if (
                heading
                and not CONTACT_HEADING.search(heading)
                and shared_keywords(question, heading)
            ):
                return True
    for topic, quote in facts:
        if not any(_holds(quote, k, v) for k, v in routes):
            continue
        about = _without_routes(quote)
        if topic and not GENERIC_CONTACT_LABEL.match(_plain_topic(topic)):
            about = f"{_plain_topic(topic)}\n{about}"
        if shared_keywords(question, about):
            return True
    return False


# ─── "The pages don't say" while a page about it was never read ──────────────

#: A page word must be this long to count (`de`, `la`, `the` say nothing of a topic).
PAGE_WORD_MIN_LEN: Final = 4
#: A page is about a question when this many of its words match (or all, when fewer).
PAGE_WORDS_MATCHED: Final = 2
#: Function and question words of other languages, left out of page and question words
#: (English ones are STOP_WORDS already).
OTHER_STOP_WORDS: Final = frozenset(
    """
    para como cual cuales cuando donde desde hasta entre sobre esta este estos estas esto
    puedo quiero tiene tienen hacer hacen hay mais pelo pela pelos pelas onde quando qual
    quais posso quero pour avec dans sont mais quoi quel quelle quels comment leur leurs
    sein oder wenn eine einer einen dass
    """.split()  # noqa: SIM905  (a word list reads better as words)
)


@dataclass(frozen=True)
class SitePage:
    """A page the site has (a path, and the page map's label when it has one)."""

    path: str
    label: str = ""


def page_path(url: str) -> str:
    """A URL's or path's pathname: no query, no trailing slash, "/" for the root."""
    parts = [s for s in (urlsplit(url).path or "/").split("/") if s]
    return "/" + "/".join(parts)


def _page_terms(text: str) -> set[str]:
    return {
        w
        for w in keywords(text.replace("-", " ").replace("_", " "))
        if len(w) >= PAGE_WORD_MIN_LEN and _fold(w) not in OTHER_STOP_WORDS
    }


def page_words(page: SitePage) -> set[str]:
    """The page's own words: its last path segment's and its label's."""
    last = page.path.rstrip("/").rsplit("/", 1)[-1]
    return _page_terms(f"{last} {page.label}")


def unread_page_about(q: Question, pages: Sequence[SitePage], read: set[str]) -> SitePage | None:
    """The unread page most about question `q` (see the module doc), or None."""
    asked = _page_terms(f"{q.text} {_plain_topic(q.topic or '')}")
    best: tuple[int, SitePage] | None = None
    for page in pages:
        if page.path == "/" or page.path in read:
            continue
        own = page_words(page)
        if not own:
            continue
        if len(own) == 1:
            # One word names the page: only that word itself counts ("dentists" is not
            # about "dentistry").
            hits = len(own & asked)
        else:
            hits = sum(1 for p in own if any(_same_word(w, p) for w in asked))
        if hits >= min(PAGE_WORDS_MATCHED, len(own)) and (best is None or hits > best[0]):
            best = (hits, page)
    return best[1] if best else None


# ─── Judging every L1 / L2 answer ────────────────────────────────────────────


@dataclass(frozen=True)
class Rejection:
    index: int
    question_id: str
    code: str  # evidence_off_question | not_said_without_route | not_said_page_unread
    message: str

    def issue(self) -> CheckIssue:
        return CheckIssue(
            code=self.code,
            severity="warning",
            path=f"questions.json:$.questions[{self.index}].evidence",
            message=self.message[:500],
        )


OFF_QUESTION: Final = "evidence_off_question"
NOT_SAID_RULE: Final = "not_said_without_route"
UNREAD_RULE: Final = "not_said_page_unread"


def judge(
    index: int,
    q: Question,
    knowledge: Mapping[str, str],
    facts: Sequence[tuple[str, str]] = (),
    pages: Sequence[SitePage] = (),
    read: set[str] | None = None,
) -> Rejection | None:
    """Why this L1 / L2 answer does not count, or None. Answers sitekit already refuses
    (no evidence, evidence not in the file, unknown target) are left to sitekit. `facts`
    is facts.jsonl as (topic, quote) pairs, where the site pairs a route with a topic;
    `pages` the site's pages and `read` the paths loaded (None: unknown, the unread-page
    rule is skipped)."""
    if not q.answered_by or q.evidence is None:
        return None
    target = q.answered_by[0]
    if target != "L1" and not target.startswith(L2_PREFIX):
        return None  # live answers carry no evidence
    text = knowledge.get(target)
    if text is None or q.evidence not in text:
        return None
    unsaid = not_said(q.evidence)
    if unsaid and read is not None and (page := unread_page_about(q, pages, read)):
        name = f"{page.label} ({page.path})" if page.label else page.path
        return Rejection(
            index,
            q.id,
            UNREAD_RULE,
            f"{q.id}: the evidence says the site does not say ({unsaid.group(0)!r}), but the"
            f" site has a page about it that was never read: {name}. Read that page and"
            " answer from it; counted unanswered until then",
        )
    # The route rules read English only (their contact lexicon is English).
    said = NOT_SAID.search(q.evidence)
    if said and not has_contact_route(q.evidence, site_contacts(knowledge.get("L1", ""))):
        return Rejection(
            index,
            q.id,
            NOT_SAID_RULE,
            f"{q.id}: the evidence says the site does not say ({said.group(0)!r}) and names"
            " no contact route; counted unanswered. Quote the route in the evidence (a form,"
            " live chat, or an email / phone number from L1's contact section), or set"
            " answered_by [] if there is none",
        )
    if (
        said
        and not asks_for_a_person(q.text)
        and not paired_route(f"{q.text}\n{q.topic}", q.evidence, knowledge, facts)
    ):
        return Rejection(
            index,
            q.id,
            NOT_SAID_RULE,
            f"{q.id}: the evidence says the site does not say ({said.group(0)!r}) and adds a"
            " contact route the site does not give for this topic (a general contact counts"
            " only for questions about reaching a person); counted unanswered. Quote a route"
            " only where the site pairs it with this topic (its own knowledge line or a"
            " fact), or set answered_by []",
        )
    q_words, cues = question_terms(q.text)
    if not q_words and not cues:
        return None  # nothing left to compare
    heading, line = evidence_parts(text, q.evidence)
    on_line = shared_keywords(q.text, line)
    with_heading = shared_keywords(q.text, f"{heading}\n{line}")
    if len(on_line) < MIN_SHARED_KEYWORDS and len(with_heading) < MIN_SHARED_KEYWORDS + 1:
        return Rejection(
            index,
            q.id,
            OFF_QUESTION,
            f"{q.id}: the evidence's line shares no keyword with the question"
            f" (question keywords: {', '.join(sorted(q_words)) or '-'}; the section heading"
            f" alone does not count); counted unanswered. Quote the {target} line that"
            " answers it, with its label, or set answered_by []",
        )
    return None


def rejections(
    questions: Sequence[Question],
    knowledge: Mapping[str, str],
    facts: Sequence[tuple[str, str]] = (),
    pages: Sequence[SitePage] = (),
    read: set[str] | None = None,
) -> list[Rejection]:
    return [
        r
        for n, q in enumerate(questions)
        if (r := judge(n, q, knowledge, facts, pages, read)) is not None
    ]


# ─── H4: every topic has a question; an answer's line is about its question ───

TOPIC_RULE: Final = "topic_without_question"
KEY_TERM_RULE: Final = "evidence_misses_key_term"
#: L1's section whose bullets are topics (`- Payments: ...`): the questions must span them.
#: (Offerings lists category names, which one "what do you sell?" question spans.)
TOPIC_SECTIONS: Final = ("facts by topic",)
_LABEL: Final = re.compile(r"^\s*[-*+]\s+(?:\*\*)?([^:*\n]{2,60}?)(?:\*\*)?\s*:\s")


def line_label(line: str) -> str | None:
    """A bullet's label (`- Final sale: ...` -> `Final sale`), or None."""
    m = _LABEL.match(line)
    return m.group(1).strip() if m else None


def l1_topics(l1: str) -> list[tuple[str, str]]:
    """(label, line) of each bullet under L1's `## Facts by topic`."""
    out: list[tuple[str, str]] = []
    section = ""
    for line in l1.splitlines():
        if line.startswith("#"):
            section = line.lstrip("# ").strip().casefold()
            continue
        if section in TOPIC_SECTIONS and (label := line_label(line)):
            out.append((label, line))
    return out


def _covers(q: Question, label: str, line: str) -> bool:
    """Whether question `q` is about the L1 topic `label`: its evidence is on that line, its
    `topic` names it, or its text shares a keyword with the label."""
    if q.evidence and q.evidence in line:
        return True
    topic = (q.topic or "").replace("-", " ").replace("_", " ")
    if topic and shared_keywords(topic, label):
        return True
    return bool(shared_keywords(q.text, label))


def topic_issues(
    questions: Sequence[Question], knowledge: Mapping[str, str], topic_ids: Sequence[str]
) -> list[CheckIssue]:
    """Errors (rubric R7; a shop eval run of 2026-10-14: "payments" and "disputes" had no question): an L1
    topic (a labelled bullet under `## Facts by topic`) or an L2 topic
    (`knowledge/l2/topics.json`) no question asks about."""
    issues: list[CheckIssue] = []
    for label, line in l1_topics(knowledge.get("L1", "")):
        if not any(_covers(q, label, line) for q in questions):
            issues.append(
                CheckIssue(
                    code=TOPIC_RULE,
                    severity="error",
                    path="knowledge/L1.md",
                    message=(
                        f"L1 topic {label!r} has no question: add a visitor question about it"
                        " (its `topic` or wording naming it) answered from that line, or drop"
                        " the line if no visitor would ask"
                    )[:500],
                )
            )
    for t in topic_ids:
        target = f"{L2_PREFIX}{t}"
        if not any(target in q.answered_by or q.follow_up_in == target for q in questions):
            issues.append(
                CheckIssue(
                    code=TOPIC_RULE,
                    severity="error",
                    path="knowledge/l2/topics.json",
                    message=(
                        f"L2 topic {t!r} has no question: add the questions it answers"
                        f' (answered_by ["{target}"] or follow_up_in "{target}")'
                    )[:500],
                )
            )
    return issues


def _about(q: Question, label: str) -> list[str]:
    """The question's key terms (its text's keywords, and its `topic`'s) a label names."""
    topic = (q.topic or "").replace("-", " ").replace("_", " ")
    return sorted(
        {*shared_keywords(q.text, label), *(shared_keywords(topic, label) if topic else [])}
    )


def key_term_issues(
    questions: Sequence[Question], knowledge: Mapping[str, str], skip: set[int]
) -> list[CheckIssue]:
    """Warnings: an L1 answer quotes an L1 topic line (`## Facts by topic`) whose label shares
    no key term with the question while another topic line's label does, and the quoted line
    leaves a question keyword unanswered (a shop eval run of 2026-10-14, q048 "Do you sell gift cards?"
    answered with "Final sale: gift cards, insoles ... cannot be returned" while L1 had a
    "Gift card cash back" line: the quote names gift cards, but is about final sale and says
    nothing of selling them). A heuristic, so a warning: the answer still counts."""
    issues: list[CheckIssue] = []
    text = knowledge.get("L1", "")
    topics = [label for label, _line in l1_topics(text)]
    for n, q in enumerate(questions):
        # L1 answers quoting a `## Facts by topic` line, whose label is the line's topic.
        if n in skip or q.answered_by[:1] != ["L1"] or q.evidence is None or q.evidence not in text:
            continue
        _heading, line = evidence_parts(text, q.evidence)
        label = line_label(line.splitlines()[-1] if line else "")
        q_words, _cues = question_terms(q.text)
        if label not in topics or not q_words or _about(q, label or ""):
            continue
        missing = sorted(w for w in q_words if w not in shared_keywords(q.text, line))
        ranked = sorted(((len(_about(q, t)), t) for t in topics if t != label), reverse=True)
        better = ranked[0][1] if ranked and ranked[0][0] else None
        if not missing or better is None:
            continue
        issues.append(
            CheckIssue(
                code=KEY_TERM_RULE,
                severity="warning",
                path=f"questions.json:$.questions[{n}].evidence",
                message=(
                    f"{q.id}: the evidence is the {label!r} line, which shares no key term with"
                    f" the question (keywords: {', '.join(sorted(q_words))}) and leaves"
                    f" {', '.join(missing)} unanswered, while the {better!r} line is about it."
                    " Quote the line that answers the question as asked; if the pages do not"
                    " say, answer with the contact route"
                )[:500],
            )
        )
    return issues


# ─── The bundle ──────────────────────────────────────────────────────────────


def _knowledge(bundle: Path, topic_ids: Iterable[str]) -> dict[str, str]:
    paths = {"L1": bundle / "knowledge/L1.md"}
    paths |= {f"{L2_PREFIX}{t}": bundle / f"knowledge/l2/{t}.md" for t in topic_ids}
    return {k: p.read_text(encoding="utf-8") for k, p in paths.items() if p.is_file()}


def _facts(bundle: Path) -> list[tuple[str, str]]:
    """facts.jsonl as (topic, quote) pairs; lines that do not parse are skipped (check_facts
    and validate judge them)."""
    path = bundle / "facts.jsonl"
    if not path.is_file():
        return []
    out: list[tuple[str, str]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            fact: object = json.loads(line)
        except ValueError:
            continue
        if not isinstance(fact, dict):
            continue
        topic: object = fact.get("topic")  # pyright: ignore[reportUnknownMemberType]
        quote: object = fact.get("quote")  # pyright: ignore[reportUnknownMemberType]
        if isinstance(quote, str):
            out.append((topic if isinstance(topic, str) else "", quote))
    return out


#: Where probe.py leaves its inventory of the sitemaps (`kept`, `navigation`, ...).
PROBE_INVENTORY: Final = "probe/inventory.json"


def _json_file(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _str_list(value: object) -> list[str]:
    return [x for x in value if isinstance(x, str)] if isinstance(value, list) else []  # pyright: ignore[reportUnknownVariableType]


def read_paths(bundle: Path) -> set[str] | None:
    """The paths `checks/pages.jsonl` loaded (any wrapper, any kind); None without it."""
    path = bundle / "checks" / "pages.jsonl"
    if not path.is_file():
        return None
    out: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            row: object = json.loads(line)
        except ValueError:
            continue
        url: object = row.get("url") if isinstance(row, dict) else None  # pyright: ignore[reportUnknownMemberType]
        if isinstance(url, str):
            out.add(page_path(url))
    return out


def site_pages(bundle: Path, work: Path | None = None) -> list[SitePage]:
    """The pages the site has: the page map's (with labels), discovery's inventory, and
    probe.py's (`$VQ_WORK/probe/inventory.json`) less its never-sampled and private ones."""
    labelled: dict[str, str] = {}
    adapter = _json_file(bundle / "adapter.json")
    if isinstance(adapter, dict):
        for key in ("pages", "listings"):
            entries: object = adapter.get(key)  # pyright: ignore[reportUnknownMemberType]
            for e in entries if isinstance(entries, list) else []:  # pyright: ignore[reportUnknownVariableType]
                if isinstance(e, dict) and isinstance(e.get("path"), str) and not e.get("origin"):  # pyright: ignore[reportUnknownMemberType]
                    labelled[page_path(str(e["path"]))] = str(e.get("label") or "")  # pyright: ignore[reportUnknownMemberType, reportUnknownArgumentType]
    paths: list[str] = []
    discovery = _json_file(bundle / "discovery.json")
    inventory: object = discovery.get("page_inventory") if isinstance(discovery, dict) else None  # pyright: ignore[reportUnknownMemberType]
    if isinstance(inventory, dict):
        types: object = inventory.get("types")  # pyright: ignore[reportUnknownMemberType]
        for samples in types.values() if isinstance(types, dict) else []:  # pyright: ignore[reportUnknownVariableType, reportUnknownMemberType]
            paths += _str_list(samples)
        paths += _str_list(inventory.get("one_off_pages"))  # pyright: ignore[reportUnknownMemberType]
    root = work or Path(os.environ.get("VQ_WORK") or Path.home() / "vq-work")
    probe = _json_file(root / PROBE_INVENTORY)
    skip: set[str] = set()
    if isinstance(probe, dict):
        for key in ("kept", "one_off_pages", "navigation"):
            paths += _str_list(probe.get(key))  # pyright: ignore[reportUnknownMemberType]
        never: object = probe.get("never_sampled")  # pyright: ignore[reportUnknownMemberType]
        skip |= {page_path(str(p)) for p in (never if isinstance(never, dict) else {})}  # pyright: ignore[reportUnknownVariableType, reportUnknownArgumentType]
        skip |= {page_path(p) for p in _str_list(probe.get("private_pages"))}  # pyright: ignore[reportUnknownMemberType]
    out = [SitePage(p, label) for p, label in labelled.items()]
    seen = set(labelled)
    for raw in paths:
        p = page_path(raw)
        if p not in seen:
            seen.add(p)
            out.append(SitePage(p))
    return [page for page in out if page.path not in skip]


@dataclass(frozen=True)
class KitCoverage:
    questions: Questions
    result: CoverageResult  # tiers with the rejected answers counted unanswered
    report: CoverageCheck
    rejected: tuple[Rejection, ...]

    def markdown(self) -> str:
        """`knowledge/coverage.md`: sitekit's table and result, then the rejected answers."""
        md = render_coverage_md(self.questions.questions, self.result)
        if not self.rejected:
            return md
        lines = [
            "## Rejected answers",
            "",
            "Counted unanswered by the test kit (`coverage.py`): the evidence does not address"
            " the question, says the site does not say without naming a contact route, or"
            " says so while a page about it was never read.",
            "",
            *(
                f"- {r.question_id} ({r.code}): {r.message.split(': ', 1)[1]}"
                for r in self.rejected
            ),
            "",
        ]
        return md + "\n" + "\n".join(lines)


def kit_coverage(bundle: Path, work: Path | None = None) -> KitCoverage:
    """sitekit's coverage with the kit's rejection rules applied (`work`: the run's
    `$VQ_WORK`, where probe.py's inventory is; default the environment's).

    Raises OSError / ValueError / ValidationError like `sitekit.coverage.coverage_bundle`."""
    questions = Questions.model_validate(
        parse_json((bundle / "questions.json").read_text(encoding="utf-8"))
    )
    menu = L2Menu.model_validate(
        parse_json((bundle / "knowledge/l2/topics.json").read_text(encoding="utf-8"))
    )
    topic_ids = [t.id for t in menu.root]
    knowledge = _knowledge(bundle, topic_ids)
    original = coverage_tiers(questions, topic_ids, knowledge)
    read = read_paths(bundle)
    pages = site_pages(bundle, work) if read is not None else []
    rejected = tuple(rejections(questions.questions, knowledge, _facts(bundle), pages, read))
    topics = topic_issues(questions.questions, knowledge, topic_ids)
    terms = key_term_issues(questions.questions, knowledge, {r.index for r in rejected})
    if not rejected:
        return KitCoverage(
            questions, original, _with_kit_issues(coverage_report(original), topics, terms), ()
        )
    dropped = {r.index for r in rejected}
    counted = [
        q.model_copy(update={"answered_by": [], "follow_up_in": None, "evidence": None})
        if n in dropped
        else q
        for n, q in enumerate(questions.questions)
    ]
    # Tiers from the counted answers; errors from what the bundle really says.
    result = dataclasses.replace(
        coverage_tiers(counted, topic_ids, knowledge), issues=original.issues
    )
    report = coverage_report(result)
    note = f"{len(rejected)} answers rejected ({', '.join(r.question_id for r in rejected)})"
    notes = "; ".join(x for x in (report.notes, note) if x)[: limits.CHECK_NOTES_MAX_CHARS]
    report = report.model_copy(
        update={
            "warnings": [*report.warnings, *(r.issue() for r in rejected)],
            "status": "warn" if report.status == "pass" else report.status,
            "notes": notes,
        }
    )
    return KitCoverage(questions, result, _with_kit_issues(report, topics, terms), rejected)


def _with_kit_issues(
    report: CoverageCheck, errors: list[CheckIssue], warnings: list[CheckIssue]
) -> CoverageCheck:
    """The report with the kit's topic errors (the check fails) and key-term warnings."""
    if not errors and not warnings:
        return report
    status = "fail" if errors or report.status == "fail" else "warn"
    return report.model_copy(
        update={
            "errors": [*report.errors, *errors],
            "warnings": [*report.warnings, *warnings],
            "status": status,
            "failed": report.failed + (1 if errors else 0),
        }
    )


def _empty(status: str, issues: list[CheckIssue]) -> CoverageCheck:
    return CoverageCheck.model_validate(
        {
            "schema_version": limits.SCHEMA_VERSION,
            "check": "coverage",
            "status": status,
            "passed": 0,
            "failed": 1 if issues else 0,
            "errors": issues,
            "warnings": [],
            "metrics": CoverageMetrics(
                questions=0,
                l1_or_live_pct=0.0,
                one_lookup_pct=0.0,
                unanswered=[],
                tiers=CoverageTiers(l1=0, l1_thin=0, l2=0, live=0, unanswered=0),
            ),
        }
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    bundle_arg(parser)
    args = parser.parse_args(argv)
    bundle: Path = args.bundle
    out = bundle / "checks" / "coverage.json"
    if is_blocked(bundle):
        write_text(out, render_check_report(_empty("skipped", [])))
        print("coverage skipped: the bundle is blocked")
        return 0
    try:
        cov = kit_coverage(bundle)
    except (OSError, ValueError, ValidationError) as exc:
        # FileNotFoundError, JSON or model errors: nothing to tier.
        issue = CheckIssue(
            code="coverage_inputs",
            severity="error",
            path="questions.json",
            message=f"questions.json and knowledge/l2/topics.json must exist and be valid: {exc}"[
                :500
            ],
        )
        write_text(out, render_check_report(_empty("fail", [issue])))
        print(f"error: {issue.message}", file=sys.stderr)
        return 1
    report, result = cov.report, cov.result
    write_text(out, render_check_report(report))
    write_text(bundle / "knowledge" / "coverage.md", cov.markdown())
    for issue in [*report.errors, *report.warnings]:
        print(f"{issue.severity}: {issue.code} at {issue.path}: {issue.message}", file=sys.stderr)
    tiers = report.metrics.tiers
    print(
        f"coverage {report.status}: {result.l1_or_live_pct:.1f} % L1 / L1 thin / live,"
        f" {result.one_lookup_pct:.1f} % with at most one L2 read;"
        f" tiers {json.dumps(tiers.model_dump())}" + (f"; {report.notes}" if report.notes else "")
    )
    return 1 if report.status == "fail" else 0


if __name__ == "__main__":
    raise SystemExit(main())
