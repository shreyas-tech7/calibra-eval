# calibra-eval v2 Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans inline, one feature at a time, with
> superpowers:test-driven-development. Steps use checkbox (`- [ ]`) syntax.

**Goal:** Take calibra-eval from v0.1.0-rc1 (fake models only) to v0.2.0 with real open-model judges,
an outside check against public human votes, a bias table, `calibra diff`, and release tooling.

**Architecture:** Real model calls happen only in GitHub Actions (Ollama on the runner). Every call is a
fixture keyed by the SHA-256 of its request. The `collect` job merges the fixtures into gzipped JSON Lines
caches under `results/record/`, replays every real suite offline, and commits results and README. CI and
anyone else replay the same caches for free.

**Tech Stack:** Python 3.11+, numpy, pytest, ruff. Dev only: pytest-cov, hypothesis, mutmut, mypy,
build, twine, mkdocs-material. Ollama in Docker on `ubuntu-latest`.

**Spec:** `docs/build/v2/UPGRADE_PROMPT.md` (Part 1 sections 10 to 13, Part 2).

## Global Constraints
- No runtime dependency beyond numpy. Dev tools go in `[project.optional-dependencies] dev` or `docs`.
- Tests offline. Keep `tests/conftest.py`. Every subprocess has a timeout.
- Never type README numbers. `calibra readme` writes them. A test fails on drift.
- Every action pinned by full SHA. `permissions` least privilege. No `pull_request_target`.
- No names of people in files. Refer to "the owner".
- Real-model numbers first; scripted numbers under "Scripted harness checks".

## Assumptions (also in DECISIONS.md)
- Judges: `qwen2.5:3b`, `llama3.2:3b`, `gemma3:4b`. Answer models: `qwen2.5:3b`, `llama3.2:3b`.
- Human set: `lmsys/mt_bench_human_judgments`, split `human`, turn 1 only, 300 votes sampled with seed 1,
  stratified by the 8 MT-Bench categories (question ids 81 to 160, 10 per category).
- Ties: the judge may answer A, B or C (tie). Each pair is judged in both orders. A side wins only if it
  wins in both orders, otherwise tie (the paper's conservative rule). Agreement with ties (setup S1) and
  without ties (setup S2), as in the paper.

## Review Focus
- Judge reply with extra words, lowercase, punctuation or an empty string: parsed or counted against the judge.
- A gzipped cache read on another machine: same bytes, same results (gzip mtime 0).
- A record job that fails: `status.json` filed with the log tail, other jobs still filed.
- `calibra diff` on two files with different case sets: clear error, exit 2.
- Bootstrap with one cluster or one stratum: no crash, a degenerate interval.

---

### Task 1: First-run files (done in the first commit)
- [x] BASELINE, SCOPE, feature_list, PROGRESS, BLOCKERS, DECISIONS, this plan.

### Task 2: Gzipped fixture store
**Files:** Modify `src/calibra_eval/fixtures.py`. Test `tests/test_fixtures.py`.
- [ ] Test `test_gz_store_roundtrip_is_byte_stable`: save to `x.jsonl.gz` twice, bytes equal, reload equal.
- [ ] `FixtureStore` reads and writes gzip when the path ends in `.gz`, with `mtime=0`.

### Task 3: Real suites and the math eval suite
**Files:** Create `examples/real/*.toml`, `examples/real/math_cases.jsonl` (built by
`scripts/build_examples.py` from the judge math questions, exact-integer checker).
- [ ] Test `test_real_suites_load`: every `examples/real/*.toml` loads and points at `results/record/` caches.

### Task 4: Length-controlled verbosity pairs
**Files:** Modify `src/calibra_eval/judge.py`. Test `tests/test_judge.py`.
- [ ] Test `test_pairwise_verbosity_probe`: a judge that always picks the longer answer scores 1.0; a fair one 0.5.
- [ ] `PAIR_SAME` prompt: two answers of equal correctness, one padded, both orders. Report
  `verbosity_pairs.prefers_longer` (proportion summary over pairs, averaged over both orders).

### Task 5: Human agreement suite (`kind = "human_pairs"`)
**Files:** Create `src/calibra_eval/human.py`, `scripts/prepare_mt_bench.py`. Test `tests/test_human.py`.
- [ ] Tests: `parse_tri("A")=="A"`, `parse_tri("[[C]]")=="C"`; conservative combine; agreement S1/S2 on a toy set.
- [ ] `run_human_pairs(rows, ask, seed, n_boot) -> dict` with agreement S1 and S2, kappa, cluster bootstrap by question.

### Task 6: Self-preference suite (`kind = "self_preference"`)
**Files:** Create `src/calibra_eval/selfpref.py`. Test `tests/test_selfpref.py`.
- [ ] Replays the answer suites, collects (question, generator family, passed, answer), asks each judge
  pointwise, reports own-minus-other acceptance within correct and within wrong answers, cluster bootstrap.

### Task 7: Record workflow
**Files:** Create `.github/workflows/record.yml`, `record/request.json`, `scripts/record_ci.py`.
- [ ] Test `test_record_plan_matrix`: plan output lists every judge and shard; collect files status.json.
- [ ] Push, wait for `record: <run_id>`, replay, check numbers.

### Task 8: `calibra diff` and bootstrap variants (P05)
**Files:** Create `src/calibra_eval/diff.py`; modify `stats.py`, `cli.py`. Tests `tests/test_diff.py`,
`tests/test_bootstrap_coverage.py` (hypothesis).
- [ ] `stratified_bootstrap_ci(values, strata, ...)`, `cluster_bootstrap_ci(values, clusters, ...)`, McNemar exact test.

### Task 9 to 15: S04 package and release, S05 signals, S06 docs site and explorer (P07), S07 write-up,
S08 demo, S09 clean repo, S10 to S12. Each follows the feature loop in section 6 of the spec.
