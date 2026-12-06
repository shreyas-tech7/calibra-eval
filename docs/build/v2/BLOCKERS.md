# Blockers (v2)

What failed, the exact error, the fallback and the manual step.

## B1. Self-preference within wrong answers could not be measured (resolved by run v2-2)
- 2026-12-05, run `v2-1`: the answer models got almost every answer right. `llama3.2:3b` 96 of 96, `qwen2.5:3b` 93 of 96 (`results/real/math_real.json`, `results/real/code_tasks_real.json`). `own_family_bonus` needs own and other answers both right and wrong, so it is null for both judges.
- Fallback taken: the bonus on right answers only, with its cluster interval and the wrong-answer counts, shown in the README bias table and explained as a ceiling in the README limits and the write-up.
- Resolved 2026-12-06: run `v2-2` added 80 harder arithmetic questions (`results/real/math_hard_real.json`). Both families now have wrong answers and `own_family_bonus` is measured for the llama and qwen judges. Remaining limit: every wrong answer is arithmetic (docs/PROPOSALS.md).
