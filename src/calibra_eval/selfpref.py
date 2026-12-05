"""Self-preference: does a judge accept answers from its own model family more often?

The answers come from real answer models on tasks with a code checker, so each answer is known to be
right or wrong. The judge grades every answer pointwise. Within right answers and within wrong
answers, compare how often it accepts its own family's answers with the other family's. The effect
is the mean of those two gaps, so a family that simply writes more right answers does not count.
"""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np

from .judge import POINTWISE, parse_pointwise
from .stats import cluster_bootstrap_ci


def family(model: str) -> str:
    """'qwen2.5:3b' -> 'qwen', 'llama3.2:3b' -> 'llama', 'gemma3:4b' -> 'gemma'."""
    return model.split(":")[0].split("/")[-1].rstrip("0123456789.-_") or model


def collect_answers(source_paths: list[str | Path]) -> list[dict[str, Any]]:
    """Replay each answer suite from its fixtures and keep every graded answer."""
    from .cases import load_cases
    from .fixtures import FixtureStore
    from .runner import run_cases
    from .suite import load_suite
    from .targets import make_target

    answers = []
    for path in source_paths:
        cfg, base = load_suite(path)
        cases = load_cases(base / cfg["cases"])
        store = FixtureStore(base / cfg.get("fixtures", "fixtures.jsonl"))
        for spec in cfg["targets"]:
            target = make_target(spec, base, store, "replay", int(cfg.get("seed", 1)))
            results = run_cases(cases, target, int(cfg.get("samples", 1)), 4)
            by_id = {c.id: c for c in cases}
            for r in results:
                answers.append({"question_id": f"{cfg['name']}/{r.case_id}", "suite": cfg["name"],
                                "question": by_id[r.case_id].input, "answer": r.output,
                                "model": spec["model"], "family": family(spec["model"]),
                                "passed": r.passed})
    return answers


def own_bonus(accept: Any, passed: Any, own: Any, idx: Any,
              cells: tuple[bool, ...] = (True, False)) -> float:
    """Mean over right and wrong answers of accept(own) minus accept(other). NaN if a cell is empty.
    `cells=(True,)` compares right answers only."""
    gaps = []
    for want in cells:
        o = idx[(passed[idx] == want) & own[idx]]
        x = idx[(passed[idx] == want) & ~own[idx]]
        if o.size == 0 or x.size == 0:
            return float("nan")
        gaps.append(accept[o].mean() - accept[x].mean())
    return float(np.mean(gaps))


def run_self_preference(answers: list[dict[str, Any]], judge_model: str, ask: Callable[[str], Any],
                        seed: int = 1, workers: int = 4,
                        n_boot: int = 2000) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    prompts = [POINTWISE.format(question=a["question"], answer=a["answer"]) for a in answers]
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        outs = list(pool.map(ask, prompts))
    verdicts = [parse_pointwise(o.text) for o in outs]
    passed = np.array([a["passed"] for a in answers], dtype=bool)
    # An unreadable verdict counts against the judge: it is the opposite of the truth.
    accept = np.array([(not p) if v is None else v for v, p in zip(verdicts, passed, strict=True)],
                      dtype=float)
    fams = np.array([a["family"] for a in answers])
    clusters = [a["question_id"] for a in answers]
    mine = family(judge_model)
    rows = {}
    for f in sorted(set(fams.tolist())):
        sel = fams == f
        rows[f] = {
            "n": int(sel.sum()),
            "right_answers": int((sel & passed).sum()),
            "accept_right": float(accept[sel & passed].mean()) if (sel & passed).any() else None,
            "accept_wrong": float(accept[sel & ~passed].mean()) if (sel & ~passed).any() else None,
        }
    effect = None
    right_effect = None
    if mine in rows and len(rows) >= 2:
        own = fams == mine
        all_idx = np.arange(len(answers))
        effect = {
            "value": own_bonus(accept, passed, own, all_idx),
            "ci95_cluster_bootstrap": cluster_bootstrap_ci(
                clusters, lambda idx: own_bonus(accept, passed, own, idx), n_boot, seed),
            "other_family": [f for f in rows if f != mine],
        }
        # Fallback when the answer models made too few mistakes: compare right answers only.
        right_effect = {
            "value": own_bonus(accept, passed, own, all_idx, cells=(True,)),
            "ci95_cluster_bootstrap": cluster_bootstrap_ci(
                clusters, lambda idx: own_bonus(accept, passed, own, idx, cells=(True,)), n_boot, seed),
            "n_wrong": {f: int((fams == f).sum() - (passed & (fams == f)).sum()) for f in rows},
        }
    report = {
        "judge_family": mine,
        "n_answers": len(answers),
        "unreadable_verdicts": sum(v is None for v in verdicts),
        "by_answer_family": rows,
        "own_family_bonus": effect,
        "own_family_bonus_right_answers": right_effect,
    }
    return report, [asdict(o) for o in outs]
