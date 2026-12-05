# Scope (v2)

## Problem
Teams grade agents with an LLM judge and then trust the judge without checking it. A small judge can
prefer the first answer, reward length, or favour answers from its own model family.

## User
An engineer who runs evals with an LLM judge and wants to know how far to trust it.

## Input, model step, output
- Input: eval cases with a code checker, judge cases with checker labels, and public human preference votes.
- Model step: small open models (Ollama on a GitHub runner) answer tasks and act as judges.
- Output: result JSON, README tables with 95% intervals, a docs site and a judge-audit explorer.

## Version 2 goals
1. Real numbers from three open judges in two or more families, recorded in GitHub Actions.
2. Outside check: judge agreement with public human votes (MT-Bench human judgments), next to the paper's range.
3. Bias table: position, verbosity (length-controlled pairs) and self-preference, each with an interval.
4. `calibra diff` with paired, stratified and cluster bootstrap statistics.
5. Shippable package, release workflow, engineering signals, docs site, write-up, demo.

## Non-goals
- No frontier models, no paid APIs, no hosted service.
- No claims about models other than the ones run.
- No new runtime dependency beyond numpy.

## Data permission
Public data only. MT-Bench human judgments are used under their published license (see docs/DATA.md).
All other cases are synthetic and written by code.

## Human approval points
Merging the pull request, publishing the release, PyPI trusted publisher, Marketplace listing.

## Failure handling
- A failed record job writes its status and log tail to `results/record/<run_id>/status.json`.
- Two failed record runs: log a blocker and fall back as Part 2 says.
- Replay mode never calls a model. A missing fixture stops the run.

## Success measure and pass mark
Every Done-means item in `feature_list.json` passes, or is blocked with a fallback and a human step.
Replay of the committed cache reproduces the README byte for byte in CI.

## Deploy path
PyPI via trusted publishing on a GitHub release (owner switch `PUBLISH_PYPI`). Docs on GitHub Pages.

## Costs
Zero. GitHub Actions minutes are free for public repos. Ollama and the models are free.

## Assumptions
- Hosted runners reach ollama.com and huggingface.co (the cloud VM does not).
- 3B to 4B models fit in 16 GB of runner RAM and run at a few tokens per second.
