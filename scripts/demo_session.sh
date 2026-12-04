#!/usr/bin/env bash
# The commands shown in the README recording. Runs offline from the committed cache.
set -e
cd "$(dirname "$0")/.."
say() { printf '\n\033[1;32m$ %s\033[0m\n' "$*"; sleep 0.6; eval "$@"; sleep 1.2; }
say ".venv/bin/calibra --version"
say ".venv/bin/calibra audit analyze --check"
say ".venv/bin/calibra readme --check"
say ".venv/bin/calibra diff results/code_tasks.json results/seed2/code_tasks.json | head -12"
