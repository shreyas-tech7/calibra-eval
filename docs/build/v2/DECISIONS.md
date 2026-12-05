# Decisions (v2)

One line each: the choice, then the reason.

- 2026-12-05: First run. No remote branch held `docs/build/v2/PROGRESS.md`, so the session started fresh on branch `claude/v2-upgrade`. Reason: section 2, step 5.
- 2026-12-05: `UPGRADE_PROMPT.md` was already in the repo, word for word. Kept as is. Reason: section 2, step 5.1.
- 2026-12-05: `AGENTS.md` already existed and `CLAUDE.md` imports it. `CLAUDE.md` becomes the one line `@AGENTS.md`, and its reading order moves into `AGENTS.md`. Reason: section 2, step 5.4.
- 2026-12-05: Hosts probed from the VM (`api.groq.com`, `openrouter.ai`, `huggingface.co`, `registry.ollama.ai`, `ollama.com`, `api.osv.dev`, `semgrep.dev`, `arxiv.org`, `datasets-server.huggingface.co`) all answer `000`. PyPI answers 200. Every model and dataset download happens in GitHub Actions. Reason: section 4.
