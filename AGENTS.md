# AGENTS.md

Every agent (Claude Code, Cowork, Codex, Hermes) reads this file before it does anything.
Confirm with this first line in your reply: "Read AGENTS.md (version <date>)."

AGENT-RULES START (version 2026-11-30)
These are stand-in rules. The agents-kit installer replaces everything between the
START and END lines with the current shared rules. Do not edit this block by hand.

1. Do not ask questions. If something is not clear, write your assumption and continue.
2. Do not stop until you have a deliverable result.
3. Use free tools and free tiers only. Do not spend money.
4. Skip any step that needs a key, a sign-in or a payment. List it under "Manual steps".
5. Never commit secrets. Keys go in .env (git ignored). List every key in .env.example.
6. Ask before you delete files, rewrite history or change anything you cannot undo.
7. Write the least code that works. Test each step before the next step.
8. Record each real choice (stack, service, data model) in DECISIONS.md.
9. Keep README.md and PROJECT_CONTEXT.md true when setup or commands change.
10. End with a plain recap: what works, what is left, Manual steps.
AGENT-RULES END

## Project notes

Put rules that are only for this project below this line. The installer keeps them.

- Read docs/build/v2/PROGRESS.md next, then docs/build/v2/DECISIONS.md and docs/build/v2/feature_list.json.
- The v2 upgrade prompt is docs/build/v2/UPGRADE_PROMPT.md. The v1 build files live in docs/build/v1/.
- Run `./init.sh` before and after any change. It installs, lints and runs every test offline.
- Never type numbers into the README. Run `calibra readme`.
- Never change `tests/reference/` values to make a test pass.
- Tests run offline. `tests/conftest.py` blocks non-local sockets.
- No new dependencies beyond numpy, pytest and ruff.

### Commands

- Install, lint and test: `./init.sh`
- Test only: `.venv/bin/python -m pytest`
- Lint: `.venv/bin/python -m ruff check src tests scripts`
- README check: `.venv/bin/calibra readme --check`
- Replay check: `bash scripts/replay_twice.sh`
- Run: `.venv/bin/calibra run examples/code_tasks/suite.toml`
- Build: `pip install -c constraints.txt -e .` (setuptools). No other build step.

### Folder map

- `src/calibra_eval/`: hashing, cases, checkers, schema, fake models, adapter, fixtures, runner, stats, judge, report.
- `examples/`: three suites with cases, fake answer banks and recorded fixtures.
- `results/`: result JSON written by `calibra run`. Never edit by hand.
- `tests/`: offline tests. `tests/reference/` holds hand-computed values.
- `scripts/`: case builders, README and preview generators, checks.
- `action.yml`: the composite action that renders a results comment.
- `tests/evals/cases.jsonl`: checker inputs and verdicts, checked by `tests/test_evals.py`.
