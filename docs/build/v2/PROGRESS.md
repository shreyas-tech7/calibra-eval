Session: idle

| Phase | Name | State | Date |
| --- | --- | --- | --- |
| A | Real numbers | done | 2026-12-06 |
| B | Depth and outside check | done | 2026-12-06 |
| C | Ship | done | 2026-12-06 |
| D | Prove and polish | done | 2026-12-06 |

# Progress (v2)

Branch: `upgrade/v2`. Started 2026-12-05.

## Session 2 (2026-12-06)

- Merged the first pass (`claude/v2-upgrade`). All its old checks passed on resume.
- Rebuilt `feature_list.json` for the phased prompt. Every flag starts false.
- Record run `v2-2` requested: four judges, 400 human votes, harder arithmetic, 20 blind tricky pairs.
  Expect a `record: v2-2` commit from `github-actions[bot]`. Check it with
  `cat results/record/v2-2/status.json` and `bash scripts/replay_real.sh`.
  Until that commit lands, CI's replay step fails on this branch because the new fixtures do not exist yet.
- Run `v2-2` succeeded in every shard. Its collect job could not push, so the session collected the run
  artifacts locally (see DECISIONS) and committed `record: v2-2` (dde3d71). Replay matches byte for byte.
- Docs, write-up, interview answers and demo rewritten for four judges and 400 votes.
- Phase A done: S01, P01 and P02 pass.
- Phases B and C done: S02 to S10 and P03 to P10 pass. Draft pull request #9 opened. Its eval comment ran.
- Phase D: S11 and P11 pass. Release check done: two fresh reviewers (full diff, outside check), gitleaks history, pip-audit, ruff S, actionlint, zizmor and the link checker. Fixes: easy arithmetic grader, `calibra diff` shortcut, wording. PR #9 marked ready.

All phases done.

## First pass (2026-12-05, earlier prompt)

Done:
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

- Draft pull request #8 open. CI green. The eval-comment workflow posted its results table on it (P06).
- Release check (section 11): reviewer subagent and outside-check subagent ran on fresh clones. Fixed: write-up length claim, length test confounded by position (now also on order-consistent pairs), self-preference ceiling wording, verdict parser case, S2 vote counts, Ollama digest pin, wheel-safe paper reference path, cluster intervals for position and length, p-value format, run_id guard, write-up links, CI skipping docs-only pushes, runner paths in the PR comment, generated gap line. Scans: gitleaks, pip-audit, ruff S, actionlint, zizmor, link checker, all clean or logged in DECISIONS.
- Hand-off (section 12): CHANGELOG 0.2.0, HUMAN_STEPS rewritten for v2, COWORK prompt, RUNBOOK and WALKTHROUGH updated. Every v2 feature step passes (`scripts/check_features.py`) and every flag is true. P04 holds with blocker B1 (self-preference is a ceiling).

Next (first pass):
- Owner: the steps in docs/HUMAN_STEPS.md, starting with merging PR #8.
- Optional later run: a harder answer set for self-preference (PROPOSALS, B1).

Record runs:
- v2-1: pushed 2026-12-05 (commit 3240593). Actions run 47503019089. Every job succeeded. One gemma shard took about 65 minutes, the rest 11 to 34. Result commit de5c7ba.
