# Design

## Context

Teams grade agents and chatbots with an LLM judge. They often trust the judge without checking it. A judge can lean on the answer order, reward length, or favor answers written by its own model family. Most eval tools report a pass rate. Few report how far the judge itself can be trusted, and fewer give an interval.

calibra-eval started as an offline eval runner with recorded fixtures. Version 0.1 had the method but only fake models. Version 0.2 adds real open models, a public human-labeled set and a bias table.

## Goals

- Measure a judge against labels it did not write: code checkers and public human votes.
- Report every number with an interval, using a resampling unit that matches the data.
- Make every number reproducible offline from a committed cache.
- Cost nothing to run.

## Non-goals

- Frontier models. The audit uses small open models on a CPU.
- A hosted service or a dashboard with accounts.
- New metrics beyond agreement, kappa and the three bias probes.
- Prompt tuning for the judges. One fixed prompt per probe, so results compare across judges.

## Design

```mermaid
flowchart LR
  P[prepare: sample 300 human votes] --> H[judge-human matrix]
  A[answers: two families on checker tasks] --> C[judge-checker matrix]
  H --> M[collect: merge fixtures]
  C --> M
  M --> R[analyze: replay only]
  R --> J[results/real/audit.json]
  J --> T[README, docs site, explorer, PR comment]
```

**Record and replay.** Every model call becomes a fixture keyed by the SHA-256 of its canonical request. Recording happens in `.github/workflows/record.yml` on a hosted runner with Ollama. Analysis reads only the merged cache, so anyone can rerun it with no network. CI replays the cache and fails if `results/real/audit.json` differs.

**Requests are built from data.** `calibra_eval/audit.py` builds every prompt from files in the repo, so record and replay produce the same keys. A shard is every n-th prompt of a fixed list.

**Three kinds of label.**

1. Checker labels. Math answers are computed by Python. Code answers run hidden unit tests. JSON answers go through a schema and a ground truth.
2. Human labels. Votes from the MT-Bench human judgments, stratified by category.
3. Equal-correctness pairs. Two answer sets that a checker scored the same, used to isolate verbosity and self-preference.

**Statistics.** Agreement and kappa use a percentile bootstrap. Human agreement resamples whole questions, because several votes share a question. `calibra diff` adds a stratified bootstrap by task type, a cluster bootstrap by question and an exact McNemar test. Coverage tests check these intervals on synthetic data with a known answer.

**Unreadable verdicts count against the judge.** If the judge's reply cannot be parsed, the case is scored as wrong. An unreadable reply must never look better than a wrong one.

## Alternatives weighed

| Choice | Alternative | Why this one |
| --- | --- | --- |
| Ollama on the runner | A free hosted API with a key | No key, no rate limits, the whole run is public and repeatable |
| Native `/api/chat` | The OpenAI-compatible `/v1` route | `num_ctx` can be fixed, and exact token counts come back |
| Cluster bootstrap by question | Plain bootstrap over votes | Votes on one question are not independent. Plain resampling is too narrow |
| Judge ties as wrong in S2 | Drop judge ties | Dropping them lets a judge look better by abstaining |
| Fixtures in the repo | Re-run models in CI | Free, offline, byte-identical |
| numpy only at runtime | scipy for tests | One dependency, and the tests we need are short |

## Trade-offs

- A 3B model on a CPU is slow, so the human sample is 300 votes and each message is cut to 800 characters. The cut changes the task a little compared with the paper.
- Three judges and two answerers is a small design. Self-preference rests on about as many answer pairs as the checker tasks allow.
- Temperature 0 with a fixed seed makes a run repeatable on one machine. Another CPU or Ollama version may differ in a few tokens.

## Risks

- The human labels carry their own noise. The paper reports 81% agreement between two humans on non-tie votes, so no judge can be expected to go far past that.
- Model tags can change upstream. Each results file stores the tag and the digest from `ollama list`.
- A dataset license can change. The license is recorded in `docs/DATA.md` with the revision.
