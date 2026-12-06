#!/usr/bin/env bash
# The commands shown in the README recording. scripts/make_demo.sh runs this under asciinema.
# Everything replays from committed fixtures: no key, no network, no model.
set -uo pipefail
cd "$(dirname "$0")/.."
OUT=$(mktemp -d)
trap 'rm -rf "$OUT"' EXIT
show() {
  local cmd="$*"
  printf '\033[1;32m$\033[0m %s\n' "${cmd//$OUT//tmp/out}"
  sleep 0.6
  eval "$@" 2>&1 | sed "s|$OUT|/tmp/out|g"
  echo
  sleep 1.6
}
export COLUMNS=110
show "calibra --version"
if ls results/real/judge_*.json >/dev/null 2>&1; then
  J=$(ls examples/real/judge_*.toml | head -1)
  show "calibra run --out $OUT $J | head -40"
  F=$(ls results/real/judge_*.json | head -2 | tr '\n' ' ')
  show "calibra diff $F | head -20"
else
  show "calibra run --out $OUT examples/judge_calibration/suite.toml | head -30"
fi
show "calibra readme --check"
