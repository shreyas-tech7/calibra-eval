# Design: calibra-eval

## Context

Teams grade agent output with an LLM judge and then trust the judge without checking it. A judge
can be wrong in quiet ways. It can prefer the first answer it reads, reward a padded answer over a
short correct one, or favour answers written by its own model family. A pass rate on a few dozen
questions also hides a wide margin of error, and two runs that differ by three points are often
the same run with different luck.

calibra-eval is a small Python library, a `calibra` command and a composite GitHub Action. It runs
evals offline from recorded fixtures, and it grades its own judge against labels it can trust.

## Goals

1. Every number in the README comes from a committed result file and replays byte for byte with no
   network and no key.
2. A judge is graded three ways: against checker labels (code tests and exact math answers),
   against public human votes (MT-Bench human judgments), and on bias probes (position, verbosity,
   self-preference). Each number has an interval.
3. Two runs or two models are compared with paired statistics on the items they share.
4. Recording real model output costs nothing. The record lane runs small open models on GitHub's
   free runners.

## Non-goals

- Running untrusted code safely. The unittest checker uses a subprocess with a timeout and a clean
  environment. It is not a sandbox.
- Ranking frontier models. The record lane runs models from 3B to 7.6B parameters because they are free to run on
  a CPU runner. The point is to measure the judge method, not to crown a model.
- A hosted service or dashboard. Reports are files: JSON, Markdown, HTML and a static site.

## Design

### Record and replay

Every model call goes through `CachedModel` (`src/calibra_eval/fixtures.py`). The request is
written as canonical JSON (sorted keys, fixed separators) and hashed with SHA-256. In replay mode
the response is read from the fixture file under that key. A missing key is an error, never a
silent model call. In record mode only missing keys call the model, so a rerun fills gaps and does
not redo work. Fixture files ending in `.gz` are gzipped with a fixed timestamp, so the same
content gives the same bytes.

### Sharded recording

`CALIBRA_SHARD=i/n` makes record mode skip every request whose key, read as an integer, is not
`i` modulo `n`. Skipped requests are not stored. The record workflow runs each judge as eight shards
in parallel and the collect job unions the shard files by name. Sharding by key means the split
does not depend on case order, worker count or which suite asked.

### The judge suite

`run_calibration` (`judge.py`) builds every prompt first and sends them through a thread pool, so
the result never depends on worker count. It asks four kinds of question:

- pointwise verdicts on 72 answers whose correctness a checker knows
- the same answers with a fixed padding paragraph, to see if length buys a pass
- swapped pairs (right first, then right second), for position bias
- length-controlled pairs: the same answer against itself plus padding, in both orders

`human.py` asks each judge about 400 MT-Bench human votes in both orders and applies the
conservative swap rule from the MT-Bench paper: a win counts only if it wins in both orders,
anything else is a tie. `selfpref.py` asks each judge to grade answers written by two model
families and reports the own-family bonus: how much more often the judge accepts its own family's
answers than the other family's, at the same correctness.

### Statistics

`stats.py` holds the standard error, percentile bootstrap, pass@k (Chen et al. 2021), Cohen's
kappa, a paired difference with paired and unpaired errors, a cluster bootstrap, a stratified
bootstrap and an exact McNemar test. The rules:

- Unreadable verdicts count against the judge. A broken judge can never look better than a
  working one.
- Repeated samples of one question are one cluster. Votes on one MT-Bench question are one
  cluster. Treating them as independent would make intervals too narrow.
- Checker-label comparisons resample within task type, so every resample keeps the same mix of
  math and code.
- NumPy is pinned in `constraints.txt` because NumPy does not promise the same random stream
  across versions, and the committed results must replay byte for byte.

`tests/test_bootstrap_coverage.py` checks on synthetic data with a known answer that the cluster
and stratified intervals hold the truth at least 85% of the time.

### Reports

`report.py` and `readme.py` render terminal tables, JSON, the HTML report, the pull request comment
and the README blocks between `<!-- calibra:...:start -->` markers. `calibra readme --check` fails
CI if the README drifts from the result files.

## Alternatives weighed

- **A paid API for the record lane.** Better models, but it needs a key and money, and a fork could
  not reproduce it. Ollama on Actions is free and anyone can rerun it.
- **One record job per judge.** Simpler, but a CPU runner takes hours on long MT-Bench prompts and
  a job stops at six hours. Eight shards keep each job far below that.
- **Normal intervals everywhere.** Cheap, but wrong near 0 and 1 and blind to clustering. The
  bootstrap costs a few seconds and handles both.
- **The full MT-Bench human set.** About 3,300 votes with both turns. Turn 2 doubles the prompt and
  needs the turn 1 context. On small CPU models that is slow and mostly measures context handling, so the
  lane samples 400 turn 1 votes, stratified by category.
- **Storing fixtures as one JSON object.** Easy to read, but every change rewrites the file. JSON
  lines sorted by key give small diffs and gzip well.

## Trade-offs

- Small judges make the human agreement numbers lower than the paper's GPT-4 numbers. The README
  says so next to the paper range instead of hiding it.
- The padding probe uses one fixed paragraph. It measures sensitivity to that paragraph, not to
  every kind of verbosity.
- Self-preference uses two answer families and one control judge. It can show a bonus, but it
  cannot separate style familiarity from true self-recognition.

## Risks

- **A model tag moves.** `ollama/ollama:latest` and model tags can change. The record lane saves
  each model's digest and the server version in `results/record/models.json`, and replay never
  needs the model again.
- **The dataset changes.** The prepare job saves the Hugging Face revision hash in
  `data/mt_bench_human/meta.json`.
- **Prompt injection in answers.** Answers and human-vote text are data. They only ever sit inside a
  prompt. Nothing parses them as instructions to calibra.
- **Workflow abuse.** Every action is pinned to a commit, permissions are least privilege, and the
  record workflow never runs on pull requests.
