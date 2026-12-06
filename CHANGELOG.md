# Changelog

## v0.2.0 (unreleased)

Real models, an outside check and a docs site.

- Record lane in GitHub Actions: Ollama on the free runner, three small open judges from three families, two answer-model families, sharded judge jobs, results committed back by the workflow. Fixtures are saved even when a run stops.
- Outside check: each judge against a seeded, stratified sample of MT-Bench first-turn human votes, with question-level cluster bootstrap intervals, next to the agreement the source paper reports.
- Bias table: position flips on swap, preference for the longer of two equal answers, and self-preference across model families, each with an interval and a plain verdict.
- `calibra ensemble`: majority and swap-and-average ensembles against the best single judge under the same rule, with the price per verdict.
- `calibra card <judge>`: a one-page judge card with recommended and ruled-out uses, each from a rule printed on the card.
- `calibra import-inspect` and `export-inspect`: read and write Inspect AI `.json` logs, with no Inspect dependency.
- Twenty tricky pairs with a known winner, written by an agent that saw no judge output, and 80 harder arithmetic questions with answers computed by code.
- `calibra diff a.json b.json`: paired comparison of two judges or two eval runs with a stratified or cluster bootstrap and an exact McNemar test.
- Statistics: cluster and stratified bootstrap. Hypothesis tests check interval coverage on synthetic data with a known answer.
- Engineering: `mypy --strict` clean, coverage floor of 85% in CI, mutation testing on the statistics and verdict parser code, CodeQL, OpenSSF Scorecard, Dependabot, zizmor, every action pinned by SHA.
- Package: version 0.2.0, SPDX license metadata, Python 3.11 to 3.13 in CI, wheel smoke test in a fresh venv, release workflow with opt-in PyPI trusted publishing.
- Docs site on GitHub Pages: home, quickstart, generated results and CLI pages, design doc, runbook, data sources and a judge explorer.
- Repo tidy: v1 build files under `docs/build/v1/`, eval cases under `tests/evals/`, the owner named by role only.
- Release check fixes: result files are strict JSON (null, not NaN). Length bias is also reported on order-consistent pairs, because the plain share mixed length with position. Position and length shares get question-level intervals. Self-preference falls back to right answers when the answer models make too few mistakes, and the README calls the result a ceiling. Verdict parsers accept lower-case letters. The README gap to the paper is generated, not typed. The record plan refuses a `run_id` that already has results, and the Ollama image is pinned by digest. CI no longer skips docs-only pushes.

## v0.1.0-rc1 (2026-11-20)

First release candidate.

- Cases in JSON Lines, suites in TOML. Checkers: exact, regex, JSON schema (built in), unit test.
- Targets: Python function, shell command, OpenAI-compatible model over urllib, fake models.
- Runner with parallel workers and a disk cache.
- Record and replay with fixtures keyed by SHA-256 of the canonical request JSON.
- Statistics: mean and SE, normal and bootstrap intervals, pass@k with intervals, paired
  differences, percent agreement and Cohen's kappa. Hand-computed reference tests.
- Judge calibration with position and verbosity bias probes.
- Cost and latency summary with an optional price table.
- Reports: terminal, JSON, static HTML, pull request comment, generated README tables.
- Three example suites with fixtures. GitHub Action for the PR comment.
- Release check fixes: unreadable judge verdicts count against the judge, first-word verdict
  parsing, cache keyed by file contents, retries and saved fixtures on provider errors, numpy pin.
- Not done: a real-model run (no provider was reachable from the build machine).

Release commit: 1129e348b2925e8540d600a6e0ad90685049e291

The commits after it only record this SHA and the hand-off notes. Tag this commit.
