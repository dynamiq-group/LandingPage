#!/usr/bin/env python3
"""Wait for a script started in the background under nohup, within one bash call's limit.

    nohup sh -c 'python3 SCRIPT ARGS; echo "VQ_EXIT $?"' > LOG 2>&1 & echo $! > PIDFILE
    python3 wait_bg.py LOG [--pid-file PIDFILE] [--max-wait 240]

A sandbox bash call is killed after BASH_LIMIT_S (295 s), and probe.py's P1 can wait up to
10 minutes per origin for a site's rate limit (CURRENT RULES 20), so P1 runs in the
background (DECISIONS W4-C), and so does every test kit run (the test kit's SKILL.md has its
launch line: the kit writes its own output to LOG, then the marker). This polls
LOG every few seconds for the `VQ_EXIT <code>` line the `sh -c` wrapper writes when the
script ends, and returns well inside one bash call:

- the script ended: prints its output (the last OUTPUT_TAIL_LINES lines, the marker
  removed) and exits with the script's own exit code (probe.py: 0 probed, 3 blocked);
- still running after `--max-wait` seconds (at most MAX_WAIT_S, below the bash limit):
  prints `STILL RUNNING ...` and the last few lines, exits STILL_RUNNING (75); run the
  same command again;
- the process (`--pid-file`) is gone without a marker (killed): exits GONE (70).

Standard library only (it runs before and after setup.sh alike).
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Final

sys.dont_write_bytecode = True

#: A sandbox bash call's limit (seconds); one wait must end well before it.
BASH_LIMIT_S: Final = 295.0
#: The longest one wait_bg.py call waits (seconds): a margin under BASH_LIMIT_S for the
#: interpreter's start and the printing.
MAX_WAIT_S: Final = 270.0
DEFAULT_WAIT_S: Final = 240.0
POLL_EVERY_S: Final = 5.0
OUTPUT_TAIL_LINES: Final = 120
PROGRESS_TAIL_LINES: Final = 5
STILL_RUNNING: Final = 75  # EX_TEMPFAIL: run the same command again
GONE: Final = 70  # the background process ended without writing its exit code
MARKER: Final = re.compile(r"^VQ_EXIT (\d+)\s*$", re.M)


def _read(log: Path) -> str:
    try:
        return log.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _alive(pid_file: Path | None) -> bool:
    """False only when `pid_file` names a process that no longer exists."""
    if pid_file is None:
        return True
    try:
        pid = int(pid_file.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return True  # no usable pid: keep waiting on the marker
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _tail(text: str, n: int) -> str:
    return "\n".join(MARKER.sub("", text).rstrip().splitlines()[-n:])


def wait(
    log: Path,
    *,
    max_wait_s: float = DEFAULT_WAIT_S,
    every_s: float = POLL_EVERY_S,
    pid_file: Path | None = None,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
    emit: Callable[[str], None] = print,
) -> int:
    """Poll `log` for the exit marker for at most min(max_wait_s, MAX_WAIT_S) seconds."""
    budget = max(0.0, min(max_wait_s, MAX_WAIT_S))
    start = clock()
    while True:
        text = _read(log)
        if (m := MARKER.search(text)) is not None:
            emit(_tail(text, OUTPUT_TAIL_LINES))
            return int(m.group(1))
        if not _alive(pid_file):
            text = _read(log)  # it may have written the marker as it ended
            if (m := MARKER.search(text)) is not None:
                emit(_tail(text, OUTPUT_TAIL_LINES))
                return int(m.group(1))
            emit(_tail(text, OUTPUT_TAIL_LINES))
            emit(f"GONE: the background run ended without an exit code (killed?); see {log}")
            return GONE
        waited = clock() - start
        if waited >= budget:
            emit(
                f"STILL RUNNING after {waited:.0f} s (a site that asks us to slow down is"
                " waited for); run this same command again. Last lines:"
            )
            emit(_tail(text, PROGRESS_TAIL_LINES) or "(no output yet)")
            return STILL_RUNNING
        sleep(min(every_s, budget - waited))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="wait_bg.py", description=(__doc__ or "").split("\n")[0])
    parser.add_argument("log", type=Path, help="the background run's output file")
    parser.add_argument("--pid-file", type=Path, help="the file `echo $! >` wrote")
    parser.add_argument(
        "--max-wait",
        type=float,
        default=DEFAULT_WAIT_S,
        help=f"seconds to wait in this call (at most {MAX_WAIT_S:.0f})",
    )
    parser.add_argument("--every", type=float, default=POLL_EVERY_S, help="poll interval (s)")
    args = parser.parse_args(argv)
    return wait(args.log, max_wait_s=args.max_wait, every_s=args.every, pid_file=args.pid_file)


if __name__ == "__main__":
    sys.exit(main())
