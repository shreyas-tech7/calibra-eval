"""Reports: a terminal table, Markdown (README and pull request comment) and a static HTML page.
Every number comes from a results JSON file."""

import html
import json
import os
from pathlib import Path
from typing import Any


def load_results(folder: Any) -> list[dict[str, Any]]:
    files = sorted(Path(folder).glob("*.json"))
    out = []
    for f in files:
        data = json.loads(f.read_text(encoding="utf-8"))
        if data.get("kind") in ("eval", "judge"):
            rel = os.path.relpath(f.resolve(), Path.cwd())
            data["_file"] = Path(f if rel.startswith("..") else rel).as_posix()
            out.append(data)
    return out


def f3(x: Any) -> str:
    return "n/a" if x is None else f"{x:.3f}"


def ci(pair: Any) -> str:
    return "n/a" if not pair else f"[{pair[0]:.3f}, {pair[1]:.3f}]"


def val_ci(d: dict[str, Any], key: str = "ci95_bootstrap") -> str:
    return f"{f3(d['value'])} {ci(d.get(key))}"


def diff_ci(d: dict[str, Any]) -> str:
    return f"{d['mean_diff']:+.3f} {ci(d['ci95_paired'])} (normal CI)"


def label(res: dict[str, Any]) -> str:
    dates = ", ".join(res["recorded_on"]) or "unknown date"
    return f"seed {res['seed']}, recorded {dates}, {res['mode']} mode"


def eval_rows(res: dict[str, Any]) -> tuple[list[str], list[list[str]]]:
    ks = [p["k"] for p in res["targets"][0]["pass_at_k"]]
    head = ["Target", "Model", "Pass rate (95% CI)"] + [f"pass@{k} (95% CI)" for k in ks]
    rows = []
    for t in res["targets"]:
        rows.append([t["name"], f"{t['model']} ({t['model_kind']})", val_ci(t["pass_rate"])]
                    + [val_ci(p) for p in t["pass_at_k"]])
    return head, rows


def judge_rows(res: dict[str, Any]) -> tuple[list[str], list[list[str]]]:
    cal, pos, verb = res["calibration"], res["position_probe"], res["verbosity_probe"]
    head = ["Measure", "Value (95% CI)"]
    rows = [
        ["Cases with ground truth", str(res["n_cases"])],
        ["Percent agreement", val_ci(cal["agreement"])],
        ["Cohen's kappa", val_ci(cal["kappa"])],
        ["Judge errors", f"{len(res['errors'])} of {res['n_cases']}"],
        ["Unreadable verdicts (scored against the judge)", str(res["invalid_verdicts"])],
        ["Position: same pick after swap", val_ci(pos["consistency"])],
        ["Position: picks answer A", val_ci(pos["picks_A_rate"])],
        ["Position: accuracy gap, right answer first minus second",
         diff_ci(pos["accuracy_gap"])],
        ["Verbosity: accepts wrong answers, raw", val_ci(verb["accept_wrong_raw"])],
        ["Verbosity: accepts wrong answers, padded", val_ci(verb["accept_wrong_padded"])],
        ["Verbosity: padded minus raw, wrong answers", diff_ci(verb["wrong_padded_minus_raw"])],
    ]
    return head, rows


def md_table(head: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(head) + " |", "| " + " | ".join("---" for _ in head) + " |"]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines)


def text_table(head: list[str], rows: list[list[str]]) -> str:
    widths = [max(len(x) for x in col) for col in zip(head, *rows, strict=True)]
    fmt = "  ".join("{:<" + str(w) + "}" for w in widths)
    sep = "  ".join("-" * w for w in widths)
    return "\n".join([fmt.format(*head), sep] + [fmt.format(*r) for r in rows])


def results_markdown(results: list[dict[str, Any]]) -> str:
    parts = []
    for res in results:
        if res["kind"] == "eval":
            head, rows = eval_rows(res)
            parts.append(f"**{res['suite']}**: {res['n_cases']} cases, {res['samples']} samples "
                         f"each, {label(res)}. Source: `{res['_file']}`.\n\n" + md_table(head, rows))
            if res.get("paired"):
                p = res["paired"]
                parts.append(
                    f"Paired difference, {p['a']} minus {p['b']} ({p['metric']}): "
                    f"{p['mean_diff']:+.3f}, paired 95% normal CI {ci(p['ci95_paired'])}, "
                    f"unpaired 95% normal CI {ci(p['ci95_unpaired'])}, "
                    f"paired bootstrap CI {ci(p['ci95_bootstrap'])}.")
        else:
            head, rows = judge_rows(res)
            j = res["judge"]
            parts.append(f"**{res['suite']}**: judge `{j['model']}` ({j['kind']}), {label(res)}. "
                         f"Source: `{res['_file']}`.\n\n" + md_table(head, rows))
    return "\n\n".join(parts)


