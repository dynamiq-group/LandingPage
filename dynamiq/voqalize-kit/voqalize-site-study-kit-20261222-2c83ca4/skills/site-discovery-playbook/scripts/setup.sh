#!/usr/bin/env bash
# P0 Setup for a discovery session (site-discovery-playbook, spec §4.2.5 P0).
#
#   bash scripts/setup.sh              # start (or join) the install in the background and
#                                      # wait for it, at most SETUP_WAIT_S in this call:
#                                      # exit 0 done, 75 STILL RUNNING (run it again), else
#                                      # the install's own exit code (it says what to fix)
#   bash scripts/setup.sh --foreground # the install itself, in this shell (the study kit's
#                                      # smoke test; the background job runs this)
#   bash scripts/setup.sh --plan       # print what it would run, change nothing (tests)
#   source ~/.vq-env                   # in every later shell: CA vars, PATH, VQ_* dirs
#
# A sandbox bash call is killed after 295 s, and a slow package index once made the install
# take 12-20 minutes: so the default call never runs it in the foreground. It starts the
# install under nohup ($VQ_WORK/setup.log, setup.pid), waits with wait_bg.py, and a second
# call joins the running install instead of starting another. Once an install has ended
# with `VQ_EXIT 0` (and ~/.vq-env exists) a call just reprints its result.
#
# What the install does, in order (idempotent; a second run skips finished steps):
#   1. Marks P0 in <outputs>/checks/phase-log.jsonl (start now, end on exit).
#   2. Trusts the egress gateway CA: NSS db for Chromium, and NODE_EXTRA_CA_CERTS,
#      SSL_CERT_FILE, REQUESTS_CA_BUNDLE for Node and Python (spec §6.5). Never
#      --ignore-certificate-errors, never verify=False.
#   3. Node's playwright, pinned, in ~/.vq-node: started in the background at once, so it
#      downloads while Python installs (waited for before the smoke test).
#   4. A venv at ~/.vq-venv, made with the first Python >= 3.12 it finds itself
#      ($VQ_PY, python3.14 ... python3.12, python3, then /usr/bin and /usr/local/bin:
#      the sandbox's python3 may be older while /usr/bin/python3.12 exists), with
#      sitekit's pinned deps (--require-hashes, from the test kit's lib/requirements.txt),
#      the sitekit wheel (--no-deps), and pinned playwright + pypdf. Faster and safer:
#      - nothing is reinstalled: a stamp in the venv (the pins, requirements.txt and the
#        wheel's sha256) skips every Python install when it matches and the imports work;
#      - when that Python already has Playwright (>= PLAYWRIGHT_PY_MIN, the image's), the
#        venv sees it (--system-site-packages) and the large Playwright wheel is never
#        downloaded; the venv's own packages still come first;
#      - `uv pip` when uv is on PATH (parallel downloads; it reads SSL_CERT_FILE), else
#        pip with binary wheels preferred, a socket timeout and retries; each install step
#        is tried twice.
#   5. Chromium: the one the image ships ($PLAYWRIGHT_BROWSERS_PATH, default
#      /opt/pw-browsers: chromium-<rev>/chrome-linux/chrome, the newest revision) is used
#      by path (VQ_CHROMIUM; every script passes it as executable_path), so nothing is
#      downloaded and the Playwright's own revision does not matter. Only when the image
#      has none: `playwright install chromium`.
#   6. Writes ~/.vq-env: the CA vars, PATH, NODE_PATH, VQ_UA (sitekit's user agent),
#      VQ_CHROMIUM, VQ_OUTPUTS, VQ_WORK, VQ_SKILLS; and sources it from ~/.bashrc.
#      Run by the study kit on the owner's machine (VQ_ENV_FILE set to its own file):
#      ~/.bashrc is never touched, every directory comes from VQ_* (VQ_OUTPUTS, VQ_WORK,
#      VQ_VENV, VQ_NODE), and the file also exports VQ_ENV_FILE, VQ_PREVIOUS and
#      VQ_KIT_VERSION and VQ_KIT. The egress CA is only trusted where the sandbox has one.
#   A smoke test launches that Chromium on inline content (no site page), through Python
#   and Node Playwright both, and prints
#   `setup: done`. Any failure prints what to fix; never symlink browser directories,
#   rename revisions or edit PATH by hand. Each step prints how long it took.
#
# Pins: change them here only; reference/cost.md and SKILL.md name no versions.
# PLAYWRIGHT_NODE matches frontend/pnpm-lock.yaml's playwright (the snippet's e2e).
set -euo pipefail

