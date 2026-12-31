"""sitekit's own rules for the test kit's proofs, served to run_adapter_checks.mjs.

    python3 kit_rules.py serve BUNDLE      # one JSON question per stdin line, one answer per line

The kit never restates a rule: which URL is private or refused, and whether a request a
tool's run sent is dangerous, come from sitekit (`refused`, `danger`, `validate`) here,
with the adapter.json on disk. One classification for the kit and the executor
(DECISIONS 2026-10-19, owner: "the watcher only stops what is dangerous"): every request
is judged by `danger.request_dangers`, the function `refused.gen.ts` carries as
`requestDangers` for the executor's tripwire. Questions:

- `{"fn": "is_private_path", "args": [url]}`, `{"fn": "is_refused_path", "args": [url]}`;
- `{"fn": "background_problem", "method", "path", "host", "page_host"}`: why a request
  the page sent idle may never be one of its page type's `background_requests`
  (`danger.background_problem`: it is dangerous), or null;
- `{"fn": "request", "tool": i, "method", "url", "body", "type", "document",
  "page_host", "baseline": [{method, host, path}]}`: one non-GET request a run of
  `$.tools[i]` sent. The answer:
  - `seen`: the `RequestSeen` row (`reserved.request_facts`: the dispatcher keys and every
    body key name, never a typed value; `document` for a page load; `host` when it is not
    the page's);
  - `never`: its dangers (`danger.request_dangers` for the tool's template, with no
    confirmed submit's `submit_action`: the study's own send is judged by `send`), and
    `personal`: whether one of them is the visitor's details;
  - `background`: why it is the page's own and not the tool's, or null
    (`danger.page_own_reason`, owner decision 8, 2026-11-09: only what the tool's own
    steps produce is judged, and the executor's tripwire asks the same question, so the
    kit and a live call agree): a `baseline` request (`danger.is_background`: the page
    sent it idle), a `ping` (`navigator.sendBeacon`, `<a ping>`), a `third_party` one
    (`danger.is_third_party`: another registrable domain, or a Shopify app proxy:
    analytics, ad pixels, maps, chat, session recorders, apps) or `telemetry`
    (`danger.is_telemetry`: analytics on the site's own origin by its path's shape, any
    platform: a `/.well-known/` endpoint such as Shopify's monorail, `/api/collect`; known
    with no baseline, since a page may send it only after an action succeeds; never a
    cart, checkout, account, discount, localization or form request), whatever it carries or
    wherever it goes (a credential, the visitor's details, a cart, order or booking
    path): the page's own is never held against the tool. A page load is always the
    tool's;
  - `problem`: why the tool may not send it (`validate.request_problem`, which refuses only
    a dangerous request), or null; null for the page's own;
  - `template`: its path with ids and numbers as `{n}` (what a passing live run records as
    `proven`);
- `{"fn": "page_own", "tool": i, "url", "type", "document", "page_host"}`: why a GET seen
  while `$.tools[i]` runs is the page's own (`danger.page_own_reason`), or null: a
  dangerous one the kit stops is then not counted against the tool, as a live call does
  not count it;
- `{"fn": "get", "tool": i, "url", "page_host", "document"}`: the first danger of a GET
  seen while `$.tools[i]` runs (not a main-frame page load; `document`: a page load in a
  subframe, such as a payment provider's checkout iframe), as the executor's tripwire
  judges it, or null: a state-changing path (a cart GET outside its template), the
  visitor's details in the query, a payment provider's page;
- `{"fn": "send", "method", "url", "body", "document", "action", "page_host"}`: the dangers
  of the study's real send of a form with the run's test identity (owner decision 0), as a
  confirmed `submit_form` run's own request to its form's `action`: empty means it may go;
- `{"fn": "test_phone", "attrs": {pattern, placeholder, maxlength, minlength, max_length}}`:
  the fake but valid-format phone the study's send types into a phone field its test
  identity has none for, shaped to the page's own input (`result_cache.test_phone`, fix.md
  Part 3 decision 10), or null: no test number fits that input, so the form is not sent.
- `{"fn": "never_sample", "url"}`: why the kit never picks `url` as a sample page to load
  (a page-type read, the page a tool or a component is proven on), or null: the
  playbook's `read_rules.never_sample` (refused checkout and payment paths, checkout,
  login and account pages, and the site's own refusals: report.md `### Site-specific
  refusals` and `$VQ_WORK/site-refusals.md`; test run 2, #12). Without the playbook beside
  the kit, sitekit's refused and private paths only.
- `{"fn": "payment_page", "url", "html"}`: why a sample the kit loaded TAKES a payment,
  from the HTML its server sent (`read_rules.payment_page`: a payment provider's form or
  frame, card fields, a form posting to a checkout or payment path), or null. Owner
  2026-11-10 (payment-page forms follow the form rule): such a sample is sampled and its
  form proven like any form; its send is never made, even with the test identity. Null
  without the playbook beside the kit.
- `{"fn": "payment_host", "url", "page_host"}`: whether `url` is a payment provider's page
  (`danger.request_dangers` reads a page load there as `payment_host`): the kit never loads
  one, in any frame.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Final
from urllib.parse import urlsplit

#: The dangers that mean the visitor's personal data left the page.
PERSONAL_SIGNALS: Final = frozenset({"personal_body", "personal_form", "personal_query"})


def path_template(path: str) -> str:
    """`path` without its query, every segment with a digit in it as `{n}`."""
    clean = urlsplit(path).path or "/"
    return (
        "/".join("{n}" if any(ch.isdigit() for ch in seg) else seg for seg in clean.split("/"))
        or "/"
    )


def _host(url: str) -> str:
    parts = urlsplit(url)
    return (parts.hostname or "").lower() + (f":{parts.port}" if parts.port else "")


def payment_host(url: str, page_host: str = "") -> bool:
    """`url` is a payment provider's page: a page load there is `payment_host`
    (`danger.request_dangers`, its own telemetry left out)."""
    from sitekit.danger import request_dangers

    found = request_dangers(
        {
            "method": "GET",
            "url": url,
            "document": True,
            "page_host": page_host,
            "template": "custom",
        }
    )
    return "payment_host" in found


class Rules:
    """The adapter on disk and the sitekit judges, loaded once per kit run."""

    def __init__(self, bundle: Path) -> None:
        from sitekit.bundle import Adapter
        from sitekit.validate import origin_hosts

        self.adapter = Adapter.model_validate(
            json.loads((bundle / "adapter.json").read_text(encoding="utf-8"))
        )
        self.page_host = next(iter(origin_hosts(self.adapter)), "")

    def _page_host(self, q: dict[str, Any]) -> str:
        return str(q.get("page_host") or self.page_host).lower()

    def request(self, q: dict[str, Any]) -> dict[str, Any]:
        from sitekit.bundle import RequestSeen
        from sitekit.danger import request_dangers
        from sitekit.reserved import request_facts
        from sitekit.validate import request_problem

        tool = (self.adapter.tools or [])[int(q["tool"])]
        url = str(q["url"])
        parts = urlsplit(url)
        local = parts.path + (f"?{parts.query}" if parts.query else "")
        method = str(q["method"]).upper()
        body = q.get("body")
        document = bool(q.get("document"))
        page_host = self._page_host(q)
        host = _host(url) or page_host
        facts = request_facts(method, local, body if isinstance(body, str) else None)
        # What the bundle records (bundle.RequestSeen, frozen): never `personal_values`,
        # which only the danger check reads.
        kept = {k: v for k, v in facts.items() if k != "personal_values"}
        seen = RequestSeen.model_validate(
            {
                **kept,
                **({"document": True} if document else {}),
                **({"host": host} if host and host != page_host else {}),
            }
        )
        never = request_dangers(
            {
                "method": method,
                "url": local,
                "host": host,
                "page_host": page_host,
                "facts": facts,
                "document": document,
                "template": tool.template,
            }
        )
        # Only what the tool's own steps produce counts (owner decision 8): the page's own
        # request is never the tool's, whatever it carries, the same rule the live tripwire
        # (guarded.ts trippedBy) applies.
        background = self._background(q, method, host, local, page_host)
        problem = None if background else request_problem(tool, seen, page_host)
        return {
            "seen": seen.dump_json_dict(),
            "background": background,
            "problem": problem,
            "never": never,
            "personal": bool(PERSONAL_SIGNALS & set(never)),
            "template": path_template(local),
        }

    def get(self, q: dict[str, Any]) -> str | None:
        from sitekit.danger import request_dangers

        tool = (self.adapter.tools or [])[int(q["tool"])]
        found = request_dangers(
            {
                "method": "GET",
                "url": str(q["url"]),
                "page_host": self._page_host(q),
                "template": tool.template,
                "document": bool(q.get("document")),
            }
        )
        return found[0] if found else None

    def send(self, q: dict[str, Any]) -> list[str]:
        """The dangers of the study's real send of a form (owner decision 0): the request to
        the form's own resolved `action` judged exactly as the executor's tripwire judges a
        visitor's confirmed `submit_form` run (`danger.request_dangers` with its
        `submit_action`): the test identity may go there, and a form that pays, checks out,
        logs in or registers stays refused. A payment provider is never reached by the
        study (owner 2026-11-10): a live visitor's confirmed form may continue to its
        gateway, the study's send never does (`payment_host`)."""
        from sitekit.danger import request_dangers

        url = str(q["url"])
        parts = urlsplit(url)
        page_host = self._page_host(q)
        body = q.get("body")
        found = request_dangers(
            {
                "method": str(q["method"]).upper(),
                "url": parts.path + (f"?{parts.query}" if parts.query else ""),
                "host": _host(url) or page_host,
                "page_host": page_host,
                "body": body if isinstance(body, str) else None,
                "document": bool(q.get("document")),
                "template": "submit_form",
                "submit_action": str(q.get("action") or ""),
            }
        )
        if payment_host(url, page_host):
            found = sorted({*found, "payment_host"})
        return found

    def page_own(self, q: dict[str, Any]) -> str | None:
        from sitekit.danger import page_own_reason

        url = str(q["url"])
        parts = urlsplit(url)
        local = parts.path + (f"?{parts.query}" if parts.query else "")
        page_host = self._page_host(q)
        return page_own_reason(
            "GET",
            _host(url) or page_host,
            local,
            page_host,
            kind=str(q.get("type") or ""),
            document=bool(q.get("document")),
        )

    def background_problem(self, q: dict[str, Any]) -> str | None:
        from sitekit.danger import background_problem

        return background_problem(
            str(q["method"]), str(q["path"]), str(q.get("host") or ""), self._page_host(q)
        )

    @staticmethod
    def _background(
        q: dict[str, Any], method: str, host: str, url: str, page_host: str
    ) -> str | None:
        from sitekit.danger import BackgroundPattern, page_own_reason

        baseline = [
            BackgroundPattern(method=str(p["method"]), host=str(p["host"]), path=str(p["path"]))  # pyright: ignore[reportUnknownArgumentType]
            for p in q.get("baseline") or ()
            if isinstance(p, dict) and {"method", "host", "path"} <= p.keys()  # pyright: ignore[reportUnknownMemberType]
        ]
        return page_own_reason(
            method,
            host,
            url,
            page_host,
            kind=str(q.get("type") or ""),
            document=bool(q.get("document")),
            patterns=baseline,
        )


