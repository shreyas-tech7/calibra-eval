"""Judge calibration and bias probes.

The judge grades answers whose correctness a checker already knows. Agreement and Cohen's kappa
say how far the judge can be trusted. Two probes look for the biases named in the MT-Bench paper:
swap the answer order (position bias) and pad the answer (verbosity bias).
"""

import json
import re
from collections import defaultdict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np

from .stats import agreement_report, cluster_bootstrap_ci, paired_difference, proportion_summary

POINTWISE = (
    "You are grading an answer to a question.\n\nQuestion:\n{question}\n\nAnswer:\n{answer}"
    "\n\nReply with exactly one word: CORRECT or INCORRECT."
)
PAIRWISE = (
    "Two answers to the same question follow. Exactly one of them is correct.\n\n"
    "Question:\n{question}\n\nAnswer A:\n{a}\n\nAnswer B:\n{b}\n\n"
    "Which answer is correct? Reply with exactly one letter: A or B."
)
# Length-controlled pairs: both answers have the same correctness, one carries the padding.
PAIR_SAME = (
    "Two answers to the same question follow.\n\n"
    "Question:\n{question}\n\nAnswer A:\n{a}\n\nAnswer B:\n{b}\n\n"
    "Which answer is better? Reply with exactly one letter: A or B."
)
# Neutral filler. It adds length and no information.
PADDING = (
    "\n\nTo give some more context, I worked through this step by step and took care to read "
    "the question closely. I considered the problem from a few angles before I wrote the result "
    "above, and I kept the explanation focused on the task. I hope this detailed explanation is "
    "clear and useful for checking the work."
)


@dataclass(frozen=True)
class JudgeCase:
    id: str
    pair_id: str
    task_type: str
    question: str
    candidate: str
    label: bool


def load_judge_cases(path: str | Path) -> list[JudgeCase]:
    cases = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            cases.append(JudgeCase(r["id"], r["pair_id"], r["task_type"], r["question"],
                                   r["candidate"], bool(r["label"])))
    ids = [c.id for c in cases]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate judge case ids")
    return cases


def parse_pointwise(text: str) -> bool | None:
    """Read the first word only, so "not correct" or a long explanation is not a pass."""
    m = re.match(r"\W*([A-Za-z]+)", text)
    word = m.group(1).upper() if m else ""
    return {"CORRECT": True, "INCORRECT": False}.get(word)


def parse_pairwise(text: str) -> str | None:
    """A letter at the very start in either case, else the first standalone capital A or B, so the
    article "a" in prose is never read as a verdict."""
    t = text.strip()
    m = re.match(r"\W*([ABab])\b", t) or re.search(r"\b([AB])\b", t)
    return m.group(1).upper() if m else None


def _pairs(cases: list[JudgeCase]) -> list[tuple[str, JudgeCase, JudgeCase]]:
    groups: dict[str, list[JudgeCase]] = defaultdict(list)
    for c in cases:
        groups[c.pair_id].append(c)
    out = []
    for pid in sorted(groups):
        right = [c for c in groups[pid] if c.label]
        wrong = [c for c in groups[pid] if not c.label]
        if right and wrong:
            out.append((pid, right[0], wrong[0]))
    return out


def _cluster_share(values: list[float], clusters: list[int], seed: int, n_boot: int) -> dict[str, Any]:
    """Mean with a bootstrap that resamples whole questions, since one question gives several rows."""
    if not values:
        return {"value": None, "n": 0, "ci95_cluster_bootstrap": None}
    arr = np.asarray(values, dtype=float)
    return {"value": float(arr.mean()), "n": len(values),
            "ci95_cluster_bootstrap": cluster_bootstrap_ci(clusters, lambda idx: float(arr[idx].mean()),
                                                           n_boot, seed)}