PLAYWRIGHT_PY="1.62.0"
PLAYWRIGHT_PY_MIN="1.45"
PLAYWRIGHT_NODE="1.62.1"
PYPDF="6.19.0"
PYTHON_MIN="3.12"
# One wait in one bash call (seconds): under the sandbox's 295 s limit; the study kit's own
# runs (another agent's shell, often 120 s) wait less.
SETUP_WAIT_S="240"
SETUP_WAIT_KIT_S="100"

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
skills="$(cd "$here/../.." && pwd)"
kit_lib="$skills/site-test-kit/lib"
CA="${VQ_EGRESS_CA:-/etc/ssl/certs/egress-gateway-ca-production.pem}"
BROWSERS="${PLAYWRIGHT_BROWSERS_PATH:-/opt/pw-browsers}"
VENV="${VQ_VENV:-$HOME/.vq-venv}"
NODE_DIR="${VQ_NODE:-$HOME/.vq-node}"
ENV_FILE="${VQ_ENV_FILE:-$HOME/.vq-env}"
# The study kit names its own env file: then ~/.bashrc is left alone.
own_env_file=0
if [[ -n "${VQ_ENV_FILE:-}" && "$VQ_ENV_FILE" != "$HOME/.vq-env" ]]; then own_env_file=1; fi
OUTPUTS="${VQ_OUTPUTS:-/mnt/session/outputs}"
WORK="${VQ_WORK:-$HOME/vq-work}"
SETUP_LOG="$WORK/setup.log"
SETUP_PID="$WORK/setup.pid"

plan=0
mode=wait
case "${1:-}" in
  --plan) plan=1; mode=foreground ;;
  --foreground) mode=foreground ;;
  "") ;;
  -h|--help) sed -n '2,11p' "$0"; exit 0 ;;
  *) echo "setup.sh: unknown argument $1" >&2; exit 2 ;;
esac

# ── The default call: start or join the background install, wait within one bash call ──
if [[ $mode == wait ]]; then
  mkdir -p "$WORK"
  waiter="$(command -v python3 || command -v python3.12 || command -v python3.13 || true)"
  if [[ -z "$waiter" ]]; then
    exec bash "$0" --foreground  # no Python at all: the install says so itself
  fi
  running=0
  if [[ -f "$SETUP_PID" ]] && kill -0 "$(cat "$SETUP_PID" 2>/dev/null || echo 0)" 2>/dev/null; then
    running=1
  fi
  if [[ $running == 0 ]]; then
    if [[ -f "$ENV_FILE" ]] && grep -qx "VQ_EXIT 0" "$SETUP_LOG" 2>/dev/null; then
      sed '/^VQ_EXIT /d' "$SETUP_LOG" | tail -n 12
      printf 'setup: already done. Run: source %s\n' "$ENV_FILE"
      exit 0
    fi
    nohup sh -c 'bash "$1" --foreground; echo "VQ_EXIT $?"' setup "$0" > "$SETUP_LOG" 2>&1 &
    echo $! > "$SETUP_PID"
    printf 'setup: installing in the background (log %s)\n' "$SETUP_LOG"
  else
    printf 'setup: joining the install already running (log %s)\n' "$SETUP_LOG"
  fi
  wait_s="$SETUP_WAIT_S"
  [[ $own_env_file == 0 ]] || wait_s="$SETUP_WAIT_KIT_S"
  wait_s="${VQ_SETUP_WAIT_S:-$wait_s}"
  set +e
  "$waiter" "$here/wait_bg.py" "$SETUP_LOG" --pid-file "$SETUP_PID" --max-wait "$wait_s" --every 3
  code=$?
  set -e
  if [[ $code == 75 ]]; then
    echo "setup: still installing; run the same command again (it joins this install)"
  fi
  exit "$code"
fi

run() {
  if [[ $plan == 1 ]]; then printf 'PLAN: %s\n' "$*"; else "$@"; fi
}
say() { printf 'setup: %s\n' "$*"; }
t_step="$(date +%s)"
took() {  # how long the step since the last call took
  local now
  now="$(date +%s)"
  [[ $plan == 1 ]] || say "$1 took $((now - t_step)) s"
  t_step="$now"
}
# A package step, tried twice (a dropped download is retried, not fatal).
twice() {
  if [[ $plan == 1 ]]; then printf 'PLAN: %s\n' "$*"; return 0; fi
  "$@" && return 0
  say "retrying once: $*"
  "$@"
}

