import importlib.util
import json
from pathlib import Path

import pytest

from calibra_eval.fixtures import FixtureStore

ROOT = Path(__file__).parent.parent
spec = importlib.util.spec_from_file_location("record_ci", ROOT / "scripts/record_ci.py")
rc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)


def test_plan_lists_every_judge_and_shard(monkeypatch, tmp_path):
    monkeypatch.delenv("GITHUB_OUTPUT", raising=False)
    out = rc.plan(str(ROOT / "examples/real/record_request.json"), results_root=tmp_path)
    req = json.loads((ROOT / "examples/real/record_request.json").read_text())
    matrix = json.loads(out["matrix"])["include"]
    assert len(matrix) == len(req["judges"]) * req["shards"]
    assert {m["slug"] for m in matrix} == {"qwen2.5-3b", "llama3.2-3b", "gemma3-4b"}
    assert len({m["model"].split(":")[0].rstrip("0123456789.") for m in matrix}) >= 2  # two families or more


def test_collect_unions_shards_and_files_status(tmp_path):
    art = tmp_path / "artifacts"
    for i in range(2):
        d = art / f"judge-x-{i}" / "results/record"
        d.mkdir(parents=True)
        s = FixtureStore(d / "judge_x.jsonl.gz")
        s.put({"seed": i}, {"text": str(i)})
        s.save()
        (d / f"models-x-{i}.json").write_text(json.dumps({"x:1b": {"digest": "sha256:ab"}}))
        rc.status(str(art / f"judge-x-{i}" / f"status-{i}.json"), f"judge-x-{i}",
                  "success" if i == 0 else "failure", str(tmp_path / "missing.log"))
    prep = art / "prep" / "mt_bench_human"
    prep.mkdir(parents=True)
    (prep / "sample.jsonl").write_text("{}\n")
    (prep / "meta.json").write_text("{}\n")
    summary = rc.collect(str(art), "run-1", root=tmp_path)
    assert summary["fixture_files"] == {"judge_x.jsonl.gz": 2}
    assert summary["failed"] == ["judge-x-1"]
    assert len(FixtureStore(tmp_path / "results/record/judge_x.jsonl.gz")) == 2
    assert json.loads((tmp_path / "results/record/models.json").read_text())["x:1b"]["digest"] == "sha256:ab"
    assert (tmp_path / "results/record/run-1/status.json").exists()
    assert (tmp_path / "data/mt_bench_human/sample.jsonl").exists()


def test_plan_refuses_a_run_id_that_is_already_recorded(monkeypatch):
    """Committed results/record/v2-1/status.json: pushing the request again must not overwrite it."""
    monkeypatch.delenv("GITHUB_OUTPUT", raising=False)
    with pytest.raises(SystemExit, match="already recorded"):
        rc.plan(str(ROOT / "examples/real/record_request.json"))


def test_plan_checks_run_id(monkeypatch, tmp_path):
    monkeypatch.delenv("GITHUB_OUTPUT", raising=False)
    req = json.loads((ROOT / "examples/real/record_request.json").read_text())
    req["run_id"] = "../x"
    p = tmp_path / "r.json"
    p.write_text(json.dumps(req))
    with pytest.raises(SystemExit, match="run_id"):
        rc.plan(str(p), results_root=tmp_path)
