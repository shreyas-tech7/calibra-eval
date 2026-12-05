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
| Revision | The record workflow asks for `main` and writes the commit it resolved to in `data/mt_bench_human/meta.json`. That commit is the revision every result in `results/real/` used. |
| What we keep | Turn 1 votes only. 300 votes, an equal quota from each of the 8 categories, drawn with seed 1. |
| Who downloads it | `scripts/prepare_mt_bench.py`, run inside the record workflow only. Tests never touch the network. |

The sample lives in `data/mt_bench_human/sample.jsonl` once the record workflow has run. The judge explorer shows the first 1200 characters of each answer.

## Code tasks

`examples/code_tasks/cases.jsonl` holds 16 small Python functions with hidden unit tests. The project wrote them. They are synthetic and carry the repository license.

## Arithmetic questions

`examples/real/math_cases.jsonl` holds 80 arithmetic questions written by `scripts/build_real_cases.py`. The answers come from Python, so the labels are exact. They are synthetic and carry the repository license.

## Models

The record workflow runs open models through Ollama on the free GitHub runner. Each run writes the model name and digest for every model to `results/record/models.json`, so a replay names the exact weights that produced each answer.

| Role | Models |
| --- | --- |
| Judges | `qwen2.5:3b`, `llama3.2:3b`, `gemma3:4b` |
| Answer models | `qwen2.5:3b`, `llama3.2:3b` |

Settings for every request: temperature 0, seed 1000, context 8192 tokens.