# ── Python >= 3.12, found here (sitekit needs it; the image's python3 may be older) ──
new_enough() {
  "$1" -c "import sys; sys.exit(0 if sys.version_info >= tuple(map(int, '$PYTHON_MIN'.split('.'))) else 1)" 2>/dev/null
}
find_python() {
  local c p
  for c in "${VQ_PY:-}" python3.14 python3.13 python3.12 python3 \
      /usr/bin/python3.14 /usr/bin/python3.13 /usr/bin/python3.12 \
      /usr/local/bin/python3.14 /usr/local/bin/python3.13 /usr/local/bin/python3.12; do
    [[ -n "$c" ]] || continue
    p="$(command -v "$c" 2>/dev/null || true)"
    [[ -n "$p" ]] || continue
    if new_enough "$p"; then printf '%s\n' "$p"; return 0; fi
  done
  return 1
}
py="$(find_python || true)"
mark_py="${py:-$(command -v python3 || true)}"  # phase.py is stdlib only (3.11 is fine)

phase_mark() {
  if [[ $plan == 1 ]]; then printf 'PLAN: phase %s P0\n' "$1"; return; fi
  [[ -n "$mark_py" ]] || return 0
  "$mark_py" "$here/phase.py" "$1" P0 --outputs "$OUTPUTS" | grep "^VQ_PHASE " || true
}

if [[ $plan == 0 ]]; then mkdir -p "$OUTPUTS/checks" "$WORK"; fi
phase_mark start
node_pid=""
cleanup() {
  [[ -z "$node_pid" ]] || kill "$node_pid" 2>/dev/null || true
  phase_mark end
}
trap cleanup EXIT

if [[ -z "$py" ]]; then
  echo "setup.sh: no Python >= $PYTHON_MIN found (looked for \$VQ_PY, python3.14-3.12 and python3 on PATH, /usr/bin, /usr/local/bin); python3 is $(python3 -V 2>&1 || echo missing). Stop and report it: do not install or link a Python yourself." >&2
  exit 1
fi
say "python: $py ($("$py" -V 2>&1))"

# ── The image's Chromium (used by path; nothing to download) ────────────────
image_chromium() {
  local d bin best="" best_rev=-1 rev
  for d in "$BROWSERS"/chromium-[0-9]*; do
    [[ -d "$d" ]] || continue
    rev="${d##*-}"
    [[ "$rev" =~ ^[0-9]+$ ]] || continue
    for bin in "$d/chrome-linux/chrome" "$d/chrome-linux64/chrome"; do
      if [[ -x "$bin" && $rev -gt $best_rev ]]; then best="$bin"; best_rev=$rev; fi
    done
  done
  [[ -n "$best" ]] && printf '%s\n' "$best"
}
chromium="$(image_chromium || true)"
if [[ -n "$chromium" ]]; then
  say "chromium: $chromium (the image's; used by path, no download)"
else
  say "chromium: none under $BROWSERS; Playwright downloads its own"
fi

# ── 1. Egress CA ────────────────────────────────────────────────────────────
ca_vars=""
if [[ -f "$CA" || $plan == 1 ]]; then
  if ! command -v certutil >/dev/null 2>&1; then
    run apt-get update -qq
    run apt-get install -y -qq libnss3-tools
  fi
  nssdb="$HOME/.pki/nssdb"
  if [[ $plan == 1 || ! -f "$nssdb/cert9.db" ]]; then
    run mkdir -p "$nssdb"
    run certutil -d "sql:$nssdb" -N --empty-password
  fi
  if [[ $plan == 1 ]] || ! certutil -d "sql:$nssdb" -L -n egress-ca >/dev/null 2>&1; then
    run certutil -d "sql:$nssdb" -A -t "C,," -n egress-ca -i "$CA"
  fi
  ca_vars="export NODE_EXTRA_CA_CERTS=\"$CA\" SSL_CERT_FILE=\"$CA\" REQUESTS_CA_BUNDLE=\"$CA\""
  export NODE_EXTRA_CA_CERTS="$CA" SSL_CERT_FILE="$CA" REQUESTS_CA_BUNDLE="$CA"
else
  say "no egress CA at $CA (not a managed sandbox?): CA trust skipped"
fi
took "CA trust"

# ── 2. Node playwright: in the background while Python installs ─────────────
node_needed=0
if command -v npm >/dev/null 2>&1 || [[ $plan == 1 ]]; then
  if [[ $plan == 1 || ! -f "$NODE_DIR/node_modules/playwright/package.json" ]] \
      || ! grep -q "\"version\": \"$PLAYWRIGHT_NODE\"" "$NODE_DIR/node_modules/playwright/package.json"; then
    node_needed=1
  fi
