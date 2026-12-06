#!/usr/bin/env bash
# Replay the committed real-model cache (results/record/) and check the JSON matches results/real/.
# No model and no network: every answer comes from the gzipped fixtures.
set -euo pipefail
cd "$(dirname "$0")/.."
CAL=${CAL:-.venv/bin/calibra}
if ! ls results/record/judge_*.jsonl.gz >/dev/null 2>&1; then
  echo "no real-model cache committed yet (results/record/judge_*.jsonl.gz); nothing to replay"
  exit 0
fi
OUT=$(mktemp -d)
trap 'rm -rf "$OUT"' EXIT
$CAL run --out "$OUT" examples/real/*.toml > /dev/null
$CAL ensemble --results "$OUT" --out "$OUT/ensembles.json" > /dev/null
status=0
for f in "$OUT"/*.json; do
  name=$(basename "$f")
  if cmp -s "$f" "results/real/$name"; then echo "matches committed results/real/$name"
  else echo "DIFFERS from committed results/real/$name"; status=1; fi
done
exit $status
