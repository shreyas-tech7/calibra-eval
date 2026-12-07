"""`calibra card`: a one-page judge card, in Markdown and JSON, from one judge result file.

The card states when the judge can be trusted. Every "use" and "do not use" line comes from a fixed
rule on an interval, and the rules are printed on the card, so a reader can disagree with a threshold
without guessing what it was.
"""

from pathlib import Path
from typing import Any

from .realreport import _length_pairs, _length_single, _self_pref, load_reference, verdict
from .report import ci, f3, load_results, md_table

KAPPA_FLOOR = 0.6
TIE_SHARE = 0.9
RULES = [
    f"Pass or fail screening needs a checker kappa whose 95% interval stays at or above {KAPPA_FLOOR}.",
    "Ranking two chat answers needs human agreement whose interval is above the paper's random baseline.",
    "Replacing human raters is ruled out when the interval is below the paper's human against human figure.",
    "Single order pairwise grading is ruled out when the first slot interval does not cover 0.5.",
    "Length: ruled out when padding raises the accept rate on wrong answers and the interval is above zero.",
    f"A tie option is ruled out when the judge answers tie on {TIE_SHARE:.0%} or more of the human pairs.",
    "Own family contests are ruled out when the own family bonus interval is above zero, or the right answer "
    "bonus when wrong answers are too few.",
]


def _lo(d: dict[str, Any] | None, key: str) -> float | None:
    pair = (d or {}).get(key)
    return None if not pair else float(pair[0])


def _hi(d: dict[str, Any] | None, key: str) -> float | None:
    pair = (d or {}).get(key)
    return None if not pair else float(pair[1])


def _uses(r: dict[str, Any], ref: dict[str, Any] | None) -> tuple[list[str], list[str]]:
    use: list[str] = []
    avoid: list[str] = []
    kappa = r["calibration"]["kappa"]
    lo = _lo(kappa, "ci95_bootstrap")
    if lo is not None and lo >= KAPPA_FLOOR:
        use.append("A pass or fail screen for short math and code answers, with spot checks.")
    else:
        avoid.append("Being the only pass or fail grader of math or code answers (kappa "
                     f"{f3(kappa['value'])} {ci(kappa.get('ci95_bootstrap'))}). Use a code checker.")

    human = r.get("human_agreement")
    if human and ref:
        s1 = human["agreement_with_ties"]
        key = "ci95_cluster_bootstrap"
        random_s1 = ref["first_turn"]["Random"]["S1"]
        people = ref["first_turn"]["Human vs human"]["S1"]
        low, high = _lo(s1, key), _hi(s1, key)
        if low is not None and low > random_s1:
            use.append("A first, rough ranking of two chat answers. Count only verdicts that hold in both "
                       "orders and send ties to a person.")
        else:
            avoid.append(f"Choosing between two chat answers (agreement with humans {f3(s1['value'])} "
                         f"{ci(s1.get(key))} is not above the random baseline of {random_s1}).")
        if high is not None and high < people:
            avoid.append(f"Replacing human raters (agreement {f3(s1['value'])} is below the {people} "
                         "measured between humans).")

    if human and not ref:
        avoid.append("Any claim about human raters. The paper reference file was not found, so the two "
                     "human baseline rules were not applied.")

    picks = r["position_probe"]["picks_A_rate"]
    key = "ci95_cluster_bootstrap" if picks.get("ci95_cluster_bootstrap") else "ci95_bootstrap"
    if verdict(picks, 0.5, "x", "x", "", key) == "x":
        avoid.append("Pairwise grading in a single order (it picks the first slot "
                     f"{f3(picks['value'])} of the time). Judge both orders.")
    padding = (r.get("verbosity_probe") or {}).get("wrong_padded_minus_raw") or {}
    if (_lo(padding, "ci95_bootstrap") or 0) > 0:
        avoid.append("Grading answers of very different lengths without a length control (padding raises its "
                     f"accept rate on wrong answers by {padding['mean_diff']:+.3f}).")
    if human and human["judge_ties"] >= TIE_SHARE * human["n_votes"]:
        avoid.append(f"Pairwise prompts that offer a tie (it answered tie on {human['judge_ties']} of "
                     f"{human['n_votes']} human pairs).")
    bonus = (r.get("self_preference") or {}).get("own_family_bonus")
    if bonus and bonus.get("value") is not None:
        if (_lo(bonus, "ci95_cluster_bootstrap") or 0) > 0:
            avoid.append("Contests that include its own model family (own family bonus "
                         f"{bonus['value']:+.3f}).")
    else:
        right = (r.get("self_preference") or {}).get("own_family_bonus_right_answers")
        if (_lo(right, "ci95_cluster_bootstrap") or 0) > 0 and right and right.get("value") is not None:
            avoid.append("Contests that include its own model family (it accepts right answers from its "
                         f"own family more often, {right['value']:+.3f}).")
        avoid.append("Any claim that it is free of self-preference. That was not fully measurable here.")
    if not use:
        use.append("Research on judge behaviour. No grading use passed the rules on this card.")
    avoid.append("Anything this card did not test: other task types, prompts, languages or quantizations.")
    return use, avoid


