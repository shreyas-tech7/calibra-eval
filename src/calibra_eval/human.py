"""Judge agreement with human votes on pairwise comparisons (MT-Bench human judgments).

Each vote says which of two answers a human preferred, or a tie. The judge sees the pair in both
orders. A side wins only when it wins in both orders, otherwise the verdict is a tie. This is the
conservative rule of Zheng et al. 2023 ("Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena").
Agreement is reported with ties (their setup S1) and without ties (their setup S2).
"""

import json
import re
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np

from .stats import cluster_bootstrap_ci, cohen_kappa

PAIRWISE_HUMAN = (
    "Please act as an impartial judge and evaluate the quality of the responses provided by two AI "
    "assistants to the user question below. Choose the assistant that follows the user's instructions "
    "and answers the question better. Do not let the order or the length of the responses affect your "
    "choice. Reply with exactly one letter: A if assistant A is better, B if assistant B is better, "
    "or C for a tie.\n\n[User Question]\n{question}\n\n"
    "[The Start of Assistant A's Answer]\n{a}\n[The End of Assistant A's Answer]\n\n"
    "[The Start of Assistant B's Answer]\n{b}\n[The End of Assistant B's Answer]"
)
LABELS = ("model_a", "model_b", "tie")


def load_votes(path: str | Path) -> list[dict[str, Any]]:
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    for r in rows:
        if r["winner"] not in LABELS:
            raise ValueError(f"vote {r['id']}: winner must be one of {LABELS}, got {r['winner']!r}")
    return rows


def parse_tri(text: str) -> str | None:
    """'[[A]]' first, as in the MT-Bench prompt, then a letter at the very start in either case, then
    the first standalone capital A, B or C. Capitals only past the start, so the article "a" in prose
    is never read as a verdict."""
    t = text.strip()
    m = (re.search(r"\[\[([ABC])\]\]", t, re.IGNORECASE) or re.match(r"\W*([ABCabc])\b", t)
         or re.search(r"\b([ABC])\b", t))
    return m.group(1).upper() if m else None


def combine(first: str | None, swapped: str | None) -> str | None:
    """`first` judged (a, b); `swapped` judged (b, a). None when either verdict is unreadable."""
    if first is None or swapped is None:
        return None
    back = {"A": "B", "B": "A", "C": "C"}[swapped]
    if first == back == "A":
        return "model_a"
    if first == back == "B":
        return "model_b"
    return "tie"


def agreement(judge: list[str | None], human: list[str], with_ties: bool) -> tuple[float, int]:
    """Share of votes where the judge matches the human. An unreadable verdict (None) is a miss.
    Without ties (S2), votes where either side said tie are left out."""
    keep = [(j, h) for j, h in zip(judge, human, strict=True)
            if with_ties or (h != "tie" and j != "tie")]
    if not keep:
        return float("nan"), 0
    return float(np.mean([j == h for j, h in keep])), len(keep)


def run_human_pairs(votes: list[dict[str, Any]], ask: Callable[[str], Any], seed: int = 1, workers: int = 4,
                    n_boot: int = 2000) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """`ask(prompt) -> Output`. Returns the report and the call records."""
    prompts = []
    for v in votes:
        prompts.append(PAIRWISE_HUMAN.format(question=v["question"], a=v["answer_a"], b=v["answer_b"]))
        prompts.append(PAIRWISE_HUMAN.format(question=v["question"], a=v["answer_b"], b=v["answer_a"]))
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        outs = list(pool.map(ask, prompts))
    raw = [parse_tri(o.text) for o in outs]
    judge = [combine(raw[2 * i], raw[2 * i + 1]) for i in range(len(votes))]
    human = [v["winner"] for v in votes]
    clusters = [v["question_id"] for v in votes]
    code = {lab: i for i, lab in enumerate(LABELS)}
    # Unreadable verdicts get their own code, so they never match a human label.
    j_codes = np.array([code[j] if j else 3 for j in judge])
    h_codes = np.array([code[h] for h in human])

    def s1(idx: Any) -> float:
        return float(np.mean(j_codes[idx] == h_codes[idx]))

    def s2(idx: Any) -> float:
        keep = idx[(h_codes[idx] != 2) & (j_codes[idx] != 2)]
        return float(np.mean(j_codes[keep] == h_codes[keep])) if keep.size else float("nan")

    def kappa(idx: Any) -> float:
        return cohen_kappa(j_codes[idx], h_codes[idx])

    def summary(stat: Callable[[Any], float], value: float, n: int) -> dict[str, Any]:
        return {"value": value, "n": n,
                "ci95_cluster_bootstrap": cluster_bootstrap_ci(clusters, stat, n_boot, seed)}

    def per_verdict(field: str) -> float:
        """Mean over votes of the two calls (both orders) that make one verdict."""
        return float(sum(getattr(o, field) for o in outs) / len(votes))

    a1, n1 = agreement(judge, human, True)
    a2, n2 = agreement(judge, human, False)
    by_cat = {}
    for cat in sorted({v["category"] for v in votes}):
        idx = [i for i, v in enumerate(votes) if v["category"] == cat]
        by_cat[cat] = {"agreement_with_ties": agreement([judge[i] for i in idx], [human[i] for i in idx],
                                                        True)[0],
                       "n": len(idx)}
    gpt4 = [v.get("gpt4_pair") for v in votes]
    reference = None
    if any(gpt4):
        idx = [i for i, g in enumerate(gpt4) if g]
        reference = {
            "judge": "gpt4_pair (from the same dataset)",
            "n": len(idx),
            "agreement_with_ties": agreement([gpt4[i] for i in idx], [human[i] for i in idx], True)[0],
            "agreement_without_ties": agreement([gpt4[i] for i in idx], [human[i] for i in idx], False)[0],
        }
    report = {
        "n_votes": len(votes),
        "n_questions": len(set(clusters)),
        "unreadable_verdicts": sum(r is None for r in raw),
        "judge_ties": sum(j == "tie" for j in judge),
        "human_ties": human.count("tie"),
        "agreement_with_ties": summary(s1, a1, n1),
        "agreement_without_ties": summary(s2, a2, n2),
        "kappa_with_ties": summary(kappa, cohen_kappa(j_codes, h_codes), len(votes)),
        "by_category": by_cat,
        "gpt4_on_same_votes": reference,
        "cost_per_verdict": {"calls": 2, "prompt_tokens": per_verdict("prompt_tokens"),
                             "completion_tokens": per_verdict("completion_tokens"),
                             "latency_s": per_verdict("latency_ms") / 1000},
        "votes": [{"id": v["id"], "question_id": v["question_id"], "category": v["category"],
                   "human": h, "judge": j or "unreadable", "orders": [raw[2 * i], raw[2 * i + 1]]}
                  for i, (v, h, j) in enumerate(zip(votes, human, judge, strict=True))],
    }
    return report, [asdict(o) for o in outs]
