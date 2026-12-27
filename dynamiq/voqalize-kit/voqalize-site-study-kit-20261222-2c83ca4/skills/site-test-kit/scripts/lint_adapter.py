"""P7 check 2: adapter.json against the adapter rules -> checks/lint.json.

    python lint_adapter.py [BUNDLE]             # default /mnt/session/outputs

Every rule is sitekit's (`sitekit.lint.lint_bundle`, the same lint the control
plane runs again when it stores the bundle): locator rules (§4.6.5: no class
selectors, no unjustified :nth-*, no XPath, no hashed ids or utility-class
tokens), locators and paths that reach refused targets (§4.6.8: payment,
checkout, account, secret inputs, COMMIT labels and paths), the visitor's own
pages (PRIVATE paths), cart tools only on a site with a cart and its cart page
(`cart_tool_without_cart`, `cart_tool_without_cart_page`), unsafe or non-JS regexes,
placeholders and `{vars}` that are never set.

One rule is added here, kit-side: report.md is held to the adapter
(`report_action_not_in_adapter`): every `### <tool>` subsection under `## How each
action is wired` names a site tool adapter.json declares (`tools[].id`), so the
report never describes a tool the bundle does not have.

The consent rule is sitekit's own (`refused_target`): a declared fillable field whose label
or option is worded as consent (any control kind: a dropdown, a radio group...) is an
error; such a control belongs in the form's `consent_checkboxes` as a FormConsent.

A blocked bundle has no adapter: the report is `skipped`. Exit 0 when there are
no errors (warnings are printed and kept in the report), 1 otherwise.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

# The skill directory is uploaded as is: never leave __pycache__ in it.
sys.dont_write_bytecode = True

from kit_common import bundle_arg, require_sitekit, write_text  # noqa: E402

require_sitekit()

from sitekit.lint import (  # noqa: E402
    RULES,
    LintIssue,
    LintReport,
    build_report,
    lint_bundle,
    render_report,
)

REPORT_RULE = "report_action_not_in_adapter"
#: Kit-side rules on top of sitekit's RULES.
KIT_RULES = (REPORT_RULE,)
_ACTIONS_SECTION = re.compile(r"^##\s+How each action is wired\s*$", re.M | re.I)
_SUBHEADING = re.compile(r"^###\s+`?([a-z][a-z0-9_]*)`?(?=[\s(:,-]|$)", re.M)


def report_issues(report_md: str, adapter: Any) -> list[LintIssue]:
    """Each `### <name>` under report.md's `## How each action is wired` is a site tool
    adapter.json declares (`tools[].id`)."""
    head = _ACTIONS_SECTION.search(report_md)
    if head is None or not isinstance(adapter, dict):
        return []
    rest = report_md[head.end() :]
    end = re.search(r"^##\s", rest, re.M)
    section = rest[: end.start()] if end else rest
    tools: Any = adapter.get("tools")  # pyright: ignore[reportUnknownMemberType]
    declared = {
        str(t.get("id"))  # pyright: ignore[reportUnknownMemberType, reportUnknownArgumentType]
        for t in (tools if isinstance(tools, list) else [])  # pyright: ignore[reportUnknownVariableType]
        if isinstance(t, dict)
    }
    issues: list[LintIssue] = []
    for m in _SUBHEADING.finditer(section):
        name = m.group(1)
        if name in declared:
            continue
        issues.append(
            LintIssue(
                code=REPORT_RULE,
                severity="error",
                path=f"report.md#{name}",
                message=(
                    f"report.md describes an action '{name}' under 'How each action is wired'"
                    " that adapter.json does not declare (tools: "
                    + (", ".join(sorted(declared)) or "none")
                    + "). Add it to adapter.json and test it, or move it to"
                    " '### Not wired, and why'"
                ),
            )
        )
    return issues


def lint(bundle: Path) -> LintReport:
    """sitekit's lint, plus the kit-side rule (report vs adapter)."""
    report = lint_bundle(bundle)
    adapter_path = bundle / "adapter.json"
    if report.status == "skipped" or not adapter_path.is_file():
        return report
    if any(i.code in ("adapter_missing", "schema") for i in report.errors) and report.passed == 0:
        return report  # the document did not parse: sitekit's report stands
    try:
        adapter: Any = json.loads(adapter_path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return report
    report_path = bundle / "report.md"
    try:
        report_md = report_path.read_text(encoding="utf-8") if report_path.is_file() else ""
    except OSError:
        report_md = ""
    return build_report(
        [
            *report.errors,
            *report.warnings,
            *report_issues(report_md, adapter),
        ],
        rules_run=len(RULES) + len(KIT_RULES),
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    bundle_arg(parser)
    args = parser.parse_args(argv)
    bundle: Path = args.bundle
    if not bundle.is_dir():
        print(f"lint: {bundle} is not a directory", file=sys.stderr)
        return 1
    report = lint(bundle)
    write_text(bundle / "checks" / "lint.json", render_report(report))
    for issue in [*report.errors, *report.warnings]:
        print(f"{issue.severity}: {issue.code} at {issue.path}: {issue.message}", file=sys.stderr)
    print(f"lint {report.status}: {len(report.errors)} errors, {len(report.warnings)} warnings")
    return 1 if report.errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
