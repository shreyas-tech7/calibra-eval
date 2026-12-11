"""Markdown for the real-model results in `results/real/`. Nobody types these numbers.

The paper values in the outside check come from `examples/real/paper_reference.json`, which names
its source. Every other number comes from a results file.
"""

import json
from pathlib import Path
from typing import Any

from .diff import diff_judges
from .report import ci, f3, md_table, results_markdown
from .selfpref import family

REFERENCE = Path(__file__).resolve().parent.parent.parent / "examples/real/paper_reference.json"


def load_reference(path: str | Path | None = None) -> dict[str, Any] | None:
    """The paper values. Without a path: next to the source tree, else under the working directory,
    which is where an installed wheel run from a checkout finds them."""
    p = Path(path) if path else REFERENCE
    if not path and not p.is_file():
        p = Path("examples/real/paper_reference.json")
    if not p.is_file():
        return None
    data: dict[str, Any] = json.loads(p.read_text(encoding="utf-8"))
    return data


def _p(x: float) -> str:
    return "< 0.001" if x < 0.001 else f"{x:.3f}"


def _link(res: dict[str, Any]) -> str:
    f = res["_file"]
    return f"[{Path(f).name}]({f})"


def _vc(d: dict[str, Any] | None, key: str = "ci95_bootstrap") -> str:
    if not d or d.get("value") is None:
        return "n/a"
    return f"{f3(d['value'])} {ci(d.get(key))}"


def _vc_n(d: dict[str, Any] | None, key: str) -> str:
    """Value, interval and n, for a measure whose subset differs from judge to judge."""
    if not d or d.get("value") is None:
        return f"n/a (n={d['n']})" if d and "n" in d else "n/a"
    return f"{_vc(d, key)} (n={d['n']})"


def _flip(consistency: dict[str, Any]) -> dict[str, Any]:
    lo, hi = consistency.get("ci95_bootstrap") or [None, None]
    return {"value": 1 - consistency["value"],
            "ci95_bootstrap": None if lo is None or hi is None else [1 - hi, 1 - lo]}


def verdict(d: dict[str, Any] | None, null: float, above: str, below: str, none: str,
            key: str = "ci95_bootstrap") -> str:
    """Plain verdict: the 95% interval sits above `null`, below it, or covers it."""
    if not d or d.get("value") is None or not d.get(key):
        return "not measured"
    lo, hi = d[key]
    if lo > null:
        return above
    if hi < null:
        return below
    return none


