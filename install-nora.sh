#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
NORA_DIR="${NORA_DIR:-$PWD/nora}"
command -v docker >/dev/null || { echo 'Install Docker on the Linux host first.' >&2; exit 1; }
docker info >/dev/null
if [[ ! -d "$NORA_DIR/.git" ]]; then
  git clone "${NORA_REPO:-https://bitbucket.org/reisert/dpx.git}" "$NORA_DIR"
fi
cd "$NORA_DIR"
if [[ ! -f conf/main.conf ]]; then ./install; fi
printf '\nReview DPXUSER and DPXGROUP in %s/conf/main.conf.\n' "$NORA_DIR"
printf 'Then run:\n  cd %q\n  ./dpxcontrol docker build\n  ./dpxcontrol start\n  ./dpxcontrol status\n' "$NORA_DIR"
