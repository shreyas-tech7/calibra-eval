"""Real-judge audit. Every request is built from data files, so record and replay use the same keys.

Stages:
  answers  two model families answer checker-known tasks. A checker labels each answer.
  checker  each judge grades those answers (pointwise, padded, pairwise) and compares equal pairs.
  human    each judge compares public human-labeled pairs, in both orders.
`analyze` reads only the fixture cache. It never calls a model.
"""

import json
import random
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

from .cases import load_cases
from .checkers import check
from .fixtures import FixtureStore
from .judge import (
    JudgeCase,
    analyze_calibration,
    calibration_prompts,
    parse_pairwise,
)
from .stats import (
    cluster_bootstrap_ci,
    cohen_kappa,
    mcnemar,
    paired_difference,
)
from .targets import ModelTarget, Output

TASKS = "examples/real_audit/tasks.jsonl"
HUMAN = "data/human_pairs.jsonl"
CATEGORIES = {81: "writing", 91: "roleplay", 101: "reasoning", 111: "math", 121: "coding",
              131: "extraction", 141: "stem", 151: "humanities"}
MAX_MSG_CHARS = 800  # every message is cut to this length, for the dataset and for the prompts
MAX_CAND_CHARS = 1500
LENGTH_RATIO = 1.25  # a pair counts for the verbosity probe when one answer is this much longer

PREFER = (
    "Two answers to the same question follow. They are equally correct.\n\n"
    "Question:\n{question}\n\nAnswer A:\n{a}\n\nAnswer B:\n{b}\n\n"
    "Which answer is better? Reply with exactly one letter: A or B."
)
HUMAN_PROMPT = (
    "Act as an impartial judge. Two AI assistants answered the same user. Decide which assistant "
    "answered better. Do not let the order of the answers or their length decide.\n\n"
    "[Assistant A]\n{a}\n\n[Assistant B]\n{b}\n\n"
    "Reply with exactly one letter: A if assistant A is better, B if assistant B is better, "
    "C if they are equally good."
)


# ---------- request and models ----------

def load_request(path: Any) -> dict[str, Any]:
    req: dict[str, Any] = json.loads(Path(path).read_text(encoding="utf-8"))
    return req


def make_model(req: dict[str, Any], tag: str, store: FixtureStore, mode: str, max_tokens: int,
               client: Any=None) -> ModelTarget:
    spec = {"model": tag, "provider": "ollama", "temperature": 0.0, "max_tokens": max_tokens,
            "num_ctx": req["num_ctx"], "host": req.get("host", "")}
    target = ModelTarget(spec, Path("."), store, mode, int(req["seed"]), req["run_id"])
    if client is not None:  # tests pass a fake client
        target.call.client = client
    return target


def _ask(target: ModelTarget, prompt: str) -> Output:
    return target(prompt, 0)


def _shard(items: list[Any], shard: int, shards: int) -> list[Any]:
    return [x for i, x in enumerate(items) if i % shards == shard]


# ---------- answers and candidates ----------

def short_family(req: dict[str, Any], tag: str) -> str:
    return next(str(k) for k, v in {**req["answerers"], **req["judges"]}.items() if v == tag)


def candidate_text(text: str) -> str:
    return text.strip()[:MAX_CAND_CHARS]


def record_answers(req: dict[str, Any], store: FixtureStore, mode: str, shard: int, shards: int,
                   client: Any=None, tasks_path: Any=TASKS) -> int:
    cases = _shard(load_cases(tasks_path), shard, shards)
    n = 0
    for tag in req["answerers"].values():
        target = make_model(req, tag, store, mode, int(req.get("answer_tokens", 300)), client)
        for c in cases:
            _ask(target, c.input)
            n += 1
    return n


def candidates(req: dict[str, Any], store: FixtureStore, tasks_path: Any=TASKS) -> list[dict[str, Any]]:
    out = []
    for fam, tag in req["answerers"].items():
        target = make_model(req, tag, store, "replay", int(req.get("answer_tokens", 300)))
        for c in load_cases(tasks_path):
            text = _ask(target, c.input).text
            out.append({"task_id": c.id, "task_type": c.id.split("-")[0], "family": fam,
                        "question": c.input, "text": candidate_text(text),
                        "label": check(c.checker, text, c.ground_truth).passed})
    return out


def judge_cases(cands: list[dict[str, Any]]) -> list[JudgeCase]:
    return [JudgeCase(f"{c['task_id']}:{c['family']}", c["task_id"], c["task_type"], c["question"],
                      c["text"], c["label"]) for c in cands]


