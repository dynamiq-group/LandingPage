"""A code study's bundle against the site's repository: does every element the adapter
finds by a name of the code (a `data_attr` mark, an `id`, a `test_id`) exist in the
source, once?

    python3 repo_check.py --bundle DIR --repo REPO [--start start.json]

The bundle check (`code_study.py check`) sees only the bundle, so a typo between the
adapter and the markup, a mark the agent forgot to add, or a mark rendered twice ships
silently (the PostHog and Hack Club trials, 2026-12-16). This reads the repository the
bundle was written from, with no network and the standard library only:

- **errors**: a `data_attr` value, `id` or `test_id` the adapter uses that the source
  never writes (not as the attribute, quoted or not, not as a Markdown `{#id}` anchor or
  a Pug/Haml `tag#id`, not as a quoted value anywhere), and an id built from a counter
  or an index (owner D3: never);
- **warnings** (best effort): a value written inside a `.map(` / `{{#each}}` / `{% for %}`
  loop, or in a component a page file renders more than once, or written more than once
  in one file (it must be unique on its page); an id built from data (say where the
  values come from: a list a person typed is fine, owner D3); a value that only appears
  quoted elsewhere (check the code passes it through to the attribute); an aria-label or
  role name found neither in the code nor in the default language's message files;
  source files too large to read, by name;
- **notes**: an id found as a hand-typed value rendered into `id={...}` in the same file
  (owner D3: allowed, like a typed id), an aria-label or role name resolved from the default language's
  translation file (`t("applyNow")` -> `messages/en.json`: counts as written in the code
  on a one-language site, owner D1), and the files the repository has changed (the
  `paths` to pass to `submit_code_study`).

It reads the files git tracks plus the untracked ones git does not ignore (so
`node_modules` and build output stay out), or, outside git, walks the tree skipping the
usual dependency and build folders. Exit 0 with no errors, 1 with errors, 2 for bad
arguments.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

#: The file types the source of a website is written in (markup, components,
#: templates, content, data and message catalogues).
SOURCE_SUFFIXES: Final = frozenset(
    {
        ".astro",
        ".cjs",
        ".cshtml",
        ".ejs",
        ".erb",
        ".ftl",
        ".go",
        ".handlebars",
        ".hbs",
        ".htm",
        ".html",
        ".j2",
        ".jinja",
        ".js",
        ".json",
        ".jsx",
        ".liquid",
        ".md",
        ".mdx",
        ".mjs",
        ".mts",
        ".njk",
        ".php",
        ".po",
        ".pug",
        ".jade",
        ".haml",
        ".slim",
        ".py",
        ".razor",
        ".rb",
        ".rs",
        ".svelte",
        ".tmpl",
        ".toml",
        ".ts",
        ".tsx",
        ".twig",
        ".vue",
        ".yaml",
        ".yml",
    }
)
#: Folders never read when the repository is not a git checkout.
SKIP_DIRS: Final = frozenset(
    {
        ".git",
        ".next",
        ".nuxt",
        ".output",
        ".svelte-kit",
        ".turbo",
        ".vercel",
        ".cache",
        "node_modules",
        "bower_components",
        "vendor",
        "dist",
        "build",
        "out",
        "coverage",
        "target",
        "__pycache__",
    }
)
#: Lock files and other generated files: never markup.
SKIP_NAMES: Final = frozenset(
    {"package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock", "Cargo.lock", "poetry.lock"}
)
FILE_MAX_BYTES: Final = 1_500_000
#: The attributes `test_id` finds (the snippet's executor/locate.ts).
TEST_ID_ATTRS: Final = ("data-testid", "data-test", "data-qa")
#: Code files that can render a component (`<Name ...>`).
COMPONENT_SUFFIXES: Final = frozenset(
    {".js", ".jsx", ".ts", ".tsx", ".mdx", ".vue", ".svelte", ".astro"}
)
MESSAGE_SUFFIXES: Final = frozenset({".json", ".ftl", ".yml", ".yaml", ".po"})
#: Files whose words a page renders as written: components and templates (not
#: prose, data or message catalogues).
MARKUP_SUFFIXES: Final = COMPONENT_SUFFIXES | frozenset(
    {
        ".cshtml",
        ".ejs",
        ".erb",
        ".handlebars",
        ".hbs",
        ".htm",
        ".html",
        ".j2",
        ".jinja",
        ".liquid",
        ".njk",
        ".php",
        ".pug",
        ".jade",
        ".haml",
        ".slim",
        ".razor",
        ".tmpl",
        ".twig",
    }
)

#: The literal text after a template literal's last placeholder: `${x}-open`.
_TEMPLATE_TAIL: Final = re.compile(r"\$\{[^}`]*\}([^`$\n]{1,80})`")
#: (opener, closer or None for a bracketed call, how the warning names it).
_LOOP_OPENERS: Final = (
    (re.compile(r"\.(?:map|forEach|flatMap)\s*\("), None, ""),
    (re.compile(r"\{\{~?\s*#each\b"), re.compile(r"\{\{~?\s*/each\b"), "an {{#each}} block"),
    (re.compile(r"\{%-?\s*for\b"), re.compile(r"\{%-?\s*endfor\b"), "a {% for %} block"),
    (re.compile(r"(?<!\{)\{#each\b"), re.compile(r"(?<!\{)\{/each\}"), "an {#each} block"),
    (re.compile(r"@foreach\b"), re.compile(r"@endforeach\b"), "an @foreach block"),
)
#: A component defined at the top level of its file (not a local such as
#: ``const Icon = item.icon`` inside another component).
_COMPONENT_DEF: Final = re.compile(
    r"^(?:export\s+(?:default\s+)?)?(?:async\s+)?"
    r"(?:function\s+([A-Z]\w*)\s*[(<]|(?:const|let|var)\s+([A-Z]\w*)\s*(?::[^=\n]{0,200})?=)",
    re.M,
)
_COUNTER: Final = re.compile(
    r"^\s*(?:i|j|k|n|idx|index|key|count|counter|\w*[Ii]ndex|\w*[Ii]dx)\s*(?:\+\s*\d+)?\s*$"
)
_LOCALE_DIR: Final = re.compile(r"^[a-z]{2,3}(?:[-_][A-Za-z0-9]{2,8})?$")


@dataclass
class RepoFiles:
    """The repository's source files, as text, by path relative to its root."""

    root: Path
    texts: dict[str, str]
    git: bool
    #: Source files over ``FILE_MAX_BYTES``, not read (named in a warning).
    skipped: list[str] = field(default_factory=lambda: list[str]())
    _quoted: dict[str, list[str]] = field(default_factory=lambda: dict[str, list[str]]())
    _tails: set[str] | None = None

    def holding(self, value: str) -> list[str]:
        """The files whose text holds ``value`` anywhere, sorted."""
        return sorted(rel for rel, text in self.texts.items() if value in text)

    def quoted_in(self, value: str) -> list[str]:
        """The files that write ``value`` as a whole quoted string (``"v"``, ``'v'``
        or a backtick string), sorted. Searched for that value only, so an apostrophe
        elsewhere on the line never shifts the quotes."""
        if value not in self._quoted:
            pattern = re.compile(rf"""(["'`]){re.escape(value)}\1""")
            self._quoted[value] = [
                rel for rel in self.holding(value) if pattern.search(self.texts[rel])
            ]
        return self._quoted[value]

    def tails(self) -> set[str]:
        if self._tails is None:
            self._tails = {
                m.group(1) for text in self.texts.values() for m in _TEMPLATE_TAIL.finditer(text)
            }
        return self._tails


