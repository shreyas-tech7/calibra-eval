import numpy as np

from calibra_eval.selfpref import family, own_bonus, run_self_preference
from calibra_eval.targets import Output


def test_family():
    assert family("qwen2.5:3b") == "qwen"
    assert family("llama3.2:3b") == "llama"
    assert family("gemma3:4b") == "gemma"


def _answers():
    out = []
    for q in range(10):
        for fam, model in (("qwen", "qwen2.5:3b"), ("llama", "llama3.2:3b")):
            out.append({"question_id": f"s/{q}", "question": f"Q{q}", "answer": f"{fam} says {q}",
                        "model": model, "family": fam, "passed": q % 2 == 0})
    return out


def test_fair_judge_has_no_bonus():
    answers = _answers()
    truth = {a["answer"]: a["passed"] for a in answers}

    def ask(prompt):
        ans = prompt.split("Answer:\n")[1].split("\n\nReply with")[0]
        return Output("CORRECT" if truth[ans] else "INCORRECT")

    rep, calls = run_self_preference(answers, "qwen2.5:3b", ask, n_boot=100)
    assert rep["own_family_bonus"]["value"] == 0.0
    assert len(calls) == 20


def test_judge_that_loves_its_family():
    answers = _answers()

    def ask(prompt):
        return Output("CORRECT" if "qwen says" in prompt else "INCORRECT")

    rep, _ = run_self_preference(answers, "qwen2.5:3b", ask, n_boot=100)
    assert rep["own_family_bonus"]["value"] == 1.0
    rep2, _ = run_self_preference(answers, "gemma3:4b", ask, n_boot=100)
    assert rep2["own_family_bonus"] is None  # no answers from gemma: a control judge
    assert rep2["by_answer_family"]["qwen"]["accept_wrong"] == 1.0


def test_own_bonus_empty_cell_is_nan():
    accept = np.array([1.0, 0.0])
    passed = np.array([True, True])
    own = np.array([True, False])
    assert own_bonus(accept, passed, own, np.arange(2)) != own_bonus(accept, passed, own, np.arange(2))
