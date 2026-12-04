# calibra-eval

Offline agent evals that also measure how far their own LLM judges can be trusted.

- **Real numbers.** Three small open models judge answers and human-labeled pairs. Results carry intervals.
- **Outside check.** Each judge is compared with public human votes from MT-Bench, next to the paper's reported range.
- **Offline replay.** Every number reproduces from a committed cache with no network and no key.
- **Free.** Recording runs on GitHub Actions with Ollama.

Start with the [quickstart](quickstart.md), read the [results](results.md), or open the [judge audit explorer](judge-explorer.md).

Small open models on a CPU are not frontier models. Do not read the results as a statement about any other model.