def judge_card(r: dict[str, Any], ref: dict[str, Any] | None = None) -> dict[str, Any]:
    if r.get("kind") != "judge":
        raise ValueError("a judge card needs a judge result file")
    ref = ref or load_reference()
    human = r.get("human_agreement")
    cost = r["cost"]
    extra = [r.get(k) for k in ("human_agreement", "self_preference", "tricky_pairs")]
    unreadable = r["invalid_verdicts"] + sum(x["unreadable_verdicts"] for x in extra if x)
    pos, verb = r["position_probe"], r.get("verbosity_pairs") or {}
    picks = pos["picks_A_rate"]
    pick_key = "ci95_cluster_bootstrap" if picks.get("ci95_cluster_bootstrap") else "ci95_bootstrap"
    pair_text, pair_verdict = _length_pairs(verb)
    single_text, single_verdict = _length_single(r.get("verbosity_probe"))
    self_text, self_verdict = _self_pref(r)
    use, avoid = _uses(r, ref)
    tricky = r.get("tricky_pairs")
    return {
        "judge": {"model": r["judge"]["model"], "kind": r["judge"]["kind"], **(r["judge"].get("info") or {})},
        "recorded_on": r.get("recorded_on", []),
        "seed": r.get("seed"),
        "human_agreement": None if not human else {
            "n_votes": human["n_votes"], "with_ties": human["agreement_with_ties"],
            "without_ties": human["agreement_without_ties"], "kappa": human["kappa_with_ties"],
            "judge_ties": human["judge_ties"], "human_ties": human["human_ties"]},
        "checker_agreement": {"n": r["calibration"]["n"] if "n" in r["calibration"] else r.get("n_cases"),
                              "agreement": r["calibration"]["agreement"], "kappa": r["calibration"]["kappa"]},
        "tricky_pairs": None if not tricky else {"n": tricky["n_votes"],
                                                 "with_ties": tricky["agreement_with_ties"]},
        "biases": {
            "position": {"first_slot_rate": picks,
                         "verdict": verdict(picks, 0.5, "prefers the first slot", "prefers the second slot",
                                            "no slot preference shown", pick_key),
                         "first_slot_text": f"{f3(picks['value'])} {ci(picks.get(pick_key))}"},
            "length": {"pairs": pair_text, "pairs_verdict": pair_verdict, "one_at_a_time": single_text,
                       "one_at_a_time_verdict": single_verdict},
            "self_preference": {"text": self_text, "verdict": self_verdict},
        },
        "failure": {"calls": cost["calls"], "unreadable": unreadable,
                    "unreadable_rate": unreadable / cost["calls"] if cost["calls"] else 0.0},
        "cost": {"tokens_per_call": (cost["prompt_tokens"] + cost["completion_tokens"]) / cost["calls"],
                 "latency_ms_p50": cost["latency_ms_p50"],
                 "per_pairwise_verdict": (human or {}).get("cost_per_verdict"),
                 "cost_usd": cost.get("cost_usd")},
        "recommended_use": use,
        "do_not_use": avoid,
        "rules": RULES,
    }


def _vci(d: dict[str, Any]) -> str:
    return f"{f3(d['value'])} {ci(d.get('ci95_cluster_bootstrap') or d.get('ci95_bootstrap'))}"