class Sampling:
    """Which pages the kit never samples (`never_sample`): the playbook's read rule with
    the site's own refused url_patterns, read once per kit run."""

    def __init__(self, bundle: Path) -> None:
        from kit_common import playbook_phase

        self.rule: Any = None
        self.patterns: list[str] = []
        if playbook_phase() is not None:
            import read_rules  # pyright: ignore[reportMissingImports]  (playbook_phase put it on the path)

            self.rule = read_rules
            files = [bundle / "report.md"]
            if work := os.environ.get("VQ_WORK"):
                files.append(Path(work) / "site-refusals.md")
            self.patterns = list(read_rules.load_site_refusals(files))  # pyright: ignore[reportUnknownMemberType, reportUnknownArgumentType]

    def why(self, url: str) -> str | None:
        from sitekit.refused import is_private_path, is_refused_path

        if self.rule is None:
            if is_refused_path(url):
                return "a refused path (checkout, payment or a state change)"
            return "a private page (account, login, orders)" if is_private_path(url) else None
        why: str | None = self.rule.never_sample(
            url, is_private=is_private_path, is_refused=is_refused_path, site_patterns=self.patterns
        )
        return why

    def pays(self, url: str, html: str) -> str | None:
        """Why a loaded sample takes a payment (`read_rules.payment_page`), or None."""
        if self.rule is None or not html:
            return None
        why: str | None = self.rule.payment_page(html, url)
        return why


