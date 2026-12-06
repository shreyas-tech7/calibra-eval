"""Ensembles of judges on the human votes, compared with the best single judge on the same votes.

Two rules. "majority" takes the label that more than half of the members gave (each member keeps the
conservative swap rule). "swap_average" scores each order +1, -1 or 0, averages over both orders and
every member, and takes the sign. Swap-and-average gives far fewer ties than the conservative rule,
which alone moves agreement, so its ensembles are compared with the best single judge under the same
rule, and that judge is compared with the best conservative one. Everything is computed from committed
results, so it costs no new calls. The price of an ensemble verdict is the sum of its members' calls,
tokens and recorded latency.
"""

import json
from collections import Counter
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import numpy as np

from .diff import paired_accuracy
from .human import LABELS, agreement, combine
from .report import load_results
from .stats import cluster_bootstrap_ci, proportion_summary

conservative = combine
COST_KEYS = ("calls", "prompt_tokens", "completion_tokens", "latency_s")
_SCORE = {"A": 1.0, "B": -1.0, "C": 0.0, None: 0.0}


def order_value(first: str | None, swapped: str | None) -> float | None:
    """Preference for the first answer, from -1 to 1. In the swapped order, A means the second answer.
    None only when neither order could be read."""
    if first is None and swapped is None:
        return None
    return (_SCORE[first] - _SCORE[swapped]) / 2


def majority(labels: Sequence[str | None]) -> str | None:
    """The label held by more than half of the members. Readable votes with no winner are a tie.
    None when half of the members or more could not be read."""
    readable = [x for x in labels if x is not None]
    if len(readable) * 2 <= len(labels):
        return None
    label, count = Counter(readable).most_common(1)[0]
    return label if count * 2 > len(labels) else "tie"


def _swap_average(orders: Sequence[Sequence[str | None]]) -> str | None:
    values = [order_value(o[0], o[1]) for o in orders]
    if all(v is None for v in values):
        return None
    total = sum(v or 0.0 for v in values)
    return "tie" if total == 0 else ("model_a" if total > 0 else "model_b")


def _cost(members: list[dict[str, Any]]) -> dict[str, Any]:
    costs = [m["human_agreement"]["cost_per_verdict"] for m in members]
    return {k: sum(c[k] for c in costs) for k in COST_KEYS}


def _mean_of(values: np.ndarray) -> Callable[[Any], float]:
    return lambda idx: float(values[idx].mean())


def ensemble_report(results: list[dict[str, Any]], config: list[dict[str, Any]], seed: int = 1,
                    n_boot: int = 2000) -> dict[str, Any]:
    judges = {r["judge"]["model"]: r for r in results
              if r.get("kind") == "judge" and r.get("human_agreement")}
    if not judges:
        raise ValueError("no judge results with human agreement")
    best_model = max(judges, key=lambda m: (judges[m]["human_agreement"]["agreement_with_ties"]["value"], m))
    base = judges[best_model]["human_agreement"]["votes"]
    ids = [v["id"] for v in base]
    human = [v["human"] for v in base]
    clusters = [v["question_id"] for v in base]
    best_right = [v["judge"] == v["human"] for v in base]

    def votes_of(model: str) -> list[dict[str, Any]]:
        if model not in judges:
            raise ValueError(f"no result for judge {model}")
        human_report = judges[model]["human_agreement"]
        if "cost_per_verdict" not in human_report or "orders" not in human_report["votes"][0]:
            raise ValueError(f"the result for judge {model} is from an older version. "
                             "run `calibra run` again")
        by_id = {v["id"]: v for v in human_report["votes"]}
        if set(by_id) != set(ids):
            raise ValueError(f"judge {model} did not see the same votes as {best_model}")
        return [by_id[i] for i in ids]

    def summary(right: np.ndarray) -> dict[str, Any]:
        return {"value": float(right.mean()), "n": len(ids),
                "ci95_cluster_bootstrap": cluster_bootstrap_ci(clusters, _mean_of(right), n_boot, seed)}

    def hits_of(picks: list[str | None]) -> np.ndarray:
        return np.array([p == h for p, h in zip(picks, human, strict=True)], dtype=float)

    def versus(right: np.ndarray, bar: list[bool]) -> dict[str, Any]:
        return paired_accuracy([bool(x) for x in right], bar, clusters, "cluster", seed, n_boot)

    # The best single judge under swap-and-average, the bar for the swap-and-average ensembles.
    swapped = {m: hits_of([_swap_average([v["orders"]]) for v in votes_of(m)]) for m in sorted(judges)}
    swap_model = max(swapped, key=lambda m: (swapped[m].mean(), m))
    swap_right = [bool(x) for x in swapped[swap_model]]

    rows = []
    for spec in config:
        members = spec["members"]
        columns = [votes_of(m) for m in members]
        if spec["rule"] == "majority":
            picks = [majority([None if c[i]["judge"] not in LABELS else c[i]["judge"] for c in columns])
                     for i in range(len(ids))]
        elif spec["rule"] == "swap_average":
            picks = [_swap_average([c[i]["orders"] for c in columns]) for i in range(len(ids))]
        else:
            raise ValueError(f"unknown ensemble rule {spec['rule']!r}")
        right = hits_of(picks)
        bar = "best_single_swap_average" if spec["rule"] == "swap_average" else "best_single"
        no_ties, n_no_ties = agreement(picks, human, False)
        row: dict[str, Any] = {
            "name": spec["name"], "rule": spec["rule"], "members": members,
            "agreement_with_ties": summary(right),
            "agreement_without_ties": {"value": no_ties, "n": n_no_ties},
            "compared_with": bar,
            "vs_bar": versus(right, swap_right if bar == "best_single_swap_average" else best_right),
            "cost_per_verdict": _cost([judges[m] for m in members]),
        }
        if spec["rule"] == "majority":  # checker cases are graded one answer at a time
            checker = [{v["id"]: v for v in judges[m]["verdicts"]} for m in members]
            hits = []
            for case in judges[members[0]]["verdicts"]:
                yes = sum(c[case["id"]]["judge"] == "correct" for c in checker)
                hits.append(("correct" if yes * 2 > len(members) else "wrong") == case["truth"])
            row["checker_agreement"] = proportion_summary(hits, seed, n_boot)
        rows.append(row)

    best = judges[best_model]["human_agreement"]
    return {
        "kind": "ensemble",
        "seed": seed,
        "n_votes": len(ids),
        "best_single": {"model": best_model, "agreement_with_ties": best["agreement_with_ties"],
                        "cost_per_verdict": best["cost_per_verdict"]},
        "best_single_swap_average": {"model": swap_model, "agreement_with_ties": summary(swapped[swap_model]),
                                     "vs_best_single": versus(swapped[swap_model], best_right),
                                     "cost_per_verdict": judges[swap_model]["human_agreement"]
                                     ["cost_per_verdict"]},
        "ensembles": rows,
    }


def run_ensembles(results_dir: str | Path, config_path: str | Path, seed: int = 1,
                  n_boot: int = 2000) -> dict[str, Any]:
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))["ensembles"]
    return ensemble_report(load_results(results_dir), config, seed, n_boot)
