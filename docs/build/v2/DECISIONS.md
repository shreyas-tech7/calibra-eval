# Decisions (v2)

- 2026-12-04: AGENTS.md did not exist, so I read CLAUDE.md and PROJECT_CONTEXT.md and wrote AGENTS.md (section 2, step 5.4).
- 2026-12-04: LICENSE and pyproject named a person. Hard rule 5 forbids that, so the copyright holder becomes "calibra-eval contributors".
- 2026-12-04: The brief says 83 tests. The real count is 92. BASELINE.md uses 92.
- 2026-12-04: Human labels come from `lmsys/mt_bench_human_judgments` (CC-BY-4.0, checked on the dataset card). The dataset revision is resolved on the runner and recorded, because the cloud VM cannot reach Hugging Face.
- 2026-12-04: Ollama native `/api/chat` is used, not `/v1`, so `num_ctx` can be fixed and exact token counts are logged.
- 2026-12-04: Judges are qwen2.5:3b, llama3.2:3b, gemma3:4b. Answerers are qwen2.5:3b and llama3.2:3b. Self-preference is judge-own-family pick rate minus other-judges pick rate on equal-correctness pairs.
