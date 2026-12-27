#!/usr/bin/env bash
# A code study's one dependency: a Python venv with the kit's sitekit wheel and its
# hash-pinned requirements. No browser, no Node, no Playwright.
#
#   bash "$KIT/code-study/setup_code.sh"            # prints the venv's python on its last line
#   bash "$KIT/code-study/setup_code.sh" --plan     # prints what it would run, runs nothing
#
# The venv is shared by every code study with this kit version:
# ${VQ_CODE_VENV:-${XDG_CACHE_HOME:-~/.cache}/voqalize-site-kit/<version>/venv-code}. Nothing is
# reinstalled when its stamp matches. Installing the pinned requirements downloads them
# from the Python package index once; nothing else here uses the network.
# Works in bash 3.2 (macOS) and any newer bash.
#
# Making the venv: `python3 -m venv` with python3 (or $VQ_PYTHON) 3.12 or newer when it
# can (Debian and Ubuntu split that into the python3-venv package); otherwise `uv venv`,
# with that python, or uv's own Python 3.12 when the system one is older or missing. uv
# installs without sudo: curl -LsSf https://astral.sh/uv/install.sh | sh
set -eu

plan=0
[ "${1:-}" = "--plan" ] && plan=1
kit="$(cd "$(dirname "$0")/.." && pwd)"
version="$(tr -d ' \n\r' < "$kit/VERSION")"
lib="$kit/skills/site-test-kit/lib"
venv="${VQ_CODE_VENV:-${XDG_CACHE_HOME:-$HOME/.cache}/voqalize-site-kit/$version/venv-code}"
req="$lib/requirements.txt"
wheel="$(ls "$lib"/wheels/voqalize_sitekit-*.whl 2>/dev/null | head -n1 || true)"
if [ -z "$wheel" ] || [ ! -f "$req" ]; then
  echo "setup_code.sh: $lib has no requirements.txt or sitekit wheel; this kit is incomplete" >&2
  exit 1
fi
py="${VQ_PYTHON:-python3}"

run() {
  if [ "$plan" = 1 ]; then echo "PLAN: $*"; else "$@"; fi
}

sha256() {
  if command -v sha256sum >/dev/null 2>&1; then sha256sum | cut -d' ' -f1
  elif command -v shasum >/dev/null 2>&1; then shasum -a 256 | cut -d' ' -f1
  else "$py" -c 'import hashlib,sys; print(hashlib.sha256(sys.stdin.buffer.read()).hexdigest())'
  fi
}

stamp="$venv/.vq-code-installed"
stamp_text="$(cat "$req" "$wheel" | sha256)"
if [ "$plan" = 0 ] && [ -x "$venv/bin/python" ] && [ -f "$stamp" ] \
    && [ "$(cat "$stamp")" = "$stamp_text" ] \
    && "$venv/bin/python" -c 'import sitekit.codebase' 2>/dev/null; then
  echo "setup_code.sh: already installed" >&2
  echo "$venv/bin/python"
  exit 0
fi

uv_install="install uv (no sudo needed: curl -LsSf https://astral.sh/uv/install.sh | sh) and run this again"
py_ok=0
if "$py" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)' 2>/dev/null; then
  py_ok=1
fi
have_uv=0
command -v uv >/dev/null 2>&1 && have_uv=1
# How the venv is made: "venv" (python -m venv) or "uv" (uv venv --python $uv_python).
if [ "$py_ok" = 1 ] && "$py" -c 'import ensurepip, venv' 2>/dev/null; then
  maker=venv
elif [ "$have_uv" = 1 ]; then
  maker=uv
  if [ "$py_ok" = 1 ]; then uv_python="$py"; else uv_python=3.12; fi
elif [ "$py_ok" = 1 ]; then
  echo "setup_code.sh: $py cannot make a venv (python3 -m venv needs the python3-venv package on" \
    "Debian and Ubuntu: sudo apt install python3-venv). Either install that, or $uv_install" >&2
  exit 1
else
  echo "setup_code.sh: needs Python 3.12 or newer and $py is not (or is missing). Set VQ_PYTHON" \
    "to a Python 3.12 or newer, or $uv_install: uv fetches its own Python 3.12" >&2
  exit 1
fi

run mkdir -p "$(dirname "$venv")"
if [ "$maker" = venv ]; then
  run "$py" -m venv --clear "$venv"
else
  # Older uv has no --clear: remove a previous venv (only a venv) first.
  if [ -f "$venv/pyvenv.cfg" ]; then run rm -rf "$venv"; fi
  run uv venv --quiet --python "$uv_python" "$venv"
fi
if [ "$have_uv" = 1 ]; then
  run uv pip install --quiet --python "$venv/bin/python" --require-hashes -r "$req"
  run uv pip install --quiet --python "$venv/bin/python" --no-deps "$wheel"
else
  run "$venv/bin/python" -m pip install --quiet --disable-pip-version-check \
    --prefer-binary --timeout 30 --retries 8 --require-hashes -r "$req"
  run "$venv/bin/python" -m pip install --quiet --disable-pip-version-check --no-deps "$wheel"
fi
if [ "$plan" = 0 ]; then
  printf '%s' "$stamp_text" > "$stamp"
fi
echo "$venv/bin/python"
