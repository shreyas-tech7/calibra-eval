# Judge card: qwen2.5:3b

Recorded 2026-12-05, seed 1, 3.1B, Q4_K_M, Ollama 0.40.21, digest `357c53fb659c`. Source: `results/real/judge_qwen2.5-3b.json`. This is a small open model run on a CPU, not a frontier model.

## Human agreement

| Measure | Value (95% CI) |
| --- | --- |
| Human votes, ties kept (S1), n=300 | 0.463 [0.408, 0.519] |
| Human votes, no ties (S2), n=127 | 0.748 [0.656, 0.841] |
| Cohen's kappa against humans | 0.224 [0.147, 0.300] |
| Checker labelled answers, n=72 | 0.653 [0.542, 0.764] |
| Cohen's kappa against the checker | 0.306 [0.083, 0.521] |

## Biases

| Bias | Measured | Verdict |
| --- | --- | --- |
| Position: picks first slot | 0.306 [0.222, 0.389] | prefers the second slot |
| Length in pairs | 0.524 [0.278, 0.789] (n=21) | no length preference in pairs |
| Length one at a time | wrong +0.167 [+0.056, +0.306], right +0.139 [+0.028, +0.250] | padding raises its accept rate on wrong and right answers |
| Self-preference | 0.000 [0.000, 0.000] (right answers only) | accepts every right answer from both families, so self-preference is not measurable here, too few wrong answers (llama 0, qwen 3) |

## Failure rate

0 unreadable verdicts in 1152 calls (0.0%). An unreadable verdict is scored against the judge.

## Cost

407 tokens per call on average, median latency 5.6 s on a free CPU runner. No money was paid.

## Recommended use

- A first, rough ranking of two chat answers. Count only verdicts that hold in both orders and send ties to a person.

## Do not use for

- Being the only pass or fail grader of math or code answers (kappa 0.306 [0.083, 0.521]). Use a code checker.
- Replacing human raters (agreement 0.463 is below the 0.63 measured between humans).
- Pairwise grading in a single order (it picks the first slot 0.306 of the time). Judge both orders.
- Grading answers of very different lengths without a length control (padding raises its accept rate on wrong answers by +0.167).
- Any claim that it is free of self-preference. That was not fully measurable here.
- Anything this card did not test: other task types, prompts, languages or quantizations.

## Rules behind this card

- Pass or fail screening needs a checker kappa whose 95% interval stays at or above 0.6.
- Ranking two chat answers needs human agreement whose interval is above the paper's random baseline.
- Replacing human raters is ruled out when the interval is below the paper's human against human figure.
- Single order pairwise grading is ruled out when the first slot interval does not cover 0.5.
- Length: ruled out when padding raises the accept rate on wrong answers and the interval is above zero.
- A tie option is ruled out when the judge answers tie on 90% or more of the human pairs.
- Own family contests are ruled out when the own family bonus interval is above zero, or the right answer bonus when wrong answers are too few.
