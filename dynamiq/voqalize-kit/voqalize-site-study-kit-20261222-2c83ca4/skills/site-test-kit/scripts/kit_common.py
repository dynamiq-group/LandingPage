"""What the test kit's Python scripts share: the bundle path, sitekit, report writing.

Not a check itself. Every contract (schemas, limits, refused and private paths,
lint rules, coverage tiers, the pack) comes from the installed `sitekit` wheel
(`../lib/wheels/`, installed by the playbook's `setup.sh`); nothing here
re-states one.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, Final

# Where a Managed Agents session's outputs live (spec §5.1).
DEFAULT_BUNDLE: Final = Path("/mnt/session/outputs")

KIT_DIR: Final = Path(__file__).resolve().parent.parent
LIB_DIR: Final = KIT_DIR / "lib"


def require_sitekit() -> None:
    """Fail with the fix, not a traceback, when the wheel is not installed."""
    try:
        import sitekit  # noqa: F401  # pyright: ignore[reportUnusedImport]
    except ImportError:
        wheels = LIB_DIR / "wheels"
        print(
            "sitekit is not installed. Run the playbook's scripts/setup.sh, or:\n"
            f"  pip install --require-hashes -r {LIB_DIR / 'requirements.txt'}\n"
            f"  pip install --no-deps {wheels}/voqalize_sitekit-*.whl",
            file=sys.stderr,
        )
        raise SystemExit(2) from None


def bundle_arg(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "bundle",
        nargs="?",
        type=Path,
        default=Path(os.environ.get("VQ_BUNDLE") or os.environ.get("VQ_OUTPUTS") or DEFAULT_BUNDLE),
        help=f"the bundle directory (default: $VQ_BUNDLE, $VQ_OUTPUTS or {DEFAULT_BUNDLE})",
    )


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def write_json(path: Path, data: Any) -> None:
    write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def read_json(path: Path) -> Any:
    from sitekit.base import parse_json

    return parse_json(path.read_text(encoding="utf-8"))


def is_blocked(bundle: Path) -> bool:
    """P1 said so: `manifest.status` is blocked, or `discovery.blocked` is an object."""
    for rel, key in (("manifest.json", "status"), ("discovery.json", "blocked")):
        path = bundle / rel
        if not path.is_file():
            continue
        try:
            data = read_json(path)
        except (ValueError, OSError):
            continue
        if not isinstance(data, dict):
            continue
        value = data.get(key)  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
        if (key == "status" and value == "blocked") or (
            key == "blocked" and isinstance(value, dict)
        ):
            return True
    return False


#: A page-map entry's navigate proof (`AdapterTest.actions`): its target, by the entry's
#: kind, and the executor command that opens it.
NAVIGATE_COMMANDS: Final = {"page": ("pages", "open_page", "page_id"),
                            "listing": ("listings", "open_listing", "listing_id")}  # fmt: skip
#: The target of the reads (page-type matches, item and listing reads, `open_item` from a
#: card): result_cache.READS_TARGET.
READS_TARGET: Final = "reads"


def navigate_targets(adapter: Any) -> list[str]:
    """Every page-map entry the test kit proves by opening it: `page:<id>` for each of
    `adapter.pages` (the cart page too), `listing:<id>` for each of `adapter.listings`."""
    if not isinstance(adapter, dict):
        return []
    out: list[str] = []
    for prefix, (key, _command, _arg) in NAVIGATE_COMMANDS.items():
        entries: Any = adapter.get(key)  # pyright: ignore[reportUnknownMemberType]
        for e in entries if isinstance(entries, list) else []:  # pyright: ignore[reportUnknownVariableType]
            if isinstance(e, dict) and isinstance(e.get("id"), str):  # pyright: ignore[reportUnknownMemberType]
                out.append(f"{prefix}:{e['id']}")
    return out


def row_target(row: Any) -> str | None:
    """The target an `AdapterTest.actions` row proves: `page:<id>`, `listing:<id>`, or the
    reads for an `open_item` from a listing card."""
    if not isinstance(row, dict):
        return None
    action: Any = row.get("action")  # pyright: ignore[reportUnknownMemberType]
    args: Any = row.get("args") or {}  # pyright: ignore[reportUnknownMemberType]
    if action == "open_item":
        return READS_TARGET
    for prefix, (_key, command, arg) in NAVIGATE_COMMANDS.items():
        if action == command and isinstance(args, dict) and isinstance(args.get(arg), str):  # pyright: ignore[reportUnknownMemberType]
            return f"{prefix}:{args[arg]}"
    return None


def declared_targets(adapter: Any) -> list[str]:
    """What a targeted refresh may focus on: every site tool as `tool:<id>` (a console
    Re-check of one tool, CURRENT RULES 21) and every page-map entry (`navigate_targets`)."""
    tools: Any = adapter.get("tools") if isinstance(adapter, dict) else None  # pyright: ignore[reportUnknownMemberType]
    ids = [
        f"tool:{t['id']}"
        for t in tools or []  # pyright: ignore[reportUnknownVariableType]
        if isinstance(t, dict) and isinstance(t.get("id"), str)  # pyright: ignore[reportUnknownMemberType]
    ]
    return [*ids, *navigate_targets(adapter)]


def _component_ids(node: Any) -> set[str]:
    """Every component a tool names (a ComponentRef, a when/state check, an arg's source)."""
    found: set[str] = set()
    if isinstance(node, dict):
        for k, v in node.items():  # pyright: ignore[reportUnknownVariableType]
            if k in ("component", "from_component") and isinstance(v, str):
                found.add(v)
            else:
                found |= _component_ids(v)
    elif isinstance(node, list):
        for v in node:  # pyright: ignore[reportUnknownVariableType]
            found |= _component_ids(v)
    return found


# ─── Action outcomes from checks/adapter-test.json (finalize's table, validate's rule) ──

#: A row robots.txt kept the reader from (run_adapter_checks.mjs NOT_TESTABLE_ROBOTS):
#: not testable, neither a pass nor a failure. Older rows say "not tried: robots.txt ...".
NOT_TESTABLE_ROBOTS: Final = "not_testable_robots"
_ROBOTS_DETAIL: Final = re.compile(r"^not (?:tried|testable): robots\.txt")
_ROBOTS_LINE: Final = re.compile(r"\((Disallow: [^)]*)\)\s*$")
#: The outcomes, in report order.
OUTCOMES: Final = ("pass", "fail", NOT_TESTABLE_ROBOTS, "not_run")

# ─── Kit errors: the test kit itself could not run a check (call 3 → B) ──────
#
# THE one definition, used by run_adapter_checks.mjs (it writes the prefix and reads the
# pattern through `python -c "import kit_common"`), validate_bundle.py and finalize.py.
# A kit error is the test kit's own failure, not the site's: the executor never answered
# (`window.__vq` not ready, page.evaluate threw), the browser or page was closed under it (a
# killed run), Chromium would not launch. Such a row is NOT RUN: neither passed nor failed,
# never `kit_failure_shipped`, never a reason to remove an action or a search / sort /
# filter part; report.md names it "not run: kit error". A site-side failure (target_not_found,
# refused_target, no page view after a navigation, a wrong page, a failed request proof, the
# cards not changing) is a failure as before.

#: What run_adapter_checks.mjs puts first in a kit-error row's detail.
KIT_ERROR_PREFIX: Final = "the test kit could not run it"
#: A row (or proof) the test kit skipped because its page's origin is stopped as
#: rate_limited for Chromium (DECISIONS W6-D): code RATE_LIMITED_CODE (adapter-test.json's
#: `code` is free text; sitekit's ErrorCode is the executor's own vocabulary, unchanged),
#: its detail starting with this. Not run, like a kit error: neither passed nor failed, never
#: a reason to remove anything, and never a replacement for an earlier real row or proof.
RATE_LIMITED_SKIP_PREFIX: Final = "skipped: origin rate-limited"
RATE_LIMITED_CODE: Final = "rate_limited"
#: What a navigate row's detail starts with once the same kit error repeated on
#: FAILED_TRIES_TO_REMOVE runs in a row on its current key (`mark_lasting`): no longer "not
#: run" but a failure of the site's, for a person to look at. Plain words only: it is
#: also part of a JavaScript RegExp (KIT_ERROR_PATTERN's lookahead).
LASTING_FAILURE_PREFIX: Final = "the site failed the same way on every try"
#: A kit error's detail (case-insensitive; also a valid JavaScript RegExp source): the
#: prefix, the rate-limited skip, Playwright's own words for a browser, page or launch
#: that went away, a connection that broke under the run (Phase 2, problem 18): reset,
#: closed or aborted, a network change, an empty reply, a broken HTTP/2 stream; and a
#: certificate or other TLS error (`net::ERR_CERT_*`, `net::ERR_SSL_*`) or a host that
#: did not answer in time (`net::ERR_TIMED_OUT`, `net::ERR_CONNECTION_TIMED_OUT`). The
#: site never answered, so such a row says nothing about the action: not run, rerun it.
#: Never for good: the same kit error again on the rerun (FAILED_TRIES_TO_REMOVE runs in
#: a row on the same key, nothing passing between) is the site's own lasting failure, and
#: `mark_lasting` rewrites the row's detail to start with LASTING_FAILURE_PREFIX, which
#: this pattern refuses: the page-map entry or listing then fails (fixed, or removed and
#: named for a person in report.md's `### Needs a person`), never left "not run" on every
#: rerun with the version partial for good. A site tool is given up only with its root
#: cause confirmed (`removal_refusal`, `rca_problems`) and held for a person.
KIT_ERROR_PATTERN: Final = (
    r"^(?!" + LASTING_FAILURE_PREFIX + r")(?:"
    r"the test kit could not run it"
    r"|skipped: origin rate-limited"
    r"|[\s\S]*?(?:target page, context or browser has been closed"
    r"|browser has been closed"
    r"|browser has disconnected"
    r"|browserType\.launch"
    r"|net::ERR_(?:CONNECTION_(?:RESET|CLOSED|ABORTED|TIMED_OUT)|NETWORK_CHANGED"
    r"|EMPTY_RESPONSE|HTTP2_PROTOCOL_ERROR|SOCKET_NOT_CONNECTED|TIMED_OUT|CERT_\w+|SSL_\w+)"
    r"|\bECONNRESET\b|\bEPIPE\b|socket hang up))"
)
_KIT_ERROR: Final = re.compile(KIT_ERROR_PATTERN, re.IGNORECASE)
#: How report.md names a kit error.
KIT_ERROR_WORDS: Final = "not run: kit error"


#: What to do about a failed try, by what its detail says (Phase 2, problem 19: "the
#: kit's try: details is needed" told nobody anything). First match wins; each hint names
#: the likely cause and the next step, in plain words.
FAILURE_HINTS: Final[tuple[tuple[re.Pattern[str], str], ...]] = (
    (
        re.compile("^" + LASTING_FAILURE_PREFIX),
        "the page never loaded for the test kit, run after run (a bad certificate, a host that"
        " never answers, a connection the site drops): open it in a browser; if it is broken"
        " for visitors too, remove the entry and tell the site owner, else rerun later",
    ),
    (
        re.compile(r"^flaky: "),
        "it passed only after failed reruns on the same definition: compare its failed and"
        " passing rows in checks/adapter-test.json history (which page, how long it waited)"
        " and fix the cause; rerunning it again proves nothing",
    ),
    (
        re.compile(r"is a region, not a control"),
        "the locator finds a section or panel, not the control: give the component (or the"
        " clicked part) the button, tab or link itself, by its role and name",
    ),
    (
        re.compile(r"did not select or open|is not selected after the click|the read-back names"),
        "the click pressed something other than the named tab, option or panel: point the"
        " click at that control (check an nth counts from 1) and read back its own state",
    ),
    (
        re.compile(r"^(\w+) is needed\b"),
        "the run gave no value for its required argument `{0}`: give it test args in"
        " checks/tool-tests.json (components.py adopt writes them) and rerun",
    ),
    (
        re.compile(r"not shown|not visible|is hidden|outside the viewport", re.I),
        "the control was hidden or off screen when tried: open the section, tab or drawer that"
        " holds it first, scroll it into view, and check its locator finds the visible copy when"
        " an id repeats on the page",
    ),
    (
        re.compile(
            r"no element matched|target_not_found|not found on the page|matched \d+ elements", re.I
        ),
        "the locator found nothing (or more than one element) on that page: render the sample"
        " page with the executor injected (pages.py render --inject) and prefer a stable hook",
    ),
    (
        re.compile(r"\bsubmit\b", re.I),
        "the control was read as a form's send button: a plain button inside a form is fine;"
        " only a real send (type submit, or the form's action) is the visitor's to press",
    ),
    (
        re.compile(r"not a text field|will not type|refused_target.*typ", re.I),
        "the field is not a plain text input (a masked id, phone or custom field): declare it"
        " as a typing part only when it takes typed text",
    ),
    (
        re.compile(r"no result card|cards did not change|same order", re.I),
        "the listing did not change as the tool claims: check the control really filters,"
        " sorts or searches here, and use a value the site lists",
    ),
    (
        re.compile(r"timeout|timed out|did not settle|no page view", re.I),
        "the page did not settle in time (a reload, a slow search, a page that kept loading):"
        " rerun once; if it repeats, end the tool on the new page or wait on its result",
    ),
    (
        re.compile(r"refused|COMMIT|private", re.I),
        "sitekit refused it as unsafe for the visitor: keep it out of the tool, or point at it"
        " instead of clicking",
    ),
)


def failure_hint(detail: Any) -> str | None:
    """The next step for a failed try's detail (FAILURE_HINTS), or None."""
    text = " ".join(str(detail or "").split())
    for pattern, hint in FAILURE_HINTS:
        m = pattern.search(text)
        if m:
            return hint.format(*m.groups())
    return None


def is_kit_error_detail(detail: Any) -> bool:
    return bool(_KIT_ERROR.search(str(detail or "")))


def is_kit_error_row(row: Any) -> bool:
    """A row the test kit itself could not run (a kit error, not a site failure)."""
    if not isinstance(row, dict) or row.get("ok") is True:  # pyright: ignore[reportUnknownMemberType]
        return False
    r: dict[str, Any] = row  # pyright: ignore[reportUnknownVariableType]
    return not is_robots_row(r) and is_kit_error_detail(r.get("detail"))


def lasting_streak(entry: Any, key: Any) -> int:
    """How many tries in a row, at the end of a result-cache entry's history
    (checks/action-results.json), were made on `key` and did not pass (failed or not
    run); a pass, or a try on another key, ends the count."""
    history: Any = entry.get("history") if isinstance(entry, dict) else None  # pyright: ignore[reportUnknownMemberType]
    n = 0
    for h in reversed(history if isinstance(history, list) else []):  # pyright: ignore[reportUnknownVariableType,reportUnknownArgumentType]
        if not isinstance(h, dict) or h.get("key") != key or h.get("status") == "passed":  # pyright: ignore[reportUnknownMemberType]
            break
        n += 1
    return n


def lasting_detail(detail: Any, tries: int) -> str:
    """A repeated kit error's detail as the site's failure (ActionResult.detail: <= 300)."""
    head = (f"{LASTING_FAILURE_PREFIX} ({tries} runs in a row; a rerun did not cure it):"
            " needs a person: ")  # fmt: skip
    return (head + " ".join(str(detail or "").split()))[:300]


def is_lasting_detail(detail: Any) -> bool:
    return " ".join(str(detail or "").split()).startswith(LASTING_FAILURE_PREFIX)


def mark_lasting(rows: list[Any], cache: Any) -> list[Any]:
    """This run's navigate rows (page-map entries and listings) with each kit error that
    is its target's FAILED_TRIES_TO_REMOVE-th try in a row on its current key
    (`lasting_streak` over the cache before this run, plus this one) rewritten as a
    failure (`lasting_detail`). A rate-limited skip is never rewritten (W6-D), nor a reads
    row (open_item)."""
    entries: Any = cache.get("entries") if isinstance(cache, dict) else None  # pyright: ignore[reportUnknownMemberType]
    out: list[Any] = []
    for row in rows:
        target = row_target(row)
        if (
            not isinstance(row, dict)
            or target is None
            or target == READS_TARGET
            or not is_kit_error_row(row)
            or is_rate_limited_row(row)
        ):
            out.append(row)
            continue
        r: dict[str, Any] = row  # pyright: ignore[reportUnknownVariableType]
        entry: Any = entries.get(target) if isinstance(entries, dict) else None  # pyright: ignore[reportUnknownMemberType]
        tries = lasting_streak(entry, r.get("cache_key")) + 1
        out.append(r | {"detail": lasting_detail(r.get("detail"), tries)}
                   if tries >= FAILED_TRIES_TO_REMOVE else r)  # fmt: skip
    return out


def is_rate_limited_row(row: Any) -> bool:
    """A row the test kit skipped because its origin was stopped as rate_limited (W6-D)."""
    if not isinstance(row, dict) or row.get("ok") is True:  # pyright: ignore[reportUnknownMemberType]
        return False
    r: dict[str, Any] = row  # pyright: ignore[reportUnknownVariableType]
    run: Any = r.get("run")
    detail = r.get("detail") or (run.get("detail") if isinstance(run, dict) else None)  # pyright: ignore[reportUnknownMemberType]
    return r.get("code") == RATE_LIMITED_CODE or str(detail or "").startswith(
        RATE_LIMITED_SKIP_PREFIX
    )


def is_robots_row(row: Any) -> bool:
    if not isinstance(row, dict):
        return False
    r: dict[str, Any] = row  # pyright: ignore[reportUnknownVariableType]
    return r.get("code") == NOT_TESTABLE_ROBOTS or bool(
        _ROBOTS_DETAIL.match(str(r.get("detail") or ""))
    )


def robots_line(row: Any) -> str | None:
    """The robots.txt line a not-testable row names (`Disallow: /cart`), or None."""
    if not isinstance(row, dict):
        return None
    r: dict[str, Any] = row  # pyright: ignore[reportUnknownVariableType]
    ev: Any = r.get("evidence")
    robots: Any = ev.get("robots") if isinstance(ev, dict) else None  # pyright: ignore[reportUnknownMemberType]
    line: Any = robots.get("line") if isinstance(robots, dict) else None  # pyright: ignore[reportUnknownMemberType]
    if isinstance(line, str) and line:
        return line
    m = _ROBOTS_LINE.search(str(r.get("detail") or ""))
    return m.group(1) if m else None


def _placeholder(row: dict[str, Any]) -> bool:
    return row.get("url") == "" and str(row.get("detail") or "").startswith("not exercised")


def action_outcomes(adapter: Any, test: Any) -> list[dict[str, Any]]:
    """Per page-map entry (`navigate_targets`), what checks/adapter-test.json says, from its
    rows alone: `pass` (a row passed), `not_testable_robots` (every row is one robots.txt
    kept the reader from; with the robots line), `not_run` (no row, only "not exercised"
    placeholders, or kit errors: `is_kit_error_row`), else `fail`. Each with its passed /
    failed / not-testable / kit-error row counts and a detail (the robots line, "not run:
    kit error: ..." for a kit error, or the last failed row's detail)."""
    rows_all: Any = test.get("actions") if isinstance(test, dict) else None  # pyright: ignore[reportUnknownMemberType]
    rows: list[dict[str, Any]] = (
        [r for r in rows_all if isinstance(r, dict)] if isinstance(rows_all, list) else []
    )  # pyright: ignore[reportUnknownVariableType]
    out: list[dict[str, Any]] = []
    for target in navigate_targets(adapter):
        mine = [r for r in rows if row_target(r) == target]
        passed = [r for r in mine if r.get("ok") is True]
        robots = [r for r in mine if r.get("ok") is not True and is_robots_row(r)]
        kit = [r for r in mine if is_kit_error_row(r)]
        rate = [r for r in kit if is_rate_limited_row(r)]
        tried = [r for r in mine if failed_try(r)]
        if passed:
            outcome = "pass"
        elif robots and not tried and not kit:
            outcome = NOT_TESTABLE_ROBOTS
        elif not tried:
            outcome = "not_run"  # no row, "not exercised" placeholders, or kit errors
        else:
            outcome = "fail"
        line = next((x for x in (robots_line(r) for r in robots) if x), None)
        detail = (
            (line or "robots.txt") if outcome == NOT_TESTABLE_ROBOTS
            else f"not run: {kit[-1].get('detail') or ''}" if outcome == "not_run" and kit
            and len(rate) == len(kit)
            else f"{KIT_ERROR_WORDS}: {kit[-1].get('detail') or ''}" if outcome == "not_run" and kit
            else str((tried[-1] if tried else mine[-1]).get("detail") or "") if mine and outcome != "pass"
            else ""
        )  # fmt: skip
        out.append({"action": target, "outcome": outcome, "passed": len(passed),
                    "failed": len(tried), "not_testable": len(robots),
                    "kit_errors": len(kit), "rate_limited": len(rate), "detail": detail,
                    "robots_line": line})  # fmt: skip
    return out


def chromium_executable() -> str | None:
    """Playwright `launch(executable_path=...)`: the sandbox image's Chromium when setup.sh
    found one (`$VQ_CHROMIUM`, the playbook's phase.CHROMIUM_ENV), else None."""
    path = os.environ.get("VQ_CHROMIUM", "")
    return path if path and Path(path).is_file() else None


def playbook_phase() -> ModuleType | None:
    """The playbook's `phase.py` (the phase log and the load wrapper have one
    owner), or None when it is not next to the kit. `$VQ_SKILLS` is looked in first."""
    places = [KIT_DIR.parent / "site-discovery-playbook" / "scripts"]
    if skills := os.environ.get("VQ_SKILLS"):
        places.insert(0, Path(skills) / "site-discovery-playbook" / "scripts")
    for place in places:
        if (place / "phase.py").is_file():
            if str(place) not in sys.path:
                sys.path.insert(0, str(place))
            import phase  # pyright: ignore[reportMissingImports]

            return phase  # pyright: ignore[reportUnknownVariableType]
    return None


# ─── Kit failures (J3) and the shipped rows (J4) ──────────────────────────────

ADAPTER_TEST: Final = "checks/adapter-test.json"
#: The failed tries finalize.py dropped from adapter-test.json (made on an adapter.json
#: that is no longer the one shipped), kept so report.md can still name them.
KIT_FAILURES: Final = "checks/kit-failures.json"


def adapter_sha256(bundle: Path) -> str | None:
    import hashlib

    path = bundle / "adapter.json"
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def row_stands(row: Any, keys: dict[str, str]) -> bool:
    """An `AdapterTest.actions` row the shipped adapter is scored by: its `cache_key` is its
    target's current key (`keys`: result_cache.current_keys). A row of a changed page-map
    entry, of changed reads or of another executor goes, whenever it was made."""
    if not isinstance(row, dict):
        return False
    target = row_target(row)
    key: Any = row.get("cache_key")  # pyright: ignore[reportUnknownMemberType]
    return target is not None and isinstance(key, str) and keys.get(target) == key


def failed_try(row: Any) -> bool:
    """A row the test kit tried and that failed on the site: not a pass, not robots.txt's,
    not a "not exercised" placeholder, not a kit error (`is_kit_error_row`)."""
    return (
        isinstance(row, dict)
        and row.get("ok") is not True  # pyright: ignore[reportUnknownMemberType]
        and not is_robots_row(row)
        and not _placeholder(row)  # pyright: ignore[reportUnknownArgumentType]
        and not is_kit_error_row(row)
    )


def _load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def kit_failures(bundle: Path) -> list[dict[str, Any]]:
    """Every failed kit test (J3), each {what, detail, shipped, state}: `shipped` when it
    still ships (an error until it is fixed and passes, or removed); state `removed` (no
    longer declared) or `earlier` (an action still declared that failed only on an earlier
    adapter.json; the shipped one is judged by its own rows) otherwise. Also state
    `kit_error` (never shipped as a failure): an action the test kit itself could
    not run (`is_kit_error_row`; no pass and no site failure of it): not run, kept, named
    in report.md "not run: kit error"; state `rate_limited` when every such row was skipped
    because its origin was stopped as rate_limited (W6-D).

    - action rows the shipped adapter.json is scored by (on their target's current key:
      row_stands): a page-map entry with no passing try;
    - checks/kit-failures.json: failed tries finalize.py dropped with the adapter they ran
      on (removed, unless the shipped adapter still declares the action)."""
    adapter: Any = _load_json(bundle / "adapter.json")
    test: Any = _load_json(bundle / ADAPTER_TEST)
    from result_cache import current_keys

    keys = current_keys(bundle)
    rows_all: Any = test.get("actions") if isinstance(test, dict) else None  # pyright: ignore[reportUnknownMemberType]
    rows: list[dict[str, Any]] = [
        r
        for r in (rows_all if isinstance(rows_all, list) else [])  # pyright: ignore[reportUnknownVariableType]
        if isinstance(r, dict) and row_stands(r, keys)
    ]
    out: list[dict[str, Any]] = []
    seen: set[str] = set()

    def add(what: str, detail: str, shipped: bool, state: str | None = None) -> None:
        if what in seen:
            return
        seen.add(what)
        out.append({"what": what, "detail": " ".join(detail.split())[:200], "shipped": shipped,
                    "state": state or ("shipped" if shipped else "removed")})  # fmt: skip

    outcomes = action_outcomes(adapter, {"actions": rows})
    for o in outcomes:
        if o["outcome"] == "fail":
            add(o["action"], str(o["detail"]), True)
    # Kit errors: not run (neither passed nor failed), after every real failure.
    for o in outcomes:
        if o["outcome"] == "not_run" and o["kit_errors"]:
            rate_only = o.get("rate_limited") == o["kit_errors"]
            add(o["action"], str(o["detail"]).removeprefix(f"{KIT_ERROR_WORDS}: ")
                .removeprefix("not run: "), False, "rate_limited" if rate_only else "kit_error")  # fmt: skip
    kept: Any = _load_json(bundle / KIT_FAILURES)
    for e in (kept.get("failed") if isinstance(kept, dict) else None) or []:  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
        if not isinstance(e, dict):
            continue
        what = str(e.get("what") or "")  # pyright: ignore[reportUnknownMemberType,reportUnknownArgumentType]
        if what and what not in seen:
            # Made on an earlier definition: what ships now is judged by its own rows. A
            # page-map entry the shipped adapter still declares failed only on an earlier one.
            still = " " not in what and what in {*navigate_targets(adapter), *tool_targets(adapter)}
            add(what, f"{e.get('detail') or ''} (on an earlier adapter.json)", False,  # pyright: ignore[reportUnknownMemberType]
                "earlier" if still else "removed")  # fmt: skip
    return out


def tool_targets(adapter: Any) -> list[str]:
    """`tool:<id>` for each site tool adapter.json declares."""
    tools: Any = adapter.get("tools") if isinstance(adapter, dict) else None  # pyright: ignore[reportUnknownMemberType]
    return [
        f"tool:{t['id']}"
        for t in (tools if isinstance(tools, list) else [])  # pyright: ignore[reportUnknownVariableType]
        if isinstance(t, dict) and isinstance(t.get("id"), str)  # pyright: ignore[reportUnknownMemberType]
    ]


def dropped_tool_failures(rows: list[Any]) -> list[dict[str, Any]]:
    """The failed tries among site-tool rows made on an earlier definition, as
    checks/kit-failures.json keeps them (run_adapter_checks.mjs keepStaleFailures)."""
    out: list[dict[str, Any]] = []
    for r in rows:
        if not isinstance(r, dict) or r.get("ok") is True or r.get("code") == NOT_TESTABLE_ROBOTS:  # pyright: ignore[reportUnknownMemberType]
            continue
        run: Any = r.get("run") or {}  # pyright: ignore[reportUnknownMemberType]
        detail = str(run.get("detail") or r.get("code") or "") if isinstance(run, dict) else ""  # pyright: ignore[reportUnknownMemberType]
        if detail.startswith("not exercised") or is_kit_error_detail(detail):
            continue
        out.append({
            "what": f"tool:{r.get('tool_id')}", "detail": " ".join(detail.split())[:200],  # pyright: ignore[reportUnknownMemberType]
            "run": run.get("id"), "adapter_sha256": run.get("adapter_sha256"),  # pyright: ignore[reportUnknownMemberType]
        })  # fmt: skip
    return out


def keep_failures(bundle: Path, failed: list[dict[str, Any]]) -> None:
    """Append `failed` to checks/kit-failures.json, once per (what, adapter_sha256)."""
    if not failed:
        return
    kept: Any = _load_json(bundle / KIT_FAILURES)
    before: list[Any] = (kept.get("failed") if isinstance(kept, dict) else None) or []  # pyright: ignore[reportUnknownMemberType]
    have = {(e.get("what"), e.get("adapter_sha256")) for e in before if isinstance(e, dict)}  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
    add: list[dict[str, Any]] = []
    for e in failed:
        if (e["what"], e["adapter_sha256"]) not in have:
            have.add((e["what"], e["adapter_sha256"]))
            add.append(e)
    if add:
        write_json(bundle / KIT_FAILURES, {"schema_version": "1", "failed": [*before, *add]})


# ─── Giving up a tool: only with a confirmed root cause (owner decision 2026-11-11) ─
#
# A study once removed every tool after one bad kit run (GTD 16 -> 0, WOM 14 -> 0), and
# another spent an hour rerunning tools whose cause it already knew (Superzoo 2026-11-11:
# four facets hidden in a closed drawer at phone width, two failing runs and up to three
# fix rounds each). A tool is given up as soon as its root cause is confirmed and no
# workaround works, never blindly after a count of runs and never without that record (RCA):
# the cause, the kit's evidence quoted from a try of the tool on its current definition that
# did not pass, the workarounds tried (open the drawer, tab or section first, the other
# width, a longer wait, another locator) with what each showed, and the decision. Tools that
# fail for one cause are given up together under one RCA. At once, with no RCA of the
# agent's: a tool whose origin is stopped as rate-limited for the run (checks/rate-limit.json:
# the kit skips every rerun there), and one lint refuses before any kit run
# (LINT_HELD_PREFIX). A passing tool is kept, and so is one the kit never tried (Confuturo
# 2026-11-10: a drafted product-section tool was dropped by hand before any run). A tool the
# kit cannot run must never block the rest: unproven, it cannot ship (sitekit validate wants
# a passing run of the shipped definition), so being able to give it up is what lets the
# others ship. What is given up is not lost: its definition, why and its RCA go to
# HELD_TOOLS, and report.md's `### Needs a person` lists them for review (finalize.py), so
# a person can put one back.

#: Tries in a row on one key that make a page-map entry's kit error the site's own lasting
#: failure (`mark_lasting`). A site tool needs no count: its RCA decides.
FAILED_TRIES_TO_REMOVE: Final = 2
HELD_TOOLS: Final = "checks/held-tools.json"
RATE_LIMIT_FILE: Final = "checks/rate-limit.json"
_CHROMIUM_KEY_SUFFIX: Final = "#chromium"  # page_budget.CHROMIUM_KEY_SUFFIX


#: held-tools.json's `why` for a tool given up before any kit run because lint refuses it.
LINT_HELD_PREFIX: Final = "lint error before any kit run: "
NEVER_TRIED: Final = (
    "the test kit has not tried it yet: run the kit first (only its results give a tool up;"
    " a tool runs on a sample that has its component, so one missing from other samples is"
    " fine)"
)


#: The refusal for a tool given up with no RCA: what the record holds and how to pass it.
RCA_NEEDED: Final = (
    "a tool is given up only with its root cause confirmed: find why the kit's try failed,"
    " try the workarounds (open its drawer, tab or section first, the other width, a longer"
    " wait, another locator), and when none works give it up with the record:"
    " `components.py prune --tools <ids> --rca <file>` (JSON {cause, evidence: the kit's"
    " words quoted from its failed try, workarounds: [{tried, result}], decision}); tools that"
    " fail for one cause go together under one record"
)


def removal_refusal(
    cache: dict[str, Any],
    tool_id: str,
    *,
    origin_stopped: bool = False,
    lint_error: str | None = None,
    rca: bool = False,
) -> str | None:
    """Why the tool `tool_id` may not be removed (checks/action-results.json, the result
    cache), or None: `origin_stopped` (its origin was stopped as rate-limited: no rerun
    can run); never tried by the kit, a `lint_error` in its definition; or `rca` (its root
    cause confirmed, `rca_problems` found none) with a try on the key it now has that did not
    pass (failed or not run) or flaky on it. A tool the kit never tried is kept
    (NEVER_TRIED). A tool whose current definition passed is never removed, unless it failed
    after or is flaky on it (`flaky_detail`)."""
    entries: Any = cache.get("entries") or {}
    entry: Any = entries.get(f"tool:{tool_id}") if isinstance(entries, dict) else None  # pyright: ignore[reportUnknownMemberType]
    if not isinstance(entry, dict):
        return None if origin_stopped or lint_error else NEVER_TRIED
    e: dict[str, Any] = entry  # pyright: ignore[reportUnknownVariableType]
    status = e.get("status")
    history: Any = e.get("history")
    tries = [h for h in history if isinstance(h, dict)] if isinstance(history, list) else []  # pyright: ignore[reportUnknownVariableType]
    on_key = [h for h in tries if h.get("key") == e.get("key")]  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
    statuses = [str(h.get("status")) for h in on_key]  # pyright: ignore[reportUnknownMemberType,reportUnknownArgumentType,reportUnknownVariableType]
    flaky = flaky_detail(e, e.get("key")) is not None
    if not flaky and (status == "passed" or (status != "failed" and "passed" in statuses)):
        return "it passes on its current definition: a passing tool is never removed"
    if origin_stopped:
        return None
    if not flaky and not any(s in ("failed", "not_run") for s in statuses):
        return (
            "the kit has not tried its current definition: rerun it"
            " (run_adapter_checks.mjs --only tool:<id>); a root cause is confirmed on the"
            " definition that would ship"
        )
    return None if rca else RCA_NEEDED


# ─── Flaky tools: a pass after reruns is not a proof (test run 2 fix 4) ─────────
#
# The kit merges rows across runs and reruns a failing tool, so a tool could ship "proven"
# by being rerun until one run passed (Vitacura's search failed in r8-r11 on one definition
# and passed in r12). A tool is FLAKY when, on the definition it has now (its target key),
# it passed in some run and FLAKY_FAILS of FLAKY_WINDOW tries in a row failed: not proven,
# never rerun by itself (the kit leaves it; `--only` still can, it stays flaky), held for a
# person at P8 (finalize.py) unless its definition changes, which is tested afresh. A tool
# that passed on its definition and has not failed since keeps its proof (no rerun); one
# failure in a window never makes it flaky. A try the kit could not run (`not_run`) is
# neither a pass nor a failure.

FLAKY_WINDOW: Final = 3
FLAKY_FAILS: Final = 2


def _tries_on(entry: Any, key: Any) -> list[dict[str, Any]]:
    history: Any = entry.get("history") if isinstance(entry, dict) else None  # pyright: ignore[reportUnknownMemberType]
    return [
        h
        for h in (history if isinstance(history, list) else [])  # pyright: ignore[reportUnknownVariableType]
        if isinstance(h, dict)
        and h.get("key") == key  # pyright: ignore[reportUnknownMemberType]
        and h.get("status") in ("passed", "failed")  # pyright: ignore[reportUnknownMemberType]
    ]


def flaky_detail(entry: Any, key: Any) -> str | None:
    """Why a result-cache entry is flaky on `key` (its target's current key), or None: it
    passed in some try on `key`, and some FLAKY_WINDOW tries in a row on `key` hold
    FLAKY_FAILS failures."""
    tries = _tries_on(entry, key)
    if not any(h.get("status") == "passed" for h in tries):
        return None
    windows = [tries[i : i + FLAKY_WINDOW] for i in range(max(1, len(tries) - FLAKY_WINDOW + 1))]
    if not any(sum(h.get("status") == "failed" for h in w) >= FLAKY_FAILS for w in windows):
        return None
    runs = lambda s: ", ".join(str(h.get("run")) for h in tries if h.get("status") == s)  # noqa: E731
    return (
        f"flaky: on its current definition it failed in {runs('failed')} and passed in"
        f" {runs('passed')} ({FLAKY_FAILS} of {FLAKY_WINDOW} tries in a row failed), so a pass"
        " after reruns is not a proof; needs a person: find what differs between runs (a"
        " slow page, another sample page, a value that changes) and fix the tool (a changed"
        " definition is tested afresh), or give it up (components.py prune --tools <id>)"
    )


def flaky_tools(cache: Any, keys: dict[str, str]) -> dict[str, str]:
    """tool id -> why it is flaky (`flaky_detail`) on its current key (`keys`: target ->
    key, result_cache.current_keys / plan), for every site tool `keys` names."""
    entries: Any = cache.get("entries") if isinstance(cache, dict) else None  # pyright: ignore[reportUnknownMemberType]
    out: dict[str, str] = {}
    for target, key in keys.items():
        if not target.startswith("tool:"):
            continue
        entry: Any = entries.get(target) if isinstance(entries, dict) else None  # pyright: ignore[reportUnknownMemberType]
        if (why := flaky_detail(entry, key)) is not None:
            out[target.removeprefix("tool:")] = why
    return out


def stopped_origins(bundle: Path) -> set[str]:
    """The site origins the test kit's Chromium loads were stopped on as rate-limited for
    this run (RATE_LIMIT_FILE, `{"origins": {key: record}}`; a Chromium key ends in
    `#chromium`, and a plain stop never stops Chromium)."""
    doc: Any = _load_json(bundle / RATE_LIMIT_FILE)
    origins: Any = doc.get("origins") if isinstance(doc, dict) else None  # pyright: ignore[reportUnknownMemberType]
    out: set[str] = set()
    for key, rec in origins.items() if isinstance(origins, dict) else []:  # pyright: ignore[reportUnknownVariableType,reportUnknownMemberType]
        k = str(key)  # pyright: ignore[reportUnknownArgumentType]
        if (
            isinstance(rec, dict)
            and rec.get("status") == "rate_limited"  # pyright: ignore[reportUnknownMemberType]
            and k.endswith(_CHROMIUM_KEY_SUFFIX)
        ):
            out.add(k.removesuffix(_CHROMIUM_KEY_SUFFIX).rstrip("/"))
    return out


def tool_origin_stopped(adapter: Any, tool: Any, stopped: set[str]) -> bool:
    """Whether a site tool runs on an origin in `stopped`: its `when.origins`, else the
    site's primary origin (where the kit tries it)."""
    if not stopped or not isinstance(tool, dict):
        return False
    t: dict[str, Any] = tool  # pyright: ignore[reportUnknownVariableType]
    when: Any = t.get("when")
    own: Any = when.get("origins") if isinstance(when, dict) else None  # pyright: ignore[reportUnknownMemberType]
    site: Any = adapter.get("site") if isinstance(adapter, dict) else None  # pyright: ignore[reportUnknownMemberType]
    site_origins: Any = site.get("origins") if isinstance(site, dict) else None  # pyright: ignore[reportUnknownMemberType]
    if isinstance(own, list) and own:
        runs_on = [str(o) for o in own]  # pyright: ignore[reportUnknownVariableType,reportUnknownArgumentType]
    elif isinstance(site_origins, list) and site_origins:
        runs_on = [str(site_origins[0])]  # pyright: ignore[reportUnknownArgumentType]
    else:
        return False
    return any(o.rstrip("/") in stopped for o in runs_on)


def last_tool_failure(bundle: Path, tool_id: str) -> str:
    """The detail of the tool's last failed row in checks/adapter-test.json, or ''."""
    test: Any = _load_json(bundle / ADAPTER_TEST)
    rows: Any = test.get("tool_results") if isinstance(test, dict) else None  # pyright: ignore[reportUnknownMemberType]
    for r in reversed(rows if isinstance(rows, list) else []):  # pyright: ignore[reportUnknownVariableType,reportUnknownArgumentType]
        if isinstance(r, dict) and r.get("tool_id") == tool_id and not r.get("ok"):  # pyright: ignore[reportUnknownMemberType]
            run: Any = r.get("run")  # pyright: ignore[reportUnknownMemberType]
            detail = (run.get("detail") if isinstance(run, dict) else None) or r.get("code")  # pyright: ignore[reportUnknownMemberType]
            return " ".join(str(detail or "").split())[:300]
    return ""


def hold_tools(bundle: Path, held: list[dict[str, Any]]) -> None:
    """Add given-up tools ({tool, why}) to HELD_TOOLS, replacing an earlier hold of the
    same id."""
    if not held:
        return
    doc: Any = _load_json(bundle / HELD_TOOLS)
    before: list[Any] = (doc.get("tools") if isinstance(doc, dict) else None) or []  # pyright: ignore[reportUnknownMemberType]
    ids = {str(h["tool"].get("id")) for h in held}
    kept = [
        h for h in before if isinstance(h, dict) and str((h.get("tool") or {}).get("id")) not in ids
    ]  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType,reportUnknownArgumentType]
    write_json(bundle / HELD_TOOLS, {"schema_version": "1", "tools": [*kept, *held]})


