# Runbook

## Run everything offline

```bash
./init.sh
.venv/bin/calibra run examples/*/suite.toml
.venv/bin/calibra audit analyze --check
.venv/bin/calibra readme --check
```

`audit analyze --check` replays the committed cache and exits 1 if `results/real/audit.json` differs.

## Rerun the real-model record lane

1. Edit `record/request.json`. Change `run_id` to a new value. Change models, seeds or shard counts if needed.
2. Commit and push to a branch. The push starts `.github/workflows/record.yml`. You can also start it by hand from the Actions tab.
3. Wait. The `collect` job commits `results/record/<run_id>/`, `results/real/audit.json` and the README tables with the message `record: <run_id>`.
4. Pull the branch and run the offline commands above.

Each job runs under 4 hours. A whole run takes about 2 hours of wall time on 18 parallel jobs.

## Check a run that failed

Open `results/record/<run_id>/status.json`. It lists each job's result and the last 50 log lines of the failing jobs. If the commit is missing, open the Actions tab and read the failing job.

| Symptom | Cause | Fix |
| --- | --- | --- |
| `prepare` fails with an HTTP error | Hugging Face was unreachable | Rerun the workflow |
| `ollama pull` fails | The tag does not exist or the registry is down | Check the tag on ollama.com/library and rerun |
| A judge job times out | The model is slower than planned | Raise `shards.human` in the request and use a new `run_id` |
| `collect` fails on push | The branch moved during the run | Rerun the `collect` job. It rebases and retries four times |
| `audit analyze --check` fails in CI | The cache and `audit.json` disagree | Run `calibra audit analyze` and commit the new `audit.json` |
| `README is out of date` | Results changed | Run `calibra readme` and commit |
| `MissingFixture` in replay | A prompt changed after recording | Revert the prompt change or record a new run |

## Rebuild the docs site

```bash
python -m pip install -e ".[docs]"
python scripts/build_docs.py
mkdocs build --strict
```

## Release

1. Merge the pull request into `main`.
2. Publish a GitHub release named `v0.2.0` from `main`. `release.yml` builds and attaches the files.
3. To publish on PyPI, add a pending trusted publisher on pypi.org for this repo and `release.yml`, and set the repo variable `PUBLISH_PYPI` to `true` before you publish the release.