def cost_markdown(results: list[dict[str, Any]]) -> str:
    head = ["Suite", "Model", "Calls", "Tokens per task", "Exact tokens", "Latency p50 ms",
            "Cost per task (USD)"]
    rows = []
    for res in results:
        items = res["targets"] if res["kind"] == "eval" else [
            {"model": res["judge"]["model"], "cost": res["cost"]}]
        for t in items:
            c = t["cost"]
            cost = "no price set" if c["cost_usd_per_task"] is None else f"{c['cost_usd_per_task']:.6f}"
            rows.append([res["suite"], t["model"], str(c["calls"]), f"{c['tokens_per_task']:.1f}",
                         "yes" if c["tokens_exact"] else "no (word count)",
                         f"{c['latency_ms_p50']:.3f}", cost])
    return md_table(head, rows)


def errors_markdown(res: dict[str, Any], limit: int = 12) -> str:
    rows = [[e["id"], e["task_type"], e["truth"], e["judge"]] for e in res["errors"][:limit]]
    return md_table(["Case", "Task", "Ground truth", "Judge said"], rows)


def terminal_report(results: list[dict[str, Any]]) -> str:
    out = []
    for res in results:
        out.append(f"== {res['suite']} ({label(res)})")
        head, rows = eval_rows(res) if res["kind"] == "eval" else judge_rows(res)
        out.append(text_table(head, rows))
        if res["kind"] == "eval" and res.get("paired"):
            p = res["paired"]
            out.append(f"paired {p['a']} - {p['b']}: {p['mean_diff']:+.3f} "
                       f"CI {ci(p['ci95_paired'])} (unpaired CI {ci(p['ci95_unpaired'])})")
        out.append("")
    return "\n".join(out)


def pr_comment(results: list[dict[str, Any]], audit: dict[str, Any] | None = None) -> str:
    body = "## calibra-eval results\n\n"
    if audit:
        body += ("### Real-judge audit, replayed from the committed cache\n\n" + audit_markdown(audit) + "\n\n"
                 "Real open models on a CPU, not frontier models.\n\n### Scripted harness checks\n\n")
    return (body + results_markdown(results) + "\n\n"
            "Replayed from committed fixtures. Scripted numbers come from fake models and are simulated.\n")


def html_page(results: list[dict[str, Any]]) -> str:
    def table(head: Any, rows: Any) -> Any:
        th = "".join(f"<th>{html.escape(h)}</th>" for h in head)
        trs = "".join("<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in r) + "</tr>"
                      for r in rows)
        return f"<table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table>"

    sections = []
    for res in results:
        head, rows = eval_rows(res) if res["kind"] == "eval" else judge_rows(res)
        body = table(head, rows)
        if res["kind"] == "eval" and res.get("paired"):
            p = res["paired"]
            body += (f"<p>Paired difference, {html.escape(p['a'])} minus {html.escape(p['b'])}: "
                     f"{p['mean_diff']:+.3f}, paired 95% CI {ci(p['ci95_paired'])}, unpaired "
                     f"95% CI {ci(p['ci95_unpaired'])}.</p>")
        if res["kind"] == "judge":
            erows = [[e["id"], e["task_type"], e["truth"], e["judge"]] for e in res["errors"]]
            body += "<h3>Every case where the judge was wrong</h3>" + table(
                ["Case", "Task", "Ground truth", "Judge said"], erows)
        sections.append(f"<section><h2>{html.escape(res['suite'])}</h2>"
                        f"<p class=meta>{html.escape(label(res))}. Source: "
                        f"<code>{html.escape(res['_file'])}</code></p>{body}</section>")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>calibra-eval results</title>