def held_tools(bundle: Path) -> list[dict[str, Any]]:
    """The tools given up for a person to review that adapter.json no longer declares."""
    doc: Any = _load_json(bundle / HELD_TOOLS)
    adapter: Any = _load_json(bundle / "adapter.json")
    shipped = set(tool_targets(adapter))
    out: list[dict[str, Any]] = []
    for h in (doc.get("tools") if isinstance(doc, dict) else None) or []:  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
        tool: Any = h.get("tool") if isinstance(h, dict) else None  # pyright: ignore[reportUnknownMemberType]
        if isinstance(tool, dict) and f"tool:{tool.get('id')}" not in shipped:  # pyright: ignore[reportUnknownMemberType]
            out.append(h)  # pyright: ignore[reportUnknownArgumentType]
    return out


# ─── The RCA a tool is given up with (owner decision 2026-11-11) ───────────────

#: The fewest characters a cause, a workaround or a decision is written in.
RCA_MIN_CHARS: Final = 12


def _flat(text: Any) -> str:
    return " ".join(str(text or "").split()).casefold()


def tool_failure_details(bundle: Path, tool_ids: list[str]) -> list[str]:
    """What the kit recorded for each try of these tools that did not pass: the details
    and codes of their rows in checks/adapter-test.json, and of checks/kit-failures.json."""
    wanted = set(tool_ids)
    out: list[str] = []
    test: Any = _load_json(bundle / ADAPTER_TEST)
    rows: Any = test.get("tool_results") if isinstance(test, dict) else None  # pyright: ignore[reportUnknownMemberType]
    for r in rows if isinstance(rows, list) else []:  # pyright: ignore[reportUnknownVariableType]
        if not isinstance(r, dict) or r.get("ok") or r.get("tool_id") not in wanted:  # pyright: ignore[reportUnknownMemberType]
            continue
        run: Any = r.get("run")  # pyright: ignore[reportUnknownMemberType]
        for v in (
            run.get("detail") if isinstance(run, dict) else None,
            r.get("detail"),
            r.get("code"),
        ):  # pyright: ignore[reportUnknownMemberType]
            if v:
                out.append(str(v))  # pyright: ignore[reportUnknownArgumentType]
    kept: Any = _load_json(bundle / KIT_FAILURES)
    for f in (kept.get("failed") if isinstance(kept, dict) else None) or []:  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
        if (
            isinstance(f, dict)
            and str(f.get("what")).removeprefix("tool:") in wanted
            and f.get("detail")
        ):  # pyright: ignore[reportUnknownMemberType,reportUnknownArgumentType]
            out.append(str(f["detail"]))  # pyright: ignore[reportUnknownArgumentType]
    return out