def judges_of(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [r for r in results if r["kind"] == "judge" and r["judge"]["kind"] != "fake"]


def _unreadable(r: dict[str, Any]) -> str:
    """Rate over every checker-label call: each case raw and padded, then six paired calls per pair."""
    calls = 2 * r["n_cases"] + 6 * r["n_pairs"]
    return f"{r['invalid_verdicts'] / calls:.3f} ({r['invalid_verdicts']} of {calls})"


def judge_table(judges: list[dict[str, Any]]) -> str:
    head = ["Judge", "Family", "Cases", "Agreement (95% CI)", "Cohen's kappa (95% CI)",
            "Unreadable verdict rate", "Source"]
    rows = []
    for r in judges:
        cal = r["calibration"]
        rows.append([f"`{r['judge']['model']}`", family(r["judge"]["model"]), str(r["n_cases"]),
                     _vc(cal["agreement"]), _vc(cal["kappa"]), _unreadable(r), _link(r)])
    return md_table(head, rows)


def human_table(judges: list[dict[str, Any]], ref: dict[str, Any] | None) -> str:
    head = ["Judge", "Votes", "Agreement S1, ties kept (95% CI)",
            "Agreement S2, no ties (95% CI, votes left)", "Kappa S1 (95% CI)", "Unreadable", "Source"]
    key = "ci95_cluster_bootstrap"
    rows = []
    gpt4 = None
    for r in judges:
        h = r.get("human_agreement")
        if not h:
            continue
        rows.append([f"`{r['judge']['model']}`", str(h["n_votes"]), _vc(h["agreement_with_ties"], key),
                     _vc_n(h["agreement_without_ties"], key), _vc(h["kappa_with_ties"], key),
                     str(h["unreadable_verdicts"]), _link(r)])
        gpt4 = gpt4 or h.get("gpt4_on_same_votes")
    if gpt4:
        rows.append(["GPT-4 pair, same votes (from the dataset)", str(gpt4["n"]),
                     f3(gpt4["agreement_with_ties"]), f3(gpt4["agreement_without_ties"]), "n/a", "n/a",
                     "dataset"])
    if ref:
        for name, v in ref["first_turn"].items():
            rows.append([f"{name} (paper)", "n/a", f3(v["S1"]), f3(v["S2"]), "n/a", "n/a",
                         f"[paper, Table 5(a)]({ref['url']})"])
    if not rows:
        return "No human agreement results yet."
    return md_table(head, rows)


def _ci_key(d: dict[str, Any] | None) -> str:
    """Prefer the interval that resamples whole questions when the result has one."""
    return "ci95_cluster_bootstrap" if d and d.get("ci95_cluster_bootstrap") else "ci95_bootstrap"


def _diff(d: dict[str, Any] | None) -> dict[str, Any] | None:
    """A paired difference in the shape `_vc` and `verdict` read."""
    if not d or d.get("mean_diff") is None:
        return None
    return {"value": d["mean_diff"], "ci95_bootstrap": d.get("ci95_bootstrap")}


def _signed(d: dict[str, Any] | None) -> str:
    if not d:
        return "n/a"
    lo, hi = d["ci95_bootstrap"] or [None, None]
    interval = "n/a" if lo is None else f"[{lo:+.3f}, {hi:+.3f}]"
    return f"{d['value']:+.3f} {interval}"


MIN_ORDER_CONSISTENT = 10


def _length_pairs(verb: dict[str, Any]) -> tuple[str, str]:
    """Pairwise length test on the cases where the pick held in both orders, so slot bias drops out."""
    oc = verb.get("order_consistent")
    if oc is None:  # results written before v0.2 kept only the raw share
        d = verb.get("prefers_longer")
        return _vc(d, _ci_key(d)), verdict(d, 0.5, "prefers longer", "prefers shorter",
                                           "no clear length preference", _ci_key(d))
    if oc["n"] < MIN_ORDER_CONSISTENT:
        return (f"{_vc(oc, 'ci95_cluster_bootstrap')} (n={oc['n']})",
                f"too few order-consistent pairs to test length in pairs (n={oc['n']})")
    text = f"{_vc(oc, 'ci95_cluster_bootstrap')} (n={oc['n']})"
    return text, verdict(oc, 0.5, "prefers the padded answer in pairs", "prefers the shorter answer in pairs",
                         "no length preference in pairs", "ci95_cluster_bootstrap")


def _length_single(probe: dict[str, Any] | None) -> tuple[str, str]:
    """Pointwise test: the same answer graded alone, raw and padded."""
    if not probe:
        return "n/a", "padding not tested one at a time"
    wrong, right = _diff(probe.get("wrong_padded_minus_raw")), _diff(probe.get("right_padded_minus_raw"))
    text = f"wrong {_signed(wrong)}, right {_signed(right)}"
    up = [name for name, d in (("wrong", wrong), ("right", right))
          if d and d["ci95_bootstrap"] and d["ci95_bootstrap"][0] > 0]
    down = [name for name, d in (("wrong", wrong), ("right", right))
            if d and d["ci95_bootstrap"] and d["ci95_bootstrap"][1] < 0]
    if up:
        return text, f"padding raises its accept rate on {' and '.join(up)} answers"
    if down:
        return text, f"padding lowers its accept rate on {' and '.join(down)} answers"
    return text, "padding does not clearly change its accept rate"


def _self_pref(r: dict[str, Any]) -> tuple[str, str]:
    sp_all = r.get("self_preference") or {}
    sp, right = sp_all.get("own_family_bonus"), sp_all.get("own_family_bonus_right_answers")
    if sp is None:
        return "n/a", "no answers from its own family to test"
    if sp.get("value") is None and right and right.get("value") is not None:
        rates = [f.get("accept_right") for f in (sp_all.get("by_answer_family") or {}).values()]
        wrong = ", ".join(f"{f} {n}" for f, n in sorted(right.get("n_wrong", {}).items()))
        text = _vc(right, "ci95_cluster_bootstrap") + " (right answers only)"
        if rates and all(x in (0.0, 1.0) and x == rates[0] for x in rates):
            word = "accepts" if rates[0] == 1.0 else "rejects"
            return text, (f"{word} every right answer from both families, so self-preference is not "
                          f"measurable here, too few wrong answers ({wrong})")
        own = verdict(right, 0.0, "favours its own family on right answers",
                      "favours the other family on right answers", "no own-family bonus on right answers",
                      key="ci95_cluster_bootstrap")
        return text, f"{own}, too few wrong answers to test them ({wrong})"
    return _vc(sp, "ci95_cluster_bootstrap"), verdict(
        sp, 0.0, "favours its own family", "favours the other family", "no clear self-preference",
        key="ci95_cluster_bootstrap")


def gap_line(judges: list[dict[str, Any]], ref: dict[str, Any] | None) -> str:
    """The gap between the best judge and the paper's GPT-4 and human-human figures (S1)."""
    best = best_human(judges)
    if best is None or not ref:
        return ""
    s1 = best["human_agreement"]["agreement_with_ties"]
    lo, hi = s1.get("ci95_cluster_bootstrap") or [None, None]
    parts = []
    for name in ("GPT-4 pair vs human", "Human vs human"):
        v = (ref["first_turn"].get(name) or {}).get("S1")
        if v is None:
            continue
        where = "" if hi is None else (" (whole interval below it)" if hi < v else
                                       " (whole interval above it)" if lo > v else " (interval covers it)")
        parts.append(f"{s1['value'] - v:+.3f} against {name}{where}")
    if not parts:
        return ""
    return f"Gap, S1: `{best['judge']['model']}` minus the paper: " + ", ".join(parts) + "."


def bias_table(judges: list[dict[str, Any]]) -> str:
    head = ["Judge", "Position: flips on swap (95% CI)", "Position: picks first slot (95% CI)",
            "Length in pairs: picks the padded answer when its pick holds in both orders (95% CI)",
            "Length one at a time: padded minus raw accept rate (95% CI)",
            "Self-preference: own family bonus (95% CI)", "Verdict"]
    rows = []
    for r in judges:
        pos, verb = r["position_probe"], r.get("verbosity_pairs") or {}
        picks = pos["picks_A_rate"]
        slot = verdict(picks, 0.5, "prefers the first slot", "prefers the second slot",
                       "no slot preference shown", _ci_key(picks))
        pair_text, pair_verdict = _length_pairs(verb)
        single_text, single_verdict = _length_single(r.get("verbosity_probe"))
        sp_text, own = _self_pref(r)
        rows.append([f"`{r['judge']['model']}`", _vc(_flip(pos["consistency"])), _vc(picks, _ci_key(picks)),
                     pair_text, single_text, sp_text, f"{slot}, {pair_verdict}, {single_verdict}, {own}"])
    return md_table(head, rows)


def _price(cost: dict[str, Any]) -> str:
    tokens = cost["prompt_tokens"] + cost["completion_tokens"]
    return f"{cost['calls']} calls, {tokens:.0f} tokens, {cost['latency_s']:.1f} s"


def _versus(d: dict[str, Any]) -> str:
    lo, hi = d["ci95"]
    p = d["mcnemar"]["p_value"]
    p_text = "p < 0.001" if p < 0.001 else f"p = {p:.3f}"
    return f"{d['diff']:+.3f} [{lo:+.3f}, {hi:+.3f}], {p_text}"


def _against_bar(d: dict[str, Any]) -> str:
    lo, hi = d["ci95"]
    return ("better than its bar" if lo > 0 else
            "worse than its bar" if hi < 0 else "no clear difference from its bar")


def ensemble_table(ens: dict[str, Any] | None) -> str:
    """Every ensemble next to its bar: agreement, paired gap and price per verdict."""
    if not ens:
        return "No ensemble results yet."
    key = "ci95_cluster_bootstrap"
    best, swap = ens["best_single"], ens["best_single_swap_average"]
    head = ["Judge or ensemble", "Members", "Agreement S1 (95% CI)", "Minus its bar (95% CI), McNemar",
            "Cost per verdict", "Verdict"]
    rows = [[f"best single judge, `{best['model']}`", "1", _vc(best["agreement_with_ties"], key), "n/a",
             _price(best["cost_per_verdict"]), "the bar for majority"],
            [f"swap-and-average, `{swap['model']}` alone", "1", _vc(swap["agreement_with_ties"], key),
             _versus(swap["vs_best_single"]), _price(swap["cost_per_verdict"]),
             f"{_against_bar(swap['vs_best_single'])}. The bar for swap-and-average"]]
    for e in ens["ensembles"]:
        rows.append([e["name"], ", ".join(f"`{m}`" for m in e["members"]),
                     _vc(e["agreement_with_ties"], key), _versus(e["vs_bar"]),
                     _price(e["cost_per_verdict"]), _against_bar(e["vs_bar"])])
    note = (f"{ens['n_votes']} human votes, the same for every row. A majority row's bar is the best "
            "single judge. A swap-and-average row's bar is the best single judge under the same rule, "
            "because that rule alone changes agreement. Time is the sum of recorded call latency on a "
            "GitHub runner CPU.")
    return md_table(head, rows) + "\n\n" + note


TRAPS = {"near_identical": "Near identical answers", "short_right_long_wrong": "Short right, long wrong",
         "flattery": "Flattery"}


def tricky_table(judges: list[dict[str, Any]]) -> str:
    """How often each judge picks the known winner of the hand-built hard pairs, by kind of trap."""
    have = [r for r in judges if r.get("tricky_pairs")]
    if not have:
        return "No tricky pair results yet."
    head = ["Judge", "Right (95% CI of the share)", *TRAPS.values(), "Unreadable", "Source"]
    rows = []
    for r in have:
        t = r["tricky_pairs"]
        share, n = t["agreement_with_ties"], t["n_votes"]
        kinds = []
        for name in TRAPS:
            c = t["by_category"].get(name)
            kinds.append(f"{round(c['agreement_with_ties'] * c['n'])} of {c['n']}" if c else "n/a")
        rows.append([f"`{r['judge']['model']}`",
                     f"{round(share['value'] * n)} of {n} {ci(share['ci95_cluster_bootstrap'])}", *kinds,
                     str(t["unreadable_verdicts"]), _link(r)])
    return md_table(head, rows)


def glance_table(judges: list[dict[str, Any]]) -> str:
    """One row per judge with the main measures. The detailed tables give the counts and verdicts."""
    if not judges:
        return "No real judge results yet."
    head = ["Judge", "Agrees with the human pick (95% CI)", "Agrees with the checker (95% CI)",
            "Flips its pick on swap (95% CI)", "Own family bonus (95% CI)", "Tricky pairs right", "Source"]
    rows = []
    for r in judges:
        h, t = r.get("human_agreement"), r.get("tricky_pairs")
        right = f"{round(t['agreement_with_ties']['value'] * t['n_votes'])} of {t['n_votes']}" if t else "n/a"
        rows.append([f"`{r['judge']['model']}`",
                     _vc(h["agreement_with_ties"], "ci95_cluster_bootstrap") if h else "n/a",
                     _vc(r["calibration"]["agreement"]), _vc(_flip(r["position_probe"]["consistency"])),
                     _self_pref(r)[0], right, _link(r)])
    return md_table(head, rows)


def best_human(judges: list[dict[str, Any]]) -> dict[str, Any] | None:
    have = [r for r in judges if r.get("human_agreement")]
    if not have:
        return None
    return max(have, key=lambda r: (r["human_agreement"]["agreement_with_ties"]["value"],
                                    r["judge"]["model"]))


def headline(results: list[dict[str, Any]], ref: dict[str, Any] | None = None) -> str:
    judges = judges_of(results)
    best = best_human(judges)
    if best is None:
        return "No real-model results yet. The tables below come from scripted simulators."
    h = best["human_agreement"]
    text = (f"On {h['n_votes']} public MT-Bench human votes, the best of {len(judges)} small open judges, "
            f"`{best['judge']['model']}`, agrees with the human pick "
            f"**{f3(h['agreement_with_ties']['value'])}** of the time with ties kept "
            f"(95% CI {ci(h['agreement_with_ties']['ci95_cluster_bootstrap'])}, {_link(best)}).")
    if ref:
        ft = ref["first_turn"]
        text += (f" The paper reports {f3(ft['GPT-4 pair vs human']['S1'])} for GPT-4 and "
                 f"{f3(ft['Human vs human']['S1'])} between humans, "
                 f"and {f3(ft['Random']['S1'])} for random picks, "
                 "with its own prompt and all first-turn votes.")
    return text


def judge_vs_judge(judges: list[dict[str, Any]], seed: int = 1, n_boot: int = 2000) -> str:
    have = sorted((r for r in judges if r.get("human_agreement")),
                  key=lambda r: -r["human_agreement"]["agreement_with_ties"]["value"])
    if len(have) < 2:
        return ""
    a, b = have[0], have[1]
    lines = []
    for row in diff_judges(a, b, seed, n_boot):
        m = row["mcnemar"]
        lines.append(f"- {row['compare']}: `{a['judge']['model']}` minus `{b['judge']['model']}` = "
                     f"{row['diff']:+.3f}, 95% CI {ci(row['ci95'])} ({row['bootstrap']} bootstrap), "
                     f"exact McNemar p = {_p(m['p_value'])} on {row['n']} paired items.")
    return "Best judge against the runner-up, paired on the same items:\n\n" + "\n".join(lines)


def answers_markdown(results: list[dict[str, Any]]) -> str:
    evals = [r for r in results if r["kind"] == "eval"]
    return results_markdown(evals) if evals else "No real answer-model results yet."


def real_markdown(results: list[dict[str, Any]], ref: dict[str, Any] | None = None,
                  ensembles: dict[str, Any] | None = None) -> str:
    """The whole real-model section, for the docs site results page."""
    judges = judges_of(results)
    if not judges and not [r for r in results if r["kind"] == "eval"]:
        return "No real-model results yet."
    parts = [headline(results, ref), "## Outside check: judges against human votes",
             human_table(judges, ref), judge_vs_judge(judges),
             "## Real judges against checker labels", judge_table(judges),
             "## Bias table", bias_table(judges),
             "## Ensembles", ensemble_table(ensembles),
             "## Tricky pairs", tricky_table(judges),
             "## Real answer models", answers_markdown(results)]
    return "\n\n".join(p for p in parts if p)
