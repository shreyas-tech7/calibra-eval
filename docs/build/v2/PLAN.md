# Plan (v2)

Assumptions are in DECISIONS.md. Order follows the critical path: the record lane has wall-clock cost, so it goes first.

1. **Record lane (P01 to P04, S01).**
   - `calibra audit` module: builds every request from data files, so record and replay hit the same fixture keys.
   - Stages: `prepare` (MT-Bench sample, 300 items stratified by category), `answers` (2 families on checker-known tasks), `human` and `checker` judging (3 judges, both orders), `analyze` (replay only).
   - `record.yml`: prepare, answers, judge matrix (model x shard), collect. Collect merges gzipped fixtures, runs analyze, writes README tables, commits `record: <run_id>`.
2. **Stats (P05).** `calibra diff`, stratified and cluster bootstrap, McNemar, hypothesis coverage tests.
3. **Action and explorer (P06, P07).**
4. **Engineering (S04, S05).** mypy strict, coverage floor, mutmut, release, CodeQL, Scorecard, Dependabot, SHA pins.
5. **Docs (S03, S06 to S11).** Clean root, mkdocs site, design, runbook, write-up, demo, study kit.
6. **Release check and hand-off (S12).**