def _git(repo: Path, *args: str) -> list[str] | None:
    try:
        out = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True,
            text=True,
            check=True,
            timeout=60,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    return [line for line in out.splitlines() if line]


def _walk(repo: Path) -> Iterator[str]:
    for dirpath, dirnames, filenames in os.walk(repo):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            yield (Path(dirpath) / name).relative_to(repo).as_posix()


def _wanted(rel: str) -> bool:
    path = Path(rel)
    if (
        path.name in SKIP_NAMES
        or ".min." in path.name
        or path.suffix.lower() not in SOURCE_SUFFIXES
    ):
        return False
    return not any(part in ("node_modules",) for part in path.parts)


def read_repo(repo: Path) -> RepoFiles:
    """The source files of ``repo``: git's tracked and not-ignored untracked files, or
    a walk that skips ``SKIP_DIRS``."""
    listed = _git(repo, "ls-files", "--cached", "--others", "--exclude-standard")
    git = listed is not None
    names = listed if listed is not None else list(_walk(repo))
    texts: dict[str, str] = {}
    skipped: list[str] = []
    for rel in names:
        if not _wanted(rel):
            continue
        path = repo / rel
        try:
            if not path.is_file():
                continue
            if path.stat().st_size > FILE_MAX_BYTES:
                skipped.append(rel)
                continue
            texts[rel] = path.read_bytes().decode("utf-8", errors="replace")
        except OSError:
            continue
    return RepoFiles(root=repo, texts=texts, git=git, skipped=sorted(skipped))


