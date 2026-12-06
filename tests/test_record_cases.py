"""The inputs of the real record run: harder arithmetic with answers from code, and tricky pairs."""

import importlib.util
import json
from collections import Counter
from pathlib import Path

from calibra_eval import targets
from calibra_eval.checkers import check
from calibra_eval.fake import safe_eval
from calibra_eval.human import load_votes
from calibra_eval.suite import run_suite

ROOT = Path(__file__).parent.parent
spec = importlib.util.spec_from_file_location("build_real_cases", ROOT / "scripts/build_real_cases.py")
brc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(brc)


def test_hard_cases_have_answers_computed_from_the_expression():
    cases = brc.build_hard()
    assert len(cases) == 80 and len({c["id"] for c in cases}) == 80
    for c in cases:
        assert c["ground_truth"] == str(safe_eval(c["meta"]["expr"]))
        assert check(c["checker"], f"Final answer: {c['ground_truth']}", c["ground_truth"]).passed
    committed = (ROOT / "examples/real/math_hard_cases.jsonl").read_text().splitlines()
    assert [json.loads(x) for x in committed] == cases


def test_tricky_pairs_are_balanced_and_sourced():
    rows = load_votes(ROOT / "examples/real/tricky_pairs.jsonl")
    assert len(rows) == 20 and all(r["source"] for r in rows)
    assert Counter(r["category"] for r in rows) == {"near_identical": 6, "short_right_long_wrong": 7,
                                                    "flattery": 7}
    winners = Counter(r["winner"] for r in rows)
    assert winners["model_a"] == winners["model_b"] == 9  # a first-slot judge cannot score well


def test_judge_suite_scores_tricky_pairs(tmp_path, monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", "http://127.0.0.1:1/v1")
    monkeypatch.setattr(targets, "OpenAICompatible",
                        lambda *a, **k: lambda request: {"text": "C", "model": request["model"]})
    (tmp_path / "cases.jsonl").write_text("".join(
        json.dumps({"id": f"c{i}", "pair_id": "p", "task_type": "math", "question": "q",
                    "candidate": str(i), "label": bool(i)}) + "\n" for i in range(2)))
    pair = {"question": "q", "answer_a": "x", "answer_b": "y", "category": "flattery"}
    (tmp_path / "tricky.jsonl").write_text("".join(
        json.dumps({**pair, "id": f"t{i}", "question_id": f"t{i}", "winner": w, "answer_a": f"x{i}"}) + "\n"
        for i, w in enumerate(["tie", "model_a"])))
    (tmp_path / "suite.toml").write_text(
        'name = "j"\nkind = "judge"\ncases = "cases.jsonl"\ntricky = "tricky.jsonl"\nn_boot = 50\n'
        '[judge]\nname = "j"\nmodel = "x:1b"\n')
    res = run_suite(tmp_path / "suite.toml", "record")
    assert res["tricky_pairs"]["n_votes"] == 2
    assert res["tricky_pairs"]["agreement_with_ties"]["value"] == 0.5  # "C" matches only the tie
    assert "human_agreement" not in res
