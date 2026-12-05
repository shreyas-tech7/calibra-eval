import json

import pytest

from calibra_eval.human import PAIRWISE_HUMAN, agreement, combine, load_votes, parse_tri, run_human_pairs
from calibra_eval.targets import Output


def _votes(n=12):
    winners = ["model_a", "model_b", "tie"]
    return [{"id": f"v{i}", "question_id": 81 + i // 2, "category": "writing" if i < 6 else "math",
             "question": f"Q{i // 2}", "answer_a": f"good answer {i}", "answer_b": f"bad answer {i}",
             "winner": winners[i % 3], "gpt4_pair": winners[i % 3]} for i in range(n)]


def test_parse_tri():
    assert parse_tri("A") == "A"
    assert parse_tri("  b.") == "B"
    assert parse_tri("[[C]]") == "C"
    assert parse_tri("Assistant A is better") == "A"
    assert parse_tri("I think [[B]]") == "B"
    assert parse_tri("neither") is None
    assert parse_tri("") is None


def test_parse_tri_ignores_a_lowercase_article():
    assert parse_tri("Both are a tie, so C") == "C"
    assert parse_tri("a") == "A"  # a bare letter at the start is still the verdict


def test_combine_is_conservative():
    assert combine("A", "B") == "model_a"  # A first, then A again after the swap
    assert combine("B", "A") == "model_b"
    assert combine("A", "A") == "tie"  # picked the first slot both times: position bias, a tie
    assert combine("C", "C") == "tie"
    assert combine("A", "C") == "tie"
    assert combine(None, "A") is None


def test_agreement_with_and_without_ties():
    judge = ["model_a", "tie", "model_b", None]
    human = ["model_a", "model_b", "model_a", "model_a"]
    assert agreement(judge, human, True) == (0.25, 4)
    s2, n2 = agreement(judge, human, False)
    assert n2 == 3 and s2 == pytest.approx(1 / 3)  # the tie is left out, the unreadable one is a miss


def _oracle(votes):
    """Answers exactly like the human: a perfect judge."""
    truth = {}
    for v in votes:
        truth[(v["answer_a"], v["answer_b"])] = {"model_a": "A", "model_b": "B", "tie": "C"}[v["winner"]]
        truth[(v["answer_b"], v["answer_a"])] = {"model_a": "B", "model_b": "A", "tie": "C"}[v["winner"]]

    def ask(prompt):
        a = prompt.split("[The Start of Assistant A's Answer]\n")[1].split("\n[The End")[0]
        b = prompt.split("[The Start of Assistant B's Answer]\n")[1].split("\n[The End")[0]
        return Output(truth[(a, b)])

    return ask


def test_perfect_judge_agrees_fully():
    votes = _votes()
    rep, calls = run_human_pairs(votes, _oracle(votes), seed=1, n_boot=100)
    assert rep["agreement_with_ties"]["value"] == 1.0
    assert rep["agreement_without_ties"]["value"] == 1.0
    assert rep["kappa_with_ties"]["value"] == 1.0
    assert rep["unreadable_verdicts"] == 0
    assert rep["n_questions"] == 6 and len(calls) == 24
    assert rep["gpt4_on_same_votes"]["agreement_with_ties"] == 1.0
    lo, hi = rep["agreement_with_ties"]["ci95_cluster_bootstrap"]
    assert lo == hi == 1.0


def test_first_slot_judge_only_ever_says_tie():
    votes = _votes()
    rep, _ = run_human_pairs(votes, lambda p: Output("A"), seed=1, n_boot=100)
    assert rep["judge_ties"] == len(votes)
    assert rep["agreement_with_ties"]["value"] == pytest.approx(4 / 12)
    assert rep["agreement_without_ties"]["n"] == 0


def test_prompt_holds_both_answers():
    text = PAIRWISE_HUMAN.format(question="q", a="x", b="y")
    assert "Assistant A's Answer]\nx\n" in text and "Assistant B's Answer]\ny\n" in text


def test_load_votes_rejects_bad_winner(tmp_path):
    p = tmp_path / "v.jsonl"
    p.write_text(json.dumps({"id": "1", "winner": "both"}) + "\n")
    with pytest.raises(ValueError):
        load_votes(p)


def test_s2_drops_votes_where_only_the_human_said_tie():
    from calibra_eval.human import agreement
    value, n = agreement(["model_a", "model_a"], ["tie", "model_a"], with_ties=False)
    assert (value, n) == (1.0, 1)


def test_agreement_needs_matching_lengths():
    import pytest

    from calibra_eval.human import agreement
    with pytest.raises(ValueError):
        agreement(["model_a"], ["model_a", "tie"], with_ties=True)
