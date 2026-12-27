import importlib.util
import json
import tomllib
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
    assert {m["slug"] for m in matrix} == {rc.slug(j) for j in req["judges"]}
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
    merged = FixtureStore(tmp_path / "results/record/judge_x.jsonl.gz")
    assert merged.get({"seed": 0}) == {"text": "0"} and merged.get({"seed": 1}) == {"text": "1"}
    assert json.loads((tmp_path / "results/record/models.json").read_text())["x:1b"]["digest"] == "sha256:ab"
    assert (tmp_path / "results/record/run-1/status.json").exists()
    assert (tmp_path / "data/mt_bench_human/sample.jsonl").exists()


def test_plan_refuses_a_run_id_that_is_already_recorded(monkeypatch, tmp_path):
    """Committed results/record/v2-1/status.json: pushing its request again must not overwrite it."""
    monkeypatch.delenv("GITHUB_OUTPUT", raising=False)
    req = json.loads((ROOT / "examples/real/record_request.json").read_text())
    req["run_id"] = "v2-1"
    p = tmp_path / "r.json"
    p.write_text(json.dumps(req))
    with pytest.raises(SystemExit, match="already recorded"):
        rc.plan(str(p))


def test_plan_checks_run_id(monkeypatch, tmp_path):
    monkeypatch.delenv("GITHUB_OUTPUT", raising=False)
    req = json.loads((ROOT / "examples/real/record_request.json").read_text())
    req["run_id"] = "../x"
    p = tmp_path / "r.json"
    p.write_text(json.dumps(req))
    with pytest.raises(SystemExit, match="run_id"):
        rc.plan(str(p), results_root=tmp_path)


def test_request_follows_the_record_plan():
    """Three or four judges, two families or more, about 400 votes, and a pinned dataset revision."""
    req = json.loads((ROOT / "examples/real/record_request.json").read_text())
    assert req["run_id"] == "v2-2"
    assert {"qwen2.5:3b", "qwen2.5:7b", "llama3.2:3b", "gemma3:4b"} == set(req["judges"])
    assert req["sample_size"] == 400
    pinned = json.loads((ROOT / "data/mt_bench_human/meta.json").read_text())["revision"]
    assert req["hf_revision"] == pinned


def test_workflow_records_every_answer_suite_the_judges_grade():
    """A judge job replays the answer suites, so the answers job must have recorded each of them."""
    workflow = (ROOT / ".github/workflows/record.yml").read_text()
    req = json.loads((ROOT / "examples/real/record_request.json").read_text())
    for judge in req["judges"]:
        cfg = tomllib.loads((ROOT / f"examples/real/judge_{rc.slug(judge)}.toml").read_text())
        assert cfg["judge"]["model"] == judge
        assert cfg["tricky"] == "tricky_pairs.jsonl"
        assert "math_hard.toml" in cfg["self_preference"]
        for suite in cfg["self_preference"]:
            assert f"examples/real/{suite}" in workflow, suite
