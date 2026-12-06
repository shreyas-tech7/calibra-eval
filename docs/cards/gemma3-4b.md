# Judge card: gemma3:4b

Recorded 2026-12-05, seed 1, 3.9B, Q4_K_M, Ollama 0.40.21, digest `68ceab7e468a`. Source: `results/real/judge_gemma3-4b.json`. This is a small open model run on a CPU, not a frontier model.

## Human agreement

| Measure | Value (95% CI) |
| --- | --- |
| Human votes, ties kept (S1), n=300 | 0.353 [0.294, 0.419] |
| Human votes, no ties (S2), n=71 | 0.845 [0.727, 0.943] |
| Cohen's kappa against humans | 0.103 [0.030, 0.182] |
| Checker labelled answers, n=72 | 0.611 [0.500, 0.722] |
| Cohen's kappa against the checker | 0.222 [-0.007, 0.441] |

## Biases

| Bias | Measured | Verdict |
| --- | --- | --- |
| Position: picks first slot | 0.667 [0.556, 0.778] | prefers the first slot |
| Length in pairs | 0.406 [0.212, 0.593] (n=32) | no length preference in pairs |
| Length one at a time | wrong +0.028 [+0.000, +0.083], right +0.167 [+0.056, +0.306] | padding raises its accept rate on right answers |
| Self-preference | n/a | no answers from its own family to test |

## Failure rate

0 unreadable verdicts in 1152 calls (0.0%). An unreadable verdict is scored against the judge.

## Cost

405 tokens per call on average, median latency 11.6 s on a free CPU runner. No money was paid.

## Recommended use

- Research on judge behaviour. No grading use passed the rules on this card.

## Do not use for

- Being the only pass or fail grader of math or code answers (kappa 0.222 [-0.007, 0.441]). Use a code checker.
- Choosing between two chat answers (agreement with humans 0.353 [0.294, 0.419] is not above the random baseline of 0.33).
- Replacing human raters (agreement 0.353 is below the 0.63 measured between humans).
- Pairwise grading in a single order (it picks the first slot 0.667 of the time). Judge both orders.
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
