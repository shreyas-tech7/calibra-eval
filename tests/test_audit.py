"""The real-judge audit, run offline with a fake model client."""

import json
from pathlib import Path

import pytest

from calibra_eval import audit
from calibra_eval.fixtures import FixtureStore, MissingFixture

REQ = {"run_id": "t1", "seed": 1, "num_ctx": 2048, "n_boot": 200,
       "answerers": {"qwen": "q:1b", "llama": "l:1b"},
       "judges": {"qwen": "q:1b", "llama": "l:1b", "gemma": "g:1b"}}


def write_tasks(path: Path, n: int = 8) -> Path:
    rows = [{"id": f"math-{i:02d}", "input": f"What is {i}+1?",
             "checker": {"type": "regex", "pattern": r"(?i)final answer:\s*(-?\d+)\b"},
             "ground_truth": str(i + 1)} for i in range(n)]
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    return path


def fake_client(request: dict) -> dict:
    """Answerers: qwen is right on even tasks, llama is right on tasks below 4, and llama writes more.
    Judges: pick A, answer C to the human prompt when both sides read the same."""
    prompt = request["messages"][-1]["content"]
    if prompt.startswith("What is "):
        n = int(prompt.split()[2].split("+")[0])
        if request["model"] == "q:1b":
            text = f"Final answer: {n + 1 if n % 2 == 0 else 0}"
        else:
            text = "I think about it a lot. " * 4 + f"Final answer: {n + 1 if n < 4 else 0}"
    elif "impartial judge" in prompt:
        text = "A"
    elif "Which answer is better" in prompt or "Which answer is correct" in prompt:
        text = "A"
    else:
        text = "CORRECT" if "Final answer: 0" not in prompt else "INCORRECT"
    return {"text": text, "model": request["model"], "prompt_tokens": 5, "completion_tokens": 1,
            "tokens_exact": True}


def human_items(n: int = 6) -> list[dict]:
    conv = lambda t: [{"role": "user", "content": "Q"}, {"role": "assistant", "content": t}]  # noqa: E731
    return [{"id": f"h{i}", "question_id": 81 + i % 3, "category": "writing", "turn": 1,
             "model_a": "x", "model_b": "y", "winner": ["model_a", "model_b", "tie"][i % 3],
             "human": "expert-1", "conv_a": conv(f"a{i}"), "conv_b": conv(f"b{i}")} for i in range(n)]


@pytest.fixture
def tasks(tmp_path):
    return write_tasks(tmp_path / "tasks.jsonl")


def record_all(tmp_path, tasks, items):
    store = FixtureStore(tmp_path / "fx.jsonl.gz")
    audit.record_answers(REQ, store, "record", 0, 1, fake_client, tasks)
    for fam in REQ["judges"]:
        for stage in ("checker", "human"):
            hp = tmp_path / "human.jsonl"
            hp.write_text("".join(json.dumps(i) + "\n" for i in items))
            audit.record_judge(REQ, fam, store, "record", stage, 0, 1, fake_client, tasks, hp)
    store.save()
    return store


def test_candidates_are_labeled_by_the_checker(tmp_path, tasks):
    store = FixtureStore(tmp_path / "fx.jsonl")
    audit.record_answers(REQ, store, "record", 0, 1, fake_client, tasks)
    cands = audit.candidates(REQ, store, tasks)
    labels = {(c["task_id"], c["family"]): c["label"] for c in cands}
    assert labels[("math-00", "qwen")] is True
    assert labels[("math-01", "qwen")] is False
    assert labels[("math-05", "llama")] is False


def test_sharding_splits_the_work(tmp_path, tasks):
    s0, s1 = FixtureStore(tmp_path / "a.jsonl"), FixtureStore(tmp_path / "b.jsonl")
    n0 = audit.record_answers(REQ, s0, "record", 0, 2, fake_client, tasks)
    n1 = audit.record_answers(REQ, s1, "record", 1, 2, fake_client, tasks)
    assert n0 + n1 == 16 and len(s0) + len(s1) == 16


