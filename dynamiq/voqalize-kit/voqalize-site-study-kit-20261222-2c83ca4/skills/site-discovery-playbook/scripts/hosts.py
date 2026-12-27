#!/usr/bin/env python3
"""Other hosts of the business: add one the study found, or list them.

    python3 hosts.py add <origin or URL> --reason "<what the visitor does there>" [--found-on URL]
    python3 hosts.py list

A main button or menu link that leads to another host is followed, never guessed at:
`add` records the host in `manifest.json` `discovered_hosts` with its relation, which
sitekit decides, never the caller (`danger.site_of`: the registrable domain):

- `same_business`: the host is on the site's own business domain (a store, an ordering or
  booking subdomain). It is added to the site's origins at once, with no owner step
  (`discovery.json`, `manifest.json` and, when it exists, `adapter.json` `site.origins`),
  and its robots.txt is read and saved (counted in the open phase) so `pages.py` and the
  test kit may read its pages. Page-map entries there carry `"origin"`.
- `third_party`: someone else's host (an outside booking or payment service). Noted for
  review only: never a site origin, never read, no page-map entry on it.

A same-business host that is the visitor's own login or account area (`account_host_why`:
its host name, the URL's path, the reason given, or its landing page asking for a password)
is private: nothing is written, it never becomes a site origin or a page-map entry, and the
script prints `ACCOUNT HOST`. The link that leads there is pointed at as an account section
(`point_account_section`), and knowledge may say where it is.

Every write is checked by sitekit first (`validate_model("manifest", ...)` and
`brief.discovered_host_issues`); nothing is written when a check fails. Exit codes: 0 done,
1 a check failed, 2 bad input, 3 refused (no phase open, or the bundle is finalized).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final
from urllib.parse import urlsplit

sys.dont_write_bytecode = True  # no __pycache__ in the skill dir (ant apply uploads it)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import phase  # noqa: E402  (sibling script)

try:
    from sitekit import limits, refused
    from sitekit.brief import discovered_host_issues
    from sitekit.bundle import Adapter, Manifest
    from sitekit.danger import site_of
    from sitekit.validate import validate_model
except ImportError:  # pragma: no cover - exercised only in a sandbox without setup
    print("hosts.py: sitekit is not installed; run scripts/setup.sh first", file=sys.stderr)
    raise SystemExit(2) from None

DEFAULT_WORK: Final = Path.home() / "vq-work"

#: robots.txt reader for a new same-business origin: (url) -> probe.Resp-like with
#: `ok`, `status`, `body`, `text()`; None when the open phase refused the load.
RobotsFetch = Callable[[str], Any]


class HostError(Exception):
    """Bad input or a failed check: the message says which."""

    def __init__(self, message: str, code: int = 2) -> None:
        super().__init__(message)
        self.code = code


def normalise_origin(text: str) -> str:
    """`scheme://host[:port]` of an origin or a URL, lower-cased; HostError otherwise."""
    parts = urlsplit(text.strip())
    if parts.scheme not in ("http", "https") or not parts.hostname or "@" in parts.netloc:
        raise HostError(f"not an http(s) origin or URL: {text!r}")
    host = parts.hostname.lower()
    origin = f"{parts.scheme}://{host}" + (f":{parts.port}" if parts.port else "")
    if not re.match(limits.ORIGIN_PATTERN, origin):
        raise HostError(f"not an origin: {origin!r}")
    return origin


def _host(origin: str) -> str:
    return (urlsplit(origin).hostname or "").lower()


def relation_of(origin: str, primary: str) -> str:
    """`same_business` when `origin` shares the primary origin's registrable domain,
    else `third_party` (sitekit's rule, the one the checks hold the manifest to)."""
    return "same_business" if site_of(_host(origin)) == site_of(_host(primary)) else "third_party"


#: A host-name label that names a login or account area, on its own.
ACCOUNT_LABELS: Final = frozenset({
    "account", "accounts", "login", "signin", "sign-in", "sso", "auth", "id", "identity",
    "customer", "customers", "cuenta", "conta", "compte", "konto", "clientes", "areaclientes",
    "my", "mi", "mein", "mon", "meu", "mijn",
})  # fmt: skip
#: A possessive that, before the brand or an account word, makes the visitor's own area
#: (`my<brand>`, `mi-cuenta`, `moncompte`).
POSSESSIVES: Final = ("my", "mi", "mein", "mon", "ma", "meu", "mijn", "moj")
ACCOUNT_WORDS: Final = frozenset({"account", "cuenta", "conta", "compte", "konto", "area", ""})
#: The reason's words (sitekit `refused.words`: lower case, accents dropped) that say the
#: host is the visitor's own login or account area.
ACCOUNT_REASON: Final = re.compile(
    r"\b(?:log ?in|sign ?in|my account|account area|customer area|client area|customer portal"
    r"|iniciar sesion|mi cuenta|area de clientes?|area privada|privad[oa]|private"
    r"|espace client|mon compte|connexion|kundenkonto|mein konto|einloggen|anmelden"
    r"|minha conta|area do cliente|accedi|il mio account|mijn account|inloggen)\b"
)
#: A login path: whole segments, an extension allowed.
LOGIN_PATH: Final = re.compile(
    r"(?:^|/)(?:log-?in|sign-?in|signin|auth|sso|iniciar-sesion|connexion|anmelden)(?:\.[a-z0-9]+)?(?:/|$)",
    re.I,
)
PASSWORD_INPUT: Final = re.compile(r"<input\b[^>]*\btype\s*=\s*[\"']?password\b", re.I)


def account_host_why(origin: str, primary: str, target: str, reason: str) -> str | None:
    """Why a same-business host is the visitor's own login or account area (private), from
    what is known before any load: its host name, the URL given, the reason; else None."""
    host, site = _host(origin), site_of(_host(primary))
    brand = site.split(".")[0]
    labels = host[: -len(site)].strip(".").split(".") if host.endswith(site) else []
    for label in labels:
        if label in ACCOUNT_LABELS:
            return f"its host name ({label}) names an account or login area"
        for p in POSSESSIVES:
            rest = label[len(p) :].strip("-_") if label.startswith(p) else None
            if rest is not None and (rest == brand or rest in ACCOUNT_WORDS):
                return f"its host name ({label}) is the visitor's own area"
    path = urlsplit(target).path or "/"
    if refused.is_private_path(target) or LOGIN_PATH.search(path):
        return f"the link goes to a login or account page ({path})"
    if ACCOUNT_REASON.search(refused.words(reason)):
        return "the reason given says it is a login or account area"
    return None


def landing_is_login(resp: Any) -> str | None:
    """Why the host's landing page is a login page (it asks for a password, or it
    redirected to an account or login path), else None."""
    if resp is None or not getattr(resp, "ok", False):
        return None
    final = str(getattr(resp, "url", "") or "")
    if final and (refused.is_private_path(final) or LOGIN_PATH.search(urlsplit(final).path or "/")):
        return f"its landing page is a login or account page ({urlsplit(final).path})"
    try:
        text = resp.text()
    except (AttributeError, UnicodeError):
        return None
    if PASSWORD_INPUT.search(text):
        return "its landing page asks for a password (a login page)"
    return None


def _same(a: str, b: str) -> bool:
    return a.rstrip("/").lower() == b.rstrip("/").lower()


def _read(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    doc = json.loads(path.read_text(encoding="utf-8"))
    return doc if isinstance(doc, dict) else None


def _write(path: Path, doc: dict[str, Any]) -> None:
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _add_origin(doc: dict[str, Any] | None, origin: str) -> bool:
    """Append `origin` to `doc.site.origins` (never first); True when it changed."""
    if doc is None or not isinstance(doc.get("site"), dict):
        return False
    origins = doc["site"].setdefault("origins", [])
    if any(_same(str(o), origin) for o in origins):
        return False
    origins.append(origin)
    return True


def add_host(
    outputs: Path,
    work: Path,
    target: str,
    reason: str,
    *,
    found_on: str | None = None,
    fetch_robots: RobotsFetch | None = None,
    fetch_page: RobotsFetch | None = None,
) -> dict[str, Any]:
    """Record `target`'s origin as a discovered host and, for the same business, add it to
    the site's origins and save its robots.txt. Returns the entry plus `robots_saved`.

    A same-business login or account host is private: nothing is written and the entry
    comes back with relation `account` and `why`. Besides its name, the URL and the reason,
    its landing page is read once (a plain GET, when robots.txt allows it; `fetch_page`, by
    default the same counted client as robots.txt, or none when only `fetch_robots` is
    given)."""
    origin = normalise_origin(target)
    reason = " ".join(reason.split())
    if not reason:
        raise HostError("--reason is empty: say what the visitor does on that host")
    if len(reason) > limits.DISCOVERED_HOST_REASON_MAX_CHARS:
        raise HostError(f"--reason is over {limits.DISCOVERED_HOST_REASON_MAX_CHARS} characters")
    manifest = _read(outputs / "manifest.json")
    if manifest is None:
        raise HostError("no manifest.json in the outputs: run probe.py (P1-P2) first")
    discovery = _read(outputs / "discovery.json")
    adapter = _read(outputs / "adapter.json")
    primary = str(manifest["site"]["origins"][0])
    if _same(origin, primary):
        raise HostError(f"{origin} is the site's primary origin, not another host")
    relation = relation_of(origin, primary)
    if relation == "same_business" and (why := account_host_why(origin, primary, target, reason)):
        return {"origin": origin, "relation": "account", "reason": reason, "why": why,
                "robots_saved": False}  # fmt: skip

    entry: dict[str, Any] = {"origin": origin, "relation": relation, "reason": reason}
    if found_on:
        entry["found_on"] = found_on
    hosts = [h for h in manifest.get("discovered_hosts") or [] if not _same(h["origin"], origin)]
    hosts.append(entry)
    if len(hosts) > limits.DISCOVERED_HOSTS_MAX:
        raise HostError(f"already {limits.DISCOVERED_HOSTS_MAX} discovered hosts", code=1)
    manifest["discovered_hosts"] = hosts
    if relation == "same_business":
        _add_origin(manifest, origin)
        _add_origin(discovery, origin)
        _add_origin(adapter, origin)

    problems = validate_model("manifest", manifest)
    if not problems:
        parsed_adapter = Adapter.model_validate(adapter) if adapter is not None else None
        problems = [
            f"{where}: {why}"
            for where, why in discovered_host_issues(
                Manifest.model_validate(manifest), parsed_adapter
            )
        ]
    if problems:
        raise HostError("; ".join(str(p) for p in problems)[:800], code=1)

    robots_saved = False
    if relation == "same_business":
        import probe  # the probe's client and robots copy (sibling script)

        counted: RobotsFetch | None = None
        if fetch_robots is None:
            fetch_robots = counted = _counted_robots_fetch(outputs)
        resp = fetch_robots(f"{origin}/robots.txt")
        if resp is None:
            raise HostError("REFUSED: no phase is open (or the bundle is finalized)", code=3)
        page_fetch = fetch_page if fetch_page is not None else counted
        landing = target if urlsplit(target).path not in ("", "/") else f"{origin}/"
        robots_ok = resp.ok or 400 <= resp.status < 500
        if (
            page_fetch is not None
            and robots_ok
            and probe.read_robots(resp).allowed(landing)
            and (why := landing_is_login(page_fetch(landing)))
        ):
            return {"origin": origin, "relation": "account", "reason": reason, "why": why,
                    "robots_saved": False}  # fmt: skip
        robots_saved = probe.save_robots(work / "probe", _host(origin), resp)

    _write(outputs / "manifest.json", manifest)
    if discovery is not None:
        _write(outputs / "discovery.json", discovery)
    if adapter is not None:
        _write(outputs / "adapter.json", adapter)
    return {**entry, "robots_saved": robots_saved}


def _counted_robots_fetch(outputs: Path) -> RobotsFetch:
    """Plain GET with our user agent, counted in the open phase like every probe read."""
    import probe

    client = probe.Client(
        limits.DISCOVERY_USER_AGENT, counter=probe.phase_counter(outputs, "fetch")
    )

    def fetch(url: str) -> Any:
        resp = client.request(url, headers={"Accept": "text/plain"})
        return None if client.closed else resp

    return fetch


def list_hosts(outputs: Path) -> list[dict[str, Any]]:
    manifest = _read(outputs / "manifest.json") or {}
    return list(manifest.get("discovered_hosts") or [])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Other hosts of the business: add one, or list them."
    )
    parser.add_argument("command", choices=("add", "list"))
    parser.add_argument("target", nargs="?", help="add: the other host's origin or a URL on it")
    parser.add_argument("--reason", default="", help="add: what the visitor does there")
    parser.add_argument("--found-on", help="add: the page whose main button or link led there")
    parser.add_argument("--outputs", help="bundle dir (default $VQ_OUTPUTS)")
    parser.add_argument("--work", help="scratch dir (default $VQ_WORK or ~/vq-work)")
    args = parser.parse_args(argv)
    outputs = phase.outputs_dir(args.outputs)
    work = Path(args.work or os.environ.get("VQ_WORK") or DEFAULT_WORK)
    if args.command == "list":
        for h in list_hosts(outputs):
            print(f"{h['relation']}\t{h['origin']}\t{h['reason']}")
        return 0
    if not args.target:
        print("hosts.py add: give the other host's origin or a URL on it", file=sys.stderr)
        return 2
    try:
        done = add_host(outputs, work, args.target, args.reason, found_on=args.found_on)
    except HostError as exc:
        print(f"hosts.py: {exc}", file=sys.stderr)
        return exc.code
    if done["relation"] == "account":
        print(
            f"ACCOUNT HOST {done['origin']}: private ({done['why']}); not added: never a site"
            " origin, never mapped. Point at the link that leads there as an account section"
            " (point_account_section); knowledge may say where it is, never what it holds"
        )
    elif done["relation"] == "same_business":
        robots = (
            "robots.txt saved"
            if done["robots_saved"]
            else ("robots.txt NOT read (the server failed): its pages cannot be read")
        )
        print(f"SAME BUSINESS {done['origin']}: added to the site's origins; {robots}")
    else:
        print(f"THIRD PARTY {done['origin']}: noted for review only; never read or mapped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
