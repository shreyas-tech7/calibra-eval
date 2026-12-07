# Tooling

The checks that guard calibra-eval, where each one runs and what it found.

| Tool | Where | What it checks |
| --- | --- | --- |
| pytest | `./init.sh`, CI on Python 3.11 to 3.13 | every test, offline. `tests/conftest.py` blocks network calls. |
| pytest-cov | CI | line coverage of `src/` must stay at 85% or more |
| hypothesis | `tests/test_properties.py`, `tests/test_bootstrap_coverage.py` | verdict parsers, statistics, and interval coverage on synthetic data with a known answer |
| mutmut | by hand, see below | that the tests notice small changes to `stats.py` and the verdict parsers |
| mypy | CI | `mypy --strict src/` passes |
| ruff | `./init.sh` | lint rules E, F, I, B and UP |
| zizmor | CI | workflow security findings at medium or higher |
| actionlint | by hand | workflow syntax |
| gitleaks | CI and before every commit | no secrets in the history |
| CodeQL | `.github/workflows/codeql.yml` | Python and Actions code scanning |
| OpenSSF Scorecard | `.github/workflows/scorecard.yml` | repository security practices |
| Dependabot | `.github/dependabot.yml` | pip and GitHub Actions updates, weekly |
| inspect_ai 0.3.295 | by hand, see below | that calibra imports a real Inspect log and Inspect reads calibra's exports |
| build and twine | CI `wheel` job | the sdist and wheel build, metadata passes `twine check --strict`, and the wheel installs and runs in a fresh venv |

## Inspect AI format check

Inspect is not a dependency, so CI tests the interop against a committed log
(`tests/fixtures/inspect_log.json`). This checks both directions against the library itself, in a
throwaway environment:

```bash
uv run --no-project --with inspect_ai==0.3.295 --with numpy python scripts/check_inspect_format.py
```

## Mutation testing

```bash
.venv/bin/mutmut run --paths-to-mutate src/calibra_eval/stats.py
.venv/bin/mutmut results
```

Run the same for `judge.py` and `human.py`, then `python scripts/mutmut_report.py` with each saved
`.mutmut-cache`. The score is in the README and the surviving lines are listed in
`docs/build/v2/mutmut.md`. Most are prompt text, which only the committed fixtures pin, and report
keys. Run mutmut in a copy of the repo, because it edits files in place.

## Every action is pinned

Each third-party action is pinned to a full commit hash with its version in a comment. Every
workflow sets `permissions: {}` at the top and grants the least each job needs. No workflow uses
`pull_request_target`, and the record workflow never runs on pull requests.
