"""Inspect AI interop, with no Inspect dependency.

Import reads an Inspect `.json` eval log and turns it into a calibra result file, so `calibra report`
and `calibra diff` work on it. Export writes a calibra result as an Inspect `.json` log that
`inspect view` and `read_eval_log` can open. The field names follow the log format of inspect_ai
0.3 (log version 2). `scripts/check_inspect_format.py` checks both directions against the library.
"""

import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from .canon import canonical_json, sha256_hex
from .cost import summarize_calls
from .stats import pass_at_k_summary, proportion_summary

TARGET = "model"  # one name for every imported log, so two models on one task pair up in `diff`
PASS_STRINGS = {"C": True, "I": False, "P": False, "N": False, "yes": True, "no": False,
                "true": True, "false": False}
SCORER = "calibra"


def passed(value: Any) -> bool:
    """One Inspect score value as pass or fail. Partial and no answer are failures. Numbers pass only
    at 1 or more."""
    if isinstance(value, (bool, int, float)):
        return bool(value >= 1)
    if isinstance(value, str) and value in PASS_STRINGS:
        return PASS_STRINGS[value]
    raise ValueError(f"cannot read the score value {value!r} as pass or fail")


def _read_log(path: Path) -> dict[str, Any]:
    raw = path.read_bytes()
    if path.suffix == ".eval" or raw.startswith(b"PK"):
        raise ValueError(f"{path.name} is a binary .eval log. Convert it first: "
                         f"inspect log convert {path.name} --to json --output-dir json-logs")
    log = json.loads(raw)
    if not isinstance(log, dict) or "eval" not in log or not log.get("samples"):
        raise ValueError(f"{path.name} is not an Inspect eval log with samples")
    if log.get("status", "success") != "success":
        raise ValueError(f"{path.name} did not finish (status {log['status']}). Its pass rate would only "
                         "cover the samples that ran")
    total = (log.get("results") or {}).get("total_samples")
    if total and len(log["samples"]) < total:
        raise ValueError(f"{path.name} holds {len(log['samples'])} of {total} samples")
    return log


def _scorer_name(log: dict[str, Any], scorer: str | None) -> str:
    headline = ((log.get("results") or {}).get("headline") or {}).get("score")
    names = sorted({n for s in log["samples"] for n in (s.get("scores") or {})})
    name = scorer or (headline if headline in names else (names[0] if names else None))
    if name not in names:
        raise ValueError(f"no scorer {name!r} in the log. It has: {', '.join(names) or 'none'}")
    return str(name)


def import_log(path: str | Path, scorer: str | None = None, seed: int = 1,
               n_boot: int = 2000) -> dict[str, Any]:
    path = Path(path)
    log = _read_log(path)
    spec = log["eval"]
    model = str(spec.get("model", "unknown"))
    name = _scorer_name(log, scorer)
    hits: dict[str, int] = defaultdict(int)
    totals: dict[str, int] = defaultdict(int)
    calls = []
    unscored = 0
    for s in log["samples"]:
        case = str(s["id"])
        totals[case] += 1
        score = (s.get("scores") or {}).get(name)
        if score is None:  # an errored or unscored sample counts against the model
            unscored += 1
        else:
            hits[case] += int(passed(score["value"]))
        usage = list((s.get("model_usage") or {}).values())
        calls.append({"prompt_tokens": sum(u.get("input_tokens", 0) for u in usage),
                      "completion_tokens": sum(u.get("output_tokens", 0) for u in usage),
                      "latency_ms": 1000 * float(s.get("total_time") or 0.0), "tokens_exact": bool(usage)})
    cases = sorted(totals)
    per_q = [hits[c] / totals[c] for c in cases]
    counts = [(totals[c], hits[c]) for c in cases]
    return {
        "suite": str(spec.get("task", path.stem)),
        "kind": "eval",
        "description": f"Imported from an Inspect AI log, scorer {name}.",
        "mode": "imported",
        "seed": seed,
        "samples": max(totals.values()),
        "n_cases": len(cases),
        "recorded_on": [str(spec["created"])[:10]] if spec.get("created") else [],
        "unscored": unscored,
        "targets": [{
            "name": TARGET,
            "model": model,
            "model_kind": "imported",
            "model_info": None,
            "pass_rate": proportion_summary(per_q, seed, n_boot),
            "pass_at_k": [pass_at_k_summary(counts, 1, seed, n_boot)],
            "cost": summarize_calls(calls, model, len(calls), None),
        }],
        "paired": None,
        "cases": [{"id": c, TARGET: f"{hits[c]}/{totals[c]}"} for c in cases],
    }


