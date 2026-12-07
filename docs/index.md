# calibra-eval

Offline agent evals that also measure how far their own LLM judges can be trusted.

Many teams grade their agents with an LLM judge and then trust the judge without checking it.
calibra-eval runs evals offline from recorded fixtures, then grades the judge three ways:

- against labels a checker already knows (code tests and exact math answers)
- against public human votes from the MT-Bench human judgments set
- on bias probes: position, verbosity and self-preference

Every number has a 95% interval, every result replays byte for byte with no network, and two runs
are compared with paired statistics.

## Where to go

- [Quickstart](quickstart.md): install, replay, compare, in ten minutes.
- [Results](results.md): every table, generated from the committed result files.
- [Judge audit explorer](explorer/index.html): pick a judge and read where it disagreed with the
  human voters.
- [Design](DESIGN.md): goals, non-goals, the record lane, the statistics and the trade-offs.
- [Write-up](writeup.md): what we built, what we found and what we would change.
- [CLI reference](cli.md): every command and flag.
- [Runbook](RUNBOOK.md): run, rerun the record lane, recover.
- [Data](DATA.md): every dataset, its source, license and revision.
- [Tooling](TOOLING.md): the checks that guard the code.

The source is on [GitHub](https://github.com/shreyas-tech7/calibra-eval).