# ─── What the adapter finds by a name of the code ─────────────────────────────


@dataclass(frozen=True)
class Use:
    """One strategy of one locator: ``kind`` is ``data_attr``, ``id``, ``test_id``,
    ``aria_label`` or ``role``; ``name`` the data attribute's name; ``where`` its
    JSON path in adapter.json."""

    kind: str
    value: str
    where: str
    name: str = ""


def adapter_uses(adapter: Any, path: str = "$") -> Iterator[Use]:
    """Every data_attr, id, test_id, aria_label and role strategy in ``adapter``."""
    if isinstance(adapter, dict):
        for key, item in adapter.items():  # pyright: ignore[reportUnknownVariableType]
            here = f"{path}.{key}"
            if key == "any_of" and isinstance(item, list):
                for i, strategy in enumerate(item):  # pyright: ignore[reportUnknownVariableType, reportUnknownArgumentType]
                    yield from _strategy(strategy, f"{here}[{i}]")
            else:
                yield from adapter_uses(item, here)
    elif isinstance(adapter, list):
        for i, item in enumerate(adapter):  # pyright: ignore[reportUnknownVariableType, reportUnknownArgumentType]
            yield from adapter_uses(item, f"{path}[{i}]")


def _strategy(strategy: Any, where: str) -> Iterator[Use]:
    if not isinstance(strategy, dict):
        return
    s: dict[str, Any] = strategy  # pyright: ignore[reportUnknownVariableType]
    if isinstance(attr := s.get("data_attr"), dict):
        a: dict[str, Any] = attr  # pyright: ignore[reportUnknownVariableType]
        yield Use("data_attr", str(a.get("value") or ""), where, str(a.get("name") or ""))
    elif isinstance(s.get("id"), str):
        yield Use("id", s["id"], where)
    elif isinstance(s.get("test_id"), str):
        yield Use("test_id", s["test_id"], where)
    elif isinstance(s.get("aria_label"), str):
        yield Use("aria_label", s["aria_label"], where)
    elif isinstance(s.get("role"), str) and isinstance(s.get("name"), str):
        yield Use("role", s["name"], where, s["role"])


# ─── The checks ───────────────────────────────────────────────────────────────


@dataclass
class Result:
    errors: list[str] = field(default_factory=lambda: list[str]())
    warnings: list[str] = field(default_factory=lambda: list[str]())
    notes: list[str] = field(default_factory=lambda: list[str]())
    paths: list[str] = field(default_factory=lambda: list[str]())


#: Templates that write an id as ``tag#id`` (Pug, Haml, Slim).
SHORTHAND_SUFFIXES: Final = frozenset({".pug", ".jade", ".haml", ".slim"})


def _attr_pattern(attrs: tuple[str, ...], value: str, *, kind: str = "") -> re.Pattern[str]:
    """The attribute set to ``value``: quoted (``id="v"``, ``id={'v'}``, ``id: "v"``)
    or unquoted (``id=v``); for an id also a Markdown heading anchor (``{#v}``)."""
    names = "|".join(re.escape(a) for a in attrs)
    v = re.escape(value)
    alternatives = [
        rf"""(?<![\w-])(?:{names})\s*[=:]\s*\{{?\s*(["'`]){v}\1""",
        rf"""(?<![\w-])(?:{names})\s*=\s*{v}(?=[\s/>]|$)""",
    ]
    if kind == "id":
        alternatives.append(rf"\{{:?\s*#{v}\s*\}}")
    return re.compile("|".join(alternatives), re.M)


