# Human steps for v0.2.0

These steps need the owner. Do them in order. Each one is free unless it says so.
Steps 2, 3, 8 and 9 are also in `docs/handoff/COWORK_PROMPT.md`, so Claude Cowork can check them for you.

## 1. Review and merge the pull request

Open https://github.com/shreyas-tech7/calibra-eval/pulls and pick the one from `upgrade/v2` into `main`.

- Read the "What changed" list and the before and after table.
- Check that the CI, docs and Eval comment checks are green on the last commit. A commit made by the record workflow does not start CI, so check the commit after it.
- If it is still a draft, click "Ready for review". Then merge. A merge commit keeps the `record:` commits on `main`. A squash merge folds them in.
- Pull request #8 (from `claude/v2-upgrade`) is an older version of the same work. Close it without merging.

## 2. Set the Pages source to GitHub Actions

Open https://github.com/shreyas-tech7/calibra-eval/settings/pages. Under "Build and deployment", set "Source" to "GitHub Actions".
v0.1 deployed from the `main` branch and `/docs`. v0.2 builds the site with MkDocs in `.github/workflows/docs.yml`, so the old setting would show raw Markdown.
After the merge, the docs workflow deploys to https://shreyas-tech7.github.io/calibra-eval/. Open it and check that the Results and Judge explorer pages load.

## 3. Check the first CodeQL, Scorecard, docs and record runs

Open https://github.com/shreyas-tech7/calibra-eval/actions after the merge.

- **CodeQL** and **Scorecard** have not run on `main` yet. Both start on the push to `main` and then weekly. Check that both are green.
- **docs** should deploy the site (step 2).
- **record** ran on the branch as runs `v2-1` and `v2-2` (see `status.json` under `results/record/`). Run `v2-2` shows red in the Actions tab: every shard succeeded, but its last job could not push, so the session committed the results from the run's artifacts (see `docs/build/v2/DECISIONS.md`). It does not run again on merge. It only starts when `examples/real/record_request.json` changes or when you start it by hand.

## 4. Spot-check 20 labeled cases

The gold labels come from code (math answers) and from public human votes (MT-Bench). No person checked them. Print 20 at random from the repo root:

```bash
python - <<'PY'
import json, random
rng = random.Random(20)
math = [json.loads(l) for f in ("math_cases", "math_hard_cases") for l in open(f"examples/real/{f}.jsonl")]
votes = [json.loads(l) for l in open("data/mt_bench_human/sample.jsonl")]
for c in rng.sample(math, 8):
    print("MATH", c["id"], "|", c["input"].splitlines()[1], "| gold:", c["ground_truth"])
for v in rng.sample(votes, 8):
    print("VOTE", v["id"], v["category"], "| human winner:", v["winner"])
    print("  Q:", v["question"][:200])
for v in rng.sample([json.loads(l) for l in open("examples/real/tricky_pairs.jsonl")], 4):
    print("TRICKY", v["id"], v["category"], "| known winner:", v["winner"])
    print("  A:", v["answer_a"][:150])
    print("  B:", v["answer_b"][:150])
PY
```

For the math lines, work out each expression and check the gold answer. For the votes, read the question and both answers in `data/mt_bench_human/sample.jsonl` and see whether the human winner looks reasonable (ties are allowed). Note what you found in `docs/build/v2/DECISIONS.md` or an issue.

## 5. Publish the GitHub release v0.2.0 from main

Do this after step 1, and after step 6 if you want the PyPI upload too.

Set `date-released` in `CITATION.cff` to the release day if it differs.

Open https://github.com/shreyas-tech7/calibra-eval/releases/new. Set the tag to `v0.2.0`, target `main`, title `v0.2.0`, and paste the `0.2.0` section of `CHANGELOG.md` as the notes. Publish.
`.github/workflows/release.yml` then builds the wheel and sdist, checks them, and attaches them to the release.

## 6. Optional: publish to PyPI

This is free, but a version number on PyPI can never be reused, even after you delete it.

1. Sign in at https://pypi.org and open https://pypi.org/manage/account/publishing/.
2. Add a pending publisher: PyPI project name `calibra-eval`, owner `shreyas-tech7`, repository `calibra-eval`, workflow `release.yml`, environment `pypi`.
3. Open https://github.com/shreyas-tech7/calibra-eval/settings/variables/actions and add the repository variable `PUBLISH_PYPI` with the value `true`.
4. Then do step 5. The `pypi` job in `release.yml` uploads with a short-lived token and no stored secret.

## 7. Delete the merged branches

After step 1, delete the old work branches. Check that each one is merged or no longer needed first.

```bash
for b in upgrade/v2 claude/v2-upgrade claude/build-calibra-eval claude/nifty-allen-pvo91j claude/project-thread-57d8sh cleanup/2026-12; do
  gh api -X DELETE "repos/shreyas-tech7/calibra-eval/git/refs/heads/$b"
done
```

Or use the trash icon on https://github.com/shreyas-tech7/calibra-eval/branches.

## 8. Upload the social preview and set the About box

- Open https://github.com/shreyas-tech7/calibra-eval/settings, then "Social preview". Upload `docs/social-preview.png` (1280 x 640).
- Set the description, website and topics from `docs/GITHUB_ABOUT.md`. That file has the `gh api` commands too.

## 9. Check the Security and Insights tabs

- https://github.com/shreyas-tech7/calibra-eval/security: open CodeQL and Dependabot alerts, and the Scorecard result after its first run.
- https://github.com/shreyas-tech7/calibra-eval/graphs/traffic: views and clones.

## 10. Optional: free provider keys

The record lane uses Ollama on the runner and needs no key. No workflow reads a provider key today.
To try a hosted OpenAI-compatible judge on your own machine, set `LLM_BASE_URL` to the provider's `/v1` address and the key in `LLM_API_KEY` in your shell, then run a suite with a real target. Never commit a key. If a later run adds a provider lane to `record.yml`, add the key as a repository secret at https://github.com/shreyas-tech7/calibra-eval/settings/secrets/actions.

## 11. Optional: list the Action on the GitHub Marketplace

`action.yml` makes the repo usable as a GitHub Action. Listing it needs you to accept the Marketplace terms: on the release form from step 5, tick "Publish this Action to the GitHub Marketplace" and follow the steps.

## 12. Optional: a second record run

To record again (a new model or a bigger sample, see `docs/PROPOSALS.md` for ideas), edit `examples/real/record_request.json`:

- Set a new `run_id`, for example `v2-3`. The workflow refuses a `run_id` that already has results.
- Keep `hf_revision` at `f7d2896d2cc5d80f8b55c2bbc722613555233c25` unless you want newer votes.

Commit the change on a branch. The push starts `record.yml`. See `docs/RUNBOOK.md` for the full steps.