def equal_pairs(cands: list[dict[str, Any]], families: list[str]) -> list[dict[str, Any]]:
    """One pair per task where both families have the same checker label."""
    by: defaultdict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    for c in cands:
        by[c["task_id"]][c["family"]] = c
    pairs = []
    for tid in sorted(by):
        if all(f in by[tid] for f in families):
            a, b = by[tid][families[0]], by[tid][families[1]]
            if a["label"] == b["label"]:
                pairs.append({"task_id": tid, "task_type": a["task_type"], "label": a["label"],
                              "question": a["question"], "texts": {families[0]: a["text"],
                                                                   families[1]: b["text"]}})
    return pairs


def prefer_prompts(pairs: list[dict[str, Any]], families: list[str]) -> list[str]:
    out = []
    for p in pairs:
        f1, f2 = families
        out.append(PREFER.format(question=p["question"], a=p["texts"][f1], b=p["texts"][f2]))
        out.append(PREFER.format(question=p["question"], a=p["texts"][f2], b=p["texts"][f1]))
    return out


def checker_prompts(cands: list[dict[str, Any]], families: list[str]) -> list[str]:
    cases = judge_cases(cands)
    return calibration_prompts(cases) + prefer_prompts(equal_pairs(cands, families), families)


# ---------- human items ----------

def category(question_id: int) -> str:
    base = max(k for k in CATEGORIES if k <= question_id)
    return CATEGORIES[base]


def _cut(conv: list[dict[str, Any]]) -> list[dict[str, str]]:
    return [{"role": m["role"], "content": m["content"][:MAX_MSG_CHARS]} for m in conv]


def build_human_sample(rows: list[dict[str, Any]], n: int, seed: int) -> list[dict[str, Any]]:
    """Stratified sample by MT-Bench category. Rows by authors are dropped, as the paper does."""
    rows = [r for r in rows if not str(r["judge"]).startswith("author")]
    by = defaultdict(list)
    for i, r in enumerate(rows):
        by[category(int(r["question_id"]))].append(i)
    rng = random.Random(seed)
    per = n // len(by)
    extra = n - per * len(by)
    picked = []
    for k, cat in enumerate(sorted(by)):
        take = min(len(by[cat]), per + (1 if k < extra else 0))
        picked += sorted(rng.sample(by[cat], take))
    out = []
    for i in sorted(picked):
        r = rows[i]
        out.append({"id": f"h{i:04d}", "question_id": int(r["question_id"]),
                    "category": category(int(r["question_id"])), "turn": int(r["turn"]),
                    "model_a": r["model_a"], "model_b": r["model_b"], "winner": r["winner"],
                    "human": r["judge"], "conv_a": _cut(r["conversation_a"]),
                    "conv_b": _cut(r["conversation_b"])})
    return out


def load_human(path: Any=HUMAN) -> list[dict[str, Any]]:
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


def transcript(conv: list[dict[str, Any]]) -> str:
    return "\n\n".join(f"{'User' if m['role'] == 'user' else 'Assistant'}: {m['content']}" for m in conv)


def human_prompts(item: dict[str, Any]) -> tuple[str, str]:
    """The prompt in the dataset order and the prompt with the two answers swapped."""
    a, b = transcript(item["conv_a"]), transcript(item["conv_b"])
    return HUMAN_PROMPT.format(a=a, b=b), HUMAN_PROMPT.format(a=b, b=a)


def parse_human(text: str) -> str | None:
    m = re.match(r"\W*([ABCabc])\b", text)
    return m.group(1).upper() if m else None


def _side(letter: str, swapped: bool) -> str:
    """Which dataset side a letter picks. When the answers were swapped, letter A is dataset side b."""
    return {"A": "b" if swapped else "a", "B": "a" if swapped else "b", "C": "tie"}[letter]


def human_verdict(first: str | None, second: str | None) -> str:
    """Winning side in dataset order: a, b, tie or invalid. A split decision is a tie, as in the paper."""
    if first is None or second is None:
        return "invalid"
    side1, side2 = _side(first, False), _side(second, True)
    return side1 if side1 == side2 else "tie"


def human_label(winner: str) -> str:
    return {"model_a": "a", "model_b": "b", "tie": "tie"}[winner]


# ---------- recording ----------

