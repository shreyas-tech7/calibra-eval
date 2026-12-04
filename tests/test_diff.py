"""calibra diff, the stratified and cluster bootstrap, and McNemar."""

from pathlib import Path

import numpy as np
import pytest

from calibra_eval.cli import main
from calibra_eval.diff import diff_files, diff_scores, load_scores
from calibra_eval.stats import cluster_bootstrap_ci, mcnemar, stratified_bootstrap_ci

ROOT = Path(__file__).resolve().parent.parent


def test_diff_against_a_hand_computed_case():
    a = {"q1": (5, 5), "q2": (0, 5), "q3": (5, 5), "q4": (5, 5)}
    b = {"q1": (5, 5), "q2": (5, 5), "q3": (0, 5), "q4": (5, 5)}
    r = diff_scores(a, b, n_boot=200)
    assert r["n_questions"] == 4 and r["mean_diff"] == 0.0
    assert r["mcnemar_majority"] == {"only_a": 1, "only_b": 1, "p_value": 1.0}


def test_diff_only_uses_shared_questions():
    r = diff_scores({"a-1": (1, 1), "a-2": (1, 1)}, {"a-2": (0, 1), "a-3": (0, 1)}, n_boot=50)
    assert (r["n_questions"], r["only_in_a"], r["only_in_b"], r["mean_diff"]) == (1, 1, 1, 1.0)


def test_diff_refuses_disjoint_files():
    with pytest.raises(ValueError, match="share no question"):
        diff_scores({"a": (1, 1)}, {"b": (1, 1)})


def test_diff_files_and_cli(capsys):
    f = ROOT / "results" / "code_tasks.json"
    r = diff_files(f, f, "strong", "weak", n_boot=200)
    assert r["mean_diff"] == pytest.approx(0.325)
    assert main(["diff", str(f), str(f), "--a-target", "strong", "--b-target", "weak", "--n-boot", "100"]) == 0
    assert "Difference A minus B | +0.325" in capsys.readouterr().out


def test_diff_rejects_judge_files_and_unknown_targets():
    with pytest.raises(ValueError, match="eval result"):
        load_scores(ROOT / "results" / "judge_calibration.json")
    with pytest.raises(ValueError, match="no target"):
        load_scores(ROOT / "results" / "code_tasks.json", "nope")


def test_stratified_bootstrap_keeps_a_constant_stratum_fixed():
    values = [1.0] * 5 + [0.0, 1.0, 0.0, 1.0, 1.0]
    ci = stratified_bootstrap_ci(values, ["a"] * 5 + ["b"] * 5, n_boot=300)
    assert ci[0] >= 0.5 + 0.0  # stratum "a" always contributes five ones
    with pytest.raises(ValueError):
        stratified_bootstrap_ci([1.0], ["a", "b"])


def test_cluster_bootstrap_resamples_whole_clusters():
    # Cluster means are 0 and 1. Any resample of two clusters gives a mean of 0, 0.5 or 1.
    ci = cluster_bootstrap_ci([0, 0, 1, 1], ["x", "x", "y", "y"], n_boot=200)
    assert set(np.round(ci, 6)) <= {0.0, 0.5, 1.0}
    with pytest.raises(ValueError):
        cluster_bootstrap_ci([1.0, 2.0], ["a"])


def test_mcnemar_exact_values():
    assert mcnemar([1, 1, 1, 1], [1, 1, 1, 1])["p_value"] == 1.0
    r = mcnemar([1] * 10 + [0] * 0, [0] * 10)  # only A right on all ten
    assert (r["only_a"], r["only_b"]) == (10, 0) and r["p_value"] == pytest.approx(2 / 2**10)
    with pytest.raises(ValueError):
        mcnemar([1], [1, 0])
