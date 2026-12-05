# Runbook

calibra-eval is a Python library, a `calibra` command and a composite GitHub Action. It has no
server. This page says how to run it, how to rerun the record lane and how to recover from each
known failure.

## Run

1. Run `./init.sh`. It makes `.venv`, installs with `constraints.txt`, lints and runs every test
   offline.
2. Replay a suite: `.venv/bin/calibra run examples/code_tasks/suite.toml`.
3. Replay the real-model results: `.venv/bin/calibra run --out results/real examples/real/*.toml`.
4. Compare two runs: `.venv/bin/calibra diff results/real/judge_qwen2.5-3b.json results/real/judge_llama3.2-3b.json`.
5. Rebuild the README tables: `.venv/bin/calibra readme`. Rebuild the HTML report:
   `.venv/bin/calibra report --html docs/report.html`.
6. Rebuild the site pages: `.venv/bin/python scripts/build_site_pages.py`, then
   `.venv/bin/mkdocs build --strict` after `pip install -e ".[docs]"`.

Nothing keeps running. Each command exits when it is done.

## Check health

- `./init.sh` ends with `init.sh: all checks passed`.
- `.venv/bin/calibra readme --check` says the README matches the result files.
- `bash scripts/replay_twice.sh` says every fixture result is identical across runs.
- `bash scripts/replay_real.sh` says every real-model result matches `results/real/`.

## Rerun the record lane

The record lane is `.github/workflows/record.yml`. It runs Ollama on GitHub's free runners. It
needs no key and costs nothing.

1. Edit `examples/real/record_request.json`. Give it a new `run_id` (for example `v2-2`). The `plan`
   job refuses a `run_id` that already has a `status.json`, so an old run is never overwritten. Set
   `hf_revision` to `f7d2896d2cc5d80f8b55c2bbc722613555233c25` to reuse the votes of run `v2-1`.
   Change the judges, answer models, shard count or sample size there if needed.
2. Commit and push to any branch. The push starts the workflow. It also runs by hand from the
   Actions tab.
3. The jobs: `plan` reads the request, `prepare` samples the human votes, `answers` records the two
   answer models, `judge` runs each judge as shards, and `collect` merges the shards, replays,
   rebuilds the README and commits `record: <run_id>` to the same branch.
4. Pull the branch. `results/record/<run_id>/status.json` lists every job and its log tail.

A rerun only calls the model for requests that are not in the committed cache. The Ollama server
image is pinned by digest in `scripts/ollama_up.sh` (0.40.21, the version run `v2-1` used).

## Recover

| Symptom | Cause | Fix |
| --- | --- | --- |
| `collect` says a judge shard failed | runner ran out of time or Ollama stopped | Read the log tail in `results/record/<run_id>/status.json`. Bump `run_id` and push. Only missing requests run again. |
| `answers` failed | model pull or a slow request | Same as above. Judges that depend on answers fail their self-preference step until answers exist. |
| `prepare` failed | Hugging Face download | Set `hf_revision` in the request to a known revision hash and rerun. |
| `replay_real.sh` reports a difference | code changed how results are computed | Run `calibra run --out results/real examples/real/*.toml`, review the diff, commit. |
| `missing fixture` in replay | a prompt changed, so its key changed | Rerun the record lane. Never edit a fixture by hand. |
| `ProviderError: HTTP 302` | the endpoint sent a redirect | Put the final URL in `LLM_BASE_URL`. |
| README check fails | results changed | Run `calibra readme` and commit the output. |
| gitleaks flags fixture files | fixture keys are SHA-256 hashes | `.gitleaks.toml` allowlists the fixture folders only. |

## Deploy

- There is no server. Other repos call `action.yml` to render a results comment. They should pin a
  release tag.
- The docs site deploys from `.github/workflows/docs.yml` on pushes to `main`. The Pages source in
  the repository settings must be "GitHub Actions".
- A release is a GitHub release published by the owner. `.github/workflows/release.yml` builds and
  attaches the files. It publishes to PyPI only when the repository variable `PUBLISH_PYPI` is
  `true` and PyPI trusted publishing is set up.

## Roll back

1. Open a pull request that reverts the bad merge commit on `main`.
2. Wait for CI to pass, then merge.
3. If a release points at the bad commit, the owner marks it as a pre-release and callers move to
   the previous tag.

## Keys

The record lane needs no key. Record mode against another OpenAI-compatible endpoint reads
`LLM_BASE_URL` and, if set, `LLM_API_KEY` from the environment. calibra never prints, logs or
stores a key. To rotate one, make a new key at the provider, delete the old one there, and update
your shell or the repository secret.