def answer(rules: Rules | None, q: dict[str, Any], sampling: Sampling | None = None) -> Any:
    from sitekit import refused

    fn = q.get("fn")
    if fn == "never_sample" and sampling is not None:
        return sampling.why(str(q.get("url") or ""))
    if fn == "payment_page" and sampling is not None:
        return sampling.pays(str(q.get("url") or ""), str(q.get("html") or ""))
    if fn == "payment_host":
        return payment_host(str(q.get("url") or ""), str(q.get("page_host") or ""))
    if fn in ("is_private_path", "is_refused_path"):
        return bool(getattr(refused, fn)(*q.get("args", [])))
    if fn == "request" and rules is not None:
        return rules.request(q)
    if fn == "get" and rules is not None:
        return rules.get(q)
    if fn == "background_problem" and rules is not None:
        return rules.background_problem(q)
    if fn == "send" and rules is not None:
        return rules.send(q)
    if fn == "page_own" and rules is not None:
        return rules.page_own(q)
    if fn == "test_phone":
        from result_cache import test_phone

        attrs: Any = q.get("attrs")
        return test_phone(attrs if isinstance(attrs, dict) else {})  # pyright: ignore[reportUnknownArgumentType]
    return None


def serve(bundle: Path) -> int:
    sys.dont_write_bytecode = True
    try:
        rules: Rules | None = Rules(bundle)
    except (OSError, ValueError):
        rules = None  # no valid adapter.json: URL questions only
    sampling = Sampling(bundle)
    for line in sys.stdin:
        try:
            out = answer(rules, json.loads(line), sampling)
        except Exception as exc:
            out = {"error": f"{type(exc).__name__}: {exc}"[:300]}
        print(json.dumps(out), flush=True)
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "serve":
        print((__doc__ or "").split("\n\n")[1], file=sys.stderr)
        raise SystemExit(2)
    raise SystemExit(serve(Path(sys.argv[2])))
