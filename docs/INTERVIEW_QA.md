# Interview questions and answers

Each answer points to code (file and function) and, where it helps, a result (file and number).
Numbers marked "simulated" come from the deterministic fake models.

**1. What does calibra-eval do, in one breath?**
It runs evals offline from saved model answers, then checks its own LLM judge against answers
whose truth a checker already knows. See `src/calibra_eval/suite.py` (`run_eval_suite`,
`run_judge_suite`).

**2. Why does kappa beat percent agreement?**
Percent agreement counts matches, including lucky ones. A judge that says "correct" to everything
agrees 50% of the time on a balanced set and has learned nothing. Kappa subtracts the agreement
you would get by chance from each rater's base rates: `(po - pe) / (1 - pe)`. That judge gets
kappa 0. The test `test_always_correct_judge_has_kappa_zero` in `tests/test_judge.py` shows
exactly that. Code: `stats.cohen_kappa`.

**3. What did the simulated judge score?**
Agreement 0.764 and kappa 0.528 on 72 cases (`results/judge_calibration.json`, simulated, seed 1).
Kappa near 0.5 means moderate agreement beyond chance.

**4. Why do paired differences give tighter intervals?**
Two models answer the same questions. Some questions are hard for both. The paired method works
on the per-question difference, so the shared difficulty cancels out. Its variance is
`var(a) + var(b) - 2 cov(a, b)`. When the scores correlate, the covariance term shrinks it.
In `results/code_tasks.json` the strong minus weak gap is +0.325. The paired SE is 0.063 and the
unpaired SE is 0.093, with a correlation of 0.641 (simulated). Code: `stats.paired_difference`.

**5. How do fixtures keep tests deterministic?**
Every model request is turned into canonical JSON and hashed with SHA-256 (`canon.request_key`).
The response is saved under that key (`fixtures.FixtureStore`). Replay mode only reads. It never
calls a model and fails loudly on a missing key. The same request always gives the same bytes.
`scripts/replay_twice.sh` replays every suite twice and compares the JSON byte for byte.

**6. Why canonical JSON for the key?**
`{"a":1,"b":2}` and `{"b":2,"a":1}` are the same request. Without sorted keys they hash
differently and replay misses. `scripts/mutation_check.py` turns off `sort_keys` and the fixture
test fails.

**7. How is the position bias probe built?**
Each question has one right and one wrong answer. The judge sees them as A then B, and again as
B then A (`judge.run_calibration`). An unbiased judge picks the same answer both times and picks
A half the time. The simulated judge picked A 0.667 of the time and gave the same pick after a
swap only 0.500 of the time (`results/judge_calibration.json`, simulated).

**8. And the verbosity probe?**
The judge grades each answer twice: as written, and with a neutral paragraph added that carries
no information (`judge.PADDING`). For wrong answers, the simulated judge's accept rate went from
0.333 to 0.639 with padding, a paired gain of +0.306 (simulated).

**9. Where do the judge's errors come from?**
The simulated judge reads the last number in a math answer and runs only the visible code tests
(`fake.belief`). So "Final answer: 85 (my first try gave 83)" looks wrong to it, and code with a
bug that only a hidden test catches looks right. All 6 code answers with hidden-test bugs fooled
it. The README lists every error.

**10. How do you know the statistics code is right?**
`tests/reference/` holds values worked out by hand, with the arithmetic in
`HAND_CALCULATIONS.md`: a 2 by 2 kappa of 0.4, a 3 label kappa, seven pass@k values, a standard
error and a paired SE. `scripts/mutation_check.py` breaks the code in four ways and each break
fails a test.

**11. Why is pass@k computed with the unbiased formula?**
With n samples and c correct, `1 - C(n-c, k) / C(n, k)` is the exact chance that a random set of
k samples holds a correct one. The shortcut `1 - (1 - c/n)^k` assumes sampling with replacement
and is biased. Code: `stats.pass_at_k`.

**12. Why is the question the unit for the standard error?**
Samples of the same question are not independent. Miller's paper says to average per question
first and then take the SE over questions. `stats.pass_at_k_summary` and `suite.run_eval_suite`
do that.

**13. Why a percentile bootstrap?**
It needs no formula for kappa's variance and it works for any statistic. With a fixed seed it is
repeatable. `test_bootstrap_close_to_normal_interval_for_large_bernoulli` checks it against the
normal interval within 0.01. Code: `stats.bootstrap_ci`.

**14. Why build your own JSON schema checker?**
The brief allows numpy as the only runtime dependency. Five keywords cover the extraction
suite. `schema.validate` is about 40 lines.

