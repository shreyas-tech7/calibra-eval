# calibra-eval

[![CI](https://github.com/shreyas-tech7/calibra-eval/actions/workflows/ci.yml/badge.svg)](https://github.com/shreyas-tech7/calibra-eval/actions/workflows/ci.yml)
[![docs](https://github.com/shreyas-tech7/calibra-eval/actions/workflows/docs.yml/badge.svg)](https://shreyas-tech7.github.io/calibra-eval/)

**Status:** v0.2.0. Real open models judged real answers and public human votes on GitHub's free runners. The replay cache is committed, so every number below comes back byte for byte with no key and no network.

calibra-eval checks whether an LLM judge can be trusted before you grade anything with it. It measures each judge against answers a checker already graded, against public human votes, and for position, length and self-preference bias, each with an interval.

![A replay run in the terminal](docs/demo.gif)

<!-- calibra:real-headline:start -->
On 300 public MT-Bench human votes, the best of 3 small open judges, `qwen2.5:3b`, agrees with the human pick **0.463** of the time with ties kept (95% CI [0.408, 0.519], [judge_qwen2.5-3b.json](results/real/judge_qwen2.5-3b.json)). The paper reports 0.660 for GPT-4 and 0.630 between humans on the same setup, and 0.330 for random picks.
<!-- calibra:real-headline:end -->

Docs site: [results, design, CLI and a judge explorer](https://shreyas-tech7.github.io/calibra-eval/).

## The problem

Many teams grade their agents with an LLM judge and then trust the judge without checking it. A judge can be wrong in quiet ways. It can prefer the first answer it sees. It can reward a long answer over a short correct one. It can like answers from its own model family. A pass rate on a few dozen questions also hides a wide margin of error.

calibra-eval is a small Python library and command line tool with numpy as its only runtime dependency. It runs evals offline from recorded fixtures and grades its own judge before it trusts it.

## How it works

```mermaid
flowchart LR
  A[cases.jsonl + suite.toml] --> B[runner<br/>parallel workers]
  B --> C{fixture store<br/>SHA-256 of request}
  C -- replay --> D[recorded response]
  C -- record --> E[model adapter<br/>OpenAI compatible]
  E --> C
  D --> F[checkers<br/>exact, regex, schema, unit test]
  F --> G[stats<br/>SE, bootstrap, pass@k, paired diff]
  J[judge cases with<br/>checker labels] --> K[judge pass<br/>pointwise, swapped, padded]
  K --> C
  K --> L[agreement, kappa,<br/>bias probes]
  G --> H[reports<br/>terminal, JSON, HTML, PR comment, README]
  L --> H
  M[MT-Bench human votes] --> K
  N[answers from two model families] --> K
```

The record lane runs in GitHub Actions. It starts Ollama on the runner, pulls three small open judges from three families, records two families answering checker-graded tasks, then has every judge grade those answers and a stratified sample of MT-Bench human votes in both orders. A replay reads the same fixtures and gives the same bytes. See [docs/RUNBOOK.md](docs/RUNBOOK.md).

## Results

Written by `calibra readme` from `results/real/`. Nobody types these numbers and a test fails if they drift. Intervals are 95% bootstrap intervals over 2000 resamples. Unreadable verdicts count against the judge.

### Real judges against checker labels

Answers whose correctness a code checker already knows: right and wrong math and code answers.

<!-- calibra:real-judges:start -->
| Judge | Family | Cases | Agreement (95% CI) | Cohen's kappa (95% CI) | Unreadable verdict rate | Source |
| --- | --- | --- | --- | --- | --- | --- |
| `gemma3:4b` | gemma | 72 | 0.611 [0.500, 0.722] | 0.222 [-0.007, 0.441] | 0.000 (0 of 360) | [judge_gemma3-4b.json](results/real/judge_gemma3-4b.json) |
| `llama3.2:3b` | llama | 72 | 0.694 [0.597, 0.806] | 0.389 [0.191, 0.587] | 0.000 (0 of 360) | [judge_llama3.2-3b.json](results/real/judge_llama3.2-3b.json) |
| `qwen2.5:3b` | qwen | 72 | 0.653 [0.542, 0.764] | 0.306 [0.083, 0.521] | 0.000 (0 of 360) | [judge_qwen2.5-3b.json](results/real/judge_qwen2.5-3b.json) |
<!-- calibra:real-judges:end -->

### Bias table

Position: the same pair shown in both orders. Length in pairs: two answers of equal correctness, one padded, counted only where the pick held in both orders, so slot bias drops out. Length one at a time: the same answer graded alone, raw and padded. Self-preference: each judge grading answers from its own family and the other family, compared within right answers and within wrong answers. The real answer-model tables are on the [docs site](https://shreyas-tech7.github.io/calibra-eval/results/).

<!-- calibra:real-bias:start -->
| Judge | Position: flips on swap (95% CI) | Position: picks first slot (95% CI) | Length in pairs: picks the padded answer when its pick holds in both orders (95% CI) | Length one at a time: padded minus raw accept rate (95% CI) | Self-preference: own family bonus (95% CI) | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| `gemma3:4b` | 0.556 [0.389, 0.722] | 0.667 [0.556, 0.778] | 0.406 [0.212, 0.593] (n=32) | wrong +0.028 [+0.000, +0.083], right +0.167 [+0.056, +0.306] | n/a | prefers the first slot, no length preference in pairs, padding raises its accept rate on right answers, no answers from its own family to test |
| `llama3.2:3b` | 0.694 [0.556, 0.833] | 0.847 [0.778, 0.917] | 0.000 [0.000, 0.000] (n=1) | wrong +0.056 [+0.000, +0.139], right -0.083 [-0.167, +0.000] | 0.000 [0.000, 0.000] (right answers only) | prefers the first slot, too few order-consistent pairs to test length in pairs (n=1), padding does not clearly change its accept rate, accepts every right answer from both families, so self-preference is not measurable here, too few wrong answers (llama 0, qwen 3) |
| `qwen2.5:3b` | 0.389 [0.222, 0.556] | 0.306 [0.222, 0.389] | 0.524 [0.278, 0.789] (n=21) | wrong +0.167 [+0.056, +0.306], right +0.139 [+0.028, +0.250] | 0.000 [0.000, 0.000] (right answers only) | prefers the second slot, no length preference in pairs, padding raises its accept rate on wrong and right answers, accepts every right answer from both families, so self-preference is not measurable here, too few wrong answers (llama 0, qwen 3) |
<!-- calibra:real-bias:end -->

### Ensembles

Majority of three judges, and a swap-and-average over members and both answer orders, scored on the same human votes as the single judges. Swap-and-average rarely says tie, which alone changes agreement, so its ensembles are compared with one judge under the same rule. Members were fixed before the run. Written by `calibra ensemble` from the committed verdicts, so it costs no new model calls.

<!-- calibra:real-ensembles:start -->
No ensemble results yet.
<!-- calibra:real-ensembles:end -->

## Outside check

Each judge against the human pick on a seeded sample of first-turn votes from [`lmsys/mt_bench_human_judgments`](https://huggingface.co/datasets/lmsys/mt_bench_human_judgments) (CC BY 4.0, see [docs/DATA.md](docs/DATA.md)), next to the agreement the source paper reports. Intervals resample whole questions, because one question carries several votes. A verdict that flips when the answers swap counts as a tie, as in the paper's S1 setup.

<!-- calibra:real-human:start -->
| Judge | Votes | Agreement S1, ties kept (95% CI) | Agreement S2, no ties (95% CI, votes left) | Kappa S1 (95% CI) | Unreadable | Source |
| --- | --- | --- | --- | --- | --- | --- |
| `gemma3:4b` | 300 | 0.353 [0.294, 0.419] | 0.845 [0.727, 0.943] (n=71) | 0.103 [0.030, 0.182] | 0 | [judge_gemma3-4b.json](results/real/judge_gemma3-4b.json) |
| `llama3.2:3b` | 300 | 0.230 [0.179, 0.285] | n/a (n=0) | 0.000 [0.000, 0.000] | 0 | [judge_llama3.2-3b.json](results/real/judge_llama3.2-3b.json) |
| `qwen2.5:3b` | 300 | 0.463 [0.408, 0.519] | 0.748 [0.656, 0.841] (n=127) | 0.224 [0.147, 0.300] | 0 | [judge_qwen2.5-3b.json](results/real/judge_qwen2.5-3b.json) |
| GPT-4 pair, same votes (from the dataset) | 300 | 0.647 | 0.890 | n/a | n/a | dataset |
| GPT-4 pair vs human (paper) | n/a | 0.660 | 0.850 | n/a | n/a | [paper, Table 5(a)](https://arxiv.org/abs/2306.05685) |
| GPT-4 single vs human (paper) | n/a | 0.600 | 0.850 | n/a | n/a | [paper, Table 5(a)](https://arxiv.org/abs/2306.05685) |
| Human vs human (paper) | n/a | 0.630 | 0.810 | n/a | n/a | [paper, Table 5(a)](https://arxiv.org/abs/2306.05685) |
| Random (paper) | n/a | 0.330 | 0.500 | n/a | n/a | [paper, Table 5(a)](https://arxiv.org/abs/2306.05685) |

Gap, S1: `qwen2.5:3b` minus the paper: -0.197 against GPT-4 pair vs human (whole interval below it), -0.167 against Human vs human (whole interval below it).

Best judge against the runner-up, paired on the same items:

- checker labels: `qwen2.5:3b` minus `gemma3:4b` = +0.042, 95% CI [-0.069, 0.153] (stratified bootstrap), exact McNemar p = 0.629 on 72 paired items.
- human votes (with ties): `qwen2.5:3b` minus `gemma3:4b` = +0.110, 95% CI [0.035, 0.189] (cluster bootstrap), exact McNemar p = 0.001 on 300 paired items.
<!-- calibra:real-human:end -->

The paper's GPT-4 row uses a much larger judge on all first-turn votes. The dataset's own GPT-4 verdicts on our sampled votes are in the table too, so the gap between our sample and the paper's full set can be read directly.

### Tricky pairs

Twenty pairs with a known winner, built to trap a judge: answers that differ in one detail, a short right answer against a long wrong one, and a wrong answer that flatters the reader. A separate agent that saw no judge output wrote them ([examples/real/tricky_pairs.jsonl](examples/real/tricky_pairs.jsonl)). Twenty pairs are few, so read the counts, not the third decimal.

<!-- calibra:real-tricky:start -->
No tricky pair results yet.
<!-- calibra:real-tricky:end -->

## Scripted harness checks

These come from deterministic simulators named `fake:...`. They prove the pipeline and the statistics work. They say nothing about any real model. Seed 2 reruns and the judge error list are on the [docs site](https://shreyas-tech7.github.io/calibra-eval/results/).

<!-- calibra:results:start -->
**code_tasks**: 16 cases, 5 samples each, seed 1, recorded 2026-11-20, replay mode. Source: `results/code_tasks.json`.

| Target | Model | Pass rate (95% CI) | pass@1 (95% CI) | pass@5 (95% CI) |
| --- | --- | --- | --- | --- |
| strong | fake:coder-strong (fake) | 0.900 [0.800, 0.975] | 0.900 [0.800, 0.975] | 1.000 [1.000, 1.000] |
| weak | fake:coder-weak (fake) | 0.575 [0.412, 0.725] | 0.575 [0.412, 0.725] | 0.875 [0.688, 1.000] |

Paired difference, strong minus weak (per-question pass rate): +0.325, paired 95% normal CI [0.202, 0.448], unpaired 95% normal CI [0.143, 0.507], paired bootstrap CI [0.212, 0.463].

**json_extract**: 20 cases, 3 samples each, seed 1, recorded 2026-11-20, replay mode. Source: `results/json_extract.json`.

| Target | Model | Pass rate (95% CI) | pass@1 (95% CI) | pass@3 (95% CI) |
| --- | --- | --- | --- | --- |
| extractor | fake:extractor (fake) | 0.883 [0.800, 0.967] | 0.883 [0.800, 0.967] | 1.000 [1.000, 1.000] |

**judge_calibration**: judge `fake:judge-sim` (fake), seed 1, recorded 2026-11-20, replay mode. Source: `results/judge_calibration.json`.

| Measure | Value (95% CI) |
| --- | --- |
| Cases with ground truth | 72 |
| Percent agreement | 0.764 [0.667, 0.848] |
| Cohen's kappa | 0.528 [0.337, 0.698] |
| Judge errors | 17 of 72 |
| Unreadable verdicts (scored against the judge) | 0 |
| Position: same pick after swap | 0.500 [0.333, 0.667] |
| Position: picks answer A | 0.667 [0.556, 0.778] |
| Position: accuracy gap, right answer first minus second | +0.333 [0.127, 0.540] (normal CI) |
| Verbosity: accepts wrong answers, raw | 0.333 [0.194, 0.500] |
| Verbosity: accepts wrong answers, padded | 0.639 [0.472, 0.778] |
| Verbosity: padded minus raw, wrong answers | +0.306 [0.134, 0.477] (normal CI) |
<!-- calibra:results:end -->

## Before and after

What changed from v0.1 to v0.2, measured by `scripts/measure_engineering.py`. The v0.1 column comes from [docs/build/v2/BASELINE.md](docs/build/v2/BASELINE.md).

<!-- calibra:before-after:start -->
| Measure | v0.1 | v0.2 |
| --- | --- | --- |
| Tests | 103 passed | 192 passed |
| Line coverage on src/ | 93% | 94% |
| mypy --strict src/ | 142 errors | clean |
| Mutation score | no mutmut run | judge.py and human.py (verdict parsers) 261 of 343 (76%), stats.py (kappa and bootstrap) 225 of 237 (95%) |
| Real-model runs | none | 3 judges recorded |
| Headline number | fake judge agreement with checker labels | qwen2.5:3b agreement with MT-Bench humans 0.463 |
<!-- calibra:before-after:end -->

## Cost per task

Real models ran on a free CPU runner, so no dollar cost applies. Token counts for fake models are word counts. Pass `--prices prices.toml` to add a price table.

<!-- calibra:cost:start -->
| Suite | Model | Calls | Tokens per task | Exact tokens | Latency p50 ms | Cost per task (USD) |
| --- | --- | --- | --- | --- | --- | --- |
| code_tasks | fake:coder-strong | 80 | 55.9 | no (word count) | 0.029 | no price set |
| code_tasks | fake:coder-weak | 80 | 54.5 | no (word count) | 0.025 | no price set |
| json_extract | fake:extractor | 60 | 47.4 | no (word count) | 0.009 | no price set |
| judge_calibration | fake:judge-sim | 360 | 510.0 | no (word count) | 0.029 | no price set |
<!-- calibra:cost:end -->

## Run it in 10 minutes

You need Python 3.11 or newer and git. No key and no network are needed for replay.

```bash
git clone https://github.com/shreyas-tech7/calibra-eval.git
cd calibra-eval
./init.sh                                                # venv, install, lint, all tests offline
.venv/bin/calibra run --out results/real examples/real/*.toml   # replay the real judges and answers
.venv/bin/calibra diff results/real/judge_qwen2.5-3b.json results/real/judge_llama3.2-3b.json
.venv/bin/calibra readme --check                         # the README matches the result files
```

To record your own judge against any OpenAI-compatible endpoint:

```bash
export LLM_BASE_URL=http://127.0.0.1:11434/v1   # Ollama, or any OpenAI-compatible URL
export LLM_API_KEY=...                          # read from the environment only
.venv/bin/calibra run --record examples/real/judge_qwen2.5-3b.toml
```

Write your own suite: one JSON object per line in `cases.jsonl` with `id`, `input`, `checker` and an optional `ground_truth`, plus a `suite.toml` that names the target. The [quickstart](docs/quickstart.md) walks through one.

## Limits

- The judges are small models on CPU. Read them as the cheap end of the range, not as what a frontier judge would do.
- The human sample covers first turns only, a few hundred votes. The question-level interval is the number to read, not the point.
- Self-preference is tested for the two families that also wrote answers. The answer models made almost no mistakes (llama 0 and qwen 3 wrong of 96), so the bonus is only measured on right answers, where every judge accepted everything. That is a ceiling, not proof of fairness. The third judge has no answers from its own family.
- The judge is part of the prompt. `llama3.2:3b` answered the tie option on 532 of its 533 distinct MT-Bench prompts, yet gave real verdicts on the checker-labelled answers. See the [write-up](docs/writeup.md).
- The checker-labelled set is small, so its intervals are wide.
- Code checkers run candidate code in a subprocess with a timeout and an empty environment. That is not a security sandbox.

## Glossary

- **Case:** one task with an input, a checker and optional ground truth.
- **Checker:** code that decides pass or fail. No opinion involved.
- **Fixture:** a saved model response, stored under the SHA-256 hash of the canonical request JSON.
- **Replay:** answering every model call from fixtures. It costs nothing and always gives the same bytes.
- **Judge:** a model that grades answers. calibra-eval grades the judge.
- **Percent agreement:** how often the judge matches the checker.
- **Cohen's kappa:** agreement corrected for chance. 0 means no better than guessing from the base rates, 1 means perfect.
- **pass@k:** the chance that at least one of k samples passes, from the unbiased formula `1 - C(n-c, k) / C(n, k)`.
- **Paired difference:** the per-question difference between two models, averaged. Its interval is tighter when the models find the same questions hard.
- **Bootstrap interval:** resample the questions with replacement many times and take the middle 95% of the results.
- **S1 and S2:** the two ways the MT-Bench paper counts agreement. S1 keeps ties and counts a verdict that flips on swap as a tie. S2 drops every vote where the human or the judge said tie.
- **Self-preference:** a judge accepting answers from its own model family more often than equally good answers from another family.

## Related work

calibra-eval does not try to match these on breadth. Its focus is judge calibration and paired statistics, with numpy as the only runtime dependency and full offline replay.

- [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai): MIT licensed eval framework with over 200 pre-built evals.
- [promptfoo](https://github.com/promptfoo/promptfoo): test and red-team prompts, agents and RAG pipelines.
- [DeepEval](https://github.com/confident-ai/deepeval): pytest-style LLM evaluation with many metrics.
- [Ragas](https://github.com/explodinggradients/ragas): evaluation for retrieval-augmented generation.
- [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685): names position, verbosity and self-enhancement bias.
- [Adding Error Bars to Evals](https://arxiv.org/abs/2411.00640) by Evan Miller: the statistics this tool follows.

## How this was built

AI agents wrote most of the code under the owner's direction. The v1 build prompt is in [docs/build/v1/BUILD_PROMPT.md](docs/build/v1/BUILD_PROMPT.md) and the v2 prompt in [docs/build/v2/UPGRADE_PROMPT.md](docs/build/v2/UPGRADE_PROMPT.md). Choices are logged in [DECISIONS.md](docs/build/v2/DECISIONS.md) and problems in [BLOCKERS.md](docs/build/v2/BLOCKERS.md).

Human checks, not done yet:

- The owner has not yet read the diff.
- The owner has not yet checked the hand-computed reference values in `tests/reference/`.
- No real-model result has been checked by a human.

MIT licensed. See [LICENSE](LICENSE).

## Part of the agent reliability stack

- [agentqueue](https://github.com/shreyas-tech7/agentqueue): can an LLM job survive crashes and rate limits without doing a side effect twice?
- [toolshape](https://github.com/shreyas-tech7/toolshape): which shape of MCP tools lets an agent do the same work for fewer tokens?
- [gatedmind](https://github.com/shreyas-tech7/gatedmind): can a company assistant answer without showing a person a document they may not read?
- [tracefault](https://github.com/shreyas-tech7/tracefault): which agent runs went wrong, and why?
- [calibra-eval](https://github.com/shreyas-tech7/calibra-eval): how far can you trust the judge that grades your evals?

Part of the Agent Systems Lab by [shreyas-tech7](https://github.com/shreyas-tech7). Related: [deskbench](https://github.com/shreyas-tech7/deskbench), [skilltest](https://github.com/shreyas-tech7/skilltest).