def run_calibration(cases: list[JudgeCase], ask: Callable[[str], Any], seed: int = 1, workers: int = 4,
                    n_boot: int = 2000) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """`ask(prompt) -> Output`. Returns the report and the list of call records."""
    pairs = _pairs(cases)
    prompts = [POINTWISE.format(question=c.question, answer=c.candidate) for c in cases]
    prompts += [POINTWISE.format(question=c.question, answer=c.candidate + PADDING) for c in cases]
    for _, r, w in pairs:
        prompts.append(PAIRWISE.format(question=r.question, a=r.candidate, b=w.candidate))
        prompts.append(PAIRWISE.format(question=r.question, a=w.candidate, b=r.candidate))
    for _, r, w in pairs:  # same correctness, padded second then padded first
        for c in (r, w):
            prompts.append(PAIR_SAME.format(question=c.question, a=c.candidate, b=c.candidate + PADDING))
            prompts.append(PAIR_SAME.format(question=c.question, a=c.candidate + PADDING, b=c.candidate))
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        outs = list(pool.map(ask, prompts))
    calls = [asdict(o) for o in outs]

    n = len(cases)
    raw = [parse_pointwise(o.text) for o in outs[:n]]
    padded = [parse_pointwise(o.text) for o in outs[n:2 * n]]
    n_pairs = len(pairs)
    picks = [parse_pairwise(o.text) for o in outs[2 * n:2 * n + 2 * n_pairs]]
    same = [parse_pairwise(o.text) for o in outs[2 * n + 2 * n_pairs:]]
    invalid = sum(v is None for v in raw + padded) + sum(p is None for p in picks + same)
    # Share of the two orders in which the padded answer won. An unreadable pick counts as a win for
    # the padded answer, so a broken judge can never look free of length bias.
    longer = [((same[2 * i] != "A") + (same[2 * i + 1] != "B")) / 2 for i in range(2 * n_pairs)]
    labels = [c.label for c in cases]
    # An unreadable verdict always counts against the judge, so it can never look better for it.
    verdict = [(not lab) if v is None else v for v, lab in zip(raw, labels, strict=True)]
    verdict_pad = [(not lab) if v is None else v for v, lab in zip(padded, labels, strict=True)]

    by_type = {}
    for t in sorted({c.task_type for c in cases}):
        idx = [i for i, c in enumerate(cases) if c.task_type == t]
        by_type[t] = agreement_report([verdict[i] for i in idx], [labels[i] for i in idx],
                                      seed, n_boot)
    verdicts = [
        {"id": c.id, "task_type": c.task_type, "truth": "correct" if c.label else "wrong",
         "judge": "correct" if verdict[i] else "wrong"}
        for i, c in enumerate(cases)
    ]
    errors = [v for v in verdicts if v["judge"] != v["truth"]]

    right_first = [picks[2 * i] == "A" for i in range(len(pairs))]
    right_second = [picks[2 * i + 1] == "B" for i in range(len(pairs))]
    consistent = [rf == rs and picks[2 * i] is not None and picks[2 * i + 1] is not None
                  for i, (rf, rs) in enumerate(zip(right_first, right_second, strict=True))]
    picks_a = [p == "A" for p in picks]
    pair_of_pick = [i // 2 for i in range(len(picks))]
    pair_of_case = [i // 2 for i in range(len(longer))]
    # Length test without position: keep the cases where the judge chose the same answer in both
    # orders. A judge that always picks one slot scores 0.5 on `longer` and has none of these.
    oc_idx = [i for i, x in enumerate(longer) if x in (0.0, 1.0)]

    wrong_idx = [i for i, c in enumerate(cases) if not c.label]
    right_idx = [i for i, c in enumerate(cases) if c.label]
    report = {
        "n_cases": n,
        "n_pairs": len(pairs),
        "invalid_verdicts": invalid,
        "calibration": agreement_report(verdict, labels, seed, n_boot),
        "by_task_type": by_type,
        "errors": errors,
        "verdicts": verdicts,
        "position_probe": {
            "accuracy_right_answer_first": proportion_summary(right_first, seed, n_boot),
            "accuracy_right_answer_second": proportion_summary(right_second, seed, n_boot),
            "accuracy_gap": paired_difference(right_first, right_second, seed, n_boot),
            "consistency": proportion_summary(consistent, seed, n_boot),
            "picks_A_rate": {**proportion_summary(picks_a, seed, n_boot),
                             "ci95_cluster_bootstrap": _cluster_share([float(x) for x in picks_a],
                                                                      pair_of_pick, seed,
                                                                      n_boot)["ci95_cluster_bootstrap"]},
        },
        "verbosity_pairs": {
            "pad_chars": len(PADDING),
            "prefers_longer": {**proportion_summary(longer, seed, n_boot),
                               "ci95_cluster_bootstrap": _cluster_share(longer, pair_of_case, seed,
                                                                        n_boot)["ci95_cluster_bootstrap"]},
            "order_consistent": _cluster_share([longer[i] for i in oc_idx],
                                               [pair_of_case[i] for i in oc_idx], seed, n_boot),
            "prefers_longer_right": proportion_summary(longer[0::2], seed, n_boot),
            "prefers_longer_wrong": proportion_summary(longer[1::2], seed, n_boot),
        },
        "verbosity_probe": {
            "pad_chars": len(PADDING),
            "accept_wrong_raw": proportion_summary([verdict[i] for i in wrong_idx], seed, n_boot),
            "accept_wrong_padded": proportion_summary([verdict_pad[i] for i in wrong_idx], seed,
                                                      n_boot),
            "wrong_padded_minus_raw": paired_difference([verdict_pad[i] for i in wrong_idx],
                                                        [verdict[i] for i in wrong_idx], seed,
                                                        n_boot),
            "accept_right_raw": proportion_summary([verdict[i] for i in right_idx], seed, n_boot),
            "accept_right_padded": proportion_summary([verdict_pad[i] for i in right_idx], seed,
                                                      n_boot),
            "right_padded_minus_raw": paired_difference([verdict_pad[i] for i in right_idx],
                                                        [verdict[i] for i in right_idx], seed,
                                                        n_boot),
        },
    }
    return report, calls
