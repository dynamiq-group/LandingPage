"""Upload the finished bundle to the self study's upload URL.

    python3 upload.py --target start.json --bundle "$VQ_OUTPUTS/bundle.tar.gz"
    python3 upload.py --url URL --header 'x-goog-if-generation-match: 0' ... --bundle FILE

`--target` is start_self_study's or get_self_study's answer saved as JSON: its `upload`
names the `url`, the `method` (PUT), every header the URL was signed with, and
`max_bytes`. The URL takes one upload only: a second PUT to it fails, and a refused
upload gets a new URL from get_self_study. The bundle's SHA-256 is checked against
`bundle.sha256` beside it when there is one, and printed: submit_self_study takes it.
Standard library only. Exit 0 when the upload landed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

TIMEOUT_S = 300.0


def load_target(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    upload = data.get("upload") if isinstance(data, dict) else None
    if not isinstance(upload, dict) or not upload.get("url"):
        raise ValueError(f"{path} has no upload target (save start_self_study's answer)")
    return upload


def expected_sha(bundle: Path) -> str | None:
    """The hash in ``bundle.sha256`` beside the bundle (``<hex>`` or ``<hex>  name``)."""
    sha_file = bundle.with_name("bundle.sha256")
    if not sha_file.is_file():
        return None
    text = sha_file.read_text(encoding="ascii", errors="replace").strip()
    return text.split()[0].lower() if text else None


def upload(url: str, headers: dict[str, str], data: bytes, method: str = "PUT") -> int:
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:
            return response.status
    except urllib.error.HTTPError as exc:
        return exc.code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="upload.py", description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--target", help="start_self_study's or get_self_study's answer (JSON)")
    parser.add_argument("--url", help="the upload URL (instead of --target)")
    parser.add_argument("--header", action="append", default=[], help="'Name: value' (repeat)")
    parser.add_argument("--bundle", required=True, help="bundle.tar.gz")
    args = parser.parse_args(argv)
    try:
        if args.target:
            target = load_target(Path(args.target))
        elif args.url:
            pairs = [h.split(":", 1) for h in args.header]
            target = {"url": args.url, "headers": {k.strip(): v.strip() for k, v in pairs}}
        else:
            raise ValueError("give --target or --url")
        bundle = Path(args.bundle)
        data = bundle.read_bytes()
    except (OSError, ValueError) as exc:
        print(f"upload: {exc}", file=sys.stderr)
        return 2
    sha = hashlib.sha256(data).hexdigest()
    expected = expected_sha(bundle)
    if expected is not None and expected != sha:
        print(f"upload: {bundle} is not the bundle bundle.sha256 names; run finalize.py again",
              file=sys.stderr)  # fmt: skip
        return 2
    max_bytes = int(target.get("max_bytes") or 0)
    if max_bytes and len(data) > max_bytes:
        print(f"upload: {len(data)} bytes is over the {max_bytes} the URL takes", file=sys.stderr)
        return 2
    status = upload(
        str(target["url"]),
        dict(target.get("headers") or {}),
        data,
        str(target.get("method") or "PUT"),
    )
    if status == 412:
        print("upload: this URL already took its one upload; get a new one from get_self_study",
              file=sys.stderr)  # fmt: skip
        return 1
    if not 200 <= status < 300:
        print(f"upload: the storage answered {status}", file=sys.stderr)
        return 1
    print(json.dumps({"uploaded": True, "bytes": len(data), "bundle_sha256": sha}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