def rca_problems(bundle: Path, tool_ids: list[str], rca: Any) -> list[str]:
    """What keeps `rca` from being the confirmed root cause these tools are given up with
    ([] when it is one): `cause` in words; `evidence` quoted word for word from what the
    kit recorded for a try of one of them that did not pass (`tool_failure_details`);
    `workarounds`, each `{tried, result}`; `decision`."""
    if not isinstance(rca, dict):
        return ["the RCA is a JSON object {cause, evidence, workarounds, decision}"]
    r: dict[str, Any] = rca  # pyright: ignore[reportUnknownVariableType]
    out: list[str] = []
    if len(_flat(r.get("cause"))) < RCA_MIN_CHARS:
        out.append("`cause`: say what makes the kit's try fail, in a sentence")
    evidence = _flat(r.get("evidence"))
    if len(evidence) < RCA_MIN_CHARS:
        out.append("`evidence`: quote what the kit saw, word for word from its failed try")
    elif not any(evidence in _flat(d) for d in tool_failure_details(bundle, tool_ids)):
        out.append(
            "`evidence` is not what the kit recorded for "
            + ", ".join(tool_ids)
            + ": quote it word for word from checks/adapter-test.json (the row's detail) or"
            " checks/kit-failures.json"
        )
    tried: Any = r.get("workarounds")
    steps = [w for w in tried if isinstance(w, dict)] if isinstance(tried, list) else []  # pyright: ignore[reportUnknownVariableType]
    if not steps or any(
        len(_flat(w.get("tried"))) < RCA_MIN_CHARS or len(_flat(w.get("result"))) < RCA_MIN_CHARS  # pyright: ignore[reportUnknownMemberType,reportUnknownArgumentType]
        for w in steps  # pyright: ignore[reportUnknownVariableType]
    ):
        out.append(
            "`workarounds`: each workaround tried, as {tried, result}: what you changed or"
            " looked at and what it showed (at least one)"
        )
    if len(_flat(r.get("decision"))) < RCA_MIN_CHARS:
        out.append("`decision`: why no workaround is left and the tool is given up")
    return out


