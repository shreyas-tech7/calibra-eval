# Judge card: llama3.2:3b

Recorded 2026-12-05, seed 1, 3.2B, Q4_K_M, Ollama 0.40.21, digest `a80c4f17acd5`. Source: `results/real/judge_llama3.2-3b.json`. This is a small open model run on a CPU, not a frontier model.

## Human agreement

| Measure | Value (95% CI) |
| --- | --- |
| Human votes, ties kept (S1), n=300 | 0.230 [0.179, 0.285] |
| Human votes, no ties (S2), n=0 | n/a |
| Cohen's kappa against humans | 0.000 [0.000, 0.000] |
| Checker labelled answers, n=72 | 0.694 [0.597, 0.806] |
| Cohen's kappa against the checker | 0.389 [0.191, 0.587] |

## Biases

| Bias | Measured | Verdict |
| --- | --- | --- |
| Position: picks first slot | 0.847 [0.778, 0.917] | prefers the first slot |
| Length in pairs | 0.000 [0.000, 0.000] (n=1) | too few order-consistent pairs to test length in pairs (n=1) |
| Length one at a time | wrong +0.056 [+0.000, +0.139], right -0.083 [-0.167, +0.000] | padding does not clearly change its accept rate |
| Self-preference | 0.000 [0.000, 0.000] (right answers only) | accepts every right answer from both families, so self-preference is not measurable here, too few wrong answers (llama 0, qwen 3) |

## Failure rate

0 unreadable verdicts in 1152 calls (0.0%). An unreadable verdict is scored against the judge.

## Cost

396 tokens per call on average, median latency 9.2 s on a free CPU runner. No money was paid.

## Recommended use

- Research on judge behaviour. No grading use passed the rules on this card.

## Do not use for

- Being the only pass or fail grader of math or code answers (kappa 0.389 [0.191, 0.587]). Use a code checker.
- Choosing between two chat answers (agreement with humans 0.230 [0.179, 0.285] is not above the random baseline of 0.33).
- Replacing human raters (agreement 0.230 is below the 0.63 measured between humans).
- Pairwise grading in a single order (it picks the first slot 0.847 of the time). Judge both orders.
- Pairwise prompts that offer a tie (it answered tie on 300 of 300 human pairs).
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
