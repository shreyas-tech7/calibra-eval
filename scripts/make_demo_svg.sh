#!/usr/bin/env bash
# Record scripts/demo_session.sh with asciinema and turn it into docs/demo.svg with svg-term-cli.
# Needs: asciinema (uv tool install asciinema) and node (npx svg-term-cli).
set -euo pipefail
cd "$(dirname "$0")/.."
CAST=$(mktemp -d)/demo.cast
asciinema rec --quiet --overwrite --cols 100 --rows 24 -c "bash scripts/demo_session.sh" "$CAST"
npx --yes svg-term-cli@2.1.1 --in "$CAST" --out docs/demo.svg --window --width 100 --height 24 --no-cursor
echo "wrote docs/demo.svg"
