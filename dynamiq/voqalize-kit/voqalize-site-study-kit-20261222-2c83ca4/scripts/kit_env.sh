#!/usr/bin/env bash
# The study kit's directories for one self study, written once to <workdir>/vq-env.
#
#   bash "$KIT/scripts/kit_env.sh" <workdir>     # then, in every shell: . <workdir>/vq-env
#
# The managed sandbox has fixed paths (/mnt/session/outputs, ~/vq-work, the previous
# version under /mnt/session/uploads/previous); the kit names its own, under one working
# directory, and every script reads them from these variables:
#
#   VQ_OUTPUTS   <workdir>/outputs     the bundle (finalize.py writes bundle.tar.gz here)
#   VQ_WORK      <workdir>/work        scratch (input.json, probe results)
#   VQ_PREVIOUS  <workdir>/previous    a refresh's previous files (fetch_previous.py)
#   VQ_ENV_FILE  <workdir>/vq-env      this file; setup.sh rewrites it and never touches ~/.bashrc
#   VQ_VENV, VQ_NODE                   the Python venv and Node packages, shared by every
#                                      study with this kit version (~/.cache/voqalize-site-kit/)
#   VQ_KIT_VERSION                     the kit's VERSION, sent with submit_self_study
#   VQ_KIT                             the unpacked kit
#
# Works in bash 3.2 (macOS) and any newer bash; nothing here is tied to one OS.
set -eu

if [ "$#" -ne 1 ]; then
  echo "usage: kit_env.sh <workdir>" >&2
  exit 2
fi
mkdir -p "$1"
work="$(cd "$1" && pwd)"
kit="$(cd "$(dirname "$0")/.." && pwd)"
version="$(tr -d ' \n\r' < "$kit/VERSION")"
cache="${XDG_CACHE_HOME:-$HOME/.cache}/voqalize-site-kit/$version"
mkdir -p "$work/outputs/checks" "$work/work" "$work/previous" "$cache"

cat > "$work/vq-env" <<EOF
# written by the study kit's scripts/kit_env.sh; setup.sh rewrites it with the rest
export VQ_KIT="$kit" VQ_KIT_VERSION="$version" VQ_SKILLS="$kit/skills"
export VQ_OUTPUTS="$work/outputs" VQ_WORK="$work/work" VQ_PREVIOUS="$work/previous"
export VQ_ENV_FILE="$work/vq-env" VQ_VENV="$cache/venv" VQ_NODE="$cache/node"
EOF
echo "kit_env: wrote $work/vq-env; run '. $work/vq-env' in every shell"