def rca_record(rca: dict[str, Any], tool_ids: list[str], at: str) -> dict[str, Any]:
    """The RCA as held-tools.json keeps it, beside each tool it gave up."""
    clean = lambda v: " ".join(str(v or "").split())  # noqa: E731
    return {
        "cause": clean(rca.get("cause")),
        "evidence": clean(rca.get("evidence")),
        "workarounds": [
            {"tried": clean(w.get("tried")), "result": clean(w.get("result"))}
            for w in rca.get("workarounds") or []
            if isinstance(w, dict)
        ],
        "decision": clean(rca.get("decision")),
        "tools": sorted(tool_ids),
        "at": at,
    }


# ─── Drafted tools: removed only by the kit's results, after the fix rounds ────
#
# Confuturo (2026-11-10): a drafted product-section tool was deleted from adapter.json by
# hand before any kit run, and five control tools were dropped after one failed run whose
# failure named its fix, with 3 fix rounds allowed (sitekit CHECK_FIX_ROUNDS_MAX). Every
# tool `components.py adopt` copies is recorded in DRAFTED_TOOLS; finalize.py lists under
# `### Removed untested` each one gone with no kit run on it, or given up after fewer fix
# rounds than allowed while its last failure has a next step (`failure_hint`).

DRAFTED_TOOLS: Final = "checks/drafted-tools.json"
#: sitekit limits.CHECK_FIX_ROUNDS_MAX (tests check they agree; kit_common imports no sitekit).
FIX_ROUNDS_MAX: Final = 3


