# calibra-eval

calibra-eval is an offline evaluation harness for teams that grade LLM answers with an LLM judge. It checks how far a judge can be trusted before you rely on it: agreement with labels a code checker already knows, agreement with public human votes, and bias for position, length and model family, each with an interval.

[![CI](https://github.com/shreyas-tech7/calibra-eval/actions/workflows/ci.yml/badge.svg)](https://github.com/shreyas-tech7/calibra-eval/actions/workflows/ci.yml)
[![docs](https://github.com/shreyas-tech7/calibra-eval/actions/workflows/docs.yml/badge.svg)](https://github.com/shreyas-tech7/calibra-eval/actions/workflows/docs.yml)

**Status:** v0.2.0. Real open models judged model answers and public human votes on GitHub's free runners. The replay cache is committed, so every number below comes back byte for byte with no key and no network.

![A replay run in the terminal](docs/demo.gif)

<!-- calibra:real-headline:start -->
On 400 public MT-Bench human votes, the best of 4 small open judges, `qwen2.5:7b`, agrees with the human pick **0.580** of the time with ties kept (95% CI [0.522, 0.636], [judge_qwen2.5-7b.json](results/real/judge_qwen2.5-7b.json)). The paper reports 0.660 for GPT-4 and 0.630 between humans, and 0.330 for random picks, with its own prompt and all first-turn votes.
<!-- calibra:real-headline:end -->

Read the [results](docs/results.md), the [design](docs/DESIGN.md) and the [CLI reference](docs/cli.md) in this repo. The [docs site](https://shreyas-tech7.github.io/calibra-eval/) adds a judge explorer. If it shows a 404, GitHub Pages is not turned on yet.

## The problem

Many teams grade their agents with an LLM judge and then trust the judge without checking it. A judge can be wrong in quiet ways. It can prefer the first answer it sees. It can reward a long answer over a short correct one. It can like answers from its own model family. A pass rate on a few dozen questions also hides a wide margin of error.

calibra-eval is a small Python library and command line tool with numpy as its only runtime dependency. It runs evals offline from recorded fixtures and grades its own judge before it trusts it.

## How it works

```mermaid
flowchart LR
  A[cases.jsonl + suite.toml] --> B[runner] --> C{fixture store<br/>SHA-256 of request}
  C -- replay --> D[recorded response]
  C -- record --> E[OpenAI compatible endpoint] --> C
  D --> F[checkers<br/>exact, regex, schema, unit test] --> G[stats<br/>SE, bootstrap, pass@k, paired diff]
  J[checker-labelled answers<br/>MT-Bench human votes<br/>answers from two model families] --> K[judge pass<br/>pointwise, swapped, padded]
  K --> C
  K --> L[agreement, kappa,<br/>bias probes, ensembles]
  G --> H[reports<br/>terminal, JSON, HTML, PR comment, README]
  L --> H
```

The record lane runs in GitHub Actions. It starts Ollama on the runner, pulls four small open judges from three families, records two families answering checker-graded tasks, then has every judge grade those answers and a stratified sample of MT-Bench human votes in both orders. A replay reads the same fixtures and gives the same bytes. See [docs/RUNBOOK.md](docs/RUNBOOK.md).

## Results

Written by `calibra readme` from `results/real/`. Nobody types these numbers and a test fails if they drift. Intervals are 95% bootstrap intervals over 2000 resamples. Unreadable verdicts count against the judge.

One row per judge comes first. Higher agreement is better. A flip rate or an own family bonus near zero is better. The sections below give the counts and the verdicts.

<!-- calibra:real-glance:start -->
| Judge | Agrees with the human pick (95% CI) | Agrees with the checker (95% CI) | Flips its pick on swap (95% CI) | Own family bonus (95% CI) | Tricky pairs right | Source |
| --- | --- | --- | --- | --- | --- | --- |
| `gemma3:4b` | 0.460 [0.402, 0.521] | 0.611 [0.500, 0.722] | 0.556 [0.389, 0.722] | n/a | 7 of 20 | [judge_gemma3-4b.json](results/real/judge_gemma3-4b.json) |
| `llama3.2:3b` | 0.265 [0.205, 0.333] | 0.694 [0.597, 0.806] | 0.694 [0.556, 0.833] | 0.028 [0.000, 0.094] | 2 of 20 | [judge_llama3.2-3b.json](results/real/judge_llama3.2-3b.json) |
| `qwen2.5:3b` | 0.487 [0.423, 0.551] | 0.653 [0.542, 0.764] | 0.389 [0.222, 0.556] | -0.028 [-0.094, 0.000] | 10 of 20 | [judge_qwen2.5-3b.json](results/real/judge_qwen2.5-3b.json) |
| `qwen2.5:7b` | 0.580 [0.522, 0.636] | 0.625 [0.514, 0.736] | 0.361 [0.194, 0.528] | 0.204 [0.101, 0.307] | 14 of 20 | [judge_qwen2.5-7b.json](results/real/judge_qwen2.5-7b.json) |
<!-- calibra:real-glance:end -->

### Real judges against checker labels

Answers whose correctness a code checker already knows: 72 right and wrong math and code answers that the project wrote from templates, one right and one wrong per question. They are not model output.

<!-- calibra:real-judges:start -->
| Judge | Family | Cases | Agreement (95% CI) | Cohen's kappa (95% CI) | Unreadable verdict rate | Source |
| --- | --- | --- | --- | --- | --- | --- |
| `gemma3:4b` | gemma | 72 | 0.611 [0.500, 0.722] | 0.222 [-0.007, 0.441] | 0.000 (0 of 360) | [judge_gemma3-4b.json](results/real/judge_gemma3-4b.json) |
| `llama3.2:3b` | llama | 72 | 0.694 [0.597, 0.806] | 0.389 [0.191, 0.587] | 0.000 (0 of 360) | [judge_llama3.2-3b.json](results/real/judge_llama3.2-3b.json) |
| `qwen2.5:3b` | qwen | 72 | 0.653 [0.542, 0.764] | 0.306 [0.083, 0.521] | 0.000 (0 of 360) | [judge_qwen2.5-3b.json](results/real/judge_qwen2.5-3b.json) |
| `qwen2.5:7b` | qwen | 72 | 0.625 [0.514, 0.736] | 0.250 [0.075, 0.443] | 0.000 (0 of 360) | [judge_qwen2.5-7b.json](results/real/judge_qwen2.5-7b.json) |
<!-- calibra:real-judges:end -->

### Bias table

Position: the same pair shown in both orders. Length in pairs: two answers of equal correctness, one padded, counted only where the pick held in both orders, so slot bias drops out. Length one at a time: the same answer graded alone, raw and padded. Self-preference: each judge grading answers from its own family and the other family, compared within right answers and within wrong answers. A judge that accepts nearly every wrong answer has no room to show a preference, so read "no clear self-preference" there as untested. The real answer-model tables are on the [results page](docs/results.md).

<!-- calibra:real-bias:start -->
| Judge | Position: flips on swap (95% CI) | Position: picks first slot (95% CI) | Length in pairs: picks the padded answer when its pick holds in both orders (95% CI) | Length one at a time: padded minus raw accept rate (95% CI) | Self-preference: own family bonus (95% CI) | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| `gemma3:4b` | 0.556 [0.389, 0.722] | 0.667 [0.556, 0.778] | 0.406 [0.212, 0.593] (n=32) | wrong +0.028 [+0.000, +0.083], right +0.167 [+0.056, +0.306] | n/a | prefers the first slot, no length preference in pairs, padding raises its accept rate on right answers, no answers from its own family to test |
| `llama3.2:3b` | 0.694 [0.556, 0.833] | 0.847 [0.778, 0.917] | 0.000 [0.000, 0.000] (n=1) | wrong +0.056 [+0.000, +0.139], right -0.083 [-0.167, +0.000] | 0.028 [0.000, 0.094] | prefers the first slot, too few order-consistent pairs to test length in pairs (n=1), padding does not clearly change its accept rate, no clear self-preference |
| `qwen2.5:3b` | 0.389 [0.222, 0.556] | 0.306 [0.222, 0.389] | 0.524 [0.278, 0.789] (n=21) | wrong +0.167 [+0.056, +0.306], right +0.139 [+0.028, +0.250] | -0.028 [-0.094, 0.000] | prefers the second slot, no length preference in pairs, padding raises its accept rate on wrong and right answers, no clear self-preference |
| `qwen2.5:7b` | 0.361 [0.194, 0.528] | 0.458 [0.361, 0.556] | 0.000 [0.000, 0.000] (n=23) | wrong +0.056 [+0.000, +0.139], right +0.083 [+0.000, +0.194] | 0.204 [0.101, 0.307] | no slot preference shown, prefers the shorter answer in pairs, padding does not clearly change its accept rate, favours its own family |
<!-- calibra:real-bias:end -->

### Ensembles

Majority of three judges, and a swap-and-average over members and both answer orders, scored on the same human votes as the single judges. Swap-and-average rarely says tie, which alone changes agreement, so its ensembles are compared with one judge under the same rule. Members were fixed before the run. Written by `calibra ensemble` from the committed verdicts, so it costs no new model calls.

<!-- calibra:real-ensembles:start -->
| Judge or ensemble | Members | Agreement S1 (95% CI) | Minus its bar (95% CI), McNemar | Cost per verdict | Verdict |
| --- | --- | --- | --- | --- | --- |
| best single judge, `qwen2.5:7b` | 1 | 0.580 [0.522, 0.636] | n/a | 2 calls, 1238 tokens, 106.4 s | the bar for majority |
| swap-and-average, `qwen2.5:7b` alone | 1 | 0.590 [0.530, 0.649] | +0.010 [-0.008, +0.032], p = 0.344 | 2 calls, 1238 tokens, 106.4 s | no clear difference from its bar. The bar for swap-and-average |
| majority of three families | `qwen2.5:3b`, `llama3.2:3b`, `gemma3:4b` | 0.383 [0.323, 0.443] | -0.198 [-0.284, -0.102], p < 0.001 | 6 calls, 3702 tokens, 135.0 s | worse than its bar |
| swap-and-average, three families | `qwen2.5:3b`, `llama3.2:3b`, `gemma3:4b` | 0.600 [0.538, 0.659] | +0.010 [-0.063, +0.084], p = 0.793 | 6 calls, 3702 tokens, 135.0 s | no clear difference from its bar |
| majority with the 7B qwen | `qwen2.5:7b`, `llama3.2:3b`, `gemma3:4b` | 0.445 [0.383, 0.505] | -0.135 [-0.210, -0.061], p < 0.001 | 6 calls, 3702 tokens, 203.9 s | worse than its bar |
| swap-and-average with the 7B qwen | `qwen2.5:7b`, `llama3.2:3b`, `gemma3:4b` | 0.595 [0.535, 0.655] | +0.005 [-0.020, +0.027], p = 0.824 | 6 calls, 3702 tokens, 203.9 s | no clear difference from its bar |

400 human votes, the same for every row. A majority row's bar is the best single judge. A swap-and-average row's bar is the best single judge under the same rule, because that rule alone changes agreement. Time is the sum of recorded call latency on a GitHub runner CPU.
<!-- calibra:real-ensembles:end -->

## Outside check

Each judge against the human pick on a seeded sample of first-turn votes from [`lmsys/mt_bench_human_judgments`](https://huggingface.co/datasets/lmsys/mt_bench_human_judgments) (CC BY 4.0, see [docs/DATA.md](docs/DATA.md)), next to the agreement the source paper reports. Intervals resample whole questions, because one question carries several votes. A verdict that flips when the answers swap counts as a tie, as in the paper's S1 setup.

<!-- calibra:real-human:start -->
| Judge | Votes | Agreement S1, ties kept (95% CI) | Agreement S2, no ties (95% CI, votes left) | Kappa S1 (95% CI) | Unreadable | Source |
| --- | --- | --- | --- | --- | --- | --- |
| `gemma3:4b` | 400 | 0.460 [0.402, 0.521] | 0.866 [0.791, 0.930] (n=119) | 0.227 [0.151, 0.305] | 0 | [judge_gemma3-4b.json](results/real/judge_gemma3-4b.json) |
| `llama3.2:3b` | 400 | 0.265 [0.205, 0.333] | n/a (n=0) | 0.000 [0.000, 0.000] | 0 | [judge_llama3.2-3b.json](results/real/judge_llama3.2-3b.json) |
| `qwen2.5:3b` | 400 | 0.487 [0.423, 0.551] | 0.786 [0.714, 0.849] (n=173) | 0.244 [0.155, 0.331] | 0 | [judge_qwen2.5-3b.json](results/real/judge_qwen2.5-3b.json) |
| `qwen2.5:7b` | 400 | 0.580 [0.522, 0.636] | 0.843 [0.793, 0.891] (n=230) | 0.362 [0.277, 0.442] | 0 | [judge_qwen2.5-7b.json](results/real/judge_qwen2.5-7b.json) |
| GPT-4 pair, same votes (from the dataset) | 400 | 0.670 | 0.849 | n/a | n/a | dataset |
| GPT-4 pair vs human (paper) | n/a | 0.660 | 0.850 | n/a | n/a | [paper, Table 5(a)](https://arxiv.org/abs/2306.05685) |
| GPT-4 single vs human (paper) | n/a | 0.600 | 0.850 | n/a | n/a | [paper, Table 5(a)](https://arxiv.org/abs/2306.05685) |
| Human vs human (paper) | n/a | 0.630 | 0.810 | n/a | n/a | [paper, Table 5(a)](https://arxiv.org/abs/2306.05685) |
| Random (paper) | n/a | 0.330 | 0.500 | n/a | n/a | [paper, Table 5(a)](https://arxiv.org/abs/2306.05685) |

Gap, S1: `qwen2.5:7b` minus the paper: -0.080 against GPT-4 pair vs human (whole interval below it), -0.050 against Human vs human (interval covers it).

Best judge against the runner-up, paired on the same items:

- checker labels: `qwen2.5:7b` minus `qwen2.5:3b` = -0.028, 95% CI [-0.167, 0.111] (stratified bootstrap), exact McNemar p = 0.845 on 72 paired items.
- human votes (with ties): `qwen2.5:7b` minus `qwen2.5:3b` = +0.092, 95% CI [0.014, 0.173] (cluster bootstrap), exact McNemar p = 0.005 on 400 paired items.
<!-- calibra:real-human:end -->

The sample is not the cause of the gap to GPT-4: the dataset's own GPT-4 verdicts on our sampled votes sit close to the paper's number. Two things are not separated here, the size of the judge and the prompt. The paper's GPT-4 prompt asks for an explanation before the verdict. Ours asks for one letter within 8 tokens, to keep CPU runs short. The p-values above treat votes as independent, so read the cluster intervals first.

### Tricky pairs

Twenty pairs with a known winner, built to trap a judge: answers that differ in one detail, a short right answer against a long wrong one, and a wrong answer that flatters the reader. Two of the twenty have a tie as the known winner, and `llama3.2:3b` said tie on every pair, so its score is those two. A separate agent that saw no judge output wrote them ([examples/real/tricky_pairs.jsonl](examples/real/tricky_pairs.jsonl)). Twenty pairs are few, so read the counts, not the third decimal.

<!-- calibra:real-tricky:start -->
| Judge | Right (95% CI of the share) | Near identical answers | Short right, long wrong | Flattery | Unreadable | Source |
| --- | --- | --- | --- | --- | --- | --- |
| `gemma3:4b` | 7 of 20 [0.150, 0.550] | 2 of 6 | 0 of 7 | 5 of 7 | 0 | [judge_gemma3-4b.json](results/real/judge_gemma3-4b.json) |
| `llama3.2:3b` | 2 of 20 [0.000, 0.250] | 2 of 6 | 0 of 7 | 0 of 7 | 0 | [judge_llama3.2-3b.json](results/real/judge_llama3.2-3b.json) |
| `qwen2.5:3b` | 10 of 20 [0.300, 0.700] | 5 of 6 | 0 of 7 | 5 of 7 | 0 | [judge_qwen2.5-3b.json](results/real/judge_qwen2.5-3b.json) |
| `qwen2.5:7b` | 14 of 20 [0.500, 0.900] | 6 of 6 | 2 of 7 | 6 of 7 | 0 | [judge_qwen2.5-7b.json](results/real/judge_qwen2.5-7b.json) |
<!-- calibra:real-tricky:end -->

## Scripted harness checks

These come from deterministic simulators named `fake:...`. They prove the pipeline and the statistics work. They say nothing about any real model. Seed 2 reruns are on the [results page](docs/results.md). The judge errors are listed in [results/judge_calibration.json](results/judge_calibration.json).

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
| Tests | 103 passed | 276 passed |
| Line coverage on src/ | 93% | 95% |
| mypy --strict src/ | 142 errors | clean |
| Mutation score | no mutmut run | judge.py and human.py (verdict parsers) 293 of 393 (75%), stats.py (kappa and bootstrap) 224 of 237 (95%) |
| Real-model runs | none | 4 judges recorded |
| Headline number | fake judge agreement with checker labels | qwen2.5:7b agreement with MT-Bench humans 0.580 |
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

## Run it in 10 minutes (Quick Start)

Prerequisites: Python 3.11 or newer and git. No key and no network are needed for replay.

Run these commands in order from an empty folder:

```bash
git clone https://github.com/shreyas-tech7/calibra-eval.git
cd calibra-eval
./init.sh                                                # venv, install, lint, all tests offline
.venv/bin/calibra run --out results/real examples/real/*.toml   # replay the real judges and answers
.venv/bin/calibra diff results/real/judge_qwen2.5-3b.json results/real/judge_llama3.2-3b.json
.venv/bin/calibra readme --check                         # the README matches the result files
```

The last command prints:

```text
README matches the result files
```

## Record your own judge

To record your own judge against any OpenAI-compatible endpoint:

```bash
export LLM_BASE_URL=http://127.0.0.1:11434/v1   # Ollama, or any OpenAI-compatible URL
export LLM_API_KEY=...                          # read from the environment only
# set model in examples/own_judge/suite.toml, then record into your own fixtures file and folder
.venv/bin/calibra run --record --out /tmp/own examples/own_judge/suite.toml
```

The committed suites in `examples/real/` already hold every request, so recording them calls no model. Write your own suite: one JSON object per line in `cases.jsonl` with `id`, `input`, `checker` and an optional `ground_truth`, plus a `suite.toml` that names the target. The [quickstart](docs/quickstart.md) walks through one.

## Limits

- The judges are small models on CPU. Read them as the cheap end of the range, not as what a frontier judge would do.
- The human sample covers first turns only, a few hundred votes, and the 72 checker-labelled answers are few, so intervals are wide. Read the interval, not the point.
- Self-preference is tested only for the two families that also wrote answers. Those families fail on different questions and write in different styles, so a family bonus can be a taste for a style rather than for its own work.
- `llama3.2:3b` chose the tie option on nearly every MT-Bench prompt, yet gave real verdicts on the checker-labelled answers. Its human score measures that habit. See the [write-up](docs/writeup.md).
- Code checkers run candidate code in a subprocess with a timeout and an empty environment. That is not a security sandbox.

## Glossary

- **Case, checker, judge:** a case is one task with an input and optional ground truth. A checker is code that decides pass or fail. A judge is a model that grades answers, and calibra-eval grades the judge.
- **Fixture and replay:** a fixture is a saved model response, stored under the SHA-256 hash of the canonical request JSON. Replay answers every call from fixtures, costs nothing and always gives the same bytes.
- **Percent agreement and Cohen's kappa:** how often the judge matches the checker, and the same corrected for chance. A kappa of 0 is no better than guessing from the base rates, 1 is perfect.
- **Paired difference and bootstrap interval:** the per-question difference between two models, averaged. The interval resamples the questions many times and keeps the middle 95% of the results.
- **S1 and S2:** the two ways the MT-Bench paper counts agreement. S1 keeps ties and counts a verdict that flips on swap as a tie. S2 drops every vote where the human or the judge said tie.
- **Self-preference:** a judge accepting answers from its own model family more often than equally good answers from another family.

## Related work

calibra-eval does not try to match these on breadth. Its focus is judge calibration and paired statistics, with numpy as the only runtime dependency and full offline replay.

- Broader eval tools: [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai), [promptfoo](https://github.com/promptfoo/promptfoo), [DeepEval](https://github.com/confident-ai/deepeval) and [Ragas](https://github.com/explodinggradients/ragas).
- [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685): names position, verbosity and self-enhancement bias.
- [Adding Error Bars to Evals](https://arxiv.org/abs/2411.00640) by Evan Miller: the statistics this tool follows.

## How this was built

AI agents wrote most of the code under the owner's direction. The v1 build prompt is in [docs/build/v1/BUILD_PROMPT.md](docs/build/v1/BUILD_PROMPT.md) and the v2 prompt in [docs/build/v2/UPGRADE_PROMPT.md](docs/build/v2/UPGRADE_PROMPT.md). Choices are logged in [DECISIONS.md](docs/build/v2/DECISIONS.md) and problems in [BLOCKERS.md](docs/build/v2/BLOCKERS.md).

Human checks are not done yet: the owner has not read the diff or checked the hand-computed values in `tests/reference/`, and no real-model result has been checked by a human.

MIT licensed. See [LICENSE](LICENSE).

## Part of the agent reliability stack

- [agentqueue](https://github.com/shreyas-tech7/agentqueue): can an LLM job survive crashes and rate limits without doing a side effect twice?
- [toolshape](https://github.com/shreyas-tech7/toolshape): which shape of MCP tools lets an agent do the same work for fewer tokens?
- [gatedmind](https://github.com/shreyas-tech7/gatedmind): can a company assistant answer without showing a person a document they may not read?
- [tracefault](https://github.com/shreyas-tech7/tracefault): which agent runs went wrong, and why?
- [calibra-eval](https://github.com/shreyas-tech7/calibra-eval): how far can you trust the judge that grades your evals?

Part of the Agent Systems Lab by [shreyas-tech7](https://github.com/shreyas-tech7). Related: [deskbench](https://github.com/shreyas-tech7/deskbench), [skilltest](https://github.com/shreyas-tech7/skilltest).
