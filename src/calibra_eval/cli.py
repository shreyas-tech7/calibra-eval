"""The `calibra` command."""

import argparse
import sys
from pathlib import Path

from . import __version__
from .adapter import ProviderError
from .fixtures import MissingFixture
from .readme import update
from .report import html_page, load_results, pr_comment, terminal_report
from .suite import _round, load_suite, run_suite, write_json


def cmd_run(args: argparse.Namespace) -> int:
    mode = "record" if args.record else "replay"
    for suite in args.suites:
        cfg, _ = load_suite(suite)
        res = run_suite(suite, mode, args.seed, args.workers, args.prices)
        out = Path(args.out) / f"{cfg['name']}.json"
        write_json(res, out)
        res["_file"] = out.as_posix()
        print(terminal_report([res]))
        print(f"wrote {out}")
    return 0


def cmd_diff(args: argparse.Namespace) -> int:
    import json

    from .diff import diff_results, render

    a = json.loads(Path(args.files[0]).read_text(encoding="utf-8"))
    b = json.loads(Path(args.files[1]).read_text(encoding="utf-8")) if len(args.files) > 1 else a
    d = diff_results(a, b, args.target_a, args.target_b, args.seed, args.n_boot)
    print(json.dumps(d, indent=2) if args.json else render(d))
    return 0


def cmd_ensemble(args: argparse.Namespace) -> int:
    from .ensemble import run_ensembles

    res = _round(run_ensembles(args.results, args.config, args.seed, args.n_boot))
    write_json(res, args.out)
    for e in res["ensembles"]:
        bar = res[e["compared_with"]]["model"]
        rule = " with swap-and-average" if e["compared_with"] == "best_single_swap_average" else ""
        print(f"{e['name']}: agreement {e['agreement_with_ties']['value']:.3f}, "
              f"{e['vs_bar']['diff']:+.3f} against {bar} alone{rule}")
    print(f"wrote {args.out}")
    return 0


def cmd_card(args: argparse.Namespace) -> int:
    from .card import card_markdown, find_judge, judge_card, slug
    from .realreport import load_reference

    res = find_judge(args.results, args.judge)
    c = judge_card(res, load_reference(args.reference))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    name = slug(c["judge"]["model"])
    source = Path(res["_file"]).as_posix()
    (out / f"{name}.md").write_text(card_markdown(c, source), encoding="utf-8")
    write_json(_round(c), out / f"{name}.json")
    print(f"wrote {out / name}.md and {name}.json")
    return 0


def cmd_import_inspect(args: argparse.Namespace) -> int:
    from .inspect_io import import_log

    res = import_log(args.log, args.scorer, args.seed)
    write_json(_round(res), args.out)
    n = res["unscored"]
    note = f", {n} unscored sample{'' if n == 1 else 's'} counted as a failure{'' if n == 1 else ' each'}"
    print(f"wrote {args.out}{note if n else ''}")
    return 0


def cmd_export_inspect(args: argparse.Namespace) -> int:
    import json

    from .inspect_io import export_log

    result = json.loads(Path(args.result).read_text(encoding="utf-8"))
    write_json(export_log(result, args.set, args.target), args.out)
    print(f"wrote {args.out}")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    results = load_results(args.results)
    print(terminal_report(results))
    if args.html:
        Path(args.html).write_text(html_page(results), encoding="utf-8")
        print(f"wrote {args.html}")
    return 0


def cmd_readme(args: argparse.Namespace) -> int:
    same = update(args.readme, args.results, check=args.check)
    if args.check:
        print("README matches the result files" if same else "README is out of date: run `calibra readme`")
        return 0 if same else 1
    print("README up to date" if same else "README updated")
    return 0


def cmd_pr_comment(args: argparse.Namespace) -> int:
    body = pr_comment(load_results(args.results))
    if args.out:
        Path(args.out).write_text(body, encoding="utf-8")
    else:
        sys.stdout.write(body)
    return 0


