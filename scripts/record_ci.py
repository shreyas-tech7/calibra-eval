"""Helpers for .github/workflows/record.yml.

  plan examples/real/record_request.json           write the job matrix to $GITHUB_OUTPUT
  model-info <out.json> <model>...    write digest and Ollama version of each pulled model
  status <out.json> <name> <status> <log>   write a job status file with the log tail on failure
  collect <artifacts dir> <run_id>    merge every artifact into results/record/ and data/
"""

import json
import os
import re
import shutil
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from calibra_eval.fixtures import FixtureStore  # noqa: E402

OLLAMA = "http://127.0.0.1:11434"


def slug(model: str) -> str:
    return model.replace(":", "-").replace("/", "-")


def plan(request_path: str, results_root: Path = ROOT) -> dict:
    req = json.loads(Path(request_path).read_text(encoding="utf-8"))
    run_id = str(req["run_id"])
    if not re.fullmatch(r"[\w.-]+", run_id):
        raise SystemExit(f"run_id {run_id!r} may hold only letters, digits, '.', '_' and '-'")
    if (results_root / "results/record" / run_id / "status.json").exists():
        # Editing the request with an old run_id would record again and overwrite committed results.
        raise SystemExit(f"run {run_id} is already recorded; set a new run_id to start a new run")
    shards = int(req.get("shards", 1))
    for m in req["judges"]:
        if not (ROOT / f"examples/real/judge_{slug(m)}.toml").exists():
            raise SystemExit(f"no suite examples/real/judge_{slug(m)}.toml for judge {m}")
    matrix = {"include": [{"model": m, "slug": slug(m), "shard": i, "shards": shards}
                          for m in req["judges"] for i in range(shards)]}
    out = {"run_id": run_id, "matrix": json.dumps(matrix),
           "answer_models": " ".join(req["answer_models"]),
           "hf_revision": str(req.get("hf_revision", "main")),
           "sample_size": str(req.get("sample_size", 300))}
    gh = os.environ.get("GITHUB_OUTPUT")
    if gh:
        with open(gh, "a", encoding="utf-8") as f:
            for k, v in out.items():
                f.write(f"{k}={v}\n")
    return out


def _get_json(path: str) -> dict:
    with urllib.request.urlopen(OLLAMA + path, timeout=30) as resp:  # noqa: S310 (local server)
        return json.loads(resp.read())


def model_info(out_path: str, models: list[str]) -> dict:
    tags = {m["name"]: m for m in _get_json("/api/tags")["models"]}
    version = _get_json("/api/version")["version"]
    info = {}
    for m in models:
        t = tags.get(m) or tags.get(m + ":latest") or {}
        info[m] = {"digest": t.get("digest"), "ollama_version": version,
                   "quantization": (t.get("details") or {}).get("quantization_level"),
                   "parameter_size": (t.get("details") or {}).get("parameter_size"),
                   "num_ctx": int(os.environ.get("OLLAMA_CONTEXT_LENGTH", "0")) or None}
    Path(out_path).write_text(json.dumps(info, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return info


def status(out_path: str, name: str, state: str, log_path: str) -> None:
    log = Path(log_path)
    tail = log.read_text(errors="replace").splitlines()[-50:] if log.exists() else []
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(json.dumps({"job": name, "status": state,
                                          "log_tail": [] if state == "success" else tail},
                                         indent=2) + "\n", encoding="utf-8")


def collect(artifacts: str, run_id: str, root: Path = ROOT) -> dict:
    """Union every fixture file by name, merge model info and job status, copy the human sample."""
    art = Path(artifacts)
    record = root / "results/record"
    record.mkdir(parents=True, exist_ok=True)
    merged: dict[str, FixtureStore] = {}
    for f in sorted(art.glob("*/**/*.jsonl.gz")):
        store = merged.setdefault(f.name, FixtureStore(record / f.name))
        for item in FixtureStore(f)._items.values():
            store.put(item["request"], item["response"])
    for store in merged.values():
        store.save()
    models_path = record / "models.json"
    models = json.loads(models_path.read_text(encoding="utf-8")) if models_path.exists() else {}
    for f in sorted(art.glob("*/**/models-*.json")):
        models.update(json.loads(f.read_text(encoding="utf-8")))
    models_path.write_text(json.dumps(models, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    jobs = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(art.glob("*/**/status-*.json"))]
    run_dir = record / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    summary = {"run_id": run_id, "jobs": jobs,
               "failed": [j["job"] for j in jobs if j["status"] != "success"],
               "fixture_files": {k: len(v._items) for k, v in sorted(merged.items())}}
    (run_dir / "status.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    for sample in art.glob("*/**/mt_bench_human/sample.jsonl"):
        dest = root / "data/mt_bench_human"
        dest.mkdir(parents=True, exist_ok=True)
        for name in ("sample.jsonl", "meta.json"):
            if (sample.parent / name).exists():
                shutil.copyfile(sample.parent / name, dest / name)
        break
    return summary


def main(argv: list[str]) -> int:
    cmd, rest = argv[0], argv[1:]
    if cmd == "plan":
        print(json.dumps(plan(rest[0]), indent=2))
    elif cmd == "model-info":
        print(json.dumps(model_info(rest[0], rest[1:]), indent=2))
    elif cmd == "status":
        status(*rest)
    elif cmd == "collect":
        summary = collect(rest[0], rest[1])
        print(json.dumps(summary, indent=2))
        return 1 if summary["failed"] else 0
    else:
        raise SystemExit(f"unknown command {cmd}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
