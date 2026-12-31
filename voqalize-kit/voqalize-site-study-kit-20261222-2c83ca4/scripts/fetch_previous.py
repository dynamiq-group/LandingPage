"""A refresh's previous version: download its files from start_self_study's signed links.

    python3 fetch_previous.py --from start.json --to "$VQ_PREVIOUS"

`start.json` is start_self_study's answer. Its `previous` is `{version, files: [{path,
url}]}` on a refresh (null on an initial study: nothing to fetch). Each file is written
at `<to>/<path>`, where the managed sandbox mounts the same files at
/mnt/session/uploads/previous. A path that would leave `<to>` is refused, and so is any
file over the bundle's limit. Standard library only. Exit 0 when every file landed.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path, PurePosixPath
from typing import Any

#: The most one file may hold (a whole bundle is at most 50 MB).
MAX_FILE_BYTES = 50 * 1024 * 1024
TIMEOUT_S = 60.0


def safe_target(root: Path, rel: str) -> Path:
    """``root/rel`` for a plain relative path; ``ValueError`` for anything else."""
    pure = PurePosixPath(rel)
    if pure.is_absolute() or not pure.parts or any(p in ("", ".", "..") for p in pure.parts):
        raise ValueError(f"refused path {rel!r}")
    if "\\" in rel:
        raise ValueError(f"refused path {rel!r}")
    return root.joinpath(*pure.parts)


def fetch(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=TIMEOUT_S) as response:
        data = response.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES:
        raise ValueError("file is over 50 MB")
    return data


def fetch_previous(start: dict[str, Any], to: Path) -> list[str]:
    previous = start.get("previous")
    if not previous:
        return []
    written: list[str] = []
    for item in previous.get("files") or []:
        path, url = str(item["path"]), str(item["url"])
        target = safe_target(to, path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(fetch(url))
        written.append(path)
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="fetch_previous.py", description=(__doc__ or "").split("\n")[0]
    )
    parser.add_argument("--from", dest="start", required=True, help="start_self_study's answer")
    parser.add_argument("--to", required=True, help="the directory ($VQ_PREVIOUS)")
    args = parser.parse_args(argv)
    try:
        start = json.loads(Path(args.start).read_text(encoding="utf-8"))
        written = fetch_previous(start, Path(args.to))
    except (OSError, ValueError, KeyError, urllib.error.URLError) as exc:
        print(f"fetch_previous: {exc}", file=sys.stderr)
        return 1
    if not written:
        print("fetch_previous: no previous version (an initial study)")
    else:
        version = start["previous"]["version"]
        print(f"fetch_previous: {len(written)} files of version {version} in {args.to}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
