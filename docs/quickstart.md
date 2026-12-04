# Quickstart

You need Python 3.11 or newer and git. Replay needs no key and no network.

```bash
git clone https://github.com/shreyas-tech7/calibra-eval.git
cd calibra-eval
./init.sh
.venv/bin/calibra audit analyze --check      # replay the real-model cache, compare with the committed audit
.venv/bin/calibra run examples/*/suite.toml  # replay the scripted example suites
.venv/bin/calibra diff results/code_tasks.json results/seed2/code_tasks.json
```

Or install the wheel:

```bash
pip install calibra-eval
calibra --version
```

The PyPI package appears only after the owner switches publishing on. Until then, install from a clone with `pip install -e .`.

## Write your own suite

One JSON object per line in `cases.jsonl` with `id`, `input`, `checker` and an optional `ground_truth`, plus a `suite.toml` that names the target. See `examples/` for the three kinds.

## Record against a model

```bash
export LLM_BASE_URL=https://api.example.com/v1   # any OpenAI-compatible endpoint
export LLM_API_KEY=...                           # read from the environment only
.venv/bin/calibra run --record examples/judge_calibration/suite.real.toml
```

To record with Ollama on your own machine, set `provider = "ollama"` on the model target.
