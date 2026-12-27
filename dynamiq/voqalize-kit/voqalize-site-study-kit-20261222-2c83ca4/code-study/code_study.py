"""A code study's bundle: finish and check it (sitekit, no browser), then pack it.

    "$VQ_CODE_VENV/bin/python" code_study.py check --bundle DIR --start start.json [--repo REPO]
    python3 code_study.py pack --bundle DIR

`check` runs `sitekit.codebase finalize` (the manifest, `discovery.json`, `report.md` and
`knowledge/questions.md` when absent, and the lint, coverage and validate reports, all with
the codebase profile) and then `sitekit.codebase check` (validate, lint, `compile_pack`,
the tools that will be dropped and why, the usefulness gaps): exactly what the control
plane runs on the upload, with no network. A coverage check below its target is one
warning line from `sitekit.codebase check` (the version is stored as `partial` and still
publishes), never an error. It needs the venv
`setup_code.sh` made. With `--repo` (recommended) it then checks the adapter against the
site's repository (`repo_check.py`, standard library only): every `data_attr` value, `id`
and `test_id` must be in the source (errors), with warnings for one rendered in a loop or
twice on a page, an id built from a counter, and aria-labels or role names found neither in
the code nor in the default language's messages; it prints the files the repository has
changed, the `paths` for `submit_code_study`.

`pack` writes `bundle.tar.gz` and `bundle.sha256` (`<hex>  bundle.tar.gz`) beside the
bundle's files, in the test kit's `finalize.py` format: only bundle files (`BUNDLE_PATHS`;
anything else is named and left out), regular files only, sorted, mtime 0, owner 0. It
needs only the standard library. Upload with the kit's `scripts/upload.py`.

Exit 0 when the step passed; 1 when it found errors (each printed); 2 for bad arguments.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import re
import sys
import tarfile
from pathlib import Path
from typing import Final

TARBALL: Final = "bundle.tar.gz"
SHA_FILE: Final = "bundle.sha256"
#: The files a bundle may hold: the test kit's finalize.py BUNDLE_PATHS, the same list
#: (tests/test_code_study.py holds them equal).
BUNDLE_PATHS: Final = tuple(
    re.compile(p)
    for p in (
        r"(?:manifest|adapter|discovery|questions|settings|stage|brief)\.json",
        r"facts\.jsonl",
        r"report\.md",
        r"knowledge/[\w.-]+\.md",
        r"knowledge/l2/[\w.-]+\.(?:md|json)",
        r"checks/[\w.-]+\.(?:json|jsonl)",
        r"checks/screenshots/[\w.-]+\.(?:png|jpe?g|webp)",
    )
)
#: The control plane's caps (sitekit.limits BUNDLE_MAX_BYTES / BUNDLE_MAX_ENTRIES).
MAX_BYTES: Final = 50 * 1024 * 1024
MAX_ENTRIES: Final = 2000


class PackError(Exception):
    pass


def in_bundle(rel: str) -> bool:
    return any(p.fullmatch(rel) for p in BUNDLE_PATHS)


def bundle_files(bundle: Path) -> tuple[list[Path], list[str]]:
    """(the files packed, the paths left out as not bundle files)."""
    files: list[Path] = []
    left: list[str] = []
    for path in sorted(bundle.rglob("*")):
        rel = path.relative_to(bundle).as_posix()
        if rel in (TARBALL, SHA_FILE):
            continue
        if path.is_symlink():
            raise PackError(f"{rel} is a link; the bundle holds regular files only")
        if path.is_dir():
            continue
        if not path.is_file():
            raise PackError(f"{rel} is not a regular file")
        if not in_bundle(rel):
            left.append(rel)
            continue
        files.append(path)
    total = sum(p.stat().st_size for p in files)
    if total > MAX_BYTES or len(files) > MAX_ENTRIES:
        raise PackError(
            f"{len(files)} files, {total} bytes: over {MAX_ENTRIES} files or {MAX_BYTES} bytes"
        )
    return files, left


def tarball(bundle: Path, files: list[Path]) -> bytes:
    """The same bytes for the same tree, on any machine (finalize.py's format)."""
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for path in files:
            info = tarfile.TarInfo(path.relative_to(bundle).as_posix())
            data = path.read_bytes()
            info.size = len(data)
            info.mode = 0o644
            info.mtime = 0
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            tar.addfile(info, io.BytesIO(data))
    out = io.BytesIO()
    with gzip.GzipFile(fileobj=out, mode="wb", mtime=0, filename="") as gz:
        gz.write(raw.getvalue())
    return out.getvalue()


def pack(bundle: Path) -> str:
    """Write ``bundle.tar.gz`` and ``bundle.sha256`` in ``bundle``; the SHA-256."""
    if not (bundle / "manifest.json").is_file():
        raise PackError("no manifest.json: run `code_study.py check` first")
    files, left = bundle_files(bundle)
    if left:
        print("pack: left out (not a bundle file): " + ", ".join(left), file=sys.stderr)
    data = tarball(bundle, files)
    sha = hashlib.sha256(data).hexdigest()
    (bundle / TARBALL).write_bytes(data)
    (bundle / SHA_FILE).write_text(f"{sha}  {TARBALL}\n", encoding="ascii")
    return sha


def check(bundle: Path, start: Path, languages: list[str], repo: Path | None = None) -> int:
    try:
        from sitekit import codebase
    except ImportError:
        print(
            "check: sitekit is not installed here; run setup_code.sh and use its venv's python",
            file=sys.stderr,
        )
        return 2
    code = codebase.main(["finalize", str(bundle), "--start", str(start)])
    if code != 0:
        return code
    args = ["check", str(bundle)]
    for language in languages:
        args += ["--language", language]
    result = codebase.main(args)
    if repo is not None:
        sys.stdout.flush()
        sys.stderr.flush()
        result = max(result, repo_result(bundle, repo, languages))
    return result


def repo_result(bundle: Path, repo: Path, languages: list[str]) -> int:
    """``repo_check.py`` (beside this file) on ``bundle`` and ``repo``; printed."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import repo_check  # pyright: ignore[reportMissingImports]

    return int(repo_check.report(repo_check.check_repo(bundle, repo, languages)))  # pyright: ignore[reportUnknownMemberType, reportUnknownArgumentType]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="code_study.py", description=(__doc__ or "").split("\n")[0]
    )
    sub = parser.add_subparsers(dest="command", required=True)
    chk = sub.add_parser("check", help="finish and check the bundle (needs the setup venv)")
    chk.add_argument("--bundle", type=Path, required=True)
    chk.add_argument("--start", type=Path, required=True, help="start_code_study's answer")
    chk.add_argument("--language", action="append", default=[], help="a site language")
    chk.add_argument(
        "--repo", type=Path, help="the site's repository: check the adapter against its source"
    )
    pk = sub.add_parser("pack", help="write bundle.tar.gz and bundle.sha256")
    pk.add_argument("--bundle", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "check":
        languages = list(args.language)
        if not languages:
            try:
                start = json.loads(args.start.read_text(encoding="utf-8"))
                languages = [str(x) for x in (start.get("bundle") or {}).get("languages") or ()]
            except (OSError, ValueError, AttributeError):
                languages = []
        if args.repo is not None and not args.repo.is_dir():
            print(f"check: --repo {args.repo} is not a folder", file=sys.stderr)
            return 2
        return check(args.bundle, args.start, languages, args.repo)
    try:
        sha = pack(args.bundle)
    except (PackError, OSError) as exc:
        print(f"pack: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"bundle": str(args.bundle / TARBALL), "bundle_sha256": sha}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
