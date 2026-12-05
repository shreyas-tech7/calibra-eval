# Blockers (v2)

What failed, the exact error, the fallback and the manual step.

## B1. Self-preference within wrong answers cannot be measured (open)
- 2026-12-05, run `v2-1`: the answer models got almost every answer right. `llama3.2:3b` 96 of 96, `qwen2.5:3b` 93 of 96 (`results/real/math_real.json`, `results/real/code_tasks_real.json`). `own_family_bonus` needs own and other answers both right and wrong, so it is null for both judges.
- Fallback taken: the bonus on right answers only, with its cluster interval and the wrong-answer counts, shown in the README bias table and explained as a ceiling in the README limits and the write-up.
- Next step (no owner action needed to merge): a harder answer set where the answer models fail often, then one more record run. Listed in docs/PROPOSALS.md. docs/HUMAN_STEPS.md notes it as an optional follow-up.