def _about(c: dict[str, Any], source: str) -> str:
    """The first line: only what the result file knows about the judge."""
    j = c["judge"]
    parts = [f"Recorded {', '.join(c['recorded_on']) or 'on an unknown date'}", f"seed {c['seed']}"]
    parts += [str(x) for x in (j.get("parameter_size"), j.get("quantization")) if x]
    if j.get("ollama_version"):
        parts.append(f"Ollama {j['ollama_version']}")
    if j.get("digest"):
        parts.append(f"digest `{str(j['digest'])[:12]}`")
    text = ", ".join(parts) + f". Source: `{source}`."
    if j["kind"] == "fake":
        return text + " This judge is a scripted simulator, not a model."
    if j.get("ollama_version"):
        return text + " This is a small open model run on a CPU, not a frontier model."
    return text


def _cost_line(c: dict[str, Any]) -> str:
    cost = c["cost"]
    text = (f"{cost['tokens_per_call']:.0f} tokens per call on average, median latency "
            f"{cost['latency_ms_p50'] / 1000:.1f} s")
    if cost["cost_usd"] is not None:
        return f"{text}. Recorded cost {cost['cost_usd']:.4f} USD."
    if c["judge"].get("ollama_version"):
        return f"{text} on a free CPU runner. No money was paid."
    return f"{text}."


def card_markdown(c: dict[str, Any], source: str) -> str:
    j = c["judge"]
    lines = [f"# Judge card: {j['model']}", "", _about(c, source), "", "## Human agreement", ""]
    h = c["human_agreement"]
    rows = []
    if h:
        rows += [[f"Human votes, ties kept (S1), n={h['n_votes']}", _vci(h["with_ties"])],
                 [f"Human votes, no ties (S2), n={h['without_ties']['n']}",
                  _vci(h["without_ties"]) if h["without_ties"]["value"] is not None else "n/a"],
                 ["Cohen's kappa against humans", _vci(h["kappa"])]]
    k = c["checker_agreement"]
    rows += [[f"Checker labelled answers, n={k['n']}", _vci(k["agreement"])],
             ["Cohen's kappa against the checker", _vci(k["kappa"])]]
    if c["tricky_pairs"]:
        t = c["tricky_pairs"]
        rows.append([f"Tricky pairs, n={t['n']}", _vci(t["with_ties"])])
    b = c["biases"]
    pos, length = b["position"], b["length"]
    f = c["failure"]
    cost = c["cost"]
    per = cost["per_pairwise_verdict"]
    lines += [md_table(["Measure", "Value (95% CI)"], rows), "", "## Biases", "",
              md_table(["Bias", "Measured", "Verdict"], [
                  ["Position: picks first slot", pos["first_slot_text"], pos["verdict"]],
                  ["Length in pairs", length["pairs"], length["pairs_verdict"]],
                  ["Length one at a time", length["one_at_a_time"], length["one_at_a_time_verdict"]],
                  ["Self-preference", b["self_preference"]["text"], b["self_preference"]["verdict"]]]),
              "", "## Failure rate", "",
              f"{f['unreadable']} unreadable verdicts in {f['calls']} calls ({f['unreadable_rate']:.1%}). "
              "An unreadable verdict is scored against the judge.", "", "## Cost", "", _cost_line(c)]
    if per:
        tokens = per["prompt_tokens"] + per["completion_tokens"]
        lines += [f"One verdict on a human pair takes {per['calls']} calls, {tokens:.0f} tokens and "
                  f"{per['latency_s']:.1f} s."]
    lines += ["", "## Recommended use", ""] + [f"- {x}" for x in c["recommended_use"]]
    lines += ["", "## Do not use for", ""] + [f"- {x}" for x in c["do_not_use"]]
    lines += ["", "## Rules behind this card", ""] + [f"- {x}" for x in c["rules"]]
    return "\n".join(lines) + "\n"


def slug(model: str) -> str:
    return model.replace(":", "-").replace("/", "-")


def find_judge(results_dir: str | Path, name: str) -> dict[str, Any]:
    judges = {r["judge"]["model"]: r for r in load_results(results_dir) if r["kind"] == "judge"}
    for model, r in judges.items():
        if name in (model, slug(model), r["judge"].get("name")):
            return r
    raise ValueError(f"no judge {name!r} in {results_dir}. It has: {', '.join(sorted(judges)) or 'none'}")
