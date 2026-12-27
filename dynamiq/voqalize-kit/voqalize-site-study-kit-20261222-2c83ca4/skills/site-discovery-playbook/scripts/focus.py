#!/usr/bin/env python3
"""A targeted refresh (LIFECYCLE v2 Part 3): carry the previous version, re-check only the focus.

    python3 focus.py carry [--input $VQ_WORK/input.json] [--previous DIR]   # P2 of a focus run
    python3 focus.py check                                                  # before finalize

A first message with `focus` ({actions: [...], feedback: "..."}) asks for the named targets
(`tool:<id>` for one site tool: the console's "Re-check" of a tool needing attention,
CURRENT RULES 21; `page:<id>` / `listing:<id>` for a page-map entry) of the previous version
to be re-checked after the business's feedback, and everything else to be reused as it was. The previous bundle is mounted read-only at
`/mnt/session/uploads/previous/` (the control plane uploads its files there). The run's
session budget is low (the control plane's): no inventory, no questions, no knowledge work.

`carry` (after `probe.py --p1-only`, which marks P1) runs P2 of a focus run and marks it:

1. reads robots.txt of every origin (one plain GET each, counted) and saves it where
   pages.py and the test kit read it;
2. copies the previous version's files into the outputs, byte for byte, except the run's
   own logs and packaging (`checks/phase-log.jsonl`, `checks/pages.jsonl`,
   `checks/rate-limit.json`, `bundle.tar.gz`, `bundle.sha256`, an older `checks/focus.json`): adapter.json, discovery.json, the
   knowledge, facts.jsonl, questions.json, report.md, settings.json and the
   checks the previous run left (adapter-test.json with its rows and request proofs,
   action-results.json, facts.json);
3. writes manifest.json for this run (the previous one with this run's id, status partial;
   one from the bundle when the previous version has none);
4. writes `checks/focus.json`: the focus, the previous version, the previous adapter.json's
   sha256, every carried file's sha256 and the files the previous version did not have (not
   carried).

Then `phase.py start P6` (P3-P5 are marked skipped in a focus run): fix only the focused
parts of adapter.json, re-run the test kit, write report.md and finalize. Every carried proof
row stands while its key is its target's current key (the test kit's result_cache.py), so
the kit re-runs exactly what the fixes changed, and the focused targets with `--only`;
validate_bundle.py refuses a changed carried knowledge file (`focus_run_scope`).

`check` prints, without loading any page, the focus and what is carried.

Exit codes: 0 done, 2 usage or input error (no focus, no previous version, an action the
previous adapter does not declare), 3 the page counters refused a robots.txt read (no
phase open, or finalized).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any, Final
from urllib.parse import urlsplit

sys.dont_write_bytecode = True  # no __pycache__ in the skill dir (ant apply uploads it)
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import page_budget  # noqa: E402  (sibling module, stdlib only)
import phase  # noqa: E402  (sibling script)


def _kit_common() -> Any:
    """The test kit's kit_common (the one definition of declared commands and the
    outside-the-focus digest finalize.py checks)."""
    places = [HERE.parent.parent / "site-test-kit" / "scripts"]
    if skills := os.environ.get("VQ_SKILLS"):
        places.insert(0, Path(skills) / "site-test-kit" / "scripts")
    for place in places:
        if (place / "kit_common.py").is_file():
            if str(place) not in sys.path:
                sys.path.insert(0, str(place))
            import kit_common  # pyright: ignore[reportMissingImports]

            return kit_common  # pyright: ignore[reportUnknownVariableType]
    raise SystemExit("focus.py: the test kit's scripts/kit_common.py is not next to the playbook")


#: Where the previous bundle is: the sandbox mounts it here; the study kit fetches it
#: into $VQ_PREVIOUS (fetch_previous.py), which wins when set.
SANDBOX_PREVIOUS: Final = Path("/mnt/session/uploads/previous")
DEFAULT_PREVIOUS: Final = Path(os.environ.get("VQ_PREVIOUS") or SANDBOX_PREVIOUS)
DEFAULT_WORK: Final = Path.home() / "vq-work"
#: Never carried: this run's own logs and packaging.
NOT_CARRIED: Final = frozenset(
    {
        "checks/phase-log.jsonl",
        "checks/phase-log.rejected.jsonl",
        "checks/pages.jsonl",
        "checks/rate-limit.json",
        "checks/focus.json",
        "bundle.tar.gz",
        "bundle.sha256",
    }
)
#: What a focus run needs from the previous version; one that is missing is named in
#: checks/focus.json and the report (the bundle then finalizes partial where a check needs it).
NEEDED: Final = (
    "adapter.json",
    "discovery.json",
    "facts.jsonl",
    "questions.json",
    "knowledge/L1.md",
    "manifest.json",
    "report.md",
    "checks/adapter-test.json",
    "checks/facts.json",
)


#: What probe.Client says when the page counters refused a request (no phase, finalized).
REFUSED: Final = "skipped:"


class FocusError(Exception):
    """The focus run cannot start (the message says why)."""


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def previous_files(previous: Path) -> list[str]:
    """The previous version's regular files (relative, sorted), never a link."""
    out: list[str] = []
    for p in sorted(previous.rglob("*")):
        if p.is_symlink() or not p.is_file():
            continue
        rel = p.relative_to(previous).as_posix()
        if rel not in NOT_CARRIED and "__pycache__" not in rel:
            out.append(rel)
    return out


