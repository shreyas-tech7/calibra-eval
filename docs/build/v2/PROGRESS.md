# Progress (v2)

Branch: `claude/v2-upgrade`. Started 2026-12-05.

## Done
- First-run files: BASELINE, SCOPE, feature_list, PLAN, DECISIONS, BLOCKERS.
- Real-model measurement code: human agreement (`human.py`), self-preference (`selfpref.py`), length-controlled pairs, sharded gzip fixtures, cluster and stratified bootstrap, `calibra diff` with McNemar.
- Record lane: `.github/workflows/record.yml`, `scripts/record_ci.py`, `scripts/ollama_up.sh`, `scripts/prepare_mt_bench.py`, suites in `examples/real/`.
- Record run `v2-1` succeeded and committed `record: v2-1` (de5c7ba): 3 judges, 2 answer models, 300 MT-Bench votes, replay cache in `results/record/`.
- Local replay matches the committed `results/real/` byte for byte (`scripts/replay_real.sh`). CI runs the same check.
- README rewritten with real tables, outside check, before and after, demo gif. `calibra readme` writes every number.
- Packaging 0.2.0, release workflow, coverage floor, Hypothesis tests, mutmut report, mypy strict, CodeQL, Scorecard, Dependabot, zizmor.
- Docs site with generated results and CLI pages and the judge explorer. `scripts/check_explorer.js` runs the explorer in docs.yml.
- Write-up (`docs/writeup.md`), WALKTHROUGH and INTERVIEW_QA (answers 17 to 23) for v2.
- Fixes after the record run: strict JSON (NaN to null), right-answer self-preference fallback, explorer stats keys.

## Next
- Release check (section 11): reviewer subagent, scans, humanizer, outside-check subagent.
- Open the draft pull request, watch eval-comment post (P06), rewrite HUMAN_STEPS, COWORK prompt.

## Record runs
- v2-1: pushed 2026-12-05 (commit 3240593). Actions run 47503019089. Every job succeeded. One gemma shard took about 65 minutes, the rest 11 to 34. Result commit de5c7ba.