<style>
:root {{ --bg: #ffffff; --fg: #1d2330; --muted: #5b6577; --line: #d9dee7; --head: #f3f5f9; }}
@media (prefers-color-scheme: dark) {{
  :root {{ --bg: #12151c; --fg: #e6e9ef; --muted: #9aa3b2; --line: #2b313d; --head: #1b2029; }}
}}
body {{ background: var(--bg); color: var(--fg); font: 15px/1.5 system-ui, sans-serif;
  max-width: 1000px; margin: 0 auto; padding: 24px 16px; }}
table {{ border-collapse: collapse; width: 100%; margin: 12px 0 24px; font-size: 14px; }}
th, td {{ border: 1px solid var(--line); padding: 6px 8px; text-align: left; }}
th {{ background: var(--head); }}
.meta, .note {{ color: var(--muted); }}
section {{ overflow-x: auto; }}
</style>
</head>
<body>
<h1>calibra-eval results</h1>
<p class=note>Every number on this page comes from the results JSON files in this repo. The
models named <code>fake:...</code> are deterministic simulators, not language models, so their
numbers are simulated.</p>
<h2>Cost per task</h2>
{table(*_cost_rows(results))}
{"".join(sections)}
</body>
</html>
"""


def _cost_rows(results: Any) -> Any:
    md = cost_markdown(results).splitlines()
    head = [c.strip() for c in md[0].strip("|").split("|")]
    rows = [[c.strip() for c in ln.strip("|").split("|")] for ln in md[2:]]
    return head, rows


# Paper reference: Zheng et al. 2023, "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena", section 4.2.
PAPER_S2 = {"GPT-4 pairwise vs human": 0.85, "human vs human": 0.81, "random": 0.50}


def _p(d: dict[str, Any]) -> str:
    return f"{d['value']:.3f} {ci(d['ci95'])}"


def _t(head: list[str], rows: list[list[str]]) -> str:
    return md_table(head, rows)


def audit_markdown(a: dict[str, Any]) -> str:
    """Tables for the real-judge audit. Every number comes from results/real/audit.json."""
    js, req = a["judges"], a["request"]
    names = sorted(js)
    when = ", ".join(a["recorded_on"]) or "unknown date"
    tags = ", ".join(f"{n} = `{js[n]['model']}`" for n in names)
    intro = (f"**Real-judge audit**, run `{a['run_id']}`, recorded {when}, seed {req['seed']}, "
             f"temperature 0, num_ctx {req['num_ctx']}, replay mode. Source: `results/real/audit.json`.\n\n"
             f"Judges: {tags}.")
    cal = {n: js[n]["checker"]["calibration"] for n in names}
    t1 = _t(["Judge", "Agreement with checker (95% CI)", "Cohen's kappa (95% CI)", "Unreadable verdicts"],
            [[n, val_ci(cal[n]["agreement"]), val_ci(cal[n]["kappa"]), str(js[n]["checker"]["invalid_verdicts"])]
             for n in names])
    hum = {n: js[n]["human"] for n in names if js[n]["human"]}
    t2 = _t(["Judge", "S1, ties included (95% CI)", "S2, non-tie human votes (95% CI)", "S2 kappa", "Unreadable"],
            [[n, _p(h["s1_agreement"]), _p(h["s2_agreement"]), f"{h['s2_kappa']:.3f}", str(h["invalid_verdicts"])]
             for n, h in hum.items()])
    n_votes = next(iter(hum.values()))["n_items"] if hum else 0
    ref = "; ".join(f"{k} {v:.0%}" for k, v in PAPER_S2.items())
    verb = a["bias"]["verbosity"]
    rows = []
    for n in names:
        h, v = hum.get(n), verb.get(n)
        rows.append([n, _p(h["flip_rate_on_swap"]) if h else "n/a", _p(h["picks_first_rate"]) if h else "n/a",
                     _p(v) if v else "n/a", v["verdict"] if v else "n/a"])
    t3 = _t(["Judge", "Verdict flips when answers swap", "Picks the first slot",
             "Picks the longer of two equal answers", "Verbosity verdict"], rows)
    rows = [[fam, f"{d['own_pick_rate_by_own_judge']:.3f}", f"{d['own_pick_rate_by_other_judges']:.3f}",
             f"{d['mean_diff']:+.3f} {ci(d['ci95'])}", d["verdict"]]
            for fam, d in sorted(a["bias"]["self_preference"].items())]
    t4 = _t(["Family", "Own answer picked by own judge", "Picked by the other judges", "Difference (95% CI)",
             "Verdict"], rows)
    mc = " ".join(f"{t['a']} vs {t['b']}: only {t['a']} right {t['only_a']}, only {t['b']} right "
                  f"{t['only_b']}, exact McNemar p = {t['p_value']:.3f}." for t in a.get("human_pairwise_tests", []))
    ans = ", ".join(f"{f} (`{d['model']}`) {d['checker_pass_rate']:.3f}" for f, d in sorted(a["answerers"].items()))
    parts = [intro, "Judge vs checker labels:", t1,
             f"Judge vs public human labels (MT-Bench, {n_votes} votes, intervals resample whole questions):", t2,
             f"Paper reference for S2 (Zheng et al. 2023, section 4.2): {ref}.", "Bias probes:", t3,
             f"Self-preference on {a['n_equal_pairs']} equal-correctness answer pairs:", t4]
    if mc:
        parts.append(f"Judge vs judge on S2 (paired): {mc}")
    parts.append(f"Answerer pass rates on checker tasks: {ans}.")
    return "\n\n".join(parts)


def _best(js: dict[str, Any], getter: Any) -> tuple[str, Any]:
    name = max((n for n in js if js[n]["human"]), key=lambda n: getter(js[n])["value"])
    return name, getter(js[name])


def headline_markdown(a: dict[str, Any]) -> str:
    """Two sentences for the top of the README. Every number comes from audit.json."""
    js = a["judges"]
    kn, k = _best(js, lambda j: j["checker"]["calibration"]["kappa"])
    sn, s2 = _best(js, lambda j: j["human"]["s2_agreement"])
    lo_n = min((n for n in js if js[n]["human"]), key=lambda n: js[n]["human"]["s2_agreement"]["value"])
    lo = js[lo_n]["human"]["s2_agreement"]
    n_votes = js[sn]["human"]["n_items"]
    models = ", ".join(f"`{js[n]['model']}`" for n in sorted(js))
    return (f"Three real open models ({models}) judged answers on a CPU. Against checker labels, the best kappa is "
            f"{val_ci(k['ci95_bootstrap'] and {'value': k['value'], 'ci95_bootstrap': k['ci95_bootstrap']})} ({kn}). "
            f"Against {n_votes} public human votes (MT-Bench, non-tie), agreement runs from {_p(lo)} ({lo_n}) to "
            f"{_p(s2)} ({sn}). The paper reports {PAPER_S2['GPT-4 pairwise vs human']:.0%} for GPT-4 and "
            f"{PAPER_S2['human vs human']:.0%} between two humans.")


def outside_markdown(a: dict[str, Any]) -> str:
    """Judge vs human agreement next to the MT-Bench paper's reported values (setup S2, non-tie votes)."""
    js = a["judges"]
    human_pair = PAPER_S2["human vs human"]
    rows = []
    for n in sorted(js):
        h = js[n]["human"]
        if not h:
            continue
        v = h["s2_agreement"]
        gap = v["value"] - human_pair
        gpt4 = PAPER_S2["GPT-4 pairwise vs human"]
        rows.append([f"{n} (`{js[n]['model']}`)", _p(v), f"{human_pair:.0%}", f"{gpt4:.0%}",
                     f"{PAPER_S2['random']:.0%}", f"{gap * 100:+.1f} points"])
    return md_table(["Judge", "Agreement with human votes, S2 (95% CI)", "Paper: human vs human",
                     "Paper: GPT-4 vs human", "Random", "Gap to human vs human"], rows)


def quality_markdown(q: dict[str, Any], base: dict[str, Any], a: dict[str, Any] | None) -> str:
    def mut(d: dict[str, Any]) -> str:
        m = d.get("mutation") or {}
        return f"{m['score_pct']}% ({m['mutants_killed']} of {m['mutants_total']} mutants)" if m else "not measured"

    rows = [
        ["Tests", str(base["tests"]), str(q["tests"])],
        ["Line coverage on `src/`", f"{base['line_coverage_pct']}%", f"{q['line_coverage_pct']}%"],
        ["Mutation score, `stats.py` and `judge.py`", mut(base), mut(q)],
        ["`mypy --strict src` errors", str(base["mypy_strict_errors"]), str(q["mypy_strict_errors"])],
        ["Judge numbers", "simulated by a fake judge", "three real open models" if a else "not yet"],
    ]
    return md_table(["Measure", f"v{base['version']}", "v0.2.0"], rows)