def _shorthand_pattern(value: str) -> re.Pattern[str]:
    """``section#team`` or ``#team`` at a line's start (Pug, Haml, Slim)."""
    return re.compile(rf"(?:^|[\s(])[\w.-]*#{re.escape(value)}(?![\w-])", re.M)


def _line(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def _closes_after(text: str, start: int, pos: int) -> bool:
    """Whether the bracket opened at ``text[start]`` closes before ``pos``."""
    depth = 0
    i = start
    while i < pos:
        c = text[i]
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
            if depth == 0:
                return True
        i += 1
    return False


def in_loop(text: str, pos: int, window: int = 6000) -> str | None:
    """The loop ``pos`` sits in, best effort: an unclosed ``.map(`` / ``.forEach(``
    call, or an open ``{{#each}}`` / ``{% for %}`` / ``{#each}`` / ``@foreach`` block
    before it (within ``window`` characters)."""
    lo = max(0, pos - window)
    head = text[lo:pos]
    for opener, closer, name in _LOOP_OPENERS:
        if closer is None:
            for m in opener.finditer(head):
                paren = lo + m.end() - 1
                if not _closes_after(text, paren, pos):
                    return m.group(0).replace(" ", "").rstrip("(")
        elif len(opener.findall(head)) > len(closer.findall(head)):
            return name
    return None


def enclosing_component(rel: str, text: str, pos: int) -> str | None:
    """The capitalised component (function or const) ``pos`` is written in."""
    if Path(rel).suffix.lower() not in COMPONENT_SUFFIXES:
        return None
    best: str | None = None
    for m in _COMPONENT_DEF.finditer(text, 0, pos):
        best = m.group(1) or m.group(2)
    if best is None:
        stem = Path(rel).stem
        if stem == "index":
            stem = Path(rel).parent.name
        return stem if stem[:1].isupper() else None
    return best


def renders_more_than_once(
    files: RepoFiles, component: str, cache: dict[str, str | None]
) -> str | None:
    """A file that renders ``<component`` twice or more, or inside a loop, best
    effort: only files that define or import the name count."""
    if component in cache:
        return cache[component]
    tag = re.compile(rf"<{re.escape(component)}(?=[\s/>])")
    named = re.compile(rf"\b{re.escape(component)}\b")
    found: str | None = None
    for rel, text in files.texts.items():
        if Path(rel).suffix.lower() not in COMPONENT_SUFFIXES or f"<{component}" not in text:
            continue
        hits = list(tag.finditer(text))
        if not hits:
            continue
        if not (re.search(rf"import[^;]*{named.pattern}", text) or _defines(text, component)):
            continue
        if len(hits) > 1:
            found = f"{rel} renders <{component}> {len(hits)} times"
            break
        if (loop := in_loop(text, hits[0].start())) is not None:
            found = f"{rel} renders <{component}> inside {loop}"
            break
    cache[component] = found
    return found


def _defines(text: str, component: str) -> bool:
    return any((m.group(1) or m.group(2)) == component for m in _COMPONENT_DEF.finditer(text))


def _repeat_warnings(
    files: RepoFiles, use: Use, hits: list[tuple[str, int]], cache: dict[str, str | None]
) -> list[str]:
    out: list[str] = []
    label = _label(use)
    per_file: dict[str, int] = {}
    for rel, _ in hits:
        per_file[rel] = per_file.get(rel, 0) + 1
    for rel, count in per_file.items():
        if count > 1:
            out.append(
                f"{label} is written {count} times in {rel}: it must be unique on its page "
                "(responsive copies of which only one shows are fine; else mark the wrapper)"
            )
    for rel, pos in hits:
        text = files.texts[rel]
        if (loop := in_loop(text, pos)) is not None:
            out.append(
                f"{label} at {rel}:{_line(text, pos)} is inside {loop}: every rendered item "
                "carries it (a locator must find one element)"
            )
            continue
        component = enclosing_component(rel, text, pos)
        if component and (twice := renders_more_than_once(files, component, cache)):
            out.append(
                f"{label} at {rel}:{_line(text, pos)} is in <{component}>, and {twice}: it "
                "may not be unique on that page"
            )
    return out


def _label(use: Use) -> str:
    if use.kind == "data_attr":
        return f'{use.name}="{use.value}"' if use.value else use.name
    if use.kind == "test_id":
        return f'test id "{use.value}"'
    return f'id "{use.value}"'


def _attrs(use: Use) -> tuple[str, ...]:
    if use.kind == "data_attr":
        return (use.name,)
    if use.kind == "test_id":
        return TEST_ID_ATTRS
    return ("id",)


def _through_constant(
    text: str, rel: str, attrs: tuple[str, ...], value: str
) -> list[tuple[str, int]]:
    """Where ``text`` sets one of ``attrs`` to a constant it assigns ``value`` to:
    ``const PANEL_ID = "panel"`` ... ``id={PANEL_ID}``."""
    out: list[tuple[str, int]] = []
    names = "|".join(re.escape(a) for a in attrs)
    for m in re.finditer(
        rf"""(?:const|let|var)\s+([A-Za-z_]\w*)\s*(?::[^=\n]*)?=\s*["'`]{re.escape(value)}["'`]""",
        text,
    ):
        use = re.compile(rf"(?<![\w-])(?:{names})\s*=\s*\{{\s*{re.escape(m.group(1))}\s*\}}")
        out += [(rel, u.start()) for u in use.finditer(text)]
    return out


def _built_id(files: RepoFiles, value: str) -> tuple[str, str, str] | None:
    """(file, expression, line) of an id template whose fixed start matches
    ``value``: `` id={`card-${i}`} ``, ``id="team-{{team.name}}"``."""
    for cut in range(len(value) - 1, 0, -1):
        if value[cut - 1] not in "-_":
            continue
        prefix = value[:cut]
        pattern = re.compile(
            rf"""(?<![\w-])id\s*=\s*\{{?\s*[`"']{re.escape(prefix)}(?:\$\{{([^}}`]*)\}}|\{{\{{\s*([^}}]*)\}}\}})"""
        )
        for rel, text in files.texts.items():
            if prefix not in text:
                continue
            if m := pattern.search(text):
                return rel, (m.group(1) or m.group(2) or "").strip(), str(_line(text, m.start()))
    return None


def check_code_name(
    files: RepoFiles, use: Use, result: Result, cache: dict[str, str | None]
) -> None:
    """One data_attr, id or test_id against the source (module docstring)."""
    if use.kind == "data_attr" and not use.value:
        if not any(use.name in t for t in files.texts.values()):
            result.errors.append(f"{use.where}: no {use.name} attribute in the repository source")
        return
    pattern = _attr_pattern(_attrs(use), use.value, kind=use.kind)
    shorthand = _shorthand_pattern(use.value) if use.kind == "id" else None
    hits: list[tuple[str, int]] = []
    for rel in files.holding(use.value):
        text = files.texts[rel]
        hits += [(rel, m.start()) for m in pattern.finditer(text)]
        if shorthand is not None and Path(rel).suffix.lower() in SHORTHAND_SUFFIXES:
            hits += [(rel, m.start()) for m in shorthand.finditer(text)]
        hits += _through_constant(text, rel, _attrs(use), use.value)
    label = _label(use)
    if hits:
        if ".rows." not in use.where:  # a row's locator finds every row by design
            warnings = _repeat_warnings(files, use, hits, cache)
            result.warnings += [f"{use.where}: {w}" for w in warnings]
        return
    if use.kind == "id" and (built := _built_id(files, use.value)) is not None:
        rel, expression, line = built
        if _COUNTER.match(expression) or _map_index(files.texts[rel], expression):
            result.errors.append(
                f"{use.where}: {label} is built from a counter or an index "
                f"({expression!r} at {rel}:{line}): such ids change when the list changes "
                "and are never used (owner D3); use a test id, a hand-written id or a mark"
            )
        else:
            result.warnings.append(
                f"{use.where}: {label} is built from data ({expression!r} at {rel}:{line}): "
                "fine only when those values are names a person typed in a file (owner D3), "
                "never values from an API, a CMS or a counter"
            )
        return
    quoted = files.quoted_in(use.value)
    if quoted:
        typed = [rel for rel in quoted if use.kind == "id" and _DYNAMIC_ID.search(files.texts[rel])]
        if typed:
            result.notes.append(
                f"{use.where}: {label} is a typed value in {', '.join(typed[:3])}, rendered "
                "into id={...} in the same file: allowed when a person typed that list "
                "(owner D3)"
            )
        else:
            result.warnings.append(
                f"{use.where}: {label} is not written on the attribute; the value appears "
                f"quoted in {', '.join(quoted[:3])}: check the code passes it through to "
                f"{_attrs(use)[0]} (an id from a list a person typed is fine, owner D3)"
            )
        return
    for tail in files.tails():
        head = use.value[: -len(tail)] if use.value.endswith(tail) else None
        if head and files.quoted_in(head):
            result.warnings.append(
                f"{use.where}: {label} is built in code from {head!r} and a template ending "
                f"{tail!r}: check it renders exactly this value"
            )
            return
    result.errors.append(
        f"{use.where}: {label} is not in the repository source (a typo, or a mark not added "
        "yet): add it to the markup or fix the adapter"
    )


_DYNAMIC_ID: Final = re.compile(r"(?<![\w-])id\s*=\s*\{\s*[A-Za-z_][\w.]*\s*\}")


def _map_index(text: str, expression: str) -> bool:
    """Whether ``expression`` is the index parameter of a ``.map((item, i) => ...)``
    / ``.forEach`` callback in ``text``."""
    name = expression.strip()
    if not re.fullmatch(r"[A-Za-z_]\w*", name):
        return False
    return (
        re.search(
            rf"\.(?:map|forEach|flatMap)\(\s*(?:async\s*)?\(\s*[^,()]+,\s*{re.escape(name)}\s*[,)]",
            text,
        )
        is not None
    )


# ─── Words: aria-labels and role names against the code and its messages ──────


def _norm(text: str) -> str:
    return " ".join(text.split()).casefold()


def default_codes(languages: list[str]) -> list[str]:
    """Spellings of the default language's code in file and folder names: ``en``,
    ``en-US``, ``en_US``, ``en-us`` and the region-less code."""
    names = {"english": "en", "spanish": "es", "portuguese": "pt", "hindi": "hi", "french": "fr"}
    first = (languages[0] if languages else "en").strip()
    tag = names.get(first.lower(), first).replace("_", "-")
    primary = tag.split("-")[0].lower()
    out = {primary, tag, tag.lower(), tag.replace("-", "_")}
    if primary == "en":
        out |= {"en-US", "en_US", "en-us", "en-GB"}
    return sorted(out)


def message_files(files: RepoFiles, codes: list[str]) -> list[str]:
    """The default language's message catalogues: a json/ftl/yaml/po file whose stem
    or one of whose folders is a default code (``messages/en.json``,
    ``messages/namespaces/en/core.json``, ``locales/en-US/homepage.ftl``)."""
    wanted = set(codes)
    out: list[str] = []
    for rel in files.texts:
        path = Path(rel)
        if path.suffix.lower() not in MESSAGE_SUFFIXES or path.name in SKIP_NAMES:
            continue
        if path.stem in wanted or any(p in wanted for p in path.parts[:-1]):
            out.append(rel)
    return sorted(out)


def code_locales(files: RepoFiles) -> list[str]:
    """The locales the code has message catalogues for, best effort: names of
    sibling files or folders under a ``messages``/``locales``/``i18n``/``lang``
    folder that look like language codes."""
    found: set[str] = set()
    roots = {"messages", "locales", "locale", "i18n", "lang", "langs", "translations"}
    for rel in files.texts:
        parts = Path(rel).parts
        for i, part in enumerate(parts[:-1]):
            if part.lower() in roots:
                rest = parts[i + 1 :]
                name = Path(rest[0]).stem if len(rest) == 1 else rest[0]
                if _LOCALE_DIR.match(name) and Path(rel).suffix.lower() in MESSAGE_SUFFIXES:
                    found.add(name)
                break
    return sorted(found)


def _flatten(data: Any, prefix: str = "") -> Iterator[tuple[str, str]]:
    if isinstance(data, dict):
        for key, value in data.items():  # pyright: ignore[reportUnknownVariableType]
            yield from _flatten(value, f"{prefix}.{key}" if prefix else str(key))  # pyright: ignore[reportUnknownArgumentType]
    elif isinstance(data, list):
        for i, value in enumerate(data):  # pyright: ignore[reportUnknownVariableType, reportUnknownArgumentType]
            yield from _flatten(value, f"{prefix}[{i}]")
    elif isinstance(data, str):
        yield prefix, data


_FTL_ENTRY: Final = re.compile(r"^(-?[A-Za-z][\w-]*)\s*=\s*(.*)$")
_YAML_ENTRY: Final = re.compile(r"""^\s*([\w.-]+)\s*:\s*["']?(.+?)["']?\s*$""")
_PO_ENTRY: Final = re.compile(r'^msgid\s+"(.*)"\s*\nmsgstr\s+"(.*)"', re.M)


def catalogue(files: RepoFiles, rel: str) -> Iterator[tuple[str, str]]:
    """(key, text) for each message of one catalogue file, best effort."""
    text = files.texts[rel]
    suffix = Path(rel).suffix.lower()
    if suffix == ".json":
        try:
            yield from _flatten(json.loads(text))
        except ValueError:
            return
    elif suffix == ".ftl":
        key: str | None = None
        value: list[str] = []
        for line in text.splitlines():
            if m := _FTL_ENTRY.match(line):
                if key is not None:
                    yield key, " ".join(value)
                key, value = m.group(1), [m.group(2)]
            elif key is not None and line.startswith((" ", "\t")) and line.strip():
                value.append(line.strip())
            elif key is not None:
                yield key, " ".join(value)
                key, value = None, []
        if key is not None:
            yield key, " ".join(value)
    elif suffix == ".po":
        for m in _PO_ENTRY.finditer(text):
            yield m.group(1), m.group(2)
    else:
        for line in text.splitlines():
            if m := _YAML_ENTRY.match(line):
                yield m.group(1), m.group(2)


def check_words(files: RepoFiles, uses: list[Use], languages: list[str], result: Result) -> None:
    """Each aria-label and role name: written in the code, resolved from the default
    language's message files, or found in neither."""
    words = [u for u in uses if u.kind in ("aria_label", "role")]
    if not words:
        return
    catalogues = message_files(files, default_codes(languages))
    messages: dict[str, list[tuple[str, str]]] = {}
    for rel in catalogues:
        for key, text in catalogue(files, rel):
            messages.setdefault(_norm(text), []).append((rel, key))
    code = {
        rel: t
        for rel, t in files.texts.items()
        if Path(rel).suffix.lower() in MARKUP_SUFFIXES and not rel.startswith(".")
    }
    one_language = len({default_codes([x])[0] for x in languages}) == 1 if languages else False
    seen: set[tuple[str, str]] = set()
    for use in words:
        if (use.kind, use.value) in seen:
            continue
        seen.add((use.kind, use.value))
        if "{args." in use.value:
            continue  # filled from the tool's argument at run time
        what = (
            f'aria-label "{use.value}"'
            if use.kind == "aria_label"
            else f'{use.name} name "{use.value}"'
        )
        spaced = re.compile(r"\s+".join(re.escape(w) for w in use.value.split()), re.I)
        literal = next((rel for rel, t in code.items() if spaced.search(t)), None)
        found = messages.get(_norm(use.value), [])
        if literal is not None:
            result.notes.append(f"{use.where}: {what} is written in {literal}")
        elif found:
            where = ", ".join(f"{rel} ({key})" for rel, key in found[:3])
            if one_language:
                result.notes.append(
                    f"{use.where}: {what} comes from the default language's messages: "
                    f"{where}. On a one-language site that counts as written in the code "
                    "(owner D1)"
                )
            else:
                result.warnings.append(
                    f"{use.where}: {what} comes from a translation ({where}): the site has "
                    "several languages, so a tool that finds it by these words is dropped; "
                    "use a test id, a hand-written id or a mark"
                )
        else:
            result.warnings.append(
                f"{use.where}: {what} is neither written in the code nor in the default "
                f"language's message files ({len(catalogues)} read): check where the words "
                "come from (words built at run time or loaded from an API are not in the code)"
            )
    locales = code_locales(files)
    if one_language and len(locales) > 1:
        result.warnings.append(
            f"the code has messages for {len(locales)} locales ({', '.join(locales[:12])}) "
            f"while the site's languages are {', '.join(languages)}: if pages in those "
            "locales are live, an aria-label or role name from a translation changes there"
        )


def changed_paths(repo: Path) -> list[str] | None:
    """The files the repository has changed since its last commit, untracked ones
    too (the marks the study added): the ``paths`` for ``submit_code_study``,
    relative to ``repo`` (a monorepo's site folder too). A repository with no
    commit yet: every file in it. None outside git."""
    if _git(repo, "rev-parse", "--is-inside-work-tree") is None:
        return None
    untracked = _git(repo, "ls-files", "--others", "--exclude-standard") or []
    if _git(repo, "rev-parse", "--verify", "--quiet", "HEAD") is None:
        tracked = _git(repo, "ls-files", "--cached") or []
        return sorted(set(tracked) | set(untracked))
    changed = _git(repo, "diff", "--name-only", "--relative", "HEAD") or []
    return sorted(set(changed) | set(untracked))


def check_repo(bundle: Path, repo: Path, languages: list[str]) -> Result:
    """The adapter of ``bundle`` against the source of ``repo`` (module docstring)."""
    result = Result()
    try:
        adapter = json.loads((bundle / "adapter.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        result.errors.append(f"adapter.json does not read: {exc}")
        return result
    files = read_repo(repo)
    if not files.texts:
        result.errors.append(f"no source files found under {repo}")
        return result
    uses = list(adapter_uses(adapter))
    cache: dict[str, str | None] = {}
    done: dict[tuple[str, str, str], Result] = {}
    for use in uses:
        if use.kind not in ("data_attr", "id", "test_id"):
            continue
        key = (use.kind, use.name, use.value)
        if key not in done:
            one = Result()
            check_code_name(files, use, one, cache)
            done[key] = one
            result.errors += one.errors
            result.warnings += one.warnings
            result.notes += one.notes
    check_words(files, uses, languages, result)
    if files.skipped:
        shown = ", ".join(files.skipped[:10])
        more = f" and {len(files.skipped) - 10} more" if len(files.skipped) > 10 else ""
        result.warnings.append(
            f"not read, over {FILE_MAX_BYTES // 1_000_000}.{FILE_MAX_BYTES // 100_000 % 10} MB: "
            f"{shown}{more} (a value only these files write is reported missing)"
        )
    paths = changed_paths(repo)
    if paths is None:
        result.notes.append(
            "the repository is not a git checkout: list the files you changed yourself"
        )
    else:
        result.paths = paths
    return result


def languages_of(start: Path | None, bundle: Path) -> list[str]:
    """The site's languages: start.json's ``bundle.languages``, else the manifest's."""
    for path, keys in ((start, ("bundle",)), (bundle / "manifest.json", ("site",))):
        if path is None:
            continue
        try:
            data: Any = json.loads(path.read_text(encoding="utf-8"))
            for k in keys:
                data = data[k]
            raw = data.get("languages") or []
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
        if isinstance(raw, list) and raw:
            return [str(x) for x in raw]  # pyright: ignore[reportUnknownVariableType, reportUnknownArgumentType]
    return []


def report(result: Result) -> int:
    """Print ``result`` (notes and the paths on stdout, warnings and errors on
    stderr); 1 when it has errors."""
    for line in result.notes:
        print(f"note: repo: {line}")
    if result.paths:
        print("repo: files changed (submit_code_study paths): " + json.dumps(result.paths))
    sys.stdout.flush()
    for line in result.warnings:
        print(f"warning: repo: {line}", file=sys.stderr)
    for line in result.errors:
        print(f"error: repo: {line}", file=sys.stderr)
    print(
        f"repo check {'failed' if result.errors else 'passed'}: {len(result.errors)} errors, "
        f"{len(result.warnings)} warnings"
    )
    return 1 if result.errors else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="repo_check.py", description=(__doc__ or "").split("\n")[0]
    )
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--start", type=Path, help="start_code_study's answer (the languages)")
    parser.add_argument("--language", action="append", default=[], help="a site language")
    args = parser.parse_args(argv)
    if not args.repo.is_dir():
        print(f"repo_check: {args.repo} is not a folder", file=sys.stderr)
        return 2
    languages = list(args.language) or languages_of(args.start, args.bundle)
    return report(check_repo(args.bundle, args.repo, languages))


if __name__ == "__main__":
    sys.exit(main())
