# Command line reference

Generated from `calibra --help`.

## `calibra`

```text
usage: calibra [-h] [--version] {run,report,readme,pr-comment,diff,audit} ...

The `calibra` command.

positional arguments:
  {run,report,readme,pr-comment,diff,audit}
    run                 run suites (replay from fixtures by default)
    report              print tables from result files, optionally write HTML
    readme              write the README tables from the result files
    pr-comment          render the pull request comment body
    diff                compare two eval result files with paired statistics
    audit               real-judge audit: record on a runner, analyze from the
                        cache

options:
  -h, --help            show this help message and exit
  --version             show program's version number and exit
```

## `calibra run`

```text
usage: calibra run [-h] [--record] [--out OUT] [--seed SEED]
                   [--workers WORKERS] [--prices PRICES]
                   suites [suites ...]

positional arguments:
  suites             suite TOML files

options:
  -h, --help         show this help message and exit
  --record           call the model for missing fixtures
  --out OUT          folder for result JSON
  --seed SEED
  --workers WORKERS
  --prices PRICES    optional price table TOML
```

## `calibra report`

```text
usage: calibra report [-h] [--results RESULTS] [--html HTML]

options:
  -h, --help         show this help message and exit
  --results RESULTS
  --html HTML
```

## `calibra readme`

```text
usage: calibra readme [-h] [--readme README] [--results RESULTS] [--check]

options:
  -h, --help         show this help message and exit
  --readme README
  --results RESULTS
  --check            exit 1 if the README is out of date
```

## `calibra pr-comment`

```text
usage: calibra pr-comment [-h] [--results RESULTS] [--out OUT] [--audit AUDIT]

options:
  -h, --help         show this help message and exit
  --results RESULTS
  --out OUT
  --audit AUDIT      audit.json to add to the comment
```

## `calibra diff`

```text
usage: calibra diff [-h] [--a-target A_TARGET] [--b-target B_TARGET]
                    [--seed SEED] [--n-boot N_BOOT] [--json]
                    a b

positional arguments:
  a
  b

options:
  -h, --help           show this help message and exit
  --a-target A_TARGET
  --b-target B_TARGET
  --seed SEED
  --n-boot N_BOOT
  --json
```

## `calibra audit`

```text
usage: calibra audit [-h] [--request REQUEST] [--out OUT] [--shard SHARD]
                     [--judge JUDGE] [--stage {checker,human}]
                     [--answers ANSWERS] [--dir DIR] [--cache CACHE]
                     [--human HUMAN] [--models MODELS] [--check]
                     {answers,judge,analyze,merge}

positional arguments:
  {answers,judge,analyze,merge}

options:
  -h, --help            show this help message and exit
  --request REQUEST
  --out OUT             folder (answers, judge) or file (analyze)
  --shard SHARD         i/n
  --judge JUDGE         judge family key from the request
  --stage {checker,human}
  --answers ANSWERS     folder with fixtures-answers-*.jsonl.gz (judge)
  --dir DIR             folder with fixtures-*.jsonl.gz (merge)
  --cache CACHE         merged fixtures .jsonl.gz (analyze)
  --human HUMAN
  --models MODELS       models.json with tags and digests (analyze)
  --check               analyze: exit 1 if the stored results differ
```