def test_replay_without_recording_fails_loudly(tmp_path, tasks):
    with pytest.raises(MissingFixture):
        audit.candidates(REQ, FixtureStore(tmp_path / "empty.jsonl"), tasks)


def test_equal_pairs_need_equal_labels(tmp_path, tasks):
    store = FixtureStore(tmp_path / "fx.jsonl")
    audit.record_answers(REQ, store, "record", 0, 1, fake_client, tasks)
    pairs = audit.equal_pairs(audit.candidates(REQ, store, tasks), ["qwen", "llama"])
    # Equal labels only: 00 and 02 both right, 05 and 07 both wrong. The rest are mixed.
    assert {p["task_id"] for p in pairs} == {"math-00", "math-02", "math-05", "math-07"}


def test_human_verdict_follows_the_paper():
    assert audit.human_verdict("A", "B") == "a"  # same side in both orders
    assert audit.human_verdict("B", "A") == "b"
    assert audit.human_verdict("A", "A") == "tie"  # first-slot pick both times is a split decision
    assert audit.human_verdict("C", "C") == "tie"
    assert audit.human_verdict(None, "A") == "invalid"
    assert audit.parse_human("  b. because") == "B"
    assert audit.parse_human("Both are fine") is None


def test_sample_is_stratified_and_drops_authors():
    rows = [{"question_id": 81 + 10 * (i % 8), "judge": "author_1" if i % 5 == 0 else f"expert_{i}",
             "model_a": "m", "model_b": "n", "winner": "tie", "turn": 1,
             "conversation_a": [{"role": "user", "content": "x" * 2000}],
             "conversation_b": [{"role": "user", "content": "y"}]} for i in range(400)]
    sample = audit.build_human_sample(rows, 80, seed=3)
    assert len(sample) == 80
    assert {s["category"] for s in sample} == set(audit.CATEGORIES.values())
    assert all(s["human"] != "author_1" for s in sample)
    assert max(len(m["content"]) for s in sample for m in s["conv_a"]) == audit.MAX_MSG_CHARS
    assert sample == audit.build_human_sample(rows, 80, seed=3)


def test_full_analysis_replays_offline(tmp_path, tasks):
    items = human_items()
    record_all(tmp_path, tasks, items)
    store = FixtureStore(tmp_path / "fx.jsonl.gz")
    res = audit.analyze(REQ, store, items, tasks)
    assert set(res["judges"]) == {"qwen", "llama", "gemma"}
    h = res["judges"]["qwen"]["human"]
    assert h["n_items"] == 6 and 0 <= h["s1_agreement"]["value"] <= 1
    assert h["flip_rate_on_swap"]["value"] == 1.0  # always answering A flips the verdict in every item
    assert res["judges"]["qwen"]["checker"]["calibration"]["agreement"]["value"] >= 0
    assert res["n_equal_pairs"] > 0
    assert set(res["bias"]["self_preference"]) <= {"qwen", "llama"}
    again = audit.analyze(REQ, store, items, tasks)
    assert json.dumps(res, sort_keys=True) == json.dumps(again, sort_keys=True)


def test_merge_fixtures(tmp_path, tasks):
    for k in range(2):
        s = FixtureStore(tmp_path / f"fixtures-a-{k}.jsonl.gz")
        audit.record_answers(REQ, s, "record", k, 2, fake_client, tasks)
        s.save()
    assert audit.merge_fixtures(tmp_path, tmp_path / "all.jsonl.gz") == 16


def test_audit_markdown_and_readme_block(tmp_path, tasks):
    from calibra_eval.report import audit_markdown

    items = human_items()
    record_all(tmp_path, tasks, items)
    res = audit.analyze(REQ, FixtureStore(tmp_path / "fx.jsonl.gz"), items, tasks)
    doc = {"run_id": "t1", "recorded_on": ["2026-12-04"], "request": REQ, **json.loads(json.dumps(res))}
    md = audit_markdown(doc)
    for needle in ("Judge vs checker labels", "S2, non-tie", "Paper reference", "Self-preference", "McNemar"):
        assert needle in md
