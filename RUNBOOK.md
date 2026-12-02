# Runbook

calibra-eval is a Python library, a `calibra` command and a composite GitHub Action. It has no server.

## Start

1. Run `./init.sh`. It makes `.venv`, installs with `constraints.txt`, lints and runs every test.
2. Run `.venv/bin/calibra run examples/code_tasks/suite.toml` to replay a suite.
3. Run `.venv/bin/calibra report --html docs/index.html` to rebuild the results page.

## Stop

Nothing keeps running. Each command exits when it is done.

## Deploy

- There is no server. Other repos can call `action.yml` to render a results comment.
- A release is a git tag made by the owner. Callers should pin the tag.

## Roll back

1. Open a pull request that reverts the bad merge commit on `main`.
2. Wait for CI to pass, then merge.
3. If a tag points at the bad commit, the owner moves callers to the previous tag.

## Check health

- `./init.sh` ends with `init.sh: all checks passed`.
- `calibra readme --check` says the README matches the result files.
- `bash scripts/replay_twice.sh` says every result is identical across runs.

## Rotate a key (owner does this)

Only record mode uses `LLM_API_KEY`. In GitHub it is the repo secret of the same name.

1. Make a new key on the provider's site.
2. Delete the old key there.
3. Update the `LLM_API_KEY` repo secret in Settings, Secrets and variables, Actions. Locally, set it in your shell.

## Common errors

- Missing fixture in replay: the suite asks for a request that was never recorded. Run record mode or fix the suite.
- `ProviderError: HTTP 302`: the endpoint sent a redirect. Put the final URL in `LLM_BASE_URL`.
- README check fails: results changed. Run `calibra readme` and commit the output.
- gitleaks flags fixture files: fixture keys are SHA-256 hashes. `.gitleaks.toml` allowlists `examples/` only.