def record_drafted(bundle: Path, tool_ids: list[str], at: str) -> None:
    """Add the tools `components.py adopt` copied into adapter.json to DRAFTED_TOOLS."""
    doc: Any = _load_json(bundle / DRAFTED_TOOLS)
    tools: Any = doc.get("tools") if isinstance(doc, dict) else None  # pyright: ignore[reportUnknownMemberType]
    kept: dict[str, Any] = dict(tools) if isinstance(tools, dict) else {}  # pyright: ignore[reportUnknownArgumentType]
    for t in tool_ids:
        kept.setdefault(t, {"adopted_at": at})
    note = (
        "Written by components.py adopt: every tool drafted into adapter.json. Only the test"
        " kit's results remove one (finalize.py ### Removed untested)."
    )
    write_json(bundle / DRAFTED_TOOLS, {"schema_version": "1", "note": note, "tools": kept})


def drafted_tool_ids(bundle: Path) -> list[str]:
    doc: Any = _load_json(bundle / DRAFTED_TOOLS)
    tools: Any = doc.get("tools") if isinstance(doc, dict) else None  # pyright: ignore[reportUnknownMemberType]
    return [str(t) for t in tools] if isinstance(tools, dict) else []  # pyright: ignore[reportUnknownVariableType]


def fix_rounds_made(entry: Any) -> int:
    """Fix rounds a result-cache entry shows: the definitions (keys) tried, less the first."""
    history: Any = entry.get("history") if isinstance(entry, dict) else None  # pyright: ignore[reportUnknownMemberType]
    keys = {
        str(h.get("key"))  # pyright: ignore[reportUnknownMemberType,reportUnknownArgumentType]
        for h in (history if isinstance(history, list) else [])  # pyright: ignore[reportUnknownVariableType]
        if isinstance(h, dict) and h.get("key")  # pyright: ignore[reportUnknownMemberType]
    }
    return max(len(keys) - 1, 0)


