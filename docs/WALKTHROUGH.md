# Walkthrough

A tour of every file in plain English. One idea per sentence.

## The big picture

calibra-eval runs tests on AI answers. It saves every model answer to a file. Later runs read the
file instead of calling the model. That makes runs free and repeatable. It also tests the AI
judge. It gives the judge answers whose truth is already known. Then it counts how often the
judge is right.

Version 0.2 adds real models. A GitHub Actions workflow starts Ollama on the free runner. Three
small open judges grade real answers and a sample of public human votes. The workflow commits the
saved answers back to the repo, so anyone can replay the real results with no key.

## Top folder

- `README.md` is the front page. Its tables are written by a script, not by hand.
- `init.sh` sets everything up and runs every test. Run it first.
- `pyproject.toml` names the package, its one dependency (numpy) and the `calibra` command.
- `LICENSE` is the MIT license.
- `CHANGELOG.md` lists what changed in each release.
- `CONTRIBUTING.md` explains how to help.
- `action.yml` is a small GitHub Action. It replays the suites and writes a pull request comment.
- `.gitleaks.toml` tunes the secret scanner. It allows the fixture hashes and nothing else.
- `.pre-commit-config.yaml` runs the secret scanner before each commit.
- `.env.example` shows the settings for record mode. The real `.env` is never committed.
- `SECURITY.md` says how to report a security problem.
- `CITATION.cff` tells people how to cite the project.
- `mkdocs.yml` builds the docs site.
- `constraints.txt` pins numpy so replays give the same bytes.
- `AGENTS.md` and `CLAUDE.md` are notes for agent sessions. The build notes live in
  `docs/build/v1/` (first build) and `docs/build/v2/` (this upgrade).

## The package: `src/calibra_eval/`

- `canon.py` turns a request into canonical JSON (sorted keys, no spaces). Then it hashes it
  with SHA-256. That hash is the fixture key.
- `cases.py` reads cases from a JSON Lines file. Each line is one case. It rejects bad lines.
- `schema.py` is a tiny JSON schema checker. It knows `type`, `required`, `properties`, `items`
  and `enum`.
- `checkers.py` decides pass or fail. There are four checkers: exact, regex, JSON schema and unit
  test. The unit test checker runs code in a fresh Python process with a time limit.
- `adapter.py` talks to any OpenAI-compatible endpoint with `urllib`. It reads the key from an
  environment variable. It waits and retries on HTTP 429.
- `fake.py` holds the fake models. They are simulators, not AI. Each answer depends only on the
  request, so it never changes. The fake judge solves math with a safe calculator. It runs only
  the visible code examples, so hidden bugs fool it.
- `fixtures.py` stores and finds saved answers. Replay mode never calls a model. Record mode
  calls the model only for new requests.
- `targets.py` defines what gets tested: a Python function, a shell command or a model.
- `runner.py` runs a target over all cases with several threads. It keeps results in a fixed
  order. It caches Python function calls on disk, keyed by the function file's contents, so an edit is never served stale.
- `stats.py` does the math: mean, standard error, bootstrap intervals, pass@k, paired
  differences, percent agreement and Cohen's kappa.
- `judge.py` runs the judge pass. It asks the judge about each answer, then again with padding,
  then in pairs with the order swapped. It reads only the first word of a verdict.
- `human.py` asks a judge about public human votes, both orders, and counts agreement the way the
  MT-Bench paper does (S1 keeps ties, S2 drops them). Intervals resample whole questions.
- `selfpref.py` checks whether a judge likes its own model family's answers more. It compares
  within right answers and within wrong answers, so a family that writes better answers does
  not look biased.
- `diff.py` compares two judges or two eval runs on the same items. It uses a paired bootstrap
  and an exact McNemar test.
- `ensemble.py` combines saved judge verdicts into majority and swap-and-average ensembles. It
  compares each with the best single judge under the same rule. It makes no model calls.
- `card.py` writes a one page judge card. Each line about what to use the judge for comes from a
  rule on an interval, and the card prints the rules.
- `inspect_io.py` reads and writes Inspect AI `.json` logs. It does not need Inspect installed.
- `realreport.py` writes the real-model tables: judges against checker labels, the outside check,
  the bias table, ensembles and tricky pairs. The paper values come from
  `examples/real/paper_reference.json`.
- `cost.py` adds up tokens and timings. It adds dollars only if you give it a price table.
- `suite.py` reads a suite TOML file and ties everything together.
- `report.py` turns result files into tables: terminal, Markdown, HTML and the PR comment.
- `readme.py` rewrites the README tables between marker comments.
- `cli.py` is the `calibra` command: `run`, `report`, `readme`, `diff`, `ensemble`, `card`,
  `import-inspect`, `export-inspect` and `pr-comment`.

## Examples: `examples/`

- `code_tasks/` has 16 small Python tasks. Each has visible tests and hidden tests. Two fake
  models answer each task 5 times. `fake_bank.json` holds the right and wrong answers.
- `json_extract/` has 20 made-up order notes. The answer must match a schema and the truth.
- `judge_calibration/` has 72 graded answers: 24 math and 12 code questions, each with one right
  and one wrong answer. Checkers made the labels. `suite.real.toml` is ready for a real judge.