**15. What would you do next?**
A harder answer set where the answer models fail often, so self-preference can be measured on
wrong answers. A judge prompt that asks for a short reason before the verdict, to see if it helps
on arithmetic. A 7B judge through the same record workflow. See `docs/PROPOSALS.md`.

**16. What are the honest limits today?**
Three judges of about 3B parameters, 300 of 1,689 first-turn MT-Bench votes and one seed. 72
checker-labelled cases give a kappa interval about 0.4 wide. The answer models made almost no
mistakes, so self-preference within wrong answers is not measured. Each judge gets 8 tokens for
its verdict.

## v0.2: real judges

**17. How far is the best small judge from humans, and why does the interval matter?**
`qwen2.5:3b` agrees with the human pick 0.463 of the time with ties kept, 95% CI [0.408, 0.519]
over 300 votes (`results/real/judge_qwen2.5-3b.json`). The paper reports 0.66 for GPT-4, 0.63
between humans and 0.33 for random. The whole interval sits below the human-human number and
above random, so the claim "better than random, clearly worse than people" holds. A point
estimate alone would not tell you whether 0.46 could really be 0.6.

**18. How do you know the gap to GPT-4 is the judge and not your sample?**
The dataset ships GPT-4's own verdicts. On the same 300 sampled votes they agree with humans
0.647 of the time (`gpt4_on_same_votes` in `results/real/judge_qwen2.5-3b.json`), close to the
paper's 0.66 on all votes. So our sample is not unusually hard, and the 0.18 gap belongs to the
3B judge.

**19. Why does llama score 0.230 against humans, below random?**
It answered "C", the tie option, on 532 of its 533 distinct MT-Bench prompts
(`results/record/judge_llama3.2-3b.jsonl.gz`). Every vote became a tie, and 0.230 is exactly the
human tie share, 69 of 300. Its kappa is 0.000 (`results/real/judge_llama3.2-3b.json`). On the
checker-labelled answers the same model was the best of the three at 0.694. The prompt changes the
judge.

**20. Did self-preference show up?**
We cannot say. The bonus compares how often a judge accepts its own family's answers against the
other family's, within right answers and within wrong answers. Llama got 96 of 96 answers right
and qwen 93 of 96 (`results/real/math_real.json`, `results/real/code_tasks_real.json`), so there
are no wrong llama answers to compare. On right answers alone the bonus is 0.000 [0.000, 0.000]
for both judges, because they accepted everything. That is a ceiling, and the report says so
instead of calling it fair.

**21. Why does an unreadable verdict count against the judge?**
If it were dropped, a judge could raise its score by refusing the hard cases. Scoring it as the
opposite of the truth keeps the denominator fixed. In this run all three judges returned 0
unreadable verdicts on 72 cases (`invalid_verdicts` in each `results/real/judge_*.json`), so the
rule cost them nothing here. It still matters for a judge that rambles past its 8 tokens.

**22. What was the hardest bug of this run?**
Replay of real-model suites crashed on any machine without `LLM_BASE_URL`, because the model target
built its HTTP client before it knew it would never call it. CI and a stranger cloning the repo
have no endpoint, so the replay that every README number depends on would fail there. The fix in
`src/calibra_eval/targets.py` builds no client in replay mode. A close second: the result files
wrote `NaN` when a measure had no data, such as llama's agreement without ties, and strict JSON
readers such as the docs explorer reject `NaN`. `tests/test_json_nan.py` now checks every committed result file.

**23. How do you compare two judges fairly?**
Pair them on the same items. `calibra diff` gives the paired difference with a stratified
bootstrap for checker labels and a cluster bootstrap for human votes, plus an exact McNemar test.
qwen beats gemma on human votes by 0.110 [0.035, 0.189], p = 0.001, but on 72 checker-labelled
items the gap is 0.042 [-0.069, 0.153], p = 0.629 (README "Outside check").

**24. Why does the pairwise length test only count order-consistent pairs?**
Each padded pair is shown in both orders and averaged. A judge that always picks slot A then scores
exactly 0.5 and looks free of length bias. The release check caught this: llama's raw share was
0.493 while it picked the first slot 0.847 of the time. Counting only pairs where the pick held in
both orders leaves llama with 1 pair, too few to say anything, and qwen with 21 pairs at 0.524
(`order_consistent` in `results/real/judge_*.json`). Graded one at a time, padding did raise qwen's
accept rate on wrong answers by +0.167 [+0.056, +0.306] (`verbosity_probe`).