else
  say "npm not found: the test kit's run_adapter_checks.mjs will not run"
fi
npm_cmd=(npm install --silent --no-fund --no-audit --prefix "$NODE_DIR" "playwright@$PLAYWRIGHT_NODE")
if [[ $node_needed == 1 ]]; then
  run mkdir -p "$NODE_DIR"
  if [[ $plan == 1 ]]; then
    printf 'PLAN: (background) %s\n' "${npm_cmd[*]}"
  else
    ( "${npm_cmd[@]}" || { sleep 2; "${npm_cmd[@]}"; } ) > "$WORK/setup-npm.log" 2>&1 &
    node_pid=$!
  fi
fi

# ── 3. Python: sitekit (hash-pinned) + playwright + pypdf ───────────────────
req="$kit_lib/requirements.txt"
wheel="$(ls "$kit_lib"/wheels/voqalize_sitekit-*.whl 2>/dev/null | head -n1 || true)"
if [[ $plan == 0 && ( ! -f "$req" || -z "$wheel" ) ]]; then
  echo "setup.sh: $kit_lib has no requirements.txt or sitekit wheel (build.sh was not run before ant apply)" >&2
  exit 1
fi
[[ -n "$wheel" ]] || wheel="$kit_lib/wheels/voqalize_sitekit-<version>-py3-none-any.whl"

# The image's Playwright, when this Python has one new enough: seen through the venv.
system_pw=0
if [[ $plan == 0 ]] && "$py" - "$PLAYWRIGHT_PY_MIN" 2>/dev/null <<'PY'
import sys
from importlib.metadata import version
have = tuple(int(x) for x in version("playwright").split(".")[:2])
need = tuple(int(x) for x in sys.argv[1].split(".")[:2])
sys.exit(0 if have >= need else 1)
PY
then
  system_pw=1
  say "playwright: the image's (seen through the venv; no download)"
fi
venv_args=(--clear)
[[ $system_pw == 0 ]] || venv_args+=(--system-site-packages)

stamp="$VENV/.vq-installed"
stamp_text="sitekit=$(sha256sum "$req" "$wheel" 2>/dev/null | cut -c1-64 | tr '\n' ' ')playwright=$PLAYWRIGHT_PY system=$system_pw pypdf=$PYPDF"
installed=0
if [[ $plan == 0 && -x "$VENV/bin/python" && -f "$stamp" ]] && [[ "$(cat "$stamp")" == "$stamp_text" ]] \
    && "$VENV/bin/python" -c 'import sitekit.validate, playwright, pypdf' 2>/dev/null; then
  installed=1
  say "python packages: already installed (stamp matches)"
fi
if [[ $installed == 0 ]]; then
  # A venv is made again only when it is missing, too old, or sees the image's packages
  # when it should not (or the other way round); a half-finished one is completed.
  want_sys="false"
  [[ $system_pw == 0 ]] || want_sys="true"
  if [[ $plan == 1 || ! -x "$VENV/bin/python" ]] || ! new_enough "$VENV/bin/python" \
      || ! grep -qx "include-system-site-packages = $want_sys" "$VENV/pyvenv.cfg" 2>/dev/null; then
    run "$py" -m venv "${venv_args[@]}" "$VENV"
  fi
  if command -v uv >/dev/null 2>&1; then
    pip=(uv pip install --quiet --python "$VENV/bin/python")
  else
    pip=("$VENV/bin/python" -m pip install --quiet --disable-pip-version-check
      --progress-bar off --prefer-binary --timeout 30 --retries 8)
  fi
  twice "${pip[@]}" --require-hashes -r "$req"
  twice "${pip[@]}" --no-deps "$wheel"
  if [[ $system_pw == 1 ]]; then
    twice "${pip[@]}" "pypdf==$PYPDF"
  else
    twice "${pip[@]}" "playwright==$PLAYWRIGHT_PY" "pypdf==$PYPDF"
  fi
  [[ $plan == 1 ]] || printf '%s' "$stamp_text" > "$stamp"
  took "python packages"
fi

# ── 4. Chromium + the Node install ──────────────────────────────────────────
if [[ -z "$chromium" ]]; then
  if [[ $(id -u) == 0 ]]; then deps="--with-deps"; else deps=""; fi
  run "$VENV/bin/python" -m playwright install $deps chromium
fi
if [[ -n "$node_pid" ]]; then
  if ! wait "$node_pid"; then
    node_pid=""
    cat "$WORK/setup-npm.log" >&2 || true
    echo "setup.sh: npm could not install playwright@$PLAYWRIGHT_NODE (see above); stop and report it" >&2
    exit 1
  fi
  node_pid=""
  took "node playwright"
