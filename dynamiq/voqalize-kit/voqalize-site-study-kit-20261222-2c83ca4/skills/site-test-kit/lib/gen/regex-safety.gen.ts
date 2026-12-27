// Generated from sitekit/lint.py by `python -m sitekit.export_ts`. Do not edit —
// regenerate with `make site-contracts` at the repo root.
//
// Whether an adapter regex (a page type's url_patterns, a wait_for url_matches,
// a {from: "url"} field's path) could backtrack for long: lint's regex_unsafe
// rule (K26-B), the same steps as `_regex_safety_problem` in lint.py, so the
// snippet refuses what lint refuses. The pattern is assumed to compile as a JS
// RegExp (lint's js_regex). Lengths are counted in code points, as Python does.

/** The longest adapter regex (limits.ADAPTER_REGEX_MAX_CHARS). */
export const ADAPTER_REGEX_MAX_CHARS = 200;
/** A {n,m} whose upper bound is above this backtracks like `*`. */
const RE_BOUNDED_MAX = 16;
/** An unbounded quantifier's breadth: the lengths it can take in a long URL. */
const RE_UNBOUNDED_BREADTH = 1000;
/** At most this many unfenced unbounded quantifiers. */
const RE_FREE_UNBOUNDED_MAX = 2;
/** How many ways the unfenced quantifiers together may split the text. */
const RE_SPLITS_MAX = 16000000;
/** Escapes both engines read alike on an ASCII character (lint _RE_PORTABLE_ESCAPES). */
const RE_PORTABLE_ESCAPES = "dDwWsSntrfv";
const RE_CLASS_ESCAPES: readonly string[] = ["\\d", "\\D", "\\w", "\\W", "\\s", "\\S"];
/** A doubled one of these in a class is possible set syntax (lint _RE_SET_OPERATORS). */
const RE_SET_OPERATORS = "&-|~";

const QUANTIFIER = /^(?:[*+?]|\{([0-9]+)(?:(,)([0-9]*))?\})/;
const ESCAPE_OR_CLASS = /^(?:\\[^\n]|\[(?:\\[^\n]|[^\]\\])*\])/u;
const GROUP_HEAD = /^\?(?::|=|!|<=|<!|<[^>]*>)/u;
const BARE = /\\\\|\[(?:\\[^\n]|[^\]\\])*\]/gu;
const BACKREFERENCE = /\\(?:[1-9]|k<)/u;
const TOKEN = /\\[\s\S]|[\s\S]/gu;
const ASCII_ALNUM = /^[0-9A-Za-z]$/;

interface ReGroup {
  alts: ReItem[][];
}

interface ReItem {
  /** A literal character, null for another one-character atom, or a group. */
  atom: string | ReGroup | null;
  /** A non-literal one-character atom as written ([^/], \d, .). */
  source: string;
  repeats: boolean;
  unbounded: boolean;
  quantified: boolean;
  breadth: number;
}

function item(atom: string | ReGroup | null, source = ""): ReItem {
  return { atom, source, repeats: false, unbounded: false, quantified: false, breadth: 1 };
}

function isGroup(atom: string | ReGroup | null): atom is ReGroup {
  return atom !== null && typeof atom === "object";
}

function codePoints(text: string): string[] {
  return Array.from(text);
}

function isAscii(ch: string): boolean {
  return (ch.codePointAt(0) ?? 0) < 0x80;
}