def last_failure_detail(bundle: Path, tool_id: str) -> str:
    """The last failure the kit saw for a tool: its row in checks/adapter-test.json, else
    checks/kit-failures.json (rows finalize dropped), else its hold's `why`."""
    if seen := last_tool_failure(bundle, tool_id):
        return seen
    doc: Any = _load_json(bundle / KIT_FAILURES)
    for f in reversed((doc.get("failed") if isinstance(doc, dict) else None) or []):  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType,reportUnknownArgumentType]
        if isinstance(f, dict) and f.get("what") == f"tool:{tool_id}":  # pyright: ignore[reportUnknownMemberType]
            return " ".join(str(f.get("detail") or "").split())[:300]  # pyright: ignore[reportUnknownMemberType]
    held: Any = _load_json(bundle / HELD_TOOLS)
    for h in (held.get("tools") if isinstance(held, dict) else None) or []:  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
        tool: Any = h.get("tool") if isinstance(h, dict) else None  # pyright: ignore[reportUnknownMemberType]
        if isinstance(tool, dict) and tool.get("id") == tool_id:  # pyright: ignore[reportUnknownMemberType]
            return str(h.get("why") or "")  # pyright: ignore[reportUnknownMemberType]
    return ""


def early_give_up(entry: Any, detail: str) -> str | None:
    """The next step (`failure_hint`) when a tool that failed was given up after fewer fix
    rounds than FIX_ROUNDS_MAX, or None: a tool that passed, is flaky, was not run (a kit
    error), or whose failure names no next step may go."""
    if not isinstance(entry, dict) or entry.get("status") != "failed":  # pyright: ignore[reportUnknownMemberType]
        return None
    e: dict[str, Any] = entry  # pyright: ignore[reportUnknownVariableType]
    if flaky_detail(e, e.get("key")) is not None or is_kit_error_detail(detail):
        return None
    if fix_rounds_made(e) >= FIX_ROUNDS_MAX:
        return None
    return failure_hint(detail)


def removed_untested(bundle: Path) -> list[dict[str, Any]]:
    """The drafted tools (DRAFTED_TOOLS) not in the shipped adapter.json that the kit never
    tried, or that were given up early (`early_give_up`): {id, kind: "untested" |
    "fix_rounds", fix_rounds, last_try, hint}. A tool held because lint refused it
    (LINT_HELD_PREFIX), because its origin was stopped as rate-limited, or with its root
    cause confirmed (its hold's `rca`) is not listed."""
    adapter: Any = _load_json(bundle / "adapter.json")
    shipped = set(tool_targets(adapter))
    cache: Any = _load_json(bundle / "checks" / "action-results.json")
    entries: Any = cache.get("entries") if isinstance(cache, dict) else None  # pyright: ignore[reportUnknownMemberType]
    entries = entries if isinstance(entries, dict) else {}
    held: dict[str, str] = {}
    with_rca: set[str] = set()
    doc: Any = _load_json(bundle / HELD_TOOLS)
    for h in (doc.get("tools") if isinstance(doc, dict) else None) or []:  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
        tool: Any = h.get("tool") if isinstance(h, dict) else None  # pyright: ignore[reportUnknownMemberType]
        if isinstance(tool, dict):
            held[str(tool.get("id"))] = str(h.get("why") or "")  # pyright: ignore[reportUnknownMemberType]
            if isinstance(h.get("rca"), dict):  # pyright: ignore[reportUnknownMemberType]
                with_rca.add(str(tool.get("id")))  # pyright: ignore[reportUnknownMemberType]
    out: list[dict[str, Any]] = []
    for tid in drafted_tool_ids(bundle):
        target = f"tool:{tid}"
        why = held.get(tid, "")
        if (
            target in shipped
            or tid in with_rca
            or why.startswith(LINT_HELD_PREFIX)
            or "rate-limited" in why
        ):
            continue
        entry: Any = entries.get(target)  # pyright: ignore[reportUnknownMemberType]
        if not isinstance(entry, dict):
            out.append({"id": target, "kind": "untested"})
            continue
        if hint := early_give_up(entry, last_failure_detail(bundle, tid)):
            history: Any = entry.get("history")  # pyright: ignore[reportUnknownMemberType]
            last: Any = history[-1] if isinstance(history, list) and history else {}
            out.append({
                "id": target, "kind": "fix_rounds", "fix_rounds": fix_rounds_made(entry),
                "last_try": str(last.get("run") if isinstance(last, dict) else ""),  # pyright: ignore[reportUnknownMemberType]
                "hint": hint,
            })  # fmt: skip
    return out


def dropped_failures(rows: list[Any]) -> list[dict[str, Any]]:
    """The failed tries among action rows finalize.py drops (another adapter.json), as
    checks/kit-failures.json keeps them: {what, detail, run, adapter_sha256}."""
    out: list[dict[str, Any]] = []
    for r in rows:
        if not failed_try(r):
            continue
        run: Any = ((r.get("evidence") or {}).get("run") or {}) if isinstance(r, dict) else {}  # pyright: ignore[reportUnknownMemberType]
        out.append({
            "what": str(row_target(r) or r.get("action")),
            "detail": " ".join(str(r.get("detail") or r.get("code") or "").split())[:200],
            "run": run.get("id"),
            "adapter_sha256": run.get("adapter_sha256"),
        })  # fmt: skip
    return out


# ─── settings.json: the explorer-chosen look (LIFECYCLE v2 Part 4) ────────────

SETTINGS_FILE: Final = "settings.json"
#: The WCAG 2 contrast minimum for body text on its background. The widget's own colours
#: (WIDGET_ACCENT / WIDGET_BACKGROUND / WIDGET_TEXT, what a colour settings.json leaves out
#: is) and the accent's minimum (ACCENT_CONTRAST_MIN) are sitekit.limits': importers name
#: them from there, so that importing this module never needs the wheel.
TEXT_CONTRAST_MIN: Final = 4.5
_HEX6: Final = re.compile(r"^#[0-9a-fA-F]{6}$")


def _luminance(hex_colour: str) -> float:
    n = int(hex_colour[1:], 16)

    def channel(c: int) -> float:
        s = c / 255
        return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = (n >> 16) & 255, (n >> 8) & 255, n & 255
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast_ratio(a: str, b: str) -> float:
    """The WCAG 2 contrast ratio of two `#rrggbb` colours (1.0 to 21.0)."""
    la, lb = _luminance(a), _luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def settings_key_problems(doc: Any) -> list[str]:
    """A settings.json key the explorer does not own: anything but sitekit's
    EXPLORER_SETTINGS_KEYS (dotted paths; `avatar` and every `voice` key are the starter's or
    the customer's). sitekit validates the schema."""
    from sitekit.bundle import EXPLORER_SETTINGS_KEYS

    if not isinstance(doc, dict):
        return ["settings.json must be an object"]
    d: dict[str, Any] = doc  # pyright: ignore[reportUnknownVariableType]
    owned = ", ".join(EXPLORER_SETTINGS_KEYS)
    parents = {k.split(".", 1)[0] for k in EXPLORER_SETTINGS_KEYS if "." in k}
    out: list[str] = []
    for k, v in d.items():
        if k in EXPLORER_SETTINGS_KEYS:
            continue
        if k in parents and isinstance(v, dict):
            out += [
                f"`{k}.{sub}` is not the explorer's to choose (only {owned})"
                for sub in v  # pyright: ignore[reportUnknownVariableType]
                if f"{k}.{sub}" not in EXPLORER_SETTINGS_KEYS
            ]
            continue
        out.append(f"`{k}` is not the explorer's to choose (only {owned})")
    return out


