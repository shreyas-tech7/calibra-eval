"""Ensembles of judges: majority of three, and swap-and-average over members and both orders."""

import json

import pytest

from calibra_eval import ensemble as en
from calibra_eval.cli import main
from calibra_eval.human import run_human_pairs
from calibra_eval.targets import Output


def test_order_value_averages_the_two_orders():
    assert en.order_value("A", "B") == 1.0  # the first answer wins in both orders
    assert en.order_value("B", "A") == -1.0
    assert en.order_value("A", "A") == 0.0  # slot bias cancels
    assert en.order_value("A", "C") == 0.5
    assert en.order_value(None, "A") == -0.5  # an unreadable order adds nothing
    assert en.order_value(None, None) is None


def test_majority_needs_more_than_half():
    assert en.majority(["model_a", "model_a", "model_b"]) == "model_a"
    assert en.majority(["model_a", "model_b", "tie"]) == "tie"
    assert en.majority(["tie", "tie", "model_a"]) == "tie"
    assert en.majority([None, "model_b", "model_b"]) == "model_b"
    assert en.majority([None, None, "model_b"]) is None  # one readable vote is not a majority


def test_human_report_keeps_both_orders_and_the_cost_of_a_verdict():
    votes = [{"id": "v0", "question_id": 81, "category": "writing", "question": "q", "answer_a": "x",
              "answer_b": "y", "winner": "model_a"}]
    outs = iter([Output("A", 10, 1, 100.0), Output("B", 12, 1, 300.0)])
    rep, _ = run_human_pairs(votes, lambda p: next(outs), workers=1, n_boot=20)
    assert rep["votes"][0]["orders"] == ["A", "B"]
    assert rep["cost_per_verdict"] == {"calls": 2, "prompt_tokens": 22.0, "completion_tokens": 2.0,
                                       "latency_s": 0.4}


def _judge(model, orders, human, checker):
    """A judge result with just the fields the ensemble reads."""
    votes = [{"id": f"v{i}", "question_id": 81 + i // 2, "human": h, "orders": list(o),
              "judge": en.conservative(*o)} for i, (o, h) in enumerate(zip(orders, human, strict=True))]
    return {"kind": "judge", "judge": {"model": model, "kind": "real"},
            "human_agreement": {"votes": votes,
                                "agreement_with_ties": {"value": sum(v["judge"] == v["human"]
                                                                     for v in votes) / len(votes)},
                                "cost_per_verdict": {"calls": 2, "prompt_tokens": 10.0,
                                                     "completion_tokens": 2.0, "latency_s": 1.0}},
            "verdicts": [{"id": f"c{i}", "task_type": "math", "truth": t, "judge": v}
                         for i, (t, v) in enumerate(checker)]}


HUMAN = ["model_a", "model_b", "model_a", "model_b"]
GOOD, BAD = [("A", "B"), ("B", "A")] * 2, [("B", "A"), ("A", "B")] * 2


def _three():
    right = [("correct", "correct"), ("wrong", "wrong")]
    wrong = [("correct", "wrong"), ("wrong", "correct")]
    return [_judge("a:1b", GOOD, HUMAN, right), _judge("b:1b", GOOD, HUMAN, right),
            _judge("c:1b", BAD, HUMAN, wrong)]


def test_majority_and_swap_average_against_the_best_single_judge():
    config = [{"name": "maj", "rule": "majority", "members": ["a:1b", "b:1b", "c:1b"]},
              {"name": "avg", "rule": "swap_average", "members": ["a:1b", "b:1b", "c:1b"]}]
    rep = en.ensemble_report(_three(), config, seed=1, n_boot=100)
    assert rep["kind"] == "ensemble" and rep["n_votes"] == 4
    assert rep["best_single"]["model"] in ("a:1b", "b:1b")
    maj, avg = rep["ensembles"]
    for e in (maj, avg):
        assert e["agreement_with_ties"]["value"] == 1.0
        assert e["vs_bar"]["diff"] == 0.0
        assert e["cost_per_verdict"] == {"calls": 6, "prompt_tokens": 30.0, "completion_tokens": 6.0,
                                         "latency_s": 3.0}
    assert maj["checker_agreement"]["value"] == 1.0
    assert "checker_agreement" not in avg  # the checker cases are graded one answer at a time


def test_swap_average_ensembles_are_compared_with_a_single_judge_under_the_same_rule():
    """Broken case: the gain from the scoring rule alone shown as a gain from using three judges."""
    half = [("A", "C"), ("C", "A")] * 2  # the conservative rule calls these ties, swap-and-average does not
    judges = [_judge(m, half, HUMAN, []) for m in ("a:1b", "b:1b", "c:1b")]
    rep = en.ensemble_report(judges, [{"name": "avg", "rule": "swap_average",
                                       "members": ["a:1b", "b:1b", "c:1b"]}], n_boot=100)
    assert rep["best_single"]["agreement_with_ties"]["value"] == 0.0
    single = rep["best_single_swap_average"]
    assert single["agreement_with_ties"]["value"] == 1.0 and single["vs_best_single"]["diff"] == 1.0
    assert single["cost_per_verdict"]["calls"] == 2
    (avg,) = rep["ensembles"]
    assert avg["compared_with"] == "best_single_swap_average" and avg["vs_bar"]["diff"] == 0.0


def test_results_without_the_new_fields_give_a_clear_error():
    """Broken case: a KeyError traceback on results written before the votes kept both orders."""
    judges = _three()
    del judges[0]["human_agreement"]["cost_per_verdict"]
    with pytest.raises(ValueError, match="run `calibra run` again"):
        en.ensemble_report(judges, [{"name": "m", "rule": "majority", "members": ["a:1b", "b:1b", "c:1b"]}])


def test_ensemble_refuses_a_missing_member():
    with pytest.raises(ValueError, match="no result for judge d:1b"):
        en.ensemble_report(_three(), [{"name": "x", "rule": "majority", "members": ["a:1b", "d:1b"]}])


def test_cli_writes_the_ensemble_file(tmp_path):
    for r in _three():
        name = r["judge"]["model"].replace(":", "-")
        (tmp_path / f"judge_{name}.json").write_text(json.dumps(r))
    config = tmp_path / "config" / "e.json"
    config.parent.mkdir()
    config.write_text(json.dumps({"ensembles": [{"name": "maj", "rule": "majority",
                                                 "members": ["a:1b", "b:1b", "c:1b"]}]}))
    out = tmp_path / "ensembles.json"
    assert main(["ensemble", "--results", str(tmp_path), "--config", str(config), "--out", str(out)]) == 0
    assert json.loads(out.read_text())["ensembles"][0]["name"] == "maj"