/** `pattern` as nested groups, enough to see quantifiers and alternatives. */
function parseRegex(pattern: string): ReGroup {
  const cps = codePoints(pattern);
  const root: ReGroup = { alts: [[]] };
  const stack: ReGroup[] = [root];
  const n = cps.length;
  let i = 0;
  while (i < n) {
    const ch = cps[i]!;
    const top = stack[stack.length - 1]!;
    const items = top.alts[top.alts.length - 1]!;
    const rest = cps.slice(i).join("");
    if (ch === "\\") {
      const nxt = cps[i + 1] ?? "";
      const literal = nxt !== "" && !ASCII_ALNUM.test(nxt);
      items.push(item(literal ? nxt : null, cps.slice(i, i + 2).join("")));
      i += 2;
      continue;
    }
    if (ch === "[") {
      const m = ESCAPE_OR_CLASS.exec(rest);
      const end = m ? i + codePoints(m[0]).length : n;
      items.push(item(null, cps.slice(i, end).join("")));
      i = end;
      continue;
    }
    if (ch === "(") {
      const group: ReGroup = { alts: [[]] };
      items.push(item(group));
      stack.push(group);
      const m = GROUP_HEAD.exec(cps.slice(i + 1).join(""));
      i += 1 + (m ? codePoints(m[0]).length : 0);
      continue;
    }
    if (ch === ")") {
      if (stack.length > 1) stack.pop();
      i += 1;
      continue;
    }
    if (ch === "|") {
      top.alts.push([]);
      i += 1;
      continue;
    }
    const q = items.length > 0 ? QUANTIFIER.exec(rest) : null;
    if (q) {
      const last = items[items.length - 1]!;
      const [all, low, comma, high] = q;
      const star = all === "*" || all === "+";
      let repeats: boolean;
      if (star) repeats = true;
      else if (low === undefined) repeats = false;
      else if (comma === undefined) repeats = Number(low) >= 2;
      else repeats = high === "" || Number(high) >= 2;
      last.repeats = last.repeats || repeats;
      last.unbounded =
        last.unbounded ||
        star ||
        (comma !== undefined && (high === "" || Number(high) > RE_BOUNDED_MAX));
      last.quantified = true;
      let breadth: number;
      if (last.unbounded) breadth = RE_UNBOUNDED_BREADTH;
      else if (low === undefined) breadth = 2;
      else breadth = comma !== undefined ? Number(high || low) - Number(low) + 1 : 1;
      last.breadth = Math.max(last.breadth, breadth);
      i += codePoints(all!).length;
      if (i < n && cps[i] === "?") i += 1; // lazy
      continue;
    }
    items.push(ch === "." || ch === "^" || ch === "$" ? item(null, ch) : item(ch));
    i += 1;
  }
  return root;
}

/** Every item of `group`, at any depth. */
function* reItems(group: ReGroup): Generator<ReItem> {
  for (const alt of group.alts) {
    for (const it of alt) {
      yield it;
      if (isGroup(it.atom)) yield* reItems(it.atom);
    }
  }
}

/** `group` and every group inside it, at any depth. */
function* reGroups(group: ReGroup): Generator<ReGroup> {
  yield group;
  for (const it of reItems(group)) {
    if (isGroup(it.atom)) yield it.atom;
  }
}

/** Whether Python `re` and JS RegExp might read the one-character atom
 * `source` differently on an ASCII character (lint _engines_may_differ). */
function enginesMayDiffer(source: string): boolean {
  const tokens = source.match(TOKEN) ?? [];
  const unsure = tokens.some((t) => {
    const cps = codePoints(t);
    return cps.length === 2 && ASCII_ALNUM.test(cps[1]!) && !RE_PORTABLE_ESCAPES.includes(cps[1]!);
  });
  if (unsure) return true;
  if (!source.startsWith("[")) return false;
  if (tokens.length < 2 || tokens[tokens.length - 1] !== "]") return true;
  let body = tokens.slice(1, -1);
  if (body[0] === "^") body = body.slice(1);
  if (body.length === 0) return true;
  // A nested [ or a doubled set operator ([[], [!--], [a&&b]): possible set syntax.
  if (body.includes("[")) return true;
  for (let j = 0; j + 1 < body.length; j++) {
    if (body[j] === body[j + 1] && RE_SET_OPERATORS.includes(body[j]!)) return true;
  }
  let k = 0;
  while (k < body.length) {
    if (k + 2 < body.length && body[k + 1] === "-") {
      const [from, to] = [body[k]!, body[k + 2]!];
      if (RE_CLASS_ESCAPES.includes(from) || RE_CLASS_ESCAPES.includes(to)) return true;
      k += 3;
    } else {
      k += 1;
    }
  }
  return false;
}

/** Whether `it` could match the character `ch` (true when unsure). */
function canMatch(it: ReItem, ch: string): boolean {
  if (typeof it.atom === "string") {
    // Case folding only on ASCII: Python and the JS runtime may fold other
    // characters by different Unicode versions.
    if (isAscii(it.atom) && isAscii(ch)) return it.atom.toLowerCase() === ch.toLowerCase();
    return true;
  }
  if (isGroup(it.atom) || !it.source) return true;
  if (!isAscii(ch) || enginesMayDiffer(it.source)) return true;
  // Python's `.` leaves out only \n; JS's also \r.
  if (it.source === ".") return ch !== "\n";
  try {
    return new RegExp(`^(?:${it.source})$`, "i").test(ch);
  } catch {
    return true;
  }
}