- Each `fixtures.jsonl` holds the saved fake-model answers.
- `real/` holds the real-model suites. `code_tasks.toml`, `math.toml` and `math_hard.toml` have
  two open models answer checker-graded tasks. The hard arithmetic is in `math_hard_cases.jsonl`,
  with answers computed by code. Each `judge_*.toml` runs one real judge. `tricky_pairs.jsonl`
  holds twenty pairs with a known winner. `ensembles.json` names the ensemble members.
  `record_request.json` starts a record run when its `run_id` changes.
  `paper_reference.json` holds the paper's agreement numbers and their source.

## Results: `results/`

- One JSON file per suite. `calibra run` writes them. The README reads them.
- `results/seed2/` holds the rerun with seed 2.
- `results/real/` holds the real-model results. `results/record/` holds the saved real answers
  (gzipped JSON Lines) and one folder per record run with its status and logs.

## Tests: `tests/`

- `conftest.py` blocks network access in tests. `test_network_guard.py` proves it works.
- `reference/` holds hand-computed values and the notes that show the arithmetic.
- `test_stats_reference.py` compares the stats code to those values.
- `test_examples.py` replays every suite and compares it to the committed results.
- `test_readme_sync.py` fails if a README number does not match the results.
- `test_repo_quality.py` checks the README order, required files and writing rules.
- `evals/` holds checker cases for the checkers themselves.
- `test_writeup_numbers.py` fails if a decimal in `docs/writeup.md` does not come from a file
  that its paragraph links.
- `test_record_cases.py` checks the hard arithmetic answers and the tricky pairs.
- `fixtures/inspect_log.json` is a small real Inspect log made with Inspect's mock model.
- `test_properties.py` uses Hypothesis to throw random inputs at the parsers and statistics.
- `test_bootstrap_coverage.py` checks that 95% intervals cover a known answer about 95% of the time.
- `test_stats_contract.py` pins output keys, defaults and edge cases found by mutation testing.
- The other test files cover one module each.

## Scripts: `scripts/`

- `build_examples.py` writes the example cases and answer banks. It checks every label.
- `replay_twice.sh` replays all suites twice and compares the bytes.
- `mutation_check.py` breaks the code on purpose and checks that the tests notice.
- `build_real_cases.py` writes the real-model task cases, with every answer computed by code.
- `check_inspect_format.py` checks the Inspect import and export against the real library.
- `check_features.py` runs the steps of every feature in `feature_list.json`.
- `check_links.py` checks links in Markdown and HTML files.
- `make_social_preview.py` draws `docs/social-preview.png`.
- `make_demo.sh` writes `docs/DEMO.md` and records `docs/demo.gif` with asciinema and agg.
- `record_ci.py` plans the record run's job matrix and collects the shards into the repo. It refuses a `run_id` that already has results.
- `ollama_up.sh` starts Ollama in Docker on the runner, from an image pinned by digest, and pulls the models.
- `prepare_mt_bench.py` downloads the human votes at a pinned revision and draws the sample.
- `replay_real.sh` replays the real suites and checks the bytes match `results/real/`.
- `build_site_pages.py` writes the docs site's results, CLI and explorer data pages.
- `check_explorer.js` runs the judge explorer's script against the built data with a small DOM stand-in, so the docs workflow catches a broken explorer.
- `measure_engineering.py` measures tests, coverage, types and mutation score for the README.
- `mutmut_report.py` turns a mutmut cache into `docs/build/v2/mutmut.md`.

## Docs: `docs/`

- `index.md`, `quickstart.md`, `results.md`, `cli.md`, `DESIGN.md`, `RUNBOOK.md`, `DATA.md`,
  `TOOLING.md` and `writeup.md` make the docs site. `explorer/` is the judge explorer page.
- `report.html` is the old single results page. It still opens from disk.
- `cards/` holds one judge card per recorded judge.
- `DEMO.md` is a real terminal transcript. `demo.gif` is the recording in the README.
- `ENVIRONMENT.md` records the build machine.
- `INTERVIEW_QA.md` has questions and answers about the design.
- `HUMAN_STEPS.md` lists what only the owner can do.
- `build/v1/` and `build/v2/` hold the prompts, plans and logs of each build.
- `GITHUB_ABOUT.md` has the repo description and topics.

## Workflows: `.github/workflows/`

- `ci.yml` runs `./init.sh`, the coverage floor, `mypy --strict`, the README check and both
  replay checks on Python 3.11, 3.12 and 3.13. It builds the wheel and smoke tests it in a fresh
  venv, and scans the workflows with zizmor.
- `eval-comment.yml` posts the results table on each pull request from this repo.
- `record.yml` records the real models. It runs when `examples/real/record_request.json` changes
  or when started by hand, and never on pull requests from forks.
- `docs.yml` builds the docs site and deploys it to GitHub Pages from `main`.
- `release.yml` builds the package on a published release and attaches it. It publishes to PyPI
  only when the repo variable `PUBLISH_PYPI` is `true`.
- `codeql.yml` and `scorecard.yml` run security scans. `.github/dependabot.yml` keeps pip and
  action versions fresh.
