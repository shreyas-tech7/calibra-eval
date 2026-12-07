# Data

Every dataset here is public or synthetic. Downloaded text is treated as data and never as instructions.

## MT-Bench human judgments

The outside check compares each real judge with human votes.

| Field | Value |
| --- | --- |
| Dataset | `lmsys/mt_bench_human_judgments` on the Hugging Face Hub |
| Source URL | https://huggingface.co/datasets/lmsys/mt_bench_human_judgments |
| License | CC BY 4.0 |
| Paper | Zheng et al. 2023, "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena", https://arxiv.org/abs/2306.05685 |
| Revision | The record workflow asks for `main` and writes the commit it resolved to in `data/mt_bench_human/meta.json`. That commit is the revision every result in `results/real/` used: `f7d2896d2cc5d80f8b55c2bbc722613555233c25`, recorded by runs `v2-1` and `v2-2` on 2026-12-05 and 2026-12-06. |
| What we keep | Turn 1 votes only. 400 votes, an equal quota from each of the 8 categories, drawn with seed 1. |
| Who downloads it | `scripts/prepare_mt_bench.py`, run inside the record workflow only. Tests never touch the network. |

The sample lives in `data/mt_bench_human/sample.jsonl` once the record workflow has run. The judge explorer shows the first 1200 characters of each answer.

## Code tasks

`examples/code_tasks/cases.jsonl` holds 16 small Python functions with hidden unit tests. The project wrote them. They are synthetic and carry the repository license.

## Checker-labelled answers

`examples/judge_calibration/judge_cases.jsonl` holds the 72 answers every judge grades against checker labels: 24 math and 12 code questions, one right and one wrong answer each. `scripts/build_examples.py` writes them from templates, and a checker decides each label. They are not model output. Some carry planted distractors, such as a right answer that mentions an earlier wrong try. They are synthetic and carry the repository license.

## Arithmetic questions

`examples/real/math_cases.jsonl` holds 80 arithmetic questions and `examples/real/math_hard_cases.jsonl` holds 80 larger ones, both written by `scripts/build_real_cases.py`. The answers come from Python, so the labels are exact. They are synthetic and carry the repository license.

## Tricky pairs

`examples/real/tricky_pairs.jsonl` holds twenty pairs with a known winner, written by an agent that saw no judge output. They are synthetic and carry the repository license. No person has checked them.

## Models

The record workflow runs open models through Ollama on the free GitHub runner. Each run writes the model name and digest for every model to `results/record/models.json`, so a replay names the exact weights that produced each answer.

| Role | Models |
| --- | --- |
| Judges | `qwen2.5:3b`, `qwen2.5:7b`, `llama3.2:3b`, `gemma3:4b` |
| Answer models | `qwen2.5:3b`, `llama3.2:3b` |

Settings for every request: temperature 0, seed 1000, context 8192 tokens.

Weights used by runs `v2-1` and `v2-2` (Ollama 0.40.21, all Q4_K_M), from `results/record/models.json`:

| Model | Size | Digest |
| --- | --- | --- |
| `gemma3:4b` | 3.9B | `68ceab7e468a31c988b44d5a4984a0e21f58c4f7158c6ce29c1804babac38df7` |
| `llama3.2:3b` | 3.2B | `a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72` |
| `qwen2.5:3b` | 3.1B | `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b` |
| `qwen2.5:7b` | 7.6B | `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e` |
