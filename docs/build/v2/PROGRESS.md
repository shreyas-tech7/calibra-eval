# Progress (v2)

Branch: `claude/v2-upgrade`. Started 2026-12-05.

## Done
- First-run files: BASELINE, SCOPE, feature_list, PLAN, DECISIONS, BLOCKERS.
- Real-model measurement code: human agreement (`human.py`), self-preference (`selfpref.py`), length-controlled pairs, sharded gzip fixtures, bootstrap helpers. Tests pass.
- Record lane: `.github/workflows/record.yml`, `scripts/record_ci.py`, `scripts/ollama_up.sh`, `scripts/prepare_mt_bench.py`, `record/request.json`, suites in `examples/real/`.

## Next
- Wait for `record: v2-1` commit on this branch. If it fails, read `results/record/v2-1/status.json`, fix, bump run_id.
- Meanwhile: P05 `calibra diff`, S04 packaging, S05 gates, S06 docs.

## Record runs
- v2-1: pushed 2026-12-05 (commit 3240593). Actions run 47503019089. prepare passed.
