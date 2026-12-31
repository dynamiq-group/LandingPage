"""Can this machine run a self study? Each check says in plain words what is missing.

    python3 preflight.py [--start start.json] [--work DIR] [--json] [--offline]

What a study needs (owner decision D8: any machine with these will do):

- a POSIX shell (bash). On Windows: WSL2, never native Windows.
- Python 3.12 or newer, with its `venv` module (setup.sh makes a venv with it).
- Node 18 or newer, with npm (the test kit's run_adapter_checks.mjs and its Playwright).
- A headless Chromium: setup.sh uses one already installed or downloads Playwright's;
  on Linux its system libraries must be there.
- Open internet: to the site's own origins, to our storage (the upload), and to the
  Python and Node package indexes setup.sh installs from.
- Disk: about 3 GB free for the browser, the venv and the study.

Exit code 0 when every required check passes, 1 when one does not. `--json` prints
`{"ok": bool, "checks": [{"name", "ok", "required", "detail", "fix"}]}`. Standard library
only, and runs on an older Python so it can say that Python is too old.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

PYTHON_MIN = (3, 12)
NODE_MIN = 18
DISK_MIN_BYTES = 3 * 1024**3
TIMEOUT_S = 10.0
#: What setup.sh installs from, besides the site and our storage.
PACKAGE_HOSTS = ("https://pypi.org/simple/pip/", "https://registry.npmjs.org/playwright")
#: Shared libraries headless Chromium needs on Linux (Playwright's list, in short).
CHROMIUM_LIBS = (
    "libnss3.so",
    "libnspr4.so",
    "libatk-1.0.so.0",
    "libatk-bridge-2.0.so.0",
    "libcups.so.2",
    "libdrm.so.2",
    "libxkbcommon.so.0",
    "libXcomposite.so.1",
    "libXdamage.so.1",
    "libXrandr.so.2",
    "libgbm.so.1",
    "libpango-1.0.so.0",
    "libcairo.so.2",
    "libasound.so.2",
)


@dataclass
class Check:
    name: str
    ok: bool
    detail: str
    fix: str = ""
    required: bool = True


def _run(cmd: list[str]) -> str | None:
    try:
        done = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return (done.stdout or done.stderr).strip() if done.returncode == 0 else None


def check_os() -> Check:
    system = platform.system()
    if system == "Windows":
        return Check(
            "operating system",
            False,
            "this is native Windows; the kit needs a Linux or macOS shell",
            "Install WSL2 (`wsl --install` in an administrator PowerShell), open the Ubuntu "
            "terminal it adds, and run the kit there.",
        )
    if "microsoft" in platform.release().lower():
        return Check("operating system", True, "Linux under WSL2")
    return Check("operating system", True, system)


def check_shell() -> Check:
    bash = shutil.which("bash")
    if bash is None:
        return Check("shell", False, "bash is not on PATH", "Install bash.")
    return Check("shell", True, bash)


def _python_version(exe: str) -> tuple[int, int] | None:
    out = _run([exe, "-c", "import sys; print('%d.%d' % sys.version_info[:2])"])
    if not out:
        return None
    major, minor = out.split(".")[:2]
    return int(major), int(minor)


def find_python() -> str | None:
    """The first Python >= 3.12, looked for as setup.sh looks for it."""
    names = [os.environ.get("VQ_PY", ""), "python3.14", "python3.13", "python3.12", "python3"]
    names += [f"{d}/python3.{m}" for d in ("/usr/bin", "/usr/local/bin") for m in (14, 13, 12)]
    for name in names:
        exe = shutil.which(name) if name else None
        found = _python_version(exe) if exe else None
        if exe and found is not None and found >= PYTHON_MIN:
            return exe
    return None


def check_python() -> tuple[Check, Check]:
    exe = find_python()
    if exe is None:
        here = f"{sys.version_info[0]}.{sys.version_info[1]}"
        return (
            Check(
                "python",
                False,
                f"no Python 3.12 or newer found (this one is {here})",
                "Install Python 3.12 or newer (macOS: `brew install python@3.12`; Debian or "
                "Ubuntu: `sudo apt install python3.12 python3.12-venv`), or set VQ_PY to it.",
            ),
            Check("python venv", False, "no Python 3.12 to check", "Install Python first."),
        )
    venv = _run([exe, "-c", "import venv, ensurepip; print('ok')"])
    return (
        Check("python", True, exe),
        Check(
            "python venv",
            venv == "ok",
            "the venv module works" if venv == "ok" else f"{exe} cannot make a venv",
            ""
            if venv == "ok"
            else "Install the venv module (Debian or Ubuntu: `sudo apt install python3.12-venv`).",
        ),
    )


def check_node() -> Check:
    node, npm = shutil.which("node"), shutil.which("npm")
    if node is None or npm is None:
        missing = " and ".join(n for n, p in (("node", node), ("npm", npm)) if p is None)
        return Check(
            "node", False, f"{missing} not on PATH", "Install Node 18 or newer (with npm)."
        )
    out = _run([node, "--version"]) or ""
    found = re.match(r"v?(\d+)", out)
    major = int(found.group(1)) if found else 0
    if major < NODE_MIN:
        return Check(
            "node", False, f"Node {out or 'unknown'} is too old", "Install Node 18 or newer."
        )
    return Check("node", True, f"Node {out}")


def check_chromium() -> Check:
    """On Linux, the system libraries headless Chromium loads (setup.sh downloads the
    browser itself when none is installed)."""
    if platform.system() != "Linux":
        return Check("chromium", True, "setup.sh installs Playwright's Chromium")
    listing = _run(["ldconfig", "-p"]) or _run(["/sbin/ldconfig", "-p"])
    if listing is None:
        return Check(
            "chromium",
            True,
            "could not list the system libraries (no ldconfig); setup.sh's browser check "
            "will say if Chromium cannot start",
            required=False,
        )
    missing = [lib for lib in CHROMIUM_LIBS if lib not in listing]
    if missing:
        return Check(
            "chromium",
            False,
            "headless Chromium needs system libraries that are missing: " + ", ".join(missing),
            "Install them: `sudo npx playwright install-deps chromium` (Debian or Ubuntu), or "
            "your distribution's packages for them.",
        )
    return Check("chromium", True, "its system libraries are installed")


def _reach(url: str) -> str | None:
    """None when ``url`` answers at all (any HTTP status), else why not."""
    request = urllib.request.Request(url, method="GET", headers={"User-Agent": "voqalize-kit"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_S):
            return None
    except urllib.error.HTTPError:
        return None  # it answered
    except (urllib.error.URLError, OSError, ValueError) as exc:
        reason = getattr(exc, "reason", exc)
        return str(reason)


def _hosts(start: dict[str, Any] | None) -> list[tuple[str, str]]:
    targets: list[tuple[str, str]] = []
    if start:
        for origin in start.get("origins") or []:
            targets.append(("the website", f"{str(origin).rstrip('/')}/robots.txt"))
        upload = (start.get("upload") or {}).get("url")
        if upload:
            parts = urlsplit(str(upload))
            targets.append(("our storage (the upload)", f"{parts.scheme}://{parts.netloc}/"))
    targets += [("the package index", url) for url in PACKAGE_HOSTS]
    return targets


def check_internet(start: dict[str, Any] | None) -> list[Check]:
    checks: list[Check] = []
    for what, url in _hosts(start):
        why = _reach(url)
        host = urlsplit(url).netloc
        checks.append(
            Check(
                f"internet: {host}",
                why is None,
                f"{what} answers" if why is None else f"{what} ({host}) cannot be reached: {why}",
                ""
                if why is None
                else f"Check the network, a proxy (HTTPS_PROXY) or a firewall that blocks {host}.",
            )
        )
    return checks


def check_disk(work: Path) -> Check:
    target = work if work.exists() else Path.home()
    free = shutil.disk_usage(target).free
    gb = free / 1024**3
    if free < DISK_MIN_BYTES:
        return Check(
            "disk",
            False,
            f"{gb:.1f} GB free at {target}; about 3 GB are needed",
            "Free some space, or run the study in a directory on a bigger disk.",
        )
    return Check("disk", True, f"{gb:.1f} GB free at {target}")


def run(start: dict[str, Any] | None, work: Path, *, offline: bool = False) -> list[Check]:
    os_check = check_os()
    if not os_check.ok:
        return [os_check]
    checks = [os_check, check_shell(), *check_python(), check_node(), check_chromium()]
    if not offline:
        checks += check_internet(start)
    checks.append(check_disk(work))
    return checks


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="preflight.py", description=(__doc__ or "").split("\n")[0]
    )
    parser.add_argument("--start", help="start_self_study's answer, saved as JSON")
    parser.add_argument("--work", default=".", help="where the study will run (disk check)")
    parser.add_argument("--json", action="store_true", help="print the checks as JSON")
    parser.add_argument("--offline", action="store_true", help="skip the internet checks")
    args = parser.parse_args(argv)
    start = None
    if args.start:
        try:
            start = json.loads(Path(args.start).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            print(f"preflight: cannot read {args.start}: {exc}", file=sys.stderr)
            return 2
    checks = run(start, Path(args.work), offline=args.offline)
    ok = all(c.ok for c in checks if c.required)
    if args.json:
        print(json.dumps({"ok": ok, "checks": [asdict(c) for c in checks]}, indent=2))
    else:
        for c in checks:
            print(f"{'ok  ' if c.ok else 'MISSING'} {c.name}: {c.detail}")
            if not c.ok and c.fix:
                print(f"        fix: {c.fix}")
        print("preflight: ready" if ok else "preflight: not ready; fix what is MISSING above")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