/** The ASCII literal characters `alt` starts with, lowercased; a non-ASCII one
 * ends it, like any other atom (its case folding is engine-specific). */
function literalPrefix(alt: readonly ReItem[]): string {
  let out = "";
  for (const it of alt) {
    if (typeof it.atom !== "string" || it.quantified || !isAscii(it.atom)) break;
    out += it.atom.toLowerCase();
  }
  return out;
}

function startsWith(text: string, prefix: string): boolean {
  const a = codePoints(text);
  const b = codePoints(prefix);
  return b.length <= a.length && b.every((c, k) => a[k] === c);
}

/** Two alternatives that can start the same way (a|aa, \d|1, x|). */
function alternativesOverlap(group: ReGroup): boolean {
  const prefixes = group.alts.map(literalPrefix);
  return prefixes.some((a, i) =>
    prefixes.slice(i + 1).some((b) => startsWith(a, b) || startsWith(b, a)),
  );
}

function regexBacktracks(group: ReGroup): string | null {
  for (const alt of group.alts) {
    for (const it of alt) {
      if (!isGroup(it.atom)) continue;
      if (it.repeats && [...reItems(it.atom)].some((inner) => inner.quantified)) {
        return "a repeated group holds another quantifier (like (a+)+ or (a?a)+)";
      }
      const groups = [...reGroups(it.atom)];
      if (it.repeats && groups.some((g) => g.alts.length > 1 && alternativesOverlap(g))) {
        return "a repeated group's alternatives overlap (like (a|aa)+)";
      }
      const problem = regexBacktracks(it.atom);
      if (problem !== null) return problem;
    }
  }
  return null;
}

/** Quantified items, at any depth, not fenced off from the next one. */
function* freeItems(group: ReGroup): Generator<ReItem> {
  for (const alt of group.alts) {
    for (let k = 0; k < alt.length; k++) {
      const it = alt[k]!;
      if (isGroup(it.atom)) yield* freeItems(it.atom);
      if (!it.quantified) continue;
      const nxt = alt[k + 1];
      const fenced =
        nxt !== undefined &&
        typeof nxt.atom === "string" &&
        !nxt.quantified &&
        !canMatch(it, nxt.atom);
      if (!fenced) yield it;
    }
  }
}

/**
 * Why `pattern` could backtrack for a long time on a URL; null when it cannot.
 * Refused: over ADAPTER_REGEX_MAX_CHARS characters, a backreference, a repeated
 * group holding another quantifier or overlapping alternatives ((a+)+, (a|aa)+),
 * more than two unbounded quantifiers ({n,m} with m > 16 counts) not fenced off
 * from each other (.*a.*a.*b), or quantifiers whose lengths multiply past the
 * cap (.{0,16} eight times in a row). The same message as lint's regex_unsafe.
 */
export function regexUnsafe(pattern: string): string | null {
  const length = codePoints(pattern).length;
  if (length > ADAPTER_REGEX_MAX_CHARS) {
    return `${length} characters; an adapter regex is at most ${ADAPTER_REGEX_MAX_CHARS}`;
  }
  // Escapes and classes reduced to one atom first, so \\1 and [\1] pass.
  const bare = pattern.replace(BARE, "a");
  if (BACKREFERENCE.test(bare)) return "a backreference";
  const tree = parseRegex(pattern);
  const problem = regexBacktracks(tree);
  if (problem !== null) return problem;
  const free = [...freeItems(tree)];
  if (free.filter((it) => it.unbounded).length > RE_FREE_UNBOUNDED_MAX) {
    return (
      `more than ${RE_FREE_UNBOUNDED_MAX} unbounded quantifiers that can match the ` +
      "same text (like .*a.*a.*b); end each with a character it cannot match " +
      "([^/]+/)"
    );
  }
  if (free.reduce((product, it) => product * it.breadth, 1) > RE_SPLITS_MAX) {
    return (
      "its quantifiers can split the text too many ways between them (like " +
      ".{0,16} eight times in a row); end each with a character it cannot " +
      "match ([^/]{0,16}/)"
    );
  }
  return null;
}
