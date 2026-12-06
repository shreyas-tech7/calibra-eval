# Quickstart

You need Python 3.11 or newer and git. No key, no GPU and no network after install.

## Install

```bash
git clone https://github.com/shreyas-tech7/calibra-eval
cd calibra-eval
./init.sh
```

`init.sh` makes `.venv`, installs calibra-eval with its dev tools, lints and runs every test
offline. It ends with `init.sh: all checks passed`.

## Replay a suite

```bash
.venv/bin/calibra run examples/code_tasks/suite.toml
```

Every model answer comes from `examples/code_tasks/fixtures.jsonl`. The result lands in
`results/code_tasks.json`.

## Replay the real-model results

```bash
.venv/bin/calibra run --out results/real examples/real/*.toml
bash scripts/replay_real.sh
```

The answers come from the gzipped cache in `results/record/`, which the record lane wrote on
GitHub's runners with small open models.

## Compare two judges

```bash
.venv/bin/calibra diff results/real/judge_qwen2.5-3b.json results/real/judge_llama3.2-3b.json
```

The diff pairs the judges on the same cases and the same human votes. It prints the accuracy of
each, the difference with a 95% interval and an exact McNemar test.

## Write your own suite

A suite is a TOML file with a cases file and one or more targets. Copy
`examples/json_extract/suite.toml`, point `cases` at your JSON lines file and pick a checker:
`exact`, `regex`, `json_schema` or `unittest`. Run it with `--record` and `LLM_BASE_URL` set to any
OpenAI-compatible endpoint, then commit the fixture file so anyone can replay it.
