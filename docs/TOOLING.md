# Tooling

| Tool | Use | Status |
| --- | --- | --- |
| uv, ruff, pytest, pytest-cov, hypothesis | tests and lint | used |
| mypy | `mypy --strict src` | used, clean |
| mutmut | mutation score on `stats.py` and `judge.py` | used, see README |
| gitleaks | secret scan before every commit | used |
| pip-audit | dependency audit | used |
| actionlint, zizmor | workflow lint | used, run with `--offline` because the build VM cannot reach the GitHub API for action tags |
| graphify | code graph | installed, see notes in `docs/build/v2/PROGRESS.md` |
| pre-commit | runs gitleaks on commit | used |
| mkdocs-material | docs site | used |
| asciinema, agg | terminal recording | see `scripts/make_demo.sh` |
| Skill installs from third-party repos | | not tried. Cloud sessions refuse them |
