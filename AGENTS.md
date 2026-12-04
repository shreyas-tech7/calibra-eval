# AGENTS.md

Paired with README.md. Update both when behavior changes.

## What this repo is
`calibra-eval` is a small Python library and `calibra` command. It runs agent evals offline from recorded
fixtures and measures how far an LLM judge can be trusted: agreement with checker labels and with human
labels, Cohen's kappa, position, verbosity and self-preference bias, bootstrap intervals, paired statistics.

## Read in this order
1. `AGENTS.md` (this file)
2. `docs/build/v2/PROGRESS.md`, `BLOCKERS.md`, `DECISIONS.md`, `feature_list.json`
3. `docs/build/v2/UPGRADE_PROMPT.md` (the standing brief)
4. v1 history is in `docs/build/v1/`

## Commands
- `./init.sh`: venv, install, ruff, all tests offline. Run before and after any change.
- `.venv/bin/calibra run examples/*/suite.toml`: replay the example suites into `results/`.
- `.venv/bin/calibra readme` and `calibra readme --check`: README tables from `results/`.
- `.venv/bin/calibra audit analyze ...`: replay the real-judge audit from the committed cache.
- `.venv/bin/calibra diff a.json b.json`: paired comparison of two result files.
- `.venv/bin/python scripts/check_links.py`: link checker.
- `bash scripts/replay_twice.sh`: byte-identical replay check.

## Rules
- Never type numbers into the README. Run `calibra readme`.
- Never change `tests/reference/` values to make a test pass.
- Tests run offline. `tests/conftest.py` blocks non-local sockets.
- Fixture key = SHA-256 of canonical request JSON.
- Every subprocess call has a timeout. Never print or commit a key.
- No personal names in files. Say "the owner".
- Real-model runs happen in `.github/workflows/record.yml`, started by committing `record/request.json`.

## Layout
`src/calibra_eval/` code, `tests/` offline tests, `examples/` suites and cases, `results/` result JSON and the
record cache, `data/` sampled public data, `scripts/` builders and checks, `docs/` docs site sources,
`record/` the record request.

## Do not read
`.venv/`, `examples/*/fixtures*.jsonl`, `results/record/**/*.gz`, `logs/`, `graphify-out/`.
