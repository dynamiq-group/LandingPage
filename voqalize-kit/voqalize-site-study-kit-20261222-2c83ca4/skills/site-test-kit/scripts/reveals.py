#!/usr/bin/env python3
"""P7: prove the reveal move once per kind and structure, never per control.

    python3 reveals.py plan  [BUNDLE]                        -> checks/reveal-plan.json
    node    prove_reveals.mjs [BUNDLE]                       -> checks/reveal-proofs.json
    python3 reveals.py apply [BUNDLE] [--rca KIND=FILE ...]  -> adapter.json, checks/held-reveals.json

A component the inventory recorded with a `reveal` (a tab set, a carousel, a section, an
info dialog: sitekit `ComponentReveal`) is opened on screen during a call by one generic
Stage move, `site.reveal`, never a site tool (owner decision 2026-11-11). Its components
fall into GROUPS, a group being the reveal's kind and the shape of its structure
(kit_common.reveal_signature). `plan` picks one sample per group (at most
REVEAL_GROUPS_PER_KIND_MAX groups of a kind), on a page that component was seen on
(`$VQ_WORK/components/<TYPE>.json`) or a sample of its page type, never a private, cart or
checkout page. `prove_reveals.mjs` runs the snippet's own `performReveal` (lib/reveal.js)
on each sample at desktop and phone width, in parallel and beside the adapter kit.

`apply` keeps `reveal` on every component of a group whose sample passed at both widths
and takes it off the rest. A group that FAILED is given up only with its confirmed root
cause (the #380 rule): `--rca KIND=FILE`, JSON {cause, evidence, workarounds: [{tried,
result}], decision}, the evidence quoted word for word from a failed run's `why` in
checks/reveal-proofs.json. Without one it names what failed, writes nothing and exits 1.
A group never tried (over the cap, no page to try it on), or one whose sample was drawn on
no page tried at either width (refused as not on this page now) or found only open already,
is taken off with that reason and needs no root cause: the move never failed.
What went is kept in checks/held-reveals.json for the report. finalize.py takes off any
reveal not proven, whatever ran before it.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from kit_common import (  # noqa: E402
    HELD_REVEALS_FILE,
    REVEAL_PLAN_FILE,
    REVEAL_PROOFS_FILE,
    bundle_arg,
    proven_reveal_signatures,
    read_json_or_none,
    require_sitekit,
    reveal_plan,
    reveal_rca_problems,
    strip_unproven_reveals,
    write_json,
)


def _seen_on(work: Path) -> dict[tuple[str, str], list[str]]:
    """Where the inventory saw each component: (page type, component id) -> page URLs."""
    out: dict[tuple[str, str], list[str]] = {}
    for path in sorted((work / "components").glob("*.json")):
        doc = read_json_or_none(path)
        if not isinstance(doc, dict) or "components" not in doc:
            continue
        pt = str(doc.get("page_type"))  # pyright: ignore[reportUnknownMemberType,reportUnknownArgumentType]
        for e in doc.get("components") or []:  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
            cid = str((e.get("component") or {}).get("id"))  # pyright: ignore[reportUnknownMemberType,reportUnknownArgumentType]
            out[(pt, cid)] = [str(u) for u in e.get("seen_on") or []]  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
    return out


def _absolute(urls: list[str], origin: str) -> list[str]:
    return [u if "://" in u else origin.rstrip("/") + "/" + u.lstrip("/") for u in urls]


def plan(bundle: Path, work: Path) -> int:
    adapter = read_json_or_none(bundle / "adapter.json")
    if not isinstance(adapter, dict):
        print("reveals: no adapter.json", file=sys.stderr)
        return 2
    origin = str((adapter.get("site") or {}).get("origins", [""])[0])  # pyright: ignore[reportUnknownMemberType,reportUnknownArgumentType]
    discovery: Any = read_json_or_none(bundle / "discovery.json") or {}
    types: Any = (discovery.get("page_inventory") or {}).get("types") or {}
    samples = {str(k): _absolute(list(v), origin) for k, v in types.items()}
    seen = {k: _absolute(v, origin) for k, v in _seen_on(work).items()}
    out = reveal_plan(adapter, samples, seen)
    write_json(bundle / REVEAL_PLAN_FILE, out)
    print(
        f"reveals: {len(out['proofs'])} sample(s) to prove"
        + (f", {len(out['skipped'])} group(s) not tried" if out["skipped"] else "")
        + f" -> {REVEAL_PLAN_FILE}"
    )
    return 0


def _rcas(pairs: list[str]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for pair in pairs:
        kind, _, path = pair.partition("=")
        out[kind] = json.loads(Path(path).read_text(encoding="utf-8"))
    return out


def apply(bundle: Path, rca_pairs: list[str]) -> int:
    path = bundle / "adapter.json"
    adapter = read_json_or_none(path)
    proofs: Any = read_json_or_none(bundle / REVEAL_PROOFS_FILE) or {}
    plan_doc: Any = read_json_or_none(bundle / REVEAL_PLAN_FILE) or {}
    if not isinstance(adapter, dict):
        print("reveals: no adapter.json", file=sys.stderr)
        return 2
    proven = proven_reveal_signatures(bundle)
    tried = [p for p in proofs.get("proofs") or [] if str(p.get("signature")) not in proven]
    # A failure of the move, as against a sample drawn on no page tried (`absent`) or found
    # open already (`pointed_only`): only a failure asks for a root cause.
    failed = [
        p
        for p in tried
        if any(not r.get("ok") and not r.get("absent") for r in p.get("runs") or [])
    ]
    unseen = [p for p in tried if p not in failed]
    rcas = _rcas(rca_pairs)
    problems: list[str] = []
    for kind in sorted({str(p.get("kind")) for p in failed}):
        if kind not in rcas:
            whys = sorted(
                {
                    str(r.get("why"))
                    for p in failed
                    if p.get("kind") == kind
                    for r in p["runs"]
                    if not r.get("ok")
                }
            )
            problems.append(
                f"the {kind} reveal failed ({'; '.join(whys)[:300]}): confirm its root cause, then --rca {kind}=FILE"
            )
            continue
        problems += [f"{kind}: {m}" for m in reveal_rca_problems(bundle, kind, rcas[kind])]
    if problems:
        print("reveals: nothing written:\n  " + "\n  ".join(problems), file=sys.stderr)
        return 1
    new, gone = strip_unproven_reveals(adapter, proven)
    held: list[dict[str, Any]] = [
        {
            "kind": p.get("kind"),
            "signature": p.get("signature"),
            "members": p.get("members"),
            "why": "failed",
            "rca": rcas.get(str(p.get("kind"))),
        }
        for p in failed
    ]
    held += [
        {
            "kind": g.get("kind"),
            "signature": g.get("signature"),
            "members": g.get("members"),
            "why": g.get("why"),
        }
        for g in plan_doc.get("skipped") or []
    ]
    held += [
        {
            "kind": p.get("kind"),
            "signature": p.get("signature"),
            "members": p.get("members"),
            "why": "not drawn, or open already, on every page tried",
        }
        for p in unseen
    ]
    if gone:
        write_json(path, new)
    write_json(bundle / HELD_REVEALS_FILE, {"held": held})
    kept = sum(
        1
        for pt in new.get("page_types") or []
        for c in pt.get("components") or []
        if c.get("reveal")
    )
    print(f"reveals: {kept} component(s) offered, {len(gone)} not offered")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan", help="one sample per reveal group -> checks/reveal-plan.json")
    bundle_arg(p)
    p.add_argument(
        "--work", type=Path, default=Path(os.environ.get("VQ_WORK") or Path.home() / "vq-work")
    )
    a = sub.add_parser("apply", help="keep proven reveals, take off the rest")
    bundle_arg(a)
    a.add_argument("--rca", action="append", default=[], metavar="KIND=FILE")
    args = parser.parse_args(argv)
    require_sitekit()
    if args.cmd == "plan":
        return plan(args.bundle, args.work)
    return apply(args.bundle, args.rca)


if __name__ == "__main__":
    raise SystemExit(main())
