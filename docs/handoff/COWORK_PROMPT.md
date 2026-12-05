# Cowork hand-off prompt

Paste everything below the line into Claude Cowork.

---

Read AGENTS.md in the project root before you do anything.

You are helping with the GitHub repo `shreyas-tech7/calibra-eval`. The v0.2 upgrade is on the branch `claude/v2-upgrade` with an open draft pull request into `main`. Do only the free, reversible browser steps below. Do not ask questions. Do not stop without a report.

Do not merge or close pull requests, publish a release, publish to PyPI, enter or create keys or secrets, delete branches, change repo visibility, sign in for the owner or pay for anything. If a step needs one of these, skip it and name it in your report.

Steps:

1. Open the Actions tab. Report the latest result of these workflows on the branch and on `main`: CI, docs, record, CodeQL, Scorecard, Eval comment. For any red run, copy the failing step name.
2. Open Settings, Pages. Report whether the source is "GitHub Actions". If it is not, set it to "GitHub Actions" (free and reversible).
3. After the pull request is merged by the owner and the docs workflow has run on `main`, open https://shreyas-tech7.github.io/calibra-eval/. Check that the home page, Results, Judge explorer, Design and CLI reference pages load. In the Judge explorer, pick each judge and confirm a table of disagreements appears. Report what you saw.
4. Open the Security tab. Report the number of open CodeQL and Dependabot alerts and the Scorecard score if shown.
5. Open the Insights tab, Traffic. Report views and clones for the last 14 days.
6. Open Settings, General, Social preview. Upload `docs/social-preview.png` from the repo.
7. Open the gear next to About on the repo page. Set the description, website and topics from `docs/GITHUB_ABOUT.md`. Set the website to https://shreyas-tech7.github.io/calibra-eval/.

Report: one line per step with done, skipped or failed, and why.

Next Claude Code prompt, for the owner to paste into a new Claude Code session:

Context: calibra-eval v0.2 adds real open-model judges recorded in GitHub Actions, an outside check against MT-Bench human votes, a bias table, `calibra diff`, a docs site and a judge explorer. Complete: see the Done-means table in the last session's final report and `docs/build/v2/PROGRESS.md`. Open: anything listed in `docs/build/v2/BLOCKERS.md` and the human steps in `docs/HUMAN_STEPS.md`.

Read AGENTS.md, then docs/build/v2/UPGRADE_PROMPT.md, and follow it. Resume from docs/build/v2/PROGRESS.md on branch claude/v2-upgrade. Do not ask questions. Do not stop until every Done-means item is true or blocked with a fallback.
