"""Download MT-Bench human judgments at a pinned revision and write a seeded, stratified sample.

Runs in the record workflow (the cloud VM cannot reach huggingface.co). Needs pyarrow, which the
workflow installs in a throwaway venv. It is not a dependency of calibra-eval.

  python scripts/prepare_mt_bench.py --revision <sha or main> --out data/mt_bench_human
"""

import argparse
import json
import random
import urllib.request
from pathlib import Path

DATASET = "lmsys/mt_bench_human_judgments"
API = "https://huggingface.co/api/datasets/" + DATASET
# MT-Bench question ids 81 to 160, ten per category, in this order.
CATEGORIES = ["writing", "roleplay", "reasoning", "math", "coding", "extraction", "stem", "humanities"]


def category(question_id: int) -> str:
    if not 81 <= question_id <= 160:
        raise ValueError(f"question id {question_id} is not an MT-Bench id (81 to 160)")
    return CATEGORIES[(question_id - 81) // 10]


def _turn1(conv) -> tuple[str, str]:
    return conv[0]["content"], conv[1]["content"]


def build_sample(human_rows, gpt4_rows, n: int = 300, seed: int = 1, max_chars: int = 24000):
    """Turn-1 votes only, stratified by category with equal quotas. Returns (sample, stats)."""
    gpt4 = {}
    for g in gpt4_rows:
        if int(g["turn"]) != 1:
            continue
        key = (int(g["question_id"]), g["model_a"], g["model_b"])
        gpt4.setdefault(key, g["winner"])
        swap = {"model_a": "model_b", "model_b": "model_a"}.get(g["winner"], g["winner"])
        gpt4.setdefault((key[0], key[2], key[1]), swap)
    votes, too_long = {c: [] for c in CATEGORIES}, 0
    turn1 = [r for r in human_rows if int(r["turn"]) == 1]
    for i, r in enumerate(turn1):
        qid = int(r["question_id"])
        q, a = _turn1(r["conversation_a"])
        _, b = _turn1(r["conversation_b"])
        if len(q) + len(a) + len(b) > max_chars:
            too_long += 1
            continue
        winner = r["winner"] if r["winner"] in ("model_a", "model_b") else "tie"
        g = gpt4.get((qid, r["model_a"], r["model_b"]))
        votes[category(qid)].append({
            "id": f"q{qid}-{r['model_a']}-{r['model_b']}-{i}", "question_id": qid,
            "category": category(qid), "model_a": r["model_a"], "model_b": r["model_b"],
            "winner": winner, "question": q, "answer_a": a, "answer_b": b,
            "gpt4_pair": None if g is None else (g if g in ("model_a", "model_b") else "tie"),
        })
    rng = random.Random(seed)  # noqa: S311 (sampling, not secrets)
    sample = []
    for k, cat in enumerate(CATEGORIES):
        quota = n // len(CATEGORIES) + (1 if k < n % len(CATEGORIES) else 0)
        pool = sorted(votes[cat], key=lambda v: v["id"])
        sample += rng.sample(pool, min(quota, len(pool)))
    stats = {"human_rows": len(human_rows), "turn1_votes": len(turn1), "too_long_dropped": too_long,
             "sample_size": len(sample), "seed": seed, "max_chars": max_chars}
    return sample, stats


def _get(url: str) -> bytes:
    if not url.startswith("https://huggingface.co/"):
        raise ValueError(url)
    with urllib.request.urlopen(url, timeout=120) as resp:  # noqa: S310 (fixed https host)
        return resp.read()


def main() -> None:
    import io

    import pyarrow.parquet as pq

    ap = argparse.ArgumentParser()
    ap.add_argument("--revision", default="main")
    ap.add_argument("--out", default="data/mt_bench_human")
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    info = json.loads(_get(f"{API}/revision/{args.revision}"))
    sha = info["sha"]
    files = [s["rfilename"] for s in info["siblings"] if s["rfilename"].endswith(".parquet")]

    def rows(split: str):
        out = []
        for f in sorted(x for x in files if Path(x).name.startswith(split)):
            data = _get(f"https://huggingface.co/datasets/{DATASET}/resolve/{sha}/{f}")
            out += pq.read_table(io.BytesIO(data)).to_pylist()
        return out

    sample, stats = build_sample(rows("human"), rows("gpt4_pair"), args.n, args.seed)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "sample.jsonl").write_text("".join(json.dumps(v, sort_keys=True, ensure_ascii=False) + "\n"
                                              for v in sample), encoding="utf-8")
    meta = {"dataset": DATASET, "revision": sha, "files": sorted(files),
            "license": (info.get("cardData") or {}).get("license"), **stats,
            "url": f"https://huggingface.co/datasets/{DATASET}/tree/{sha}"}
    (out / "meta.json").write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