def manifest_for_run(
    previous: Any, data: dict[str, Any], outputs: Path, platform_hint: str | None
) -> dict[str, Any]:
    """This run's manifest: the previous one (its conflicts and site kept) with this run's
    id, status partial and placeholder checks; built from the input when there is none."""
    from sitekit import limits
    from sitekit.validate import validate_json, validate_model

    skipped = {"status": "skipped", "passed": 0, "failed": 0, "notes": "not reached"}
    if isinstance(previous, dict):
        doc: dict[str, Any] = dict(previous)  # pyright: ignore[reportUnknownArgumentType]
    else:
        l1 = outputs / "knowledge" / "L1.md"
        first = l1.read_text(encoding="utf-8").splitlines()[0] if l1.is_file() else ""
        name = first.lstrip("# ").split(" — ")[0].strip() or str(data.get("site_id"))
        doc = {
            "schema_version": limits.SCHEMA_VERSION,
            "site": {"site_id": data.get("site_id"), "origins": data.get("origins"), "name": name},
            "platform": platform_hint or "custom",
            "conflicts": [],
            "network": {"blocked_hosts": [], "user_agent": limits.DISCOVERY_USER_AGENT},
        }
    doc.pop("reader_override_robots", None)  # finalize.py writes the input's grant, exactly
    doc.update(
        {
            "run_id": data.get("run_id"),
            "status": "partial",
            "compiled_at": phase.now_iso(),
            "checks": {
                k: dict(skipped) for k in ("validate", "lint", "facts", "adapter", "coverage")
            },
            "coverage": {
                "questions": 0,
                "l1_or_live_pct": 0,
                "one_lookup_pct": 0,
                "unanswered": [],
            },
            "cost": {"list_cost_cents": None},
        }
    )
    if validate_json("manifest", doc) or validate_model("manifest", doc):
        doc["platform"] = "custom"  # a platform name the contract does not know
    problems = validate_json("manifest", doc) or validate_model("manifest", doc)
    if problems:
        raise FocusError(f"the previous manifest.json cannot be carried: {problems[0][:200]}")
    return doc


def read_robots(data: dict[str, Any], outputs: Path, work: Path) -> list[str]:
    """One plain GET of robots.txt per origin, counted, saved for pages.py and the test kit
    (probe.py's own client and rules). Returns what went wrong, per origin."""
    import probe  # sibling; needs sitekit

    from sitekit import limits

    problems: list[str] = []
    origins = [str(o) for o in data.get("origins") or []]
    client = probe.Client(
        limits.DISCOVERY_USER_AGENT, counter=probe.phase_counter(outputs, "fetch")
    )
    probe_dir = work / "probe"
    probe.write_robots_grant(work, probe.robots_grant(data.get("reader_override_robots"))[0])
    for origin in origins:
        host = urlsplit(origin).hostname or ""
        resp = client.request(origin.rstrip("/") + "/robots.txt", headers={"Accept": "text/plain"})
        if resp.error and resp.error.startswith("skipped:"):
            problems.append(f"{origin}: {resp.error}")
            continue
        if not probe.save_robots(probe_dir, host, resp):
            problems.append(f"{origin}: robots.txt did not answer ({resp.status}); not read")
    return problems


