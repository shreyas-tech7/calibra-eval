# Baseline (v0.1.0-rc1)

Measured on 2026-12-05 from `main` at commit `71790e2`, on the cloud VM (Python 3.13, 4 CPUs).
Every value below comes from a command run in this session.

| Measure | Value | Command |
| --- | --- | --- |
| Tests | 103 passed | `.venv/bin/python -m pytest` |
| Line coverage on `src/` | 93% (965 statements, 68 missed) | `pytest --cov=src/calibra_eval` |
| Lint | clean | `ruff check src tests scripts` |
| Type check | `mypy --strict src/`: 142 errors in 16 files | `mypy --strict src/` |
| Mutation testing | no mutmut run. `scripts/mutation_check.py` catches 7 of 7 hand-written mutants | `python scripts/mutation_check.py` |
| CI badge | green (`CI` on `main`, 2026-12-05) | `gh api repos/<owner>/calibra-eval/actions/runs` |
| Real-model runs | none. F15 and F16 false | `feature_list.json` |

## README headline numbers in v0.1

Every number in the v0.1 README comes from a deterministic fake model (`fake:...`), not a language model.

| Number | Value | Source | Lane |
| --- | --- | --- | --- |
| code_tasks pass rate, strong | 0.900 [0.800, 0.975] | `results/code_tasks.json` | fake |
| code_tasks pass rate, weak | 0.575 [0.412, 0.725] | `results/code_tasks.json` | fake |
| json_extract pass rate | 0.883 [0.800, 0.967] | `results/json_extract.json` | fake |
| Judge agreement with checker labels | 0.764 [0.667, 0.848] | `results/judge_calibration.json` | fake |
| Judge Cohen's kappa | 0.528 [0.337, 0.698] | `results/judge_calibration.json` | fake |
| Position: same pick after swap | 0.500 [0.333, 0.667] | `results/judge_calibration.json` | fake |
| Verbosity: padded minus raw, wrong answers | +0.306 [0.134, 0.477] | `results/judge_calibration.json` | fake |

No number in v0.1 was compared with anything outside the repo.
