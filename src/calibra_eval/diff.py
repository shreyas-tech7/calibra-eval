"""`calibra diff`: compare two result files on the same items, with paired statistics.

Judge results are paired by case id (checker labels, stratified bootstrap by task type) and by
vote id (human votes, cluster bootstrap by question). Eval results are paired by case and target,
and every case is one cluster of repeated samples. Exact McNemar tests the discordant items.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from .stats import cluster_bootstrap_ci, mcnemar_exact, stratified_bootstrap_ci


def _rate(cell: str) -> tuple[int, int]:
    passed, total = cell.split("/")
    return int(passed), int(total)


def paired_accuracy(a: list[bool], b: list[bool], groups: list[Any], how: str,
                    seed: int = 1, n_boot: int = 2000) -> dict[str, Any]:
    """Accuracy of a and b on the same items and the difference a - b with a 95% interval.

    `how` is "stratified" (resample items within each group) or "cluster" (resample whole groups)."""
    xa = np.asarray(a, dtype=float)
    xb = np.asarray(b, dtype=float)
    if xa.shape != xb.shape or xa.size == 0:
        raise ValueError("a and b must score the same, non-empty set of items")
    d = xa - xb

    def stat(idx: np.ndarray) -> float:
        return float(d[idx].mean())

    if how == "stratified":
        ci = stratified_bootstrap_ci(groups, stat, n_boot, seed)
    elif how == "cluster":
        ci = cluster_bootstrap_ci(groups, stat, n_boot, seed)
    else:
        raise ValueError(f"unknown bootstrap {how!r}")
    return {"n": int(xa.size), "a": float(xa.mean()), "b": float(xb.mean()),
            "diff": float(d.mean()), "ci95": ci, "bootstrap": how,
            "mcnemar": mcnemar_exact(a, b)}


def cluster_rate_diff(rows_a: list[tuple[int, int]], rows_b: list[tuple[int, int]],
                      seed: int = 1, n_boot: int = 2000) -> dict[str, Any]:
    """Pass rate difference over repeated samples. Each case is one cluster of its samples, so the
    interval does not pretend that five samples of one question are five questions."""
    pa = np.array([p for p, _ in rows_a], dtype=float)
    na = np.array([n for _, n in rows_a], dtype=float)
    pb = np.array([p for p, _ in rows_b], dtype=float)
    nb = np.array([n for _, n in rows_b], dtype=float)
    if pa.size == 0 or pa.size != pb.size:
        raise ValueError("a and b must score the same, non-empty set of cases")

    def stat(idx: np.ndarray) -> float:
        return float(pa[idx].sum() / na[idx].sum() - pb[idx].sum() / nb[idx].sum())

    out: dict[str, Any] = {
        "n_cases": int(pa.size), "samples_a": int(na.sum()), "samples_b": int(nb.sum()),
        "a": float(pa.sum() / na.sum()), "b": float(pb.sum() / nb.sum()),
        "diff": stat(np.arange(pa.size)),
        "ci95": cluster_bootstrap_ci(list(range(pa.size)), stat, n_boot, seed),
        "bootstrap": "cluster",
        "mcnemar": None,
    }
    if np.all(na == 1) and np.all(nb == 1):  # one sample each: items are right or wrong
        out["mcnemar"] = mcnemar_exact(pa == 1, pb == 1)
    return out


def _judge_label(r: dict[str, Any]) -> str:
    j = r.get("judge") or {}
    return str(j.get("model") or j.get("name") or r.get("suite"))


def diff_judges(a: dict[str, Any], b: dict[str, Any], seed: int = 1,
                n_boot: int = 2000) -> list[dict[str, Any]]:
    out = []
    va = {v["id"]: v for v in a.get("verdicts") or []}
    vb = {v["id"]: v for v in b.get("verdicts") or []}
    ids = sorted(va.keys() & vb.keys())
    if ids:
        ca = [va[i]["judge"] == va[i]["truth"] for i in ids]
        cb = [vb[i]["judge"] == vb[i]["truth"] for i in ids]
        types = [va[i]["task_type"] for i in ids]
        row = paired_accuracy(ca, cb, types, "stratified", seed, n_boot)
        row["by_task_type"] = {}
        for t in sorted(set(types)):
            idx = [k for k, x in enumerate(types) if x == t]
            row["by_task_type"][t] = {"n": len(idx), "a": float(np.mean([ca[k] for k in idx])),
                                      "b": float(np.mean([cb[k] for k in idx]))}
        out.append({"compare": "checker labels", **row})
    ha = {v["id"]: v for v in (a.get("human_agreement") or {}).get("votes") or []}
    hb = {v["id"]: v for v in (b.get("human_agreement") or {}).get("votes") or []}
    vids = sorted(ha.keys() & hb.keys())
    if vids:
        ca = [ha[i]["judge"] == ha[i]["human"] for i in vids]
        cb = [hb[i]["judge"] == hb[i]["human"] for i in vids]
        clusters = [ha[i].get("question_id", i) for i in vids]
        out.append({"compare": "human votes (with ties)",
                    **paired_accuracy(ca, cb, clusters, "cluster", seed, n_boot)})
    return out


def diff_evals(a: dict[str, Any], b: dict[str, Any], target_a: str | None = None, target_b: str | None = None,
               seed: int = 1, n_boot: int = 2000) -> list[dict[str, Any]]:
    ca = {c["id"]: c for c in a.get("cases") or []}
    cb = {c["id"]: c for c in b.get("cases") or []}
    ids = sorted(ca.keys() & cb.keys())
    names_a = [t["name"] for t in a.get("targets") or []]
    names_b = [t["name"] for t in b.get("targets") or []]
    if target_a or target_b:
        pairs = [(target_a or target_b or "", target_b or target_a or "")]
    elif a.get("suite") == b.get("suite") and a.get("seed") == b.get("seed") and len(names_a) == 2:
        pairs = [(names_a[0], names_a[1])]  # one run: compare its two targets
    else:
        pairs = [(n, n) for n in names_a if n in names_b]  # two runs: same target, run a vs run b
    out = []
    for ta, tb in pairs:
        if not ids or ta not in ca[ids[0]] or tb not in cb[ids[0]]:
            raise ValueError(f"target {ta!r} or {tb!r} not found in both files")
        row = cluster_rate_diff([_rate(ca[i][ta]) for i in ids], [_rate(cb[i][tb]) for i in ids],
                                seed, n_boot)
        out.append({"compare": f"{ta} vs {tb}", **row})
    return out


def _eval_label(r: dict[str, Any]) -> str:
    text = f"{r.get('suite')} (seed {r.get('seed')})"
    if r.get("mode") == "imported":  # the target is always called "model", so name the model here
        text += f", {r['targets'][0]['model']}"
    return text


def diff_results(a: dict[str, Any], b: dict[str, Any], target_a: str | None = None,
                 target_b: str | None = None, seed: int = 1, n_boot: int = 2000) -> dict[str, Any]:
    if a.get("kind") != b.get("kind"):
        raise ValueError(f"cannot compare a {a.get('kind')} result with a {b.get('kind')} result")
    if a.get("kind") == "judge":
        rows = diff_judges(a, b, seed, n_boot)
        label_a, label_b = _judge_label(a), _judge_label(b)
    else:
        rows = diff_evals(a, b, target_a, target_b, seed, n_boot)
        label_a, label_b = _eval_label(a), _eval_label(b)
    if not rows:
        raise ValueError("the two files share no items to compare")
    return {"kind": a.get("kind"), "a": label_a, "b": label_b, "comparisons": rows}


def _pct(x: float | None) -> str:
    return "n/a" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{100 * x:.1f}%"


def render(d: dict[str, Any]) -> str:
    lines = [f"a = {d['a']}", f"b = {d['b']}", ""]
    for r in d["comparisons"]:
        ci = r["ci95"]
        ci_s = f"[{100 * ci[0]:+.1f}, {100 * ci[1]:+.1f}] pts" if ci else "n/a"
        n = r.get("n", r.get("n_cases"))
        lines.append(f"{r['compare']}: n={n}  a {_pct(r['a'])}  b {_pct(r['b'])}  "
                     f"a-b {100 * r['diff']:+.1f} pts  95% CI {ci_s} ({r['bootstrap']} bootstrap)")
        m = r.get("mcnemar")
        if m:
            lines.append(f"  McNemar exact: a only {m['a_only']}, b only {m['b_only']}, "
                         f"p = {m['p_value']:.3g}")
        verdict = "no clear difference" if ci is None or ci[0] <= 0 <= ci[1] else \
            ("a is better" if r["diff"] > 0 else "b is better")
        lines.append(f"  verdict: {verdict}")
    return "\n".join(lines)
