"""Inspect AI interop. `fixtures/inspect_log.json` is a real log written by inspect_ai 0.3.295 with its
mock model (events removed to keep it small). Three samples, one wrong answer."""

import json
from pathlib import Path

import pytest

from calibra_eval import inspect_io
from calibra_eval.cli import main
from calibra_eval.diff import diff_results
from calibra_eval.report import load_results, terminal_report

ROOT = Path(__file__).parent.parent
LOG = ROOT / "tests/fixtures/inspect_log.json"


def test_import_matches_inspect_accuracy():
    log = json.loads(LOG.read_text(encoding="utf-8"))
    res = inspect_io.import_log(LOG)
    target = res["targets"][0]
    accuracy = log["results"]["scores"][0]["metrics"]["accuracy"]["value"]
    assert res["kind"] == "eval" and res["n_cases"] == 3 and res["samples"] == 1
    assert target["model"] == "mockllm/model"
    assert target["pass_rate"]["value"] == pytest.approx(accuracy)
    assert {c["id"]: c[target["name"]] for c in res["cases"]} == {"add-1": "1/1", "mul-1": "0/1",
                                                                  "sub-1": "1/1"}
    assert target["cost"]["tokens_per_task"] == pytest.approx(50 / 3)  # from the log's token counts
    assert res["unscored"] == 0


def test_imported_logs_work_with_report_and_diff(tmp_path):
    out = tmp_path / "a.json"
    assert main(["import-inspect", str(LOG), "--out", str(out)]) == 0
    res = load_results(tmp_path)
    assert "mockllm/model" in terminal_report(res)
    d = diff_results(res[0], res[0])
    assert d["comparisons"][0]["diff"] == 0.0


def test_unscored_samples_count_as_failures(tmp_path):
    log = json.loads(LOG.read_text(encoding="utf-8"))
    log["samples"][0]["scores"] = None
    log["samples"][0]["error"] = {"message": "boom", "traceback": "", "traceback_ansi": ""}
    p = tmp_path / "log.json"
    p.write_text(json.dumps(log))
    res = inspect_io.import_log(p)
    assert res["unscored"] == 1 and res["targets"][0]["pass_rate"]["value"] == pytest.approx(1 / 3)


@pytest.mark.parametrize("value,passed", [("C", True), ("I", False), ("P", False), ("N", False),
                                          (1, True), (0.0, False), (0.5, False), (True, True),
                                          ("yes", True), ("no", False)])
def test_score_values(value, passed):
    assert inspect_io.passed(value) is passed


def test_unknown_score_values_are_refused():
    with pytest.raises(ValueError, match="score value"):
        inspect_io.passed({"a": 1})
    with pytest.raises(ValueError, match="score value"):
        inspect_io.passed("excellent")


def test_binary_eval_logs_are_refused_with_the_fix(tmp_path, capsys):
    p = tmp_path / "x.eval"
    p.write_bytes(b"PK\x03\x04")
    assert main(["import-inspect", str(p), "--out", str(tmp_path / "o.json")]) == 2
    assert "inspect log convert" in capsys.readouterr().err


def _round_trip(result_path, tmp_path, *extra):
    out = tmp_path / "export.json"
    assert main(["export-inspect", str(result_path), "--out", str(out), *extra]) == 0
    return out, json.loads(out.read_text(encoding="utf-8"))


def test_export_judge_checker_cases(tmp_path):
    source = ROOT / "results/real/judge_qwen2.5-3b.json"
    res = json.loads(source.read_text())
    out, log = _round_trip(source, tmp_path)
    assert log["version"] == 2 and log["status"] == "success"
    assert log["eval"]["model"] == "ollama/qwen2.5:3b"
    assert len(log["samples"]) == res["n_cases"]
    right = sum(v["judge"] == v["truth"] for v in res["verdicts"])
    share = pytest.approx(right / res["n_cases"])
    assert log["results"]["scores"][0]["metrics"]["accuracy"]["value"] == share
    assert inspect_io.import_log(out)["targets"][0]["pass_rate"]["value"] == share


def test_export_human_votes(tmp_path):
    source = ROOT / "results/real/judge_qwen2.5-3b.json"
    res = json.loads(source.read_text())
    _, log = _round_trip(source, tmp_path, "--set", "human")
    assert len(log["samples"]) == res["human_agreement"]["n_votes"]
    assert log["results"]["scores"][0]["metrics"]["accuracy"]["value"] == pytest.approx(
        res["human_agreement"]["agreement_with_ties"]["value"], abs=1e-6)


def test_export_eval_result_keeps_pass_counts(tmp_path):
    source = ROOT / "results/code_tasks.json"
    res = json.loads(source.read_text())
    out, log = _round_trip(source, tmp_path, "--target", "weak")
    assert len(log["samples"]) == res["n_cases"] * res["samples"] and log["eval"]["config"]["epochs"] == 5
    back = inspect_io.import_log(out)
    assert back["targets"][0]["pass_rate"]["value"] == pytest.approx(res["targets"][1]["pass_rate"]["value"])


def _write_log(tmp_path, name, **changes):
    log = json.loads(LOG.read_text(encoding="utf-8"))
    log.update(changes.pop("top", {}))
    log["eval"].update(changes)
    p = tmp_path / name
    p.write_text(json.dumps(log))
    return p


@pytest.mark.parametrize("top", [{"status": "error"}, {"status": "cancelled"}])
def test_an_unfinished_log_is_refused(tmp_path, top):
    """Broken case: a run that stopped after one sample imported as a perfect pass rate."""
    with pytest.raises(ValueError, match="did not finish"):
        inspect_io.import_log(_write_log(tmp_path, "x.json", top=top))


def test_a_log_with_missing_samples_is_refused(tmp_path):
    log = json.loads(LOG.read_text(encoding="utf-8"))
    log["samples"] = log["samples"][:1]
    (tmp_path / "x.json").write_text(json.dumps(log))
    with pytest.raises(ValueError, match="1 of 3 samples"):
        inspect_io.import_log(tmp_path / "x.json")


def test_two_models_on_the_same_task_can_be_compared(tmp_path):
    """Broken case: the target was named after the model, so diff found nothing in common."""
    a = inspect_io.import_log(LOG)
    b = inspect_io.import_log(_write_log(tmp_path, "b.json", model="mockllm/other"))
    d = diff_results(a, b)
    assert d["comparisons"][0]["n_cases"] == 3
    assert "mockllm/model" in d["a"] and "mockllm/other" in d["b"]


def test_export_does_not_invent_a_provider():
    res = json.loads((ROOT / "results/real/judge_qwen2.5-3b.json").read_text())
    res["judge"] = {"model": "llama-3.1-8b-instant", "kind": "real", "name": "g", "info": None}
    assert inspect_io.export_log(res)["eval"]["model"] == "llama-3.1-8b-instant"


def test_import_says_how_many_samples_were_unscored(tmp_path, capsys):
    log = json.loads(LOG.read_text(encoding="utf-8"))
    log["samples"][0]["scores"] = None
    (tmp_path / "x.json").write_text(json.dumps(log))
    assert main(["import-inspect", str(tmp_path / "x.json"), "--out", str(tmp_path / "o.json")]) == 0
    assert "1 unscored sample counted as a failure" in capsys.readouterr().out
