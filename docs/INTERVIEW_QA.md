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
A judge prompt that asks for a short reason before the verdict, to see if it helps on arithmetic.
Wrong code answers, so self-preference is not measured on sums alone. A second seed of the human
sample. See `docs/PROPOSALS.md`.

**16. What are the honest limits today?**
Four judges of at most 7.6B parameters, 400 of 1,689 first-turn MT-Bench votes and one seed. The
checker-labelled set has 72 cases, so its intervals are wide. Every wrong answer used for
self-preference is arithmetic. Each judge gets 8 tokens for its verdict, and no human has checked
any real-model output.

## v0.2: real judges

**17. How far is the best small judge from humans, and why does the interval matter?**
`qwen2.5:7b` agrees with the human pick 0.580 of the time with ties kept, 95% CI [0.522, 0.636]
over 400 votes (`results/real/judge_qwen2.5-7b.json`). The paper reports 0.66 for GPT-4, 0.63
between humans and 0.33 for random (`examples/real/paper_reference.json`). The interval covers the
paper's human-human number and stays below GPT-4, so the honest claim is "not clearly different from
the paper's human-human figure, clearly below GPT-4". That figure was measured on the paper's data,
not on our sample. A point estimate alone would not support either half.

**18. Is the gap to GPT-4 the judge or your sample?**
The dataset ships GPT-4's own verdicts. On the same 400 sampled votes they agree with humans
0.670 of the time (`gpt4_on_same_votes` in `results/real/judge_qwen2.5-7b.json`), close to the
paper's 0.66 on all votes. So the sample is not unusually hard. That does not separate judge size
from the prompt: the paper's GPT-4 prompt asks for an explanation first, ours asks for one letter.

**19. Why does llama score 0.265 against humans, below random?**
It answered "C", the tie option, on 792 of 800 calls (`orders` in
`results/real/judge_llama3.2-3b.json`). Every vote became a tie, and 0.265 is exactly the human
tie share, 106 of 400. Its kappa is 0.000. On the checker-labelled answers the same model scored
highest of the four at 0.694. The prompt changes the judge.

**20. Did self-preference show up?**
In one judge. `qwen2.5:7b` accepted qwen answers more often than llama answers of the same
correctness, by +0.204 [0.101, 0.307] (`self_preference` in `results/real/judge_qwen2.5-7b.json`).
The 3B qwen and llama judges showed nothing, but they accepted at least 0.889 of wrong answers, so
they had little room to differ. The two families also write their working differently, so a style
preference would look the same. I would not call it self-recognition.

**21. Why does an unreadable verdict count against the judge?**
If it were dropped, a judge could raise its score by refusing the hard cases. Scoring it as the
opposite of the truth keeps the denominator fixed. In this run all four judges returned 0
unreadable verdicts (`invalid_verdicts` in each `results/real/judge_*.json`), so the rule cost
them nothing here. It still matters for a judge that rambles past its 8 tokens.

**22. What was the hardest bug?**
The swap-and-average ensemble looked like it beat the best single judge. It did not. That rule
adds up four or six verdicts and almost never ends in a tie, while the single judge used the
conservative rule where any flip is a tie. Humans rarely vote tie, so the rule alone moved
agreement. A reviewer agent caught it by scoring one judge under both rules. Now each
swap-and-average row is compared with the best single judge under the same rule
(`src/calibra_eval/ensemble.py`). With four judges the three-family version scores 0.600 against
0.590, a gain of +0.010 [-0.063, +0.084] (`results/real/ensembles.json`). Nothing crashed and
every test passed, which is why it was hard.

**23. How do you compare two judges fairly?**
Pair them on the same items. `calibra diff` gives the paired difference with a stratified
bootstrap for checker labels and a cluster bootstrap for human votes, plus an exact McNemar test.
The 7B qwen beats the 3B qwen on human votes by 0.092 [0.014, 0.173], p = 0.005, but on the 72
checker-labelled items the gap is -0.028 [-0.167, 0.111], p = 0.845 (README "Outside check").

**24. Why does the pairwise length test only count order-consistent pairs?**
Each padded pair is shown in both orders and averaged. A judge that always picks slot A then scores
exactly 0.5 and looks free of length bias. Counting only pairs where the pick held in both orders
removes the slot effect. Llama keeps 1 such pair, too few to say anything. `qwen2.5:7b` keeps 23
and picks the padded answer in none of them (`verbosity_pairs.order_consistent` in
`results/real/judge_*.json`). Graded one at a time, padding raised the 3B qwen's accept rate on
wrong answers by +0.167 [+0.056, +0.306] (`verbosity_probe`).

**25. Why did none of the ensembles help?**
Majority voting needs members that are each good and wrong in different places. Here one member
(llama) says tie on every human vote, so a side only wins when both other members pick it.
Agreement falls to 0.383, which is 0.198 below the best single judge
(`results/real/ensembles.json`). Swap-and-average only matches its bar and costs three times the
calls.

**26. What did the tricky pairs show that the averages hid?**
The pairs have a known winner and were written by an agent that saw no judge output
(`examples/real/tricky_pairs.jsonl`). `qwen2.5:7b` got 14 of 20 and all 6 near-identical pairs,
but only 2 of 7 where a short right answer faces a long wrong one. The other three judges got 0 of
those 7 (`tricky_pairs` in `results/real/judge_*.json`). Its misses there were
mostly ties (4 of 7), and it picked the long wrong answer once. The 3B qwen and gemma did pick the
long answer in 7 and 6 of the 7 pairs, so length matters for them. llama's 0 of 7 is all ties,
because it says tie to everything, and two of the twenty pairs have a tie as the answer. Twenty
pairs are few, so I read the counts only.

**27. Is the outside check really outside?**
The votes come from a public dataset collected by other people, pinned by revision
(`data/mt_bench_human/meta.json`), and the paper numbers are copied with their table reference.
The sample was drawn with seed 1 before the judges saw it, and no prompt was tuned on it. It is
still first turns only, one seed, and the votes are one person each, so it is a reference point
and not ground truth.

**28. What did the record run teach you about CI?**
A re-run workflow uses the workflow file of the commit that triggered it, but the last job checked
out the branch head. The final push failed because the older file did not add the new card folder.
All model calls had succeeded and were saved as run artifacts, so the fix was to collect them
again, not to spend hours re-recording (`results/record/v2-2/status.json`,
`docs/build/v2/DECISIONS.md`).
