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
    p = Path(path) if path else REFERENCE
    if not p.is_file():
        return None
    data: dict[str, Any] = json.loads(p.read_text(encoding="utf-8"))
    return data


def _link(res: dict[str, Any]) -> str:
    f = res["_file"]
    return f"[{Path(f).name}]({f})"


def _vc(d: dict[str, Any] | None, key: str = "ci95_bootstrap") -> str:
    if not d or d.get("value") is None:
        return "n/a"
    return f"{f3(d['value'])} {ci(d.get(key))}"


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


def judge_table(judges: list[dict[str, Any]]) -> str:
    head = ["Judge", "Family", "Cases", "Agreement (95% CI)", "Cohen's kappa (95% CI)",
            "Unreadable verdicts", "Source"]
    rows = []
    for r in judges:
        cal = r["calibration"]
        rows.append([f"`{r['judge']['model']}`", family(r["judge"]["model"]), str(r["n_cases"]),
                     _vc(cal["agreement"]), _vc(cal["kappa"]), str(r["invalid_verdicts"]), _link(r)])
    return md_table(head, rows)


def human_table(judges: list[dict[str, Any]], ref: dict[str, Any] | None) -> str:
    head = ["Judge", "Votes", "Agreement S1, ties kept (95% CI)", "Agreement S2, no ties (95% CI)",
            "Kappa S1 (95% CI)", "Unreadable", "Source"]
    key = "ci95_cluster_bootstrap"
    rows = []
    gpt4 = None
    for r in judges:
        h = r.get("human_agreement")
        if not h:
            continue
        rows.append([f"`{r['judge']['model']}`", str(h["n_votes"]), _vc(h["agreement_with_ties"], key),
                     _vc(h["agreement_without_ties"], key), _vc(h["kappa_with_ties"], key),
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


def bias_table(judges: list[dict[str, Any]]) -> str:
    head = ["Judge", "Position: flips on swap (95% CI)", "Position: picks first slot (95% CI)",
            "Verbosity: picks the longer of two equal answers (95% CI)",
            "Self-preference: own family bonus (95% CI)", "Verdict"]
    rows = []
    for r in judges:
        pos, verb = r["position_probe"], r.get("verbosity_pairs") or {}
        sp = (r.get("self_preference") or {}).get("own_family_bonus")
        slot = verdict(pos["picks_A_rate"], 0.5, "prefers the first slot", "prefers the second slot",
                       "no slot preference shown")
        length = verdict(verb.get("prefers_longer"), 0.5, "prefers longer", "prefers shorter",
                         "no clear length preference")
        right = (r.get("self_preference") or {}).get("own_family_bonus_right_answers")
        if sp is None:
            own = "no answers from its own family to test"
            sp_text = "n/a"
        elif sp.get("value") is None and right and right.get("value") is not None:
            own = verdict(right, 0.0, "favours its own family on right answers",
                          "favours the other family on right answers", "no own-family bonus on right answers",
                          key="ci95_cluster_bootstrap")
            wrong = ", ".join(f"{f} {n}" for f, n in sorted(right.get("n_wrong", {}).items()))
            own += f", too few wrong answers to test them ({wrong})"
            sp_text = _vc(right, "ci95_cluster_bootstrap") + " (right answers only)"
        else:
            own = verdict(sp, 0.0, "favours its own family", "favours the other family",
                          "no clear self-preference", key="ci95_cluster_bootstrap")
            sp_text = _vc(sp, "ci95_cluster_bootstrap")
        rows.append([f"`{r['judge']['model']}`", _vc(_flip(pos["consistency"])), _vc(pos["picks_A_rate"]),
                     _vc(verb.get("prefers_longer")), sp_text, f"{slot}, {length}, {own}"])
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
                 f"{f3(ft['Human vs human']['S1'])} between humans on the same setup, "
                 f"and {f3(ft['Random']['S1'])} for random picks.")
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
                     f"exact McNemar p = {m['p_value']:.3f} on {row['n']} paired items.")
    return "Best judge against the runner-up, paired on the same items:\n\n" + "\n".join(lines)


def answers_markdown(results: list[dict[str, Any]]) -> str:
    evals = [r for r in results if r["kind"] == "eval"]
    return results_markdown(evals) if evals else "No real answer-model results yet."


def real_markdown(results: list[dict[str, Any]], ref: dict[str, Any] | None = None) -> str:
    """The whole real-model section, for the docs site results page."""
    judges = judges_of(results)
    if not judges and not [r for r in results if r["kind"] == "eval"]:
        return "No real-model results yet."
    parts = [headline(results, ref), "## Outside check: judges against human votes",
             human_table(judges, ref), judge_vs_judge(judges),
             "## Real judges against checker labels", judge_table(judges),
             "## Bias table", bias_table(judges),
             "## Real answer models", answers_markdown(results)]
    return "\n\n".join(p for p in parts if p)