def _sample(case: str, epoch: int, ok: bool, answer: str, target: str,
            metadata: dict[str, Any]) -> dict[str, Any]:
    return {"id": case, "epoch": epoch, "input": f"calibra case {case}", "target": target, "messages": [],
            "scores": {SCORER: {"value": "C" if ok else "I", "answer": answer}}, "metadata": metadata}


def _judge_samples(result: dict[str, Any], which: str) -> list[dict[str, Any]]:
    if which == "checker":
        return [_sample(v["id"], 1, v["judge"] == v["truth"], v["judge"], v["truth"],
                        {"task_type": v["task_type"]}) for v in result["verdicts"]]
    human = result.get("human_agreement")
    if not human:
        raise ValueError("this judge result has no human votes")
    return [_sample(v["id"], 1, v["judge"] == v["human"], v["judge"], v["human"],
                    {"category": v["category"], "question_id": v["question_id"]}) for v in human["votes"]]


def _eval_samples(result: dict[str, Any], target: str) -> list[dict[str, Any]]:
    out = []
    for row in result["cases"]:
        hits, total = (int(x) for x in row[target].split("/"))
        # A result file keeps pass counts per case, not the order of the epochs.
        out += [_sample(row["id"], e + 1, e < hits, "", "pass", {"epoch_order": "not recorded"})
                for e in range(total)]
    return out


def export_log(result: dict[str, Any], which: str = "checker", target: str | None = None) -> dict[str, Any]:
    """A calibra result as an Inspect log. For a judge, a sample is "correct" when the judge agreed with
    the checker (`which="checker"`) or the human vote (`which="human"`). For an eval result, one target
    per log, one epoch per sample."""
    if result.get("kind") == "judge":
        model = result["judge"]["model"]
        if (result["judge"].get("info") or {}).get("ollama_version") and "/" not in model:
            model = f"ollama/{model}"
        task = f"{result['suite']}_{which}"
        samples = _judge_samples(result, which)
    elif result.get("kind") == "eval":
        names = {t["name"]: t for t in result["targets"]}
        name = target or next(iter(names))
        if name not in names:
            raise ValueError(f"no target {name!r}. The result has: {', '.join(names)}")
        model, task = names[name]["model"], f"{result['suite']}_{name}"
        samples = _eval_samples(result, name)
    else:
        raise ValueError("only eval and judge results can be exported")
    ids = list(dict.fromkeys(s["id"] for s in samples))
    accuracy = sum(s["scores"][SCORER]["value"] == "C" for s in samples) / len(samples)
    key = sha256_hex(canonical_json({"task": task, "samples": samples}))[:22]
    created = (result.get("recorded_on") or ["1970-01-01"])[0] + "T00:00:00+00:00"
    return {
        "version": 2,
        "status": "success",
        "eval": {"eval_id": key, "run_id": key, "task_id": key, "created": created, "task": task,
                 "model": model, "dataset": {"name": result["suite"], "samples": len(ids), "sample_ids": ids},
                 "config": {"epochs": max(s["epoch"] for s in samples)},
                 "metadata": {"exported_by": "calibra-eval", "seed": result.get("seed")}},
        "results": {"total_samples": len(samples), "completed_samples": len(samples),
                    "scores": [{"name": SCORER, "scorer": SCORER,
                                "metrics": {"accuracy": {"name": "accuracy", "value": accuracy}}}]},
        "samples": samples,
    }