def carry(data: dict[str, Any], previous: Path, outputs: Path, work: Path) -> dict[str, Any]:
    """P2 of a focus run (see the module docstring); returns checks/focus.json."""
    kc = _kit_common()
    focus = page_budget.focus_from_input(data)
    if focus is None:
        raise FocusError(
            "the first message has no `focus` {actions, feedback}: not a targeted refresh"
        )
    actions = [str(a) for a in focus["actions"]]  # pyright: ignore[reportGeneralTypeIssues,reportUnknownVariableType,reportUnknownArgumentType]
    if not (previous / "adapter.json").is_file():
        raise FocusError(
            f"no previous version at {previous} (adapter.json): a targeted refresh needs one"
        )
    adapter: Any = _json(previous / "adapter.json")
    # An action, or a site tool as `tool:<id>` (the console's Re-check of one tool).
    declared = kc.declared_targets(adapter)
    unknown = [a for a in actions if a not in declared]
    if unknown:
        raise FocusError(
            f"the previous adapter.json does not declare {', '.join(unknown)}"
            f" (it declares {', '.join(declared)}): a targeted refresh redoes declared"
            " tool:<id> site tools and page:<id> / listing:<id> page-map entries"
        )
    outputs.mkdir(parents=True, exist_ok=True)
    phase.mark(outputs, "P2", "start")
    try:
        robots_problems = read_robots(data, outputs, work)
        if any(REFUSED in p for p in robots_problems):
            raise FocusError("; ".join(robots_problems))
        files = previous_files(previous)
        carried: dict[str, str] = {}
        for rel in files:
            target = outputs / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(previous / rel, target)
            carried[rel] = _sha(target)
        missing = [rel for rel in NEEDED if rel not in carried]
        discovery: Any = _json(outputs / "discovery.json")
        platform = discovery.get("platform") if isinstance(discovery, dict) else None  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
        manifest = manifest_for_run(_json(previous / "manifest.json"), data, outputs,
                                    platform if isinstance(platform, str) else None)  # fmt: skip
        (outputs / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                                               encoding="utf-8")  # fmt: skip
        record = {
            "schema_version": "1",
            "previous_version": data.get("previous_version"),
            "focus": {"actions": actions, "feedback": focus["feedback"]},
            "carried_from": str(previous),
            "previous_adapter_sha256": _sha(previous / "adapter.json"),
            "carried_files": carried,
            "missing_files": missing,
            "robots": robots_problems,
            "at": phase.now_iso(),
        }
        path = outputs / kc.FOCUS_FILE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return record
    finally:
        phase.mark(outputs, "P2", "end")


def check(outputs: Path) -> list[str]:
    """A focus run's focus and what it carried."""
    kc = _kit_common()
    record = kc.focus_record(outputs)
    if record is None:
        return [f"not a targeted refresh: no {kc.FOCUS_FILE} (focus.py carry writes it)"]
    focus = kc.focus_actions(record)
    adapter: Any = _json(outputs / "adapter.json")
    declared = kc.declared_targets(adapter)
    carried = [a for a in declared if a not in focus]
    lines = [
        f"focus: {', '.join(focus)}; carried: {', '.join(carried) or 'none'}",
        "a carried row stands while its key is its target's current key: run_adapter_checks.mjs"
        f" re-runs every other target, and `--only {','.join(focus)}` the focused ones",
    ]
    missing: Any = record.get("missing_files") or []
    if missing:
        lines.append(f"not carried (the previous version did not have them): {', '.join(missing)}")
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="focus.py", description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("command", choices=("carry", "check"))
    parser.add_argument(
        "--input", help="the first message, saved as JSON (default $VQ_WORK/input.json)"
    )
    parser.add_argument("--previous", help=f"the previous bundle (default {DEFAULT_PREVIOUS})")
    parser.add_argument(
        "--outputs", help="bundle dir (default $VQ_OUTPUTS or /mnt/session/outputs)"
    )
    parser.add_argument("--work", help="scratch dir (default $VQ_WORK or ~/vq-work)")
    args = parser.parse_args(argv)
    outputs = phase.outputs_dir(args.outputs)
    if args.command == "check":
        print("\n".join(check(outputs)))
        return 0
    work = Path(args.work or os.environ.get("VQ_WORK") or DEFAULT_WORK)
    source = Path(args.input) if args.input else work / "input.json"
    data = _json(source)
    if not isinstance(data, dict):
        print(f"focus.py: cannot read the first message at {source}", file=sys.stderr)
        return 2
    try:
        record = carry(
            data, Path(args.previous) if args.previous else DEFAULT_PREVIOUS, outputs, work
        )  # pyright: ignore[reportUnknownArgumentType]
    except (FocusError, phase.PhaseError) as exc:
        print(f"focus.py: {exc}", file=sys.stderr)
        return 3 if REFUSED in str(exc) else 2
    print(
        f"FOCUS: re-check {', '.join(record['focus']['actions'])} of version {record['previous_version']}"
    )
    print(f"carried {len(record['carried_files'])} files from {record['carried_from']}")
    if record["missing_files"]:
        print(
            f"not carried (the previous version did not have them): {', '.join(record['missing_files'])}"
        )
    for problem in record["robots"]:
        print(f"robots: {problem}")
    print("Next: phase.py start P6 (P3-P5 are skipped), fix only the focused targets, test kit"
          " --only <the focus>, then a plain run, report, finalize.py")  # fmt: skip
    return 0


if __name__ == "__main__":
    sys.exit(main())
