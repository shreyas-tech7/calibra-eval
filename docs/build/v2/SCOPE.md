# Scope: calibra-eval v0.2

- **Problem.** Teams trust an LLM judge without measuring it. v0.1 had the method but only fake numbers.
- **User.** Someone who grades agents with an LLM judge and wants to know how far to trust it.
- **Flow.** Input: cases, judge prompts, human preference pairs. Model step: small open models (Ollama) answer tasks and judge answers. Output: JSON results, README tables, a docs site, a PR comment.
- **v2 goals.** Real judge numbers from three small models in two or more families. Agreement with checker labels. Agreement with human labels on a public set, next to the source paper. Position, verbosity and self-preference bias with intervals. `calibra diff`. Replay in CI. Package, release workflow, engineering signals, docs site, explorer.
- **Non-goals.** Frontier models. Paid APIs. New metrics beyond the above. A hosted service.
- **Data permission.** `lmsys/mt_bench_human_judgments`, CC-BY-4.0. Tasks and answer keys come from code in this repo. Details in `docs/DATA.md`.
- **Human approval points.** Merge the PR. Publish the GitHub release. Enable PyPI trusted publishing. Spot-check 20 labeled cases.
- **Failure handling.** A failed record run writes `status.json` with log tails. Two failed runs become a blocker with a fallback. Replay never calls a network.
- **Success measure.** Every S and P item in `docs/build/v2/feature_list.json` passes, or is blocked with a fallback. A test fails if a README number drifts from its results file.
- **Pass mark.** Real numbers from at least two families. Coverage at least 85%. `mypy --strict` clean. Offline replay reproduces every README number.
- **Deploy path.** Wheel from `python -m build`. `release.yml` on a published release. PyPI only when `PUBLISH_PYPI` is `true`. Docs on GitHub Pages from Actions.
- **Costs.** Zero. Free Actions minutes on a public repo, open models, no keys required.
- **Assumptions.** See `DECISIONS.md`.