class _CommandList(argparse.HelpFormatter):
    """A fixed help column. Python before 3.13 measures the command names without their indent, so
    the longest one wraps there and not on 3.13, and the CLI reference page is checked byte for byte."""

    def __init__(self, prog: str) -> None:
        super().__init__(prog)
        self._action_max_length = 20


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="calibra", description=__doc__, formatter_class=_CommandList)
    p.add_argument("--version", action="version", version=f"calibra-eval {__version__}")
    # A short metavar keeps the usage line the same on every Python version (the CLI page is checked).
    sub = p.add_subparsers(dest="cmd", required=True, metavar="command")

    r = sub.add_parser("run", help="run suites (replay from fixtures by default)")
    r.add_argument("suites", nargs="+", help="suite TOML files")
    r.add_argument("--record", action="store_true", help="call the model for missing fixtures")
    r.add_argument("--out", default="results", help="folder for result JSON")
    r.add_argument("--seed", type=int, default=None)
    r.add_argument("--workers", type=int, default=None)
    r.add_argument("--prices", default=None, help="optional price table TOML")
    r.set_defaults(fn=cmd_run)

    rep = sub.add_parser("report", help="print tables from result files, optionally write HTML")
    rep.add_argument("--results", default="results")
    rep.add_argument("--html", default=None)
    rep.set_defaults(fn=cmd_report)

    rd = sub.add_parser("readme", help="write the README tables from the result files")
    rd.add_argument("--readme", default="README.md")
    rd.add_argument("--results", default="results")
    rd.add_argument("--check", action="store_true", help="exit 1 if the README is out of date")
    rd.set_defaults(fn=cmd_readme)

    df = sub.add_parser("diff", help="compare two result files on the same items (paired)")
    df.add_argument("files", nargs="+", help="a.json [b.json]; one eval file compares its two targets")
    df.add_argument("--target-a", default=None)
    df.add_argument("--target-b", default=None)
    df.add_argument("--seed", type=int, default=1)
    df.add_argument("--n-boot", type=int, default=2000)
    df.add_argument("--json", action="store_true", help="print JSON instead of text")
    df.set_defaults(fn=cmd_diff)

    en = sub.add_parser("ensemble", help="compare judge ensembles with the best single judge")
    en.add_argument("--results", default="results/real")
    en.add_argument("--config", default="examples/real/ensembles.json")
    en.add_argument("--out", default="results/real/ensembles.json")
    en.add_argument("--seed", type=int, default=1)
    en.add_argument("--n-boot", type=int, default=2000)
    en.set_defaults(fn=cmd_ensemble)

    cd = sub.add_parser("card", help="write a one page judge card (Markdown and JSON)")
    cd.add_argument("judge", help="model tag or suite name, for example qwen2.5:3b")
    cd.add_argument("--results", default="results/real")
    cd.add_argument("--out", default="docs/cards")
    cd.add_argument("--reference", default=None, help="paper reference JSON for the human baselines")
    cd.set_defaults(fn=cmd_card)

    ii = sub.add_parser("import-inspect", help="turn an Inspect AI .json eval log into a result file")
    ii.add_argument("log")
    ii.add_argument("--out", required=True, help="result JSON to write")
    ii.add_argument("--scorer", default=None, help="scorer name; the log's headline score by default")
    ii.add_argument("--seed", type=int, default=1)
    ii.set_defaults(fn=cmd_import_inspect)

    ei = sub.add_parser("export-inspect", help="write a result file as an Inspect AI .json eval log")
    ei.add_argument("result")
    ei.add_argument("--out", required=True, help="log JSON to write")
    ei.add_argument("--set", choices=("checker", "human"), default="checker",
                    help="judge results: score against the checker labels or the human votes")
    ei.add_argument("--target", default=None, help="eval results: which target to export")
    ei.set_defaults(fn=cmd_export_inspect)

    pc = sub.add_parser("pr-comment", help="render the pull request comment body")
    pc.add_argument("--results", default="results")
    pc.add_argument("--out", default=None)
    pc.set_defaults(fn=cmd_pr_comment)

    args = p.parse_args(argv)
    try:
        rc: int = args.fn(args)
        return rc
    except (MissingFixture, ProviderError, ValueError) as e:  # setup and provider problems
        print(f"error: {e.args[0] if e.args else e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
