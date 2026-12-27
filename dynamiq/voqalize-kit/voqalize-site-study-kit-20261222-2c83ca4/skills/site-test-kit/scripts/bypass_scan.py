"""The bypass scan: site pages loaded OUTSIDE the playbook's wrappers (the run's one stop).

Every site page goes through the wrappers (pages.py, probe.py, check_facts.py,
run_adapter_checks.mjs, settings_pick.py measure, focus.py carry): robots.txt, the private
and refused checks, the pacing and the load log. A command or a script the session wrote
that loads the site any other way (curl, wget, urllib, requests, fetch(), its own
Playwright) skips them. This module says whether one does, from the text alone:

- `command_bypass(command, hosts)`: why a shell command loads the site outside the
  wrappers (what is left once every wrapper call is cut out: `without_wrappers`), or None;
- `file_bypass(content, hosts)`: why a script file can (page-loading code that names the
  site, or that loads targets it does not show), or None (`site_free` code is harmless:
  a browser self-test, a package-index check);
- `scan_files(paths, hosts)`: the files among `paths` that do, with the reason.

The eval's guard (eval/eval_analysis.py PageGuard) stops an eval run on it, from the
session's commands; finalize.py warns from it over the session's script files. Nothing
stops a production run on it yet: that gate is the runner's (it is to run `command_bypass`
over the session's commands), an open dependency. Standard library only.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Iterator, Sequence
from pathlib import Path
from typing import Final
from urllib.parse import urlsplit


def join_path(directory: str, name: str) -> str:
    return directory.rstrip("/") + "/" + name.removeprefix("./")


#: The scripts that log their own pages (phase.py load; their output says how many).
#: settings_pick.py measure renders through pages.py's loader (its lines and tags); focus.py
#: carry reads robots.txt through probe.py's counted client (its P2 end mark has the count).
PAGE_WRAPPERS = (
    "pages.py",
    "probe.py",
    "check_facts.py",
    "run_adapter_checks.mjs",
    "settings_pick.py",
    "focus.py",
)

FETCH_TOOL = re.compile(r"\bcurl\b|\bwget\b|urllib|\brequests\.|\bhttpx\b|\bfetch\(")
RENDER_TOOL = re.compile(r"playwright|puppeteer|chromium\.launch|\.goto\(")
#: Code that can load a page by itself, with or without a host name in it (urllib.parse
#: alone cannot): what a script file or `-c` code must not contain to be harmless.
LOADS_PAGES = re.compile(
    r"\bcurl\b|\bwget\b|urlopen|urllib\.request\.(?:urlopen|Request|build_opener)"
    r"|\bimport\s+urllib\.request\b|urllib3|\brequests\.(?:get|post|head|Session|request)\b"
    r"|\bimport\s+requests\b|\bhttpx\b|http\.client|aiohttp|\bfetch\(|XMLHttpRequest"
    r"|sync_playwright|async_playwright|chromium\.launch|\.goto\(|new_page\(|newPage\("
    r"|from\s+['\"]playwright|require\(['\"]playwright|puppeteer\.launch|\bhttps?\.get\("
)
#: A URL or scheme a load call may name (the site's hosts are checked separately).
ANY_URL = re.compile(r"^(?:[a-z][a-z0-9+.-]*://|data:|about:|blob:)", re.I)
#: A call that loads what its first argument names: Playwright's goto, urllib's urlopen,
#: fetch, requests / httpx / Node's http(s).get. The argument is either a quoted literal
#: (group ``lit``) or anything else (a variable, an f-string: not known).
LOAD_CALL = re.compile(
    r"""(?:\.goto|\burlopen|\bfetch|\b(?:requests|httpx)\.(?:get|post|head|request)"""
    r"""|\bhttps?\.get|\burllib\.request\.Request)\(\s*"""
    r"""(?:(?P<q>['"])(?P<lit>[^'"\n]*)(?P=q)\s*[,)]|(?P<other>))"""
)
FETCH_CLI = re.compile(r"\b(?:curl|wget)\b(?P<args>[^\n;&|]*)")
#: Page-loading code left once every load call above is accounted for: a session object, a
#: client, a raw socket library or a navigation by click cannot be told apart from a site load.
UNKNOWN_LOADS = re.compile(
    r"\brequests\.\w|\bhttpx\.\w|aiohttp|urllib3|http\.client|XMLHttpRequest|\bhttps?\.request\("
    r"|\.goto\(|\burlopen\(|\bfetch\("
)
#: Code that can navigate to a target it does not show, after inline content or any load:
#: script in the page, a click or key press, a meta refresh, a location / href write, a new
#: window, or a URL from the environment or the command line.
HIDDEN_NAV = re.compile(
    r"\.evaluate(?:_handle)?\(|\.evaluateHandle\(|\.add_?[iI]nit_?[sS]cript\(|\.click\("
    r"|\.dblclick\(|\.press\(|\.tap\(|\.dispatch_?[eE]vent\(|http-equiv|\blocation\b"
    r"|\bhref\s*=|window\.open|wait_for_url|waitForURL|expect_navigation|waitForNavigation"
    r"|process\.env|process\.argv|os\.environ|os\.getenv|sys\.argv"
)
#: Hosts that are tooling, never a site under test: the package indexes and browser
#: download hosts a setup check may reach. Any other host may be the site's own (a CDN, a
#: platform twin, a bare IP) and counts.
TOOLING_HOSTS = (
    "pypi.org", "files.pythonhosted.org", "registry.npmjs.org", "registry.yarnpkg.com",
    "cdn.playwright.dev", "playwright.azureedge.net", "playwright.download.prss.microsoft.com",
    "nodejs.org", "github.com", "objects.githubusercontent.com", "deb.debian.org",
    "security.debian.org", "archive.ubuntu.com", "security.ubuntu.com",
)  # fmt: skip
LOOPBACK = ("localhost", "127.0.0.1", "::1", "[::1]")
#: curl / wget switches that follow redirects (wget does by default).
FOLLOWS = re.compile(r"^(?:-[a-zA-Z]*L[a-zA-Z]*|--location(?:-trusted)?)$")
#: A browser self-test: inline content instead of a page (Playwright, Puppeteer).
INLINE_CONTENT = re.compile(r"\.(?:set_content|setContent)\(")
LAUNCH_ONLY = re.compile(r"\.launch\(|\bexecutable_?[pP]ath\b")
MAKES_PAGE = re.compile(r"\bnew_?[pP]age\(|\.goto\(|\.route\(|\bconnect_over_cdp|connectOverCDP")
IMPORT_LINE = re.compile(r"^\s*(?:import|from)\s+[\w.]+(?:\s+import\s+[\w., ()*]+)?\s*$", re.M)


def non_site_target(target: str) -> bool:
    """A literal load target that is never the site: ``data:``, ``about:``, ``blob:``,
    loopback, or a tooling host (TOOLING_HOSTS or a subdomain of one)."""
    lowered = target.lower()
    if lowered.startswith(("data:", "about:", "blob:")):
        return True
    try:
        host = (urlsplit(lowered).hostname or "").rstrip(".")
    except ValueError:
        return False
    return host in LOOPBACK or tooling_host(lowered)


def tooling_host(url: str) -> bool:
    """Whether `url` is on a tooling host (TOOLING_HOSTS or a subdomain of one)."""
    try:
        host = (urlsplit(url.lower()).hostname or "").rstrip(".")
    except ValueError:
        return False
    return any(host == h or host.endswith("." + h) for h in TOOLING_HOSTS)


def site_free(code: str, hosts: Iterable[str]) -> bool:
    """Whether `code` (a command or a script the session wrote, with no wrapper call in it)
    can only load pages that are not the site's: every load call names a literal URL and
    each is ``data:``, ``about:``, ``blob:``, ``localhost`` / ``127.0.0.1`` or a tooling host
    (TOOLING_HOSTS: package indexes, browser downloads), as in a browser self-test with
    ``set_content`` or a ``curl -sI https://pypi.org`` reachability check. Any other host
    (a bare IP, a CDN, a platform twin) may be the site's and counts; so does a curl / wget
    that follows redirects to one, a load whose target the code does not show (a variable,
    a URL file, a session object, the environment or argv), and a navigation by script,
    click, key press, meta refresh or location write. Code that shows no URL, renders no
    inline content and makes a page (it may read a URL list) is not site-free; a launch-only
    check (Chromium started or its path printed, no page) loads none."""
    hosts = [h.lower() for h in hosts]
    if HIDDEN_NAV.search(IMPORT_LINE.sub(" ", code)):
        return False
    targets: list[str] = []
    rest = code
    for m in FETCH_CLI.finditer(code):
        args = [a.strip("'\"") for a in m.group("args").split()]
        urls = [a for a in args if ANY_URL.match(a)]
        listed = any(a in ("-i", "-K", "--config") or a.startswith("--input-file") for a in args)
        if not urls or listed or any(a.startswith(("$", "@")) for a in args):
            return False  # `curl "$u"`, `curl -K list`, `wget -i urls.txt`
        follows = m.group(0).lstrip().startswith("wget") or any(FOLLOWS.match(a) for a in args)
        if follows and not all(tooling_host(u) for u in urls):
            return False  # a redirect may land on the site
        targets += urls
        rest = rest.replace(m.group(0), " ")
    for m in LOAD_CALL.finditer(code):
        literal = m.group("lit")
        if literal is None or not ANY_URL.match(literal):
            return False  # page.goto(url), fetch(`${base}/x`), a relative path
        targets.append(literal)
        rest = rest.replace(m.group(0), " ")
    if UNKNOWN_LOADS.search(IMPORT_LINE.sub(" ", rest)):
        return False
    for target in targets:
        lowered = target.lower()
        if any(h in lowered for h in hosts) or not non_site_target(target):
            return False
    # Positive evidence only: the URLs it loads are shown, or it is a browser self-test that
    # renders inline content. Code that only imports a loader (or launches Chromium for a
    # list it reads) may still load the site.
    if targets or INLINE_CONTENT.search(code):
        return True
    # A launch-only self-test: Chromium started (or its path printed), no page ever made.
    return bool(LAUNCH_ONLY.search(code)) and not MAKES_PAGE.search(code)


#: Running a script or inline code: `python3 x.py`, `python3 -c`, `node x.mjs`, `bash x.sh`.
RUNS_CODE = re.compile(r"\b(?:python3?|node|bash|sh|deno|bun)\s+(?:-[A-Za-z]+\s+)*(\S+)")

#: The arguments of one script call, up to the end of that command: never past a `;`, `&`,
#: `|` or newline, a ` #` comment, or into a `$(...)` / backtick substitution (that code
#: runs on its own and is looked at as such).
ARGS = r"""(?:[^\n;&|#`$]|\$(?!\()|(?<=\S)#)*"""
#: Running a counting wrapper (not reading it, not asking for its --help): its path (group
#: ``path``), its name (``name``), then its arguments (``args``). Whether that path is the
#: kit's own script is PageGuard.is_kit_script's call.
WRAPPER_RUN = re.compile(
    r"""\b(?:python[\d.]*|node)\s+(?:-[A-Za-z]+\s+)*["']?(?P<path>[^\s"';|&]*?"""
    r"""(?P<name>""" + "|".join(re.escape(w) for w in PAGE_WRAPPERS) + r"""))["']?"""
    r"""(?![ \t]+(?:-h|--help)\b)(?P<args>""" + ARGS + ")"
)
#: Running a wrapper or a playbook script (phase.py, finalize.py, ...): what the page
#: estimate for commands outside the wrappers leaves out, when it is the kit's own script.
SCRIPT_RUN = re.compile(
    r"""\b(?:python[\d.]*|node)\s+(?:-[A-Za-z]+\s+)*["']?(?P<path>[^\s"';|&]*?"""
    r"""(?P<name>(?:pages|probe|check_facts|phase|finalize|coverage|validate_bundle"""
    r"""|lint_adapter|settings_pick|focus)\.py|run_adapter_checks\.mjs))["']?(?P<args>"""
    + ARGS
    + ")"
)
#: The kit's script directories: a literal absolute path to a wrapper must be in one.
KIT_SCRIPT_DIR = re.compile(r"/site-(?:discovery-playbook|test-kit)/scripts/[^/]+$")
CD = re.compile(r"""\bcd\s+["']?([^\s"';&|)]+)""")

#: Says whether a wrapper / script call (a WRAPPER_RUN or SCRIPT_RUN match in the command)
#: runs the kit's own script, not a file of the same name the session made.
KitCheck = Callable[[str, "re.Match[str]"], bool]


def literal_kit_path(command: str, m: re.Match[str]) -> bool:
    """What the command alone shows: a literal absolute path (given, or a bare name after a
    literal `cd` in the same command) outside the kit's script dirs is not the kit's."""
    path = m.group("path").removeprefix("./")
    if "/" not in path:
        cds = list(CD.finditer(command, 0, m.start()))
        if cds and not cds[-1].group(1).startswith(("$", "~")):
            path = join_path(cds[-1].group(1), path)
    return not (path.startswith("/") and not KIT_SCRIPT_DIR.search(path))


#: Shell or inline-code loops, and the bounds they state (`seq 1 300`, `{1..300}`, `range(300)`).
LOOP = re.compile(r"\bfor\b[^\n;]*\b(?:in|do)\b|\bwhile\b|\bxargs\b|\.map\(|\bforEach\(")
SEQ = re.compile(r"\bseq\s+(?:(\d+)\s+)?(?:(\d+)\s+)?(\d+)\b")
BRACE_RANGE = re.compile(r"\{(\d+)\.\.(\d+)(?:\.\.(\d+))?\}")
RANGE_CALL = re.compile(r"\brange\(\s*(\d+)\s*(?:,\s*(\d+)\s*)?(?:,\s*(\d+)\s*)?\)")
#: A C-style loop in JS or shell: `for (let i = 0; i < 500; i++)`, `for ((i=1; i<=300; i++))`.
C_FOR = re.compile(
    r"\bfor\s*\(\(?\s*(?:let|var|const)?\s*\w+\s*=\s*(\d+)\s*;\s*\w+\s*(<=?)\s*(\d+)\s*;"
)


def loop_factor(command: str) -> int | None:
    """How many times a command's loop runs: 1 with no loop, the largest bound a loop
    states (`seq`, `{a..b}`, `range()`), None for a loop whose length the command does not
    show (a URL file, a sitemap, a variable)."""
    bounds: list[int] = []
    for m in SEQ.finditer(command):
        nums = [int(x) for x in m.groups() if x is not None]
        first, last = (1, nums[0]) if len(nums) == 1 else (nums[0], nums[-1])
        step = nums[1] if len(nums) == 3 else 1
        bounds.append(max((last - first) // max(step, 1) + 1, 0))
    for m in BRACE_RANGE.finditer(command):
        a, b, step = int(m.group(1)), int(m.group(2)), int(m.group(3) or 1)
        bounds.append(abs(b - a) // max(step, 1) + 1)
    for m in C_FOR.finditer(command):
        first, last = int(m.group(1)), int(m.group(3))
        bounds.append(max(last - first + (m.group(2) == "<="), 0))
    for m in RANGE_CALL.finditer(command):
        nums = [int(x) for x in m.groups() if x is not None]
        first, last = (0, nums[0]) if len(nums) == 1 else (nums[0], nums[1])
        step = nums[2] if len(nums) == 3 else 1
        bounds.append(max((last - first + step - 1) // max(step, 1), 0))
    if bounds:
        return max(max(bounds), 1)
    return None if LOOP.search(command) else 1


def site_hosts(origins: Iterable[str]) -> list[str]:
    """Bare host names (no ``www.``) the guard looks for in commands."""
    out: list[str] = []
    for origin in origins:
        host = re.sub(r"^[a-z]+://", "", origin.strip().lower()).split("/")[0].split(":")[0]
        host = host.removeprefix("www.")
        if host and host not in out:
            out.append(host)
    return out


def without_wrappers(command: str, is_kit: KitCheck = literal_kit_path) -> str:
    """`command` with every run of a counting wrapper or playbook script of the kit cut out
    (the call and its arguments only, never a comment after it or a `$(...)` in it): what
    is left is all that can load pages outside the wrappers (a loop around ``pages.py`` is
    the wrapper's own count, never multiplied by the loop's bound). A script of the same
    name that is not the kit's (``is_kit``) stays in."""
    out: list[str] = []
    last = 0
    for m in SCRIPT_RUN.finditer(command):
        if is_kit(command, m):
            out.append(command[last : m.start()])
            out.append(" ")
            last = m.end()
    out.append(command[last:])
    return "".join(out)


def command_bypass(
    command: str, hosts: Sequence[str], is_kit: KitCheck = literal_kit_path
) -> str | None:
    """Why `command` loads the site outside the wrappers, or None: once every wrapper call
    is cut out, what is left names one of `hosts` and runs a page-loading tool (curl, wget,
    urllib, requests, fetch(), Playwright), or runs page-loading code whose targets are
    not all shown to be other hosts (`site_free`)."""
    rest = without_wrappers(command, is_kit)
    runs = bool(RUNS_CODE.search(rest) or re.search(r"\bcurl\b|\bwget\b", rest))
    if not runs:
        return None
    lowered = rest.lower()
    if any(h in lowered for h in hosts) and (FETCH_TOOL.search(rest) or RENDER_TOOL.search(rest)):
        return "loads the site outside the wrappers: " + " ".join(rest.split())[:160]
    if LOADS_PAGES.search(rest) and not site_free(rest, hosts):
        return (
            "runs page-loading code whose targets it does not show: " + " ".join(rest.split())[:160]
        )
    return None


def file_bypass(content: str, hosts: Sequence[str]) -> str | None:
    """Why a script file can load the site outside the wrappers, or None."""
    if not LOADS_PAGES.search(content):
        return None
    if any(h in content.lower() for h in hosts):
        return "page-loading code that names the site"
    if not site_free(content, hosts):
        return "page-loading code whose targets it does not show"
    return None


#: The script files a session writes (scanned by `scan_files`).
SCRIPT_SUFFIXES: Final = frozenset({".py", ".js", ".mjs", ".cjs", ".ts", ".sh"})
#: Bigger files are not scripts the agent wrote by hand.
SCRIPT_MAX_BYTES: Final = 1_000_000


def script_files(roots: Iterable[Path], skip: Iterable[Path] = ()) -> Iterator[Path]:
    """Script files under `roots` (recursively), outside every `skip` directory."""
    skipped = [s.resolve() for s in skip]
    for root in roots:
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*")):
            if path.suffix not in SCRIPT_SUFFIXES or not path.is_file():
                continue
            real = path.resolve()
            if any(real.is_relative_to(s) for s in skipped):
                continue
            if "node_modules" in real.parts or path.stat().st_size > SCRIPT_MAX_BYTES:
                continue
            yield path


def scan_files(paths: Iterable[Path], hosts: Sequence[str]) -> list[tuple[Path, str]]:
    """(file, why) for each file in `paths` that can load the site outside the wrappers."""
    out: list[tuple[Path, str]] = []
    for path in paths:
        try:
            content = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if (why := file_bypass(content, hosts)) is not None:
            out.append((path, why))
    return out
