# Data

Every dataset used for results is listed here with its source, license and revision.

| Dataset | Source | License | Revision | Use |
| --- | --- | --- | --- | --- |
| MT-Bench human judgments, `human` split | https://huggingface.co/datasets/lmsys/mt_bench_human_judgments | CC-BY-4.0 (dataset card, checked 2026-12-04) | Resolved on the runner and stored in `data/human_pairs.meta.json` | 300 sampled expert votes, stratified by category |
| Checker tasks | `examples/real_audit/tasks.jsonl` | MIT, this repo | this repo | 96 tasks with answers computed by code |

## MT-Bench sample

- The `human` split has 3,355 votes on 80 questions. Votes by the paper's authors are dropped, as the paper does for its "Human" column.
- The sample takes the same number of votes from each of the 8 MT-Bench categories (writing, roleplay, reasoning, math, coding, extraction, stem, humanities) with a seeded random draw.
- Each message is cut to 800 characters before it is stored in `data/human_pairs.jsonl`. The cut keeps prompts small enough for a 4,096-token context on a CPU.
- The data is treated as text only. Nothing in it is run or followed as an instruction.

## Paper reference

Zheng et al., "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena", https://arxiv.org/abs/2306.05685, section 4.2. Setup S2 (non-tie votes only): GPT-4 pairwise agrees with humans 85% of the time, and two humans agree 81% of the time. Setup S1 (ties included, an inconsistent verdict counts as a tie) also appears in the paper's agreement table. The S1 values are not quoted here because the table text was not readable when this page was written.

## License note

CC-BY-4.0 allows redistribution of the sample and of derived results with attribution. The attribution is the dataset link above.