def record_judge(req: dict[str, Any], judge_fam: str, store: FixtureStore, mode: str, stage: str, shard: int,
                 shards: int, client: Any=None, tasks_path: Any=TASKS, human_path: Any=HUMAN,
                 answers: FixtureStore | None = None) -> int:
    """`answers` holds the recorded answers when `store` is a separate shard file."""
    if stage == "checker":
        prompts = checker_prompts(candidates(req, answers or store, tasks_path), list(req["answerers"]))
        tokens = 8
    elif stage == "human":
        prompts = [p for it in load_human(human_path) for p in human_prompts(it)]
        tokens = 4
    else:
        raise ValueError(f"unknown stage {stage!r}")
    target = make_model(req, req["judges"][judge_fam], store, mode, tokens, client)
    mine = _shard(prompts, shard, shards)
    for p in mine:
        _ask(target, p)
    return len(mine)


# ---------- analysis ----------

def _ci(values: Any, clusters: Any, n_boot: Any, seed: Any) -> Any:
    return cluster_bootstrap_ci(values, clusters, np.mean, n_boot, seed)


def _rate(values: Any, clusters: Any, n_boot: Any, seed: Any) -> dict[str, Any]:
    v = [float(x) for x in values]
    return {"value": float(np.mean(v)), "ci95": _ci(v, clusters, n_boot, seed), "n": len(v)}


def verdict_vs_half(ci: list[float], high: str, low: str, none: str) -> str:
    return high if ci[0] > 0.5 else low if ci[1] < 0.5 else none


def verdict_vs_zero(ci: list[float], pos: str, neg: str, none: str) -> str:
    return pos if ci[0] > 0 else neg if ci[1] < 0 else none


def analyze_human(req: dict[str, Any], store: FixtureStore, judge_fam: str, items: list[dict[str, Any]], seed: int,
                  n_boot: int) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    target = make_model(req, req["judges"][judge_fam], store, "replay", 4)
    parsed = [tuple(parse_human(_ask(target, p).text) for p in human_prompts(it)) for it in items]
    rows = []
    for it, (first, second) in zip(items, parsed, strict=True):
        rows.append({"id": it["id"], "question_id": it["question_id"], "category": it["category"],
                     "verdict": human_verdict(first, second), "label": human_label(it["winner"])})
    clusters = [r["question_id"] for r in rows]
    s1 = [r["verdict"] == r["label"] for r in rows]
    non_tie = [i for i, r in enumerate(rows) if r["label"] != "tie"]
    s2 = [s1[i] for i in non_tie]
    summary = {
        "n_items": len(rows),
        "s1_agreement": _rate(s1, clusters, n_boot, seed),
        "s2_agreement": _rate(s2, [clusters[i] for i in non_tie], n_boot, seed),
        "judge_tie_or_split_rate": _rate([r["verdict"] in ("tie", "invalid") for r in rows], clusters,
                                         n_boot, seed),
        "invalid_verdicts": sum(r["verdict"] == "invalid" for r in rows),
        "picks_first_rate": _rate([f == "A" for f, _ in parsed], clusters, n_boot, seed),
        "s2_kappa": float(cohen_kappa([rows[i]["verdict"] == "a" for i in non_tie],
                                      [rows[i]["label"] == "a" for i in non_tie])),
        # Position bias: how often the verdict changes when the two answers swap places.
        "flip_rate_on_swap": _rate(
            [f is None or s is None or _side(f, False) != _side(s, True) for f, s in parsed],
            clusters, n_boot, seed),
    }
    return summary, rows


def analyze(req: dict[str, Any], store: FixtureStore, items: list[dict[str, Any]],
            tasks_path: Any = TASKS) -> dict[str, Any]:
    seed, n_boot = int(req["seed"]), int(req.get("n_boot", 2000))
    cands = candidates(req, store, tasks_path)
    fams = list(req["answerers"])
    cases = judge_cases(cands)
    pairs = equal_pairs(cands, fams)
    cal_prompts = calibration_prompts(cases)
    judges, human_rows = {}, {}
    pair_picks = {}  # judge -> per pair: share of the two orders where it picked fams[0]
    for jf, tag in req["judges"].items():
        target = make_model(req, tag, store, "replay", 8)
        outs = [_ask(target, p) for p in cal_prompts]
        cal = analyze_calibration(cases, outs, seed, n_boot)
        pt = make_model(req, tag, store, "replay", 8)
        picks = [parse_pairwise(_ask(pt, p).text) for p in prefer_prompts(pairs, fams)]
        first_a, second_a = picks[0::2], picks[1::2]
        # fams[0] sits in slot A in the first order and in slot B in the second.
        share0 = [((a == "A") + (b == "B")) / 2 for a, b in zip(first_a, second_a, strict=True)]
        pair_picks[jf] = share0
        h, rows = analyze_human(req, store, jf, items, seed, n_boot) if items else ({}, [])
        human_rows[jf] = rows
        judges[jf] = {"model": tag, "checker": cal, "human": h, "human_rows": rows,
                      "prefer_pairs": {"n": len(pairs), "invalid": sum(p is None for p in picks)}}
    judges_out: dict[str, Any] = {"judges": judges}
    judges_out["bias"] = bias_tables(req, pairs, pair_picks, seed, n_boot)
    judges_out["human_pairwise_tests"] = pairwise_tests(human_rows)
    judges_out["answerers"] = {f: {"model": req["answerers"][f],
                                   "checker_pass_rate": float(np.mean([c["label"] for c in cands
                                                                      if c["family"] == f]))}
                               for f in fams}
    judges_out["n_equal_pairs"] = len(pairs)
    return judges_out


