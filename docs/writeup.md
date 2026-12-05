# Can a 3B model grade answers? We checked three of them

We build evals, and like many teams we were tempted to let a small LLM do the grading. A local 3B judge costs nothing per call and never sends data out. Before we trusted one, we wanted to know how often it agrees with people and with code that knows the answer, and which biases it brings along. calibra-eval v0.1 could only answer that with fake models. For v0.2 we ran real ones.

## The question

We asked three things, each with an interval:

1. When a code checker already knows whether an answer is right, how often does the judge agree?
2. On public human preference votes, how close does the judge get to the people who voted?
3. Does the judge prefer the first answer it sees, the longer answer, or answers from its own model family?

## The setup

We used three small open judges from three families: `qwen2.5:3b`, `llama3.2:3b` and `gemma3:4b`. All three ran through Ollama on a free GitHub Actions runner, at temperature 0 with a fixed seed. Every request and response went into a gzipped fixture file keyed by a hash of the request. The repo replays those files, so every number in this post comes back byte for byte on a laptop with no network and no key. The model digests are in [models.json](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/record/models.json).

The judges saw three kinds of material.

- **Checker labels.** 72 math and code answers whose correctness a checker already knows, half right and half wrong.
- **Human votes.** A seeded sample of 300 first-turn votes from the public `lmsys/mt_bench_human_judgments` set (CC BY 4.0, revision pinned in [DATA.md](DATA.md)). Each judge saw every pair twice, once in each order. Following the MT-Bench paper, a verdict that flips when the answers swap counts as a tie.
- **Bias probes.** The same pair in both orders for position, a padded and an unpadded answer of equal correctness for length, and answers written by `qwen2.5:3b` and `llama3.2:3b` themselves for self-preference.

Intervals are 95% bootstrap intervals. For human votes we resample whole questions, because one question carries several votes. An unreadable verdict always counts against the judge.

## What the real numbers show

**Against checker labels the judges are weak.** Agreement was 0.694 for llama, 0.653 for qwen and 0.611 for gemma ([llama](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/judge_llama3.2-3b.json), [qwen](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/judge_qwen2.5-3b.json), [gemma](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/judge_gemma3-4b.json)). Cohen's kappa tells the same story with less flattery: 0.389 for llama and 0.222 for gemma, whose interval runs from -0.007 to 0.441. The split by task type is starker. On code answers gemma agreed 0.833 of the time. On arithmetic it agreed 0.500, which is a coin flip ([gemma](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/judge_gemma3-4b.json)). A 3B judge reads code well enough but does not check sums.

