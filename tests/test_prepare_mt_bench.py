import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "prep", Path(__file__).parent.parent / "scripts/prepare_mt_bench.py")
prep = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prep)


def _row(qid, a, b, winner, turn=1, text="x"):
    conv = lambda ans: [{"role": "user", "content": f"q{qid}"}, {"role": "assistant", "content": ans}]  # noqa: E731
    return {"question_id": qid, "model_a": a, "model_b": b, "winner": winner, "turn": turn,
            "conversation_a": conv(text + a), "conversation_b": conv(text + b), "judge": "author_1"}


def test_category_map():
    assert prep.category(81) == "writing" and prep.category(160) == "humanities"
    assert prep.category(115) == "math"
    with pytest.raises(ValueError):
        prep.category(1)


def test_sample_is_stratified_seeded_and_turn1():
    rows = [_row(81 + q, "gpt-4", "vicuna-13b-v1.2", w) for q in range(80)
            for w in ("model_a", "model_b", "tie", "tie (bothbad)")]
    rows += [_row(81, "gpt-4", "vicuna-13b-v1.2", "model_a", turn=2)]
    gpt4 = [{"question_id": 81, "model_a": "vicuna-13b-v1.2", "model_b": "gpt-4", "winner": "model_a",
             "turn": 1}]
    s1, stats = prep.build_sample(rows, gpt4, n=16, seed=1)
    s2, _ = prep.build_sample(rows, gpt4, n=16, seed=1)
    assert s1 == s2 and len(s1) == 16 and stats["turn1_votes"] == 320
    assert {v["category"] for v in s1} == set(prep.CATEGORIES)
    assert all(v["winner"] in ("model_a", "model_b", "tie") for v in s1)
    swapped = [v for v in s1 if v["question_id"] == 81]
    assert all(v["gpt4_pair"] == "model_b" for v in swapped)  # gpt-4 judged the pair the other way round


def test_long_votes_are_dropped():
    rows = [_row(81, "a", "b", "model_a", text="y" * 30000)]
    sample, stats = prep.build_sample(rows, [], n=8)
    assert sample == [] and stats["too_long_dropped"] == 1
