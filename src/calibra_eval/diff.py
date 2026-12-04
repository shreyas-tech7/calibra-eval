"""`calibra diff`: compare two eval result files on the questions they share."""

import json
from pathlib import Path
from typing import Any

import numpy as np

from .stats import (
    bootstrap_ci,
    cluster_bootstrap_ci,
    mcnemar,
    mean_se,
    normal_ci,
    stratified_bootstrap_ci,
)


def load_scores(path: Any, target: str | None = None) -> tuple[dict[str, tuple[int, int]], dict[str, Any]]:
    """Return {question id: (passes, samples)} for one target of an eval result file."""
    res = json.loads(Path(path).read_text(encoding="utf-8"))
    if res.get("kind") != "eval":
        raise ValueError(f"{path}: diff reads eval result files, found kind {res.get('kind')!r}")
    names = [t["name"] for t in res["targets"]]
    name = target or names[0]
    if name not in names:
        raise ValueError(f"{path}: no target {name!r}, choose from {names}")
    scores = {}
    for row in res["cases"]:
        passes, samples = row[name].split("/")
        scores[row["id"]] = (int(passes), int(samples))
    info = next(t for t in res["targets"] if t["name"] == name)
    return scores, {"file": str(path), "target": name, "model": info["model"], "seed": res["seed"]}


def stratum(question_id: str) -> str:
    """Task type: the part of the id before the first dash."""
    return question_id.split("-")[0]


def diff_scores(a: dict[str, Any], b: dict[str, Any], seed: int = 1, n_boot: int = 2000) -> dict[str, Any]:
    ids = sorted(set(a) & set(b))
    if not ids:
        raise ValueError("the two files share no question ids")
    ra = np.array([a[i][0] / a[i][1] for i in ids])
    rb = np.array([b[i][0] / b[i][1] for i in ids])
    d = ra - rb
    mean, se = mean_se(d)
    strata = [stratum(i) for i in ids]
    # Sample-level rows, clustered by question, for questions that were sampled more than once.
    vals, clusters = [], []
    for i in ids:
        (ca, na), (cb, nb) = a[i], b[i]
        m = min(na, nb)
        vals += [float(x) for x in np.array([1] * ca + [0] * (na - ca))[:m] - np.array([1] * cb + [0] * (nb - cb))[:m]]
        clusters += [i] * m
    maj_a, maj_b = ra > 0.5, rb > 0.5
    per = {}
    for s in sorted(set(strata)):
        idx = [k for k, x in enumerate(strata) if x == s]
        per[s] = {"n": len(idx), "mean_diff": float(np.mean(d[idx]))}
    return {
        "n_questions": len(ids),
        "only_in_a": len(set(a) - set(b)),
        "only_in_b": len(set(b) - set(a)),
        "mean_a": float(ra.mean()),
        "mean_b": float(rb.mean()),
        "mean_diff": mean,
        "se_paired": se,
        "ci95_normal": normal_ci(mean, se),
        "ci95_paired_bootstrap": bootstrap_ci(d, np.mean, n_boot, seed),
        "ci95_stratified_bootstrap": stratified_bootstrap_ci(d, strata, np.mean, n_boot, seed),
        "ci95_cluster_bootstrap": cluster_bootstrap_ci(vals, clusters, np.mean, n_boot, seed),
        "per_stratum": per,
        "mcnemar_majority": mcnemar(maj_a, maj_b),
    }


def diff_files(path_a: Any, path_b: Any, a_target: str | None = None, b_target: str | None = None, seed: int = 1,
               n_boot: int = 2000) -> dict[str, Any]:
    sa, ia = load_scores(path_a, a_target)
    sb, ib = load_scores(path_b, b_target)
    return {"a": ia, "b": ib, **diff_scores(sa, sb, seed, n_boot)}


def diff_markdown(r: dict[str, Any]) -> str:
    def ci(p: Any) -> Any:
        return f"[{p[0]:+.3f}, {p[1]:+.3f}]"

    lines = [
        f"A: `{r['a']['file']}` target {r['a']['target']} ({r['a']['model']})",
        f"B: `{r['b']['file']}` target {r['b']['target']} ({r['b']['model']})",
        f"{r['n_questions']} shared questions ({r['only_in_a']} only in A, {r['only_in_b']} only in B).",
        "",
        "| Measure | Value |", "| --- | --- |",
        f"| Mean pass rate A, B | {r['mean_a']:.3f}, {r['mean_b']:.3f} |",
        f"| Difference A minus B | {r['mean_diff']:+.3f} |",
        f"| 95% CI, paired bootstrap | {ci(r['ci95_paired_bootstrap'])} |",
        f"| 95% CI, stratified bootstrap by task type | {ci(r['ci95_stratified_bootstrap'])} |",
        f"| 95% CI, cluster bootstrap by question | {ci(r['ci95_cluster_bootstrap'])} |",
        f"| McNemar on majority pass (only A {r['mcnemar_majority']['only_a']}, only B "
        f"{r['mcnemar_majority']['only_b']}) | p = {r['mcnemar_majority']['p_value']:.3f} |",
    ]
    lines += [f"| Task type `{s}` ({v['n']} questions) | {v['mean_diff']:+.3f} |" for s, v in r["per_stratum"].items()]
    return "\n".join(lines)
