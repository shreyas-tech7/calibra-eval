# Decisions (v2)

One line each: the choice, then the reason.

- 2026-12-05: First run. No remote branch held `docs/build/v2/PROGRESS.md`, so the session started fresh on branch `claude/v2-upgrade`. Reason: section 2, step 5.
- 2026-12-05: `UPGRADE_PROMPT.md` was already in the repo, word for word. Kept as is. Reason: section 2, step 5.1.
- 2026-12-05: `AGENTS.md` already existed and `CLAUDE.md` imports it. `CLAUDE.md` becomes the one line `@AGENTS.md`, and its reading order moves into `AGENTS.md`. Reason: section 2, step 5.4.
- 2026-12-05: Hosts probed from the VM (`api.groq.com`, `openrouter.ai`, `huggingface.co`, `registry.ollama.ai`, `ollama.com`, `api.osv.dev`, `semgrep.dev`, `arxiv.org`, `datasets-server.huggingface.co`) all answer `000`. PyPI answers 200. Every model and dataset download happens in GitHub Actions. Reason: section 4.
- 2026-12-05: Record lane runs Ollama (`ollama/ollama:latest`, digest and version saved per model in `results/record/models.json`) on GitHub's free runners. Judges: qwen2.5:3b, llama3.2:3b, gemma3:4b. Answer models: qwen2.5:3b, llama3.2:3b. Reason: free, no keys, two families plus one control family for self-preference.
- 2026-12-05: Judge work is split into 6 shards per judge by request hash (`CALIBRA_SHARD`, record mode only). Reason: CPU runners are slow and each job has a 6 hour cap; shards keep every job far below it.
- 2026-12-05: Fixtures are committed even when a job fails, and record mode only calls missing requests. Reason: a re-run with a new run_id fills only the gaps.
- 2026-12-05: Human set is MT-Bench human judgments, turn 1 only, 300 votes stratified by 8 categories, votes longer than 24000 characters dropped, context 8192. Reason: turn 2 needs the turn-1 context and doubles prompt length on small models; the length cut keeps prompts inside the context window.
- 2026-12-05: The pairwise prompt follows the MT-Bench style but is shorter, and the swap rule is the conservative one (a win only if it wins in both orders, else tie). Reason: small models; the paper used the same conservative rule. Numbers are compared with the paper's range, not claimed equal.
- 2026-12-05: pyarrow is installed only inside the record workflow's prepare job, pinned. Reason: no new runtime dependencies; parquet is only needed to sample the human set.
- 2026-12-05: Model request timeout is configurable (`CALIBRA_TIMEOUT_S`, 900 in the record lane). Reason: long MT-Bench prompts on CPU can take minutes.
- 2026-12-05: v1 build files (PROGRESS, BLOCKERS, DECISIONS, HANDOVER, feature_list.json, PROJECT_CONTEXT, SCOPE, BUILD_PROMPT, PLAN, RELEASE_CHECK) moved to `docs/build/v1/` with `git mv`. `RUNBOOK.md` moved to `docs/RUNBOOK.md`, `evals/` to `tests/evals/`, `record/request.json` to `examples/real/record_request.json`, `docs/index.html` to `docs/report.html` (the docs site needs `index.md`). Reason: S09 root list.
- 2026-12-05: Kept at the root beyond the S09 list: `action.yml` (GitHub needs the composite action at the root so `uses: shreyas-tech7/calibra-eval@v0.2.0` works), `constraints.txt` (the action and CI install with it), `mkdocs.yml` (mkdocs will not use a docs_dir that holds its own config) and dotfiles (`.env.example`, `.gitignore`, `.gitattributes`, `.gitleaks.toml`, `.pre-commit-config.yaml`). Reason: the action and the build need them.
- 2026-12-05: The commit that moved the record request used `[skip ci]`. Reason: a push that adds the request file at its new path would start a second record run while v2-1 is still running.
- 2026-12-05: `LICENSE` keeps its copyright holder line as written in v1. The name was removed everywhere else (pyproject authors, README, tests, docs). Reason: hard rule 5, while not changing the legal notice of an existing license.