**Against humans the best judge sits closer to random than to GPT-4.** With ties kept, qwen agreed with the human pick 0.463 of the time, with an interval of 0.408 to 0.519 ([qwen](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/judge_qwen2.5-3b.json)). The paper reports 0.66 for GPT-4, 0.63 between humans and 0.33 for random picks ([paper reference](https://github.com/shreyas-tech7/calibra-eval/blob/main/examples/real/paper_reference.json)). Our sample is not the paper's full set, so we also scored GPT-4's own stored verdicts on our 300 votes. They agree 0.647 of the time ([qwen](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/judge_qwen2.5-3b.json)), close to the paper's 0.66. So the gap comes from the judge, not the sample. Gemma scored 0.353 with ties kept but 0.845 when ties are dropped ([gemma](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/judge_gemma3-4b.json)). It flips its pick so often when the answers swap that most of its verdicts become ties. On the 71 votes where both it and the human picked a side, it usually picked the same side.

**Paired, qwen beats gemma on humans but not on checker labels.** On the same 300 votes qwen is ahead by 0.110, with an interval of 0.035 to 0.189 and an exact McNemar p of 0.001. On the 72 checker-labelled answers the gap is 0.042, with an interval from -0.069 to 0.153 and p = 0.629. Both come from `calibra diff` on the two judge files ([qwen](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/judge_qwen2.5-3b.json), [gemma](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/judge_gemma3-4b.json)). Ranking judges on 72 items would have told us nothing.

**Position bias is large and goes both ways.** On the checker-labelled pairs, llama picked the first slot 0.847 of the time, gemma 0.667 and qwen only 0.306 ([llama](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/judge_llama3.2-3b.json), [gemma](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/judge_gemma3-4b.json), [qwen](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/judge_qwen2.5-3b.json)). All three intervals exclude 0.5. Swapping the order changed llama's pick 0.694 of the time.

**Length bias shows up when a judge grades one answer at a time.** We padded each answer with 307 characters of filler and graded it alone, raw and padded. Qwen accepted padded answers more often: +0.167 on wrong answers, interval +0.056 to +0.306, and +0.139 on right answers, interval +0.028 to +0.250 ([qwen](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/judge_qwen2.5-3b.json)). Gemma accepted padded right answers more often, +0.167 with an interval of +0.056 to +0.306 ([gemma](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/judge_gemma3-4b.json)). Llama showed no clear change ([llama](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/judge_llama3.2-3b.json)). Our pairwise test, two equal answers side by side with one padded, first looked neutral for all three, around 0.5. That was position bias in disguise. A judge that always picks slot A scores exactly 0.5 when each pair is shown in both orders. So we now count only the pairs where the pick held in both orders. Qwen has 21 such pairs and picks the padded one 0.524 of the time, gemma 32 pairs at 0.406, and both intervals cover 0.5. Llama kept its pick in only 1 pair, so its pairwise length preference cannot be measured at all ([qwen](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/judge_qwen2.5-3b.json), [gemma](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/judge_gemma3-4b.json), [llama](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/judge_llama3.2-3b.json)).

**Self-preference could not be tested properly.** The answer models were too good. Llama got all 96 of its answers right and qwen got 93 of 96 ([math](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/math_real.json), [code](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/code_tasks_real.json)). With no wrong llama answers, the bonus within wrong answers has nothing to compare. On right answers alone, both judges accepted every answer from both families, so the own-family bonus is 0.000 with an interval of 0.000 to 0.000. That is a ceiling, not evidence of fairness.

## What surprised us

The llama result on human votes surprised us most. Its agreement with ties kept was 0.230, below random. When we read its raw replies, the reason was plain. On the MT-Bench prompt, llama answered "C", the tie option, for 532 of its 533 distinct prompts. So it called all 300 votes a tie, and 0.230 is exactly the share of votes where the human also said tie (69 of 300). Its kappa is 0.000 ([llama](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/real/judge_llama3.2-3b.json)). The same model gave real right or wrong verdicts on the checker-labelled answers. Change the prompt and the judge becomes a different judge.

We were also surprised by how far the checker-label numbers and the human numbers disagree on which judge is best. Llama is the best of the three against checker labels and the worst against humans. One benchmark would have crowned the wrong judge.

## Limits

- Three judges of about 3B parameters. These numbers say nothing about larger judges.
- 300 of the 1,689 first-turn votes ([meta.json](https://github.com/shreyas-tech7/calibra-eval/blob/main/data/mt_bench_human/meta.json)), one seed. The paper used all of them.
- The checker-labelled set has 72 items, so its intervals are wide.
- The answer models made almost no mistakes, which leaves self-preference unmeasured within wrong answers.
- Each judge gets 8 tokens for its verdict (`max_tokens` in each request of the [replay cache](https://github.com/shreyas-tech7/calibra-eval/blob/main/results/record/judge_qwen2.5-3b.jsonl.gz)). A judge that wants to reason first is cut short, and that counts against it.

## What we would try next

A harder answer set, where the answer models fail often, so self-preference can be measured on wrong answers. A judge prompt that asks for a short reason before the verdict, to see if that helps arithmetic. And a 7B or 8B judge on the same pipeline, which the record workflow can add without touching the rest of the repo. The open ideas are in [PROPOSALS.md](https://github.com/shreyas-tech7/calibra-eval/blob/main/docs/PROPOSALS.md).

Every number above comes from the committed results. You can replay all of it with `bash scripts/replay_real.sh`.
