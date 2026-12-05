# CLI reference

Generated from the `calibra` argparse help by `scripts/build_site_pages.py`.

## calibra

```text
usage: calibra [-h] [--version] {run,report,readme,diff,pr-comment} ...

The `calibra` command.

positional arguments:
  {run,report,readme,diff,pr-comment}
    run                 run suites (replay from fixtures by default)
    report              print tables from result files, optionally write HTML
    readme              write the README tables from the result files
    diff                compare two result files on the same items (paired)
    pr-comment          render the pull request comment body

options:
  -h, --help            show this help message and exit
  --version             show program's version number and exit
```

## calibra run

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

## calibra diff

```text
usage: calibra diff [-h] [--target-a TARGET_A] [--target-b TARGET_B]
                    [--seed SEED] [--n-boot N_BOOT] [--json]
                    files [files ...]

positional arguments:
  files                a.json [b.json]; one eval file compares its two targets

options:
  -h, --help           show this help message and exit
  --target-a TARGET_A
  --target-b TARGET_B
  --seed SEED
  --n-boot N_BOOT
  --json               print JSON instead of text
```

## calibra report

```text
usage: calibra report [-h] [--results RESULTS] [--html HTML]

options:
  -h, --help         show this help message and exit
  --results RESULTS
  --html HTML
```

## calibra readme

```text
usage: calibra readme [-h] [--readme README] [--results RESULTS] [--check]

options:
  -h, --help         show this help message and exit
  --readme README
  --results RESULTS
  --check            exit 1 if the README is out of date
```

## calibra pr-comment

```text
usage: calibra pr-comment [-h] [--results RESULTS] [--out OUT]

options:
  -h, --help         show this help message and exit
  --results RESULTS
  --out OUT
```