fi
if [[ $node_needed == 1 || $plan == 1 ]]; then
  [[ -n "$chromium" ]] || run "$NODE_DIR/node_modules/.bin/playwright" install chromium
fi

# ── 5. ~/.vq-env ────────────────────────────────────────────────────────────
ua="$("$VENV/bin/python" -c 'from sitekit.limits import DISCOVERY_USER_AGENT as u; print(u)' 2>/dev/null || echo '<sitekit DISCOVERY_USER_AGENT>')"
chromium_env=""
if [[ -n "$chromium" ]]; then
  chromium_env="# The sandbox image Chromium: pages.py, probe.py and the test kit launch it by path.
export VQ_CHROMIUM=\"$chromium\"
"
fi
env_text="# written by site-discovery-playbook/scripts/setup.sh
${ca_vars}
export PATH=\"$VENV/bin:$NODE_DIR/node_modules/.bin:\$PATH\"
export NODE_PATH=\"$NODE_DIR/node_modules\"
# run_adapter_checks.mjs looks here first (ESM import ignores NODE_PATH); VQ_PYTHON reads sitekit.
export VQ_NODE_MODULES=\"$NODE_DIR/node_modules\" VQ_PYTHON=\"$VENV/bin/python\"
export VQ_UA='$ua'
export VQ_OUTPUTS=\"$OUTPUTS\" VQ_WORK=\"$WORK\" VQ_SKILLS=\"$skills\"
${chromium_env}"
if [[ $own_env_file == 1 ]]; then
  env_text="${env_text}# The study kit's run (its own env file; nothing in ~/.bashrc).
export VQ_ENV_FILE=\"$ENV_FILE\" VQ_VENV=\"$VENV\" VQ_NODE=\"$NODE_DIR\"
export VQ_PREVIOUS=\"${VQ_PREVIOUS:-}\" VQ_KIT_VERSION=\"${VQ_KIT_VERSION:-}\" VQ_KIT=\"${VQ_KIT:-}\"
"
fi
if [[ $plan == 1 ]]; then
  printf 'PLAN: write %s:\n%s' "$ENV_FILE" "$env_text"
  printf 'PLAN: smoke: launch %s on inline content (Python and Node Playwright)\n' "${chromium:-Playwright Chromium}"
else
  printf '%s' "$env_text" > "$ENV_FILE"
  if [[ $own_env_file == 0 ]]; then
    grep -qxF "source $ENV_FILE" "$HOME/.bashrc" 2>/dev/null || echo "source $ENV_FILE" >> "$HOME/.bashrc"
  fi
  # Smoke: the installed sitekit answers, and Chromium starts and renders inline content
  # (no site page, nothing counted).
  "$VENV/bin/python" -c 'import sitekit.validate, sitekit.refused, playwright, pypdf' \
    || { rm -f "$stamp"; echo "setup.sh: install check failed" >&2; exit 1; }
  if ! VQ_CHROMIUM="$chromium" "$VENV/bin/python" - <<'PY'
import os
from playwright.sync_api import sync_playwright
path = os.environ.get("VQ_CHROMIUM") or None
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, **({"executable_path": path} if path else {}))
    page = b.new_page()
    page.set_content("<p>ok</p>")
    assert page.inner_text("p") == "ok"
    print(f"setup: chromium {b.version} answers")
    b.close()
PY
  then
    echo "setup.sh: Chromium did not start (see above); stop and report it" >&2
    exit 1
  fi
  # The test kit drives the same Chromium through Node Playwright: check that pairing now,
  # not in P7.
  if command -v node >/dev/null 2>&1 && [[ -f "$NODE_DIR/node_modules/playwright/package.json" ]]; then
    if ! VQ_CHROMIUM="$chromium" NODE_PATH="$NODE_DIR/node_modules" node -e '
const { chromium } = require("playwright");
(async () => {
  const path = process.env.VQ_CHROMIUM;
  const b = await chromium.launch({ headless: true, ...(path ? { executablePath: path } : {}) });
  const page = await b.newPage();
  await page.setContent("<p>ok</p>");
  if ((await page.innerText("p")) !== "ok") throw new Error("inline content did not render");
  console.log(`setup: node playwright drives chromium ${b.version()}`);
  await b.close();
})().catch((e) => { console.error(e.message); process.exit(1); });'
    then
      echo "setup.sh: Node Playwright could not drive Chromium (see above); stop and report it" >&2
      exit 1
    fi
  fi
  took "smoke test"
fi
say "done. Run: source $ENV_FILE"
