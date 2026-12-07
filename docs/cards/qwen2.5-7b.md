# Judge card: qwen2.5:7b

Recorded 2026-12-06, seed 1, 7.6B, Q4_K_M, Ollama 0.40.21, digest `845dbda0ea48`. Source: `results/real/judge_qwen2.5-7b.json`. This is a small open model run on a CPU, not a frontier model.

## Human agreement

| Measure | Value (95% CI) |
| --- | --- |
| Human votes, ties kept (S1), n=400 | 0.580 [0.522, 0.636] |
| Human votes, no ties (S2), n=230 | 0.843 [0.793, 0.891] |
| Cohen's kappa against humans | 0.362 [0.277, 0.442] |
| Checker labelled answers, n=72 | 0.625 [0.514, 0.736] |
| Cohen's kappa against the checker | 0.250 [0.075, 0.443] |
| Tricky pairs, n=20 | 0.700 [0.500, 0.900] |

## Biases

| Bias | Measured | Verdict |
| --- | --- | --- |
| Position: picks first slot | 0.458 [0.361, 0.556] | no slot preference shown |
| Length in pairs | 0.000 [0.000, 0.000] (n=23) | prefers the shorter answer in pairs |
| Length one at a time | wrong +0.056 [+0.000, +0.139], right +0.083 [+0.000, +0.194] | padding does not clearly change its accept rate |
| Self-preference | 0.204 [0.101, 0.307] | favours its own family |

## Failure rate

0 unreadable verdicts in 1552 calls (0.0%). An unreadable verdict is scored against the judge.

## Cost

414 tokens per call on average, median latency 22.5 s on a free CPU runner. No money was paid.
One verdict on a human pair takes 2 calls, 1238 tokens and 106.4 s.

## Recommended use

- A first, rough ranking of two chat answers. Count only verdicts that hold in both orders and send ties to a person.

## Do not use for

- Being the only pass or fail grader of math or code answers (kappa 0.250 [0.075, 0.443]). Use a code checker.
- Contests that include its own model family (own family bonus +0.204).
- Anything this card did not test: other task types, prompts, languages or quantizations.

## Rules behind this card

- Pass or fail screening needs a checker kappa whose 95% interval stays at or above 0.6.
- Ranking two chat answers needs human agreement whose interval is above the paper's random baseline.
- Replacing human raters is ruled out when the interval is below the paper's human against human figure.
- Single order pairwise grading is ruled out when the first slot interval does not cover 0.5.
- Length: ruled out when padding raises the accept rate on wrong answers and the interval is above zero.
- A tie option is ruled out when the judge answers tie on 90% or more of the human pairs.
- Own family contests are ruled out when the own family bonus interval is above zero, or the right answer bonus when wrong answers are too few.