def settings_contrast_problems(doc: Any) -> list[str]:
    """settings.json colours that do not read: text on the background under
    TEXT_CONTRAST_MIN, the accent against the background under ACCENT_CONTRAST_MIN (a colour
    left out is the widget's own, so the widget's own accent on a dark background counts;
    the message names the readable accent sitekit's look.settled_accent derives)."""
    colours: Any = doc.get("colours") if isinstance(doc, dict) else None  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
    if not isinstance(colours, dict):
        return []
    from sitekit.limits import ACCENT_CONTRAST_MIN, WIDGET_ACCENT, WIDGET_BACKGROUND, WIDGET_TEXT
    from sitekit.look import settled_accent

    c: dict[str, Any] = colours  # pyright: ignore[reportUnknownVariableType]
    bg, text, accent = (
        c.get("background") or WIDGET_BACKGROUND,
        c.get("text") or WIDGET_TEXT,
        c.get("accent"),
    )
    if not all(isinstance(x, str) and _HEX6.match(x) for x in (bg, text)):
        return []  # the schema says what is wrong
    out: list[str] = []
    ratio = contrast_ratio(str(bg), str(text))
    if ratio < TEXT_CONTRAST_MIN:
        out.append(f"text {text} on background {bg} has contrast {ratio:.2f} (needs"
                   f" {TEXT_CONTRAST_MIN}): leave both out (the widget's own are used)")  # fmt: skip
    if accent is None or (isinstance(accent, str) and _HEX6.match(accent)):
        # The accent the widget draws (its own when none is set) against this background.
        fixed = settled_accent(accent, str(bg))
        if fixed != accent:
            shown = accent or WIDGET_ACCENT
            which = f"accent {shown}" if accent else f"the widget's own accent {shown}"
            out.append(f"{which} on background {bg} has contrast"
                       f" {contrast_ratio(shown, str(bg)):.2f} (needs {ACCENT_CONTRAST_MIN}):"
                       f" set colours.accent to {fixed}, which reads on it")  # fmt: skip
    return out


# ─── A targeted refresh (LIFECYCLE v2 Part 3, the first message's `focus`) ────

#: The focus run's record, written by the playbook's focus.py from the first message and
#: the previous version: which tools and pages are re-checked, the business's feedback, and
#: what was carried over (with the previous adapter.json's sha256 and each carried file's
#: sha256). A carried proof row stands while its key is its target's current one, like any
#: other row (result_cache.current_keys), so nothing here decides what still stands.
FOCUS_FILE: Final = "checks/focus.json"
#: Carried files a focus run may not change: the knowledge it reuses as it is.
FOCUS_FROZEN_PREFIXES: Final = ("knowledge/",)
FOCUS_FROZEN_FILES: Final = ("facts.jsonl", "questions.json")

# ─── Orphan components (DECISIONS W6-F) ────────────────────────────────────────


def _dialog_component(tool: Any) -> set[str]:
    """`when.dialog: "open:<component id>"`: the component a tool's precondition names."""
    when: Any = tool.get("when") if isinstance(tool, dict) else None  # pyright: ignore[reportUnknownMemberType]
    dialog: Any = when.get("dialog") if isinstance(when, dict) else None  # pyright: ignore[reportUnknownMemberType]
    if isinstance(dialog, str) and dialog.startswith("open:"):
        return {dialog.removeprefix("open:")}
    return set()


def used_components(adapter: Any) -> dict[str, set[str]]:
    """{page type id: the component ids something still uses there}: every site tool
    available on the page type (its refs, state reads, read-back, preconditions, argument
    sources, `when.dialog: open:<id>`; a tool without `available_on` counts on every page
    type) and the page type's own reads (`reads`: the item, the cart, the listing's grid,
    the dialogs and every StateRef)."""
    if not isinstance(adapter, dict):
        return {}
    pts: Any = adapter.get("page_types")  # pyright: ignore[reportUnknownMemberType]
    page_types: list[dict[str, Any]] = (
        [t for t in pts if isinstance(t, dict)] if isinstance(pts, list) else []
    )  # pyright: ignore[reportUnknownVariableType]
    tools_raw: Any = adapter.get("tools")  # pyright: ignore[reportUnknownMemberType]
    tool_list: list[dict[str, Any]] = (
        [t for t in tools_raw if isinstance(t, dict)] if isinstance(tools_raw, list) else []
    )  # pyright: ignore[reportUnknownVariableType]
    out: dict[str, set[str]] = {}
    for pt in page_types:
        pid = str(pt.get("id"))
        used = _component_ids({k: v for k, v in pt.items() if k != "components"}) | _read_ids(pt)
        for tool in tool_list:
            on: Any = tool.get("available_on")
            if isinstance(on, list) and on and pid not in on:
                continue
            used |= _component_ids(tool) | _dialog_component(tool)
        out[pid] = used
    return out


def _read_ids(page_type: dict[str, Any]) -> set[str]:
    """The components a page type's `reads` name by id: the item, the cart, the listing's
    grid and the dialogs (the StateRefs among them name theirs as `component`)."""
    reads: Any = page_type.get("reads")
    if not isinstance(reads, dict):
        return set()
    r: dict[str, Any] = reads  # pyright: ignore[reportUnknownVariableType]
    listing: Any = r.get("listing")
    named: list[Any] = [
        r.get("item"),
        r.get("cart"),
        listing.get("grid") if isinstance(listing, dict) else None,
    ]  # pyright: ignore[reportUnknownMemberType]
    dialogs: Any = r.get("dialogs")
    named += dialogs if isinstance(dialogs, list) else []  # pyright: ignore[reportUnknownVariableType]
    return {x for x in named if isinstance(x, str)}


#: Components no site tool names but the voice agent still uses, so never orphans: an
#: `account_section` is what the built-in `point_account_section` points at (by its id); a
#: `listing_grid` holds the cards the agent talks through, and is what the page type's
#: listing row read names; a filter (`facet`, `filter_panel`, `active_filters`) is what the
#: agent narrows a catalogue with and points at. Every region-bearing hint (sitekit's
#: `pack.REGION_HINTS`: a section, accordion or tabs, and a dialog trigger, popup or quick
#: view) is kept too (`kept_without_tool`): a region Stage's `{show: ...}` points at,
#: whether or not a tool opens it.
KEPT_WITHOUT_TOOL: Final = frozenset(
    {"account_section", "listing_grid", "facet", "filter_panel", "active_filters"}
)


def kept_without_tool() -> frozenset[str]:
    """KEPT_WITHOUT_TOOL plus sitekit's region hints (read when needed, so importing this
    module never needs the wheel)."""
    from sitekit.pack import REGION_HINTS

    return KEPT_WITHOUT_TOOL | REGION_HINTS


def orphan_components(adapter: Any) -> list[tuple[str, str]]:
    """(page type, component id) of every declared component no site tool and no part of
    its page type uses: left over after tools were removed (W6-F), never shipped. A
    component of a `kept_without_tool` hint (a region, a filter, an account section, the
    listing grid) is never one, nor one a reveal cue opens (`reveal`: a carousel)."""
    used = used_components(adapter)
    kept = kept_without_tool()
    pts: Any = adapter.get("page_types") if isinstance(adapter, dict) else None  # pyright: ignore[reportUnknownMemberType]
    out: list[tuple[str, str]] = []
    for pt in pts if isinstance(pts, list) else []:  # pyright: ignore[reportUnknownVariableType]
        if not isinstance(pt, dict):
            continue
        comps: Any = pt.get("components")  # pyright: ignore[reportUnknownMemberType]
        for c in comps if isinstance(comps, list) else []:  # pyright: ignore[reportUnknownVariableType]
            cid: Any = c.get("id") if isinstance(c, dict) else None  # pyright: ignore[reportUnknownMemberType]
            pid = str(pt.get("id"))  # pyright: ignore[reportUnknownMemberType,reportUnknownArgumentType]
            if isinstance(c, dict) and (c.get("hint") in kept or c.get("reveal")):  # pyright: ignore[reportUnknownMemberType]
                continue
            if isinstance(cid, str) and cid not in used.get(pid, set()):
                out.append((pid, cid))
    return out


def prune_components(adapter: Any) -> tuple[Any, list[tuple[str, str]]]:
    """adapter.json without its orphan components (`orphan_components`; a page type left with
    none loses the key), and what went. The adapter is returned as it was when none is."""
    import copy

    gone = orphan_components(adapter)
    if not gone:
        return adapter, []
    out: dict[str, Any] = copy.deepcopy(adapter)
    drop = set(gone)
    for pt in out.get("page_types") or []:
        if not isinstance(pt, dict) or not isinstance(pt.get("components"), list):  # pyright: ignore[reportUnknownMemberType]
            continue
        pid = str(pt.get("id"))  # pyright: ignore[reportUnknownMemberType,reportUnknownArgumentType]
        kept = [
            c for c in pt["components"]  # pyright: ignore[reportUnknownVariableType]
            if not (isinstance(c, dict) and (pid, c.get("id")) in drop)  # pyright: ignore[reportUnknownMemberType]
        ]  # fmt: skip
        if kept:
            pt["components"] = kept
        else:
            pt.pop("components")  # pyright: ignore[reportUnknownMemberType]
    return out, gone


def focus_record(bundle: Path) -> dict[str, Any] | None:
    """checks/focus.json when this bundle is a targeted refresh's (a dict with `focus`
    {actions, feedback} and `previous_adapter_sha256`), else None."""
    doc: Any = _load_json(bundle / FOCUS_FILE)
    if not isinstance(doc, dict):
        return None
    focus: Any = doc.get("focus")  # pyright: ignore[reportUnknownMemberType]
    actions: Any = focus.get("actions") if isinstance(focus, dict) else None  # pyright: ignore[reportUnknownMemberType]
    if not isinstance(actions, list) or not all(isinstance(a, str) for a in actions):  # pyright: ignore[reportUnknownVariableType]
        return None
    return doc  # pyright: ignore[reportUnknownVariableType]