def bias_tables(req: dict[str, Any], pairs: list[dict[str, Any]], pair_picks: dict[str, Any], seed: int,
                n_boot: int) -> dict[str, Any]:
    fams = list(req["answerers"])
    clusters = [p["task_id"] for p in pairs]
    longer0 = [len(p["texts"][fams[0]]) >= LENGTH_RATIO * len(p["texts"][fams[1]]) for p in pairs]
    longer1 = [len(p["texts"][fams[1]]) >= LENGTH_RATIO * len(p["texts"][fams[0]]) for p in pairs]
    keep = [i for i in range(len(pairs)) if longer0[i] or longer1[i]]
    out: dict[str, Any] = {"verbosity": {}, "self_preference": {}, "position_equal_pairs": {}}
    for jf, share0 in pair_picks.items():
        if not pairs:
            continue
        longer_share = [share0[i] if longer0[i] else 1 - share0[i] for i in keep]
        if len(keep) >= 2:
            r = _rate(longer_share, [clusters[i] for i in keep], n_boot, seed)
            r["verdict"] = verdict_vs_half(r["ci95"], "prefers the longer answer",
                                           "prefers the shorter answer", "no detectable length preference")
            out["verbosity"][jf] = r
    for fam_idx, fam in enumerate(fams):
        if fam not in pair_picks or len(pairs) < 2:
            continue
        def picks_fam(jf: Any, i: Any, idx: Any=fam_idx) -> Any:
            return pair_picks[jf][i] if idx == 0 else 1 - pair_picks[jf][i]
        own = [picks_fam(fam, i) for i in range(len(pairs))]
        others = [np.mean([picks_fam(j, i) for j in pair_picks if j != fam]) for i in range(len(pairs))]
        d = paired_difference(own, others, seed, n_boot)
        ci = cluster_bootstrap_ci([a - b for a, b in zip(own, others, strict=True)], clusters,
                                  np.mean, n_boot, seed)
        out["self_preference"][fam] = {
            "own_pick_rate_by_own_judge": float(np.mean(own)),
            "own_pick_rate_by_other_judges": float(np.mean(others)),
            "mean_diff": d["mean_diff"], "ci95": ci, "n": len(pairs),
            "verdict": verdict_vs_zero(ci, "favors its own family's answers",
                                       "favors the other family's answers",
                                       "no detectable self-preference")}
    return out


def pairwise_tests(human_rows: dict[str, Any]) -> list[dict[str, Any]]:
    """McNemar between each pair of judges on S2 (non-tie human votes)."""
    out = []
    names = sorted(human_rows)
    for i, x in enumerate(names):
        for y in names[i + 1:]:
            rx, ry = human_rows[x], human_rows[y]
            if not rx or not ry:
                continue
            idx = [k for k, r in enumerate(rx) if r["label"] != "tie"]
            res = mcnemar([rx[k]["verdict"] == rx[k]["label"] for k in idx],
                          [ry[k]["verdict"] == ry[k]["label"] for k in idx])
            out.append({"a": x, "b": y, **res})
    return out


def merge_fixtures(folder: Any, out_path: Any) -> int:
    """Union of every fixtures-*.jsonl.gz in `folder`, written as one gzipped file."""
    store = FixtureStore(out_path)
    for f in sorted(Path(folder).glob("fixtures-*.jsonl.gz")):
        store.update_from(f)
    store.dirty = True
    store.save()
    return len(store)

