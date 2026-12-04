# Baseline (v0.1.0-rc1), measured 2026-12-04

Commands: `./init.sh`, `pytest --cov=src/calibra_eval`, `mypy --strict src`, `calibra readme --check`.

| Measure | v0.1.0-rc1 |
| --- | --- |
| Tests | 92 passed (the brief says 83, the real count is 92) |
| Line coverage on `src/` | 93% (961 statements, 68 missed) |
| `ruff check src tests scripts` | clean |
| `mypy --strict src` | 141 errors in 16 files |
| Mutation score (mutmut) | not measured. `scripts/mutation_check.py` catches 7 of 7 hand-made bugs |
| CI badge | CI workflow green on `cleanup/2026-12` |
| README matches results | yes (`calibra readme --check`) |
| Real-model numbers | none |

## README headline numbers and where they come from

All come from deterministic simulators (`fake:` models), not language models.

- code_tasks: strong 0.900, weak 0.575 pass rate (fake:coder-strong, fake:coder-weak).
- json_extract: 0.883 pass rate (fake:extractor).
- judge_calibration: agreement 0.764, kappa 0.528 (fake:judge-sim).
- Position, verbosity: designed noise in the simulator.

Human agreement, self-preference, `calibra diff` and stratified or cluster bootstrap did not exist.
