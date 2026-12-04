"""Download the public MT-Bench human judgments and write the stratified sample.

Runs on a GitHub Actions runner (Hugging Face is not reachable from the build VM).
Needs: pip install huggingface_hub pyarrow
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from calibra_eval.audit import build_human_sample  # noqa: E402

REPO = "lmsys/mt_bench_human_judgments"
FILE = "data/human-00000-of-00001-25f4910818759289.parquet"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--revision", default="main", help="commit hash, or main to resolve it now")
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default="data/human_pairs.jsonl")
    a = ap.parse_args()

    import pyarrow.parquet as pq
    from huggingface_hub import HfApi, hf_hub_download

    sha = HfApi().dataset_info(REPO, revision=a.revision).sha
    path = hf_hub_download(REPO, FILE, repo_type="dataset", revision=sha)
    rows = pq.read_table(path).to_pylist()
    sample = build_human_sample(rows, a.n, a.seed)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in sample), encoding="utf-8")
    meta = {"dataset": REPO, "revision": sha, "license": "cc-by-4.0", "rows_total": len(rows),
            "n_sample": len(sample), "seed": a.seed, "file": FILE}
    out.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n")
    print(json.dumps(meta))


if __name__ == "__main__":
    main()
