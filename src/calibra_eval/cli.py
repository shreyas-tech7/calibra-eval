"""The `calibra` command."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import __version__, audit
from .adapter import ProviderError
from .diff import diff_files, diff_markdown
from .fixtures import FixtureStore, MissingFixture
from .readme import update
from .report import html_page, load_results, pr_comment, terminal_report
from .suite import _round, load_suite, run_suite, write_json


def cmd_run(args: Any) -> int:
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


def cmd_report(args: Any) -> int:
    results = load_results(args.results)
    print(terminal_report(results))
    if args.html:
        Path(args.html).write_text(html_page(results), encoding="utf-8")
        print(f"wrote {args.html}")
    return 0


def cmd_readme(args: Any) -> int:
    same = update(args.readme, args.results, check=args.check)
    if args.check:
        print("README matches the result files" if same else "README is out of date: run `calibra readme`")
        return 0 if same else 1
    print("README up to date" if same else "README updated")
    return 0


def cmd_pr_comment(args: Any) -> int:
    audit = json.loads(Path(args.audit).read_text(encoding="utf-8")) if args.audit else None
    body = pr_comment(load_results(args.results), audit)
    if args.out:
        Path(args.out).write_text(body, encoding="utf-8")
    else:
        sys.stdout.write(body)
    return 0


def cmd_diff(args: Any) -> int:
    res = diff_files(args.a, args.b, args.a_target, args.b_target, args.seed, args.n_boot)
    print(json.dumps(res, indent=2, sort_keys=True) if args.json else diff_markdown(res))
    return 0


def _shard(text: str) -> tuple[int, int]:
    i, n = text.split("/")
    return int(i), int(n)


def cmd_audit(args: Any) -> int:
    req = audit.load_request(args.request)
    out = Path(args.out)
    if args.action in ("answers", "judge"):
        shard, shards = _shard(args.shard)
        out.mkdir(parents=True, exist_ok=True)
        if args.action == "answers":
            store = FixtureStore(out / f"fixtures-answers-{shard}of{shards}.jsonl.gz")
            n = audit.record_answers(req, store, "record", shard, shards)
        else:
            store = FixtureStore(out / f"fixtures-{args.stage}-{args.judge}-{shard}of{shards}.jsonl.gz")
            answers = FixtureStore(out / "none.jsonl")
            for f in sorted(Path(args.answers).glob("fixtures-answers-*.jsonl.gz")) if args.answers else []:
                answers.update_from(f)
            n = audit.record_judge(req, args.judge, store, "record", args.stage, shard, shards,
                                   answers=answers if args.answers else None)
        store.save()
        print(f"recorded {n} calls into {store.path}")
        return 0
    if args.action == "merge":
        print(f"merged {audit.merge_fixtures(args.dir, out)} fixtures into {out}")
        return 0
    run_dir = f"results/record/{req['run_id']}"
    store = FixtureStore(args.cache or f"{run_dir}/fixtures.jsonl.gz")
    args.models = args.models or f"{run_dir}/models.json"
    items = audit.load_human(args.human) if Path(args.human).exists() else []
    result = _round(audit.analyze(req, store, items))
    models = json.loads(Path(args.models).read_text()) if args.models and Path(args.models).exists() else {}
    doc = {"kind": "audit", "run_id": req["run_id"], "recorded_on": store.dates(), "request": req,
           "models": models, **result}
    target = Path(args.out)
    if args.check:
        old = json.loads(target.read_text(encoding="utf-8"))
        same = all(old.get(k) == doc[k] for k in result)
        print("audit results match the committed cache" if same else "audit results differ from the cache")
        return 0 if same else 1
    write_json(doc, target)
    print(f"wrote {target}")
    return 0


def main(argv: Any=None) -> int:
    p = argparse.ArgumentParser(prog="calibra", description=__doc__)
    p.add_argument("--version", action="version", version=f"calibra-eval {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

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

    pc = sub.add_parser("pr-comment", help="render the pull request comment body")
    pc.add_argument("--results", default="results")
    pc.add_argument("--out", default=None)
    pc.add_argument("--audit", default=None, help="audit.json to add to the comment")
    pc.set_defaults(fn=cmd_pr_comment)

    df = sub.add_parser("diff", help="compare two eval result files with paired statistics")
    df.add_argument("a")
    df.add_argument("b")
    df.add_argument("--a-target", default=None)
    df.add_argument("--b-target", default=None)
    df.add_argument("--seed", type=int, default=1)
    df.add_argument("--n-boot", type=int, default=2000)
    df.add_argument("--json", action="store_true")
    df.set_defaults(fn=cmd_diff)

    au = sub.add_parser("audit", help="real-judge audit: record on a runner, analyze from the cache")
    au.add_argument("action", choices=["answers", "judge", "analyze", "merge"])
    au.add_argument("--request", default="record/request.json")
    au.add_argument("--out", default="results/real/audit.json",
                    help="folder (answers, judge) or file (analyze)")
    au.add_argument("--shard", default="0/1", help="i/n")
    au.add_argument("--judge", default=None, help="judge family key from the request")
    au.add_argument("--stage", choices=["checker", "human"], default=None)
    au.add_argument("--answers", default=None, help="folder with fixtures-answers-*.jsonl.gz (judge)")
    au.add_argument("--dir", default="rec", help="folder with fixtures-*.jsonl.gz (merge)")
    au.add_argument("--cache", default=None, help="merged fixtures .jsonl.gz (analyze)")
    au.add_argument("--human", default=audit.HUMAN)
    au.add_argument("--models", default=None, help="models.json with tags and digests (analyze)")
    au.add_argument("--check", action="store_true", help="analyze: exit 1 if the stored results differ")
    au.set_defaults(fn=cmd_audit)

    args = p.parse_args(argv)
    try:
        code: int = args.fn(args)
        return code
    except (MissingFixture, ProviderError, ValueError) as e:  # setup and provider problems
        print(f"error: {e.args[0] if e.args else e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
