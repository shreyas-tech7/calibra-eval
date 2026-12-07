import json
from pathlib import Path

import pytest

from calibra_eval.cli import main
from calibra_eval.diff import cluster_rate_diff, diff_results, paired_accuracy, render

ROOT = Path(__file__).resolve().parent.parent


def judge(name, verdicts, votes=None):
    r = {"kind": "judge", "suite": name, "judge": {"model": name},
         "verdicts": [{"id": i, "task_type": t, "truth": "correct", "judge": j}
                      for i, t, j in verdicts]}
    if votes is not None:
        r["human_agreement"] = {"votes": [{"id": i, "question_id": q, "human": "A", "judge": j}
                                          for i, q, j in votes]}
    return r


def test_paired_accuracy_counts_and_mcnemar():
    a = [True] * 8 + [False] * 2
    b = [True] * 5 + [False] * 5
    r = paired_accuracy(a, b, ["x"] * 5 + ["y"] * 5, "stratified", n_boot=500)
    assert r["a"] == 0.8 and r["b"] == 0.5 and r["diff"] == pytest.approx(0.3)
    assert r["mcnemar"] == {"a_only": 3, "b_only": 0, "p_value": 0.25}
    assert r["ci95"][0] <= 0.3 <= r["ci95"][1]


def test_paired_accuracy_rejects_bad_input():
    with pytest.raises(ValueError):
        paired_accuracy([True], [True, False], ["x"], "cluster")
    with pytest.raises(ValueError):
        paired_accuracy([True], [True], ["x"], "naive")


def test_cluster_rate_diff_uses_cases_as_clusters():
    r = cluster_rate_diff([(5, 5), (0, 5)], [(5, 5), (0, 5)], n_boot=200)
    assert r["diff"] == 0 and r["ci95"] == [0.0, 0.0] and r["mcnemar"] is None
    one = cluster_rate_diff([(1, 1), (0, 1), (1, 1)], [(0, 1), (0, 1), (1, 1)], n_boot=200)
    assert one["mcnemar"] == {"a_only": 1, "b_only": 0, "p_value": 1.0}


def test_judges_pair_by_case_and_by_vote():
    a = judge("ja", [("c1", "math", "correct"), ("c2", "code", "correct"), ("c3", "code", "wrong")],
              [("v1", 1, "A"), ("v2", 1, "A"), ("v3", 2, "B")])
    b = judge("jb", [("c1", "math", "wrong"), ("c2", "code", "correct"), ("c9", "code", "correct")],
              [("v1", 1, "B"), ("v2", 1, "A"), ("v3", 2, "B")])
    d = diff_results(a, b, n_boot=200)
    checker, human = d["comparisons"]
    assert checker["n"] == 2 and checker["a"] == 1.0 and checker["b"] == 0.5
    assert checker["bootstrap"] == "stratified" and set(checker["by_task_type"]) == {"code", "math"}
    assert human["n"] == 3 and human["bootstrap"] == "cluster"
    assert human["mcnemar"]["a_only"] == 1
    assert "verdict" in render(d)


def test_kind_mismatch_and_no_overlap_are_errors():
    with pytest.raises(ValueError, match="cannot compare"):
        diff_results({"kind": "judge"}, {"kind": "eval"})
    with pytest.raises(ValueError, match="no items"):
        diff_results(judge("a", [("x", "t", "correct")]), judge("b", [("y", "t", "correct")]))


def test_eval_one_file_compares_its_two_targets():
    r = json.loads((ROOT / "results/code_tasks.json").read_text())
    d = diff_results(r, r, n_boot=200)
    assert [c["compare"] for c in d["comparisons"]] == ["strong vs weak"]
    two = diff_results(r, json.loads((ROOT / "results/seed2/code_tasks.json").read_text()), n_boot=200)
    assert [c["compare"] for c in two["comparisons"]] == ["strong vs strong", "weak vs weak"]
    with pytest.raises(ValueError, match="not found"):
        diff_results(r, r, "strong", "nope", n_boot=200)


def test_two_files_of_one_suite_are_compared_target_by_target():
    """Broken case: a copy of the same file was read as one run and gave 'strong vs weak: a is better'."""
    r = json.loads((ROOT / "results/code_tasks.json").read_text())
    d = diff_results(r, json.loads(json.dumps(r)), n_boot=200)
    assert [c["compare"] for c in d["comparisons"]] == ["strong vs strong", "weak vs weak"]
    assert all(c["diff"] == 0 for c in d["comparisons"])


def test_cli_diff_text_and_json(capsys):
    assert main(["diff", str(ROOT / "results/code_tasks.json"), "--n-boot", "200"]) == 0
    assert "strong vs weak" in capsys.readouterr().out
    assert main(["diff", str(ROOT / "results/judge_calibration.json"),
                 str(ROOT / "results/seed2/judge_calibration.json"), "--json", "--n-boot", "200"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["comparisons"][0]["compare"] == "checker labels"
    assert main(["diff", str(ROOT / "results/code_tasks.json"),
                 str(ROOT / "results/judge_calibration.json")]) == 2