def focus_actions(record: dict[str, Any]) -> list[str]:
    return [str(a) for a in record["focus"]["actions"]]


# ─── Reveals: proven once per kind and structure, never per control ──────────
#
# A component's `reveal` (sitekit `ComponentReveal`) is what the call's reveal cue opens on
# screen. The kit proves the reveal move (the snippet's own `performReveal`, lib/reveal.js)
# on one sample per GROUP: the reveal's kind and the shape of its structure (which locator
# strategies its root and parts use, owner decision 2026-11-11). A group that passed at both
# widths keeps every component in it; one that failed is given up only with its confirmed
# root cause (#380); one never tried does not ship.

REVEAL_PLAN_FILE: Final = "checks/reveal-plan.json"
REVEAL_PROOFS_FILE: Final = "checks/reveal-proofs.json"
HELD_REVEALS_FILE: Final = "checks/held-reveals.json"
#: The most structures of one kind proven on a site: a site that draws one kind in more
#: ways than this ships only the first ones.
REVEAL_GROUPS_PER_KIND_MAX: Final = 3
#: The most other members of a group a proof falls back to when the sample is open already.
REVEAL_ALTERNATES_MAX: Final = 2


def _shape(locator: Any) -> str:
    """The strategies a locator uses, by key (`id`, `role`, `css_stable`...), in order."""
    if not isinstance(locator, dict):
        return "-"
    keys: list[str] = []
    for s in locator.get("any_of") or []:  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
        if isinstance(s, dict):
            keys.append(next(iter(s), "?"))  # pyright: ignore[reportUnknownArgumentType]
    within = locator.get("within")  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
    return "+".join(keys) + (f"<{_shape(within)}" if within else "")


def reveal_signature(component: dict[str, Any]) -> str:
    """A reveal's group: its kind and the shape of its root and parts (a section opened by a
    role + name toggle is one group, one opened by a data-target toggle another)."""
    reveal: Any = component.get("reveal") or {}
    parts: Any = component.get("parts") or {}
    shaped = ",".join(f"{k}:{_shape(v)}" for k, v in sorted(parts.items()))  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType,reportUnknownArgumentType]
    return f"{reveal.get('kind')}|root:{_shape(component.get('root'))}|{shaped}"  # pyright: ignore[reportUnknownMemberType]


def reveal_groups(adapter: Any) -> list[dict[str, Any]]:
    """Every reveal group of `adapter`, in page-type order: {kind, signature, members:
    [(page type, component id)]}, the first member its sample."""
    groups: dict[str, dict[str, Any]] = {}
    for pt in adapter.get("page_types") or []:
        for c in pt.get("components") or []:
            if not isinstance(c, dict) or not c.get("reveal"):  # pyright: ignore[reportUnknownMemberType]
                continue
            sig = reveal_signature(c)  # pyright: ignore[reportUnknownArgumentType]
            g = groups.setdefault(
                sig, {"kind": c["reveal"].get("kind"), "signature": sig, "members": []}
            )
            g["members"].append([pt.get("id"), c.get("id")])  # pyright: ignore[reportUnknownMemberType]
    return list(groups.values())


def _sample_option(component: dict[str, Any]) -> str:
    """What a proof opens: a tab set's or carousel's second option (the first is usually
    open already), nothing for a section or dialog."""
    options: Any = (component.get("reveal") or {}).get("options") or []  # pyright: ignore[reportUnknownMemberType]
    return str(options[1]["label"]) if len(options) > 1 else ""  # pyright: ignore[reportUnknownArgumentType]


def reveal_plan(
    adapter: Any, samples: dict[str, list[str]], seen_on: dict[tuple[str, str], list[str]]
) -> dict[str, Any]:
    """What to prove: one sample per group (at most REVEAL_GROUPS_PER_KIND_MAX groups a kind),
    on a page its component was seen on, else the page type's samples (at most two), never a
    private, cart or checkout page; and the groups left unproven, with why."""
    from sitekit import refused

    cart_page = next(
        (str(p.get("path")) for p in adapter.get("pages") or [] if p.get("kind") == "cart"), None
    )
    comps = {
        (str(pt.get("id")), str(c.get("id"))): c
        for pt in adapter.get("page_types") or []
        for c in pt.get("components") or []
        if isinstance(c, dict)
    }
    per_kind: dict[str, int] = {}
    proofs: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []

    def urls_of(pt_id: str, cid: str) -> list[str]:
        urls = [
            u
            for u in [*seen_on.get((pt_id, cid), []), *samples.get(pt_id, [])]
            if not refused.is_private_path(u) and not refused.look_only(u, cart_page)
        ]
        return list(dict.fromkeys(urls))[:2]

    for g in reveal_groups(adapter):
        # The sample, then other members (another page type's first) standing in when it is
        # drawn on no page tried or is open already there (an FAQ's first answer shown at
        # load): a proof presses something.
        firsts: dict[str, list[str]] = {}
        for pt_id, cid in g["members"]:
            firsts.setdefault(pt_id, []).append(cid)
        order = [(pt, c) for pt, cs in firsts.items() for c in cs[:1]]
        order += [(pt, c) for pt, cs in firsts.items() for c in cs[1:]]
        targets = [
            {"page_type": pt, "component": c, "option": _sample_option(comps[(pt, c)]), "urls": u}
            for pt, c in order
            if (u := urls_of(pt, c))
        ][: 1 + REVEAL_ALTERNATES_MAX]
        if per_kind.get(g["kind"], 0) >= REVEAL_GROUPS_PER_KIND_MAX:
            skipped.append(
                {**g, "why": f"over {REVEAL_GROUPS_PER_KIND_MAX} structures of one kind"}
            )
            continue
        if not targets:
            skipped.append({**g, "why": "no page of its type to try it on"})
            continue
        per_kind[g["kind"]] = per_kind.get(g["kind"], 0) + 1
        proofs.append({**g, **targets[0], "alternates": targets[1:]})
    return {"proofs": proofs, "skipped": skipped}


def reveal_failure_details(bundle: Path, kind: str) -> list[str]:
    """What the kit recorded for each failed try of a reveal of `kind`."""
    doc = read_json_or_none(bundle / REVEAL_PROOFS_FILE) or {}
    out: list[str] = []
    for p in doc.get("proofs") or []:
        if p.get("kind") != kind:
            continue
        for run in p.get("runs") or []:
            if not run.get("ok"):
                out.append(str(run.get("why") or ""))
    return out


def reveal_rca_problems(bundle: Path, kind: str, rca: Any) -> list[str]:
    """What keeps `rca` from being the confirmed root cause a reveal kind is given up with:
    the shape a tool's RCA has (`rca_problems`), its evidence quoted from the reveal proof's
    failed try (checks/reveal-proofs.json)."""
    if not isinstance(rca, dict):
        return ["the RCA is a JSON object {cause, evidence, workarounds, decision}"]
    r: dict[str, Any] = rca  # pyright: ignore[reportUnknownVariableType]
    out: list[str] = []
    if len(_flat(r.get("cause"))) < RCA_MIN_CHARS:
        out.append("`cause`: say what makes the reveal fail, in a sentence")
    evidence = _flat(r.get("evidence"))
    if len(evidence) < RCA_MIN_CHARS or not any(
        evidence in _flat(d) for d in reveal_failure_details(bundle, kind)
    ):
        out.append(
            f"`evidence`: quote what the kit saw for the {kind} reveal, word for word from"
            f" {REVEAL_PROOFS_FILE} (a failed run's `why`)"
        )
    tried: Any = r.get("workarounds")
    steps = [w for w in tried if isinstance(w, dict)] if isinstance(tried, list) else []  # pyright: ignore[reportUnknownVariableType]
    if not steps:
        out.append("`workarounds`: each workaround tried, as {tried, result} (at least one)")
    if len(_flat(r.get("decision"))) < RCA_MIN_CHARS:
        out.append("`decision`: say that the kind is not offered, and why that is right")
    return out


def read_json_or_none(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def proven_reveal_signatures(bundle: Path) -> set[str]:
    """The groups whose sample passed (checks/reveal-proofs.json): it opened something by a
    press at one width at least (not only pointed at what was open, `pointed_only`), and at
    each other width it was ok or not drawn there (`absent`, refused as not on this page now)."""
    doc = read_json_or_none(bundle / REVEAL_PROOFS_FILE) or {}
    return {
        str(p.get("signature"))
        for p in doc.get("proofs") or []
        if any(run.get("ok") and not run.get("pointed_only") for run in p.get("runs") or [])
        and all(run.get("ok") or run.get("absent") for run in p["runs"])
    }


def strip_unproven_reveals(adapter: Any, proven: set[str]) -> tuple[Any, list[dict[str, Any]]]:
    """adapter.json without the `reveal` of every component whose group is not proven, and
    which went ({page_type, component, kind}). The adapter is returned as it was when none."""
    import copy

    out: Any = copy.deepcopy(adapter)
    gone: list[dict[str, Any]] = []
    for pt in out.get("page_types") or []:
        for c in pt.get("components") or []:
            if isinstance(c, dict) and c.get("reveal") and reveal_signature(c) not in proven:  # pyright: ignore[reportUnknownMemberType,reportUnknownArgumentType]
                gone.append({"page_type": pt.get("id"), "component": c.get("id"), "kind": c["reveal"].get("kind")})  # fmt: skip
                del c["reveal"]
    return (out, gone) if gone else (adapter, [])
