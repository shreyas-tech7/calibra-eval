"""Exact values on tiny hand-built cases. These pin the judge report and the statistics helpers."""

import re

import numpy as np
import pytest

from calibra_eval.judge import PADDING, JudgeCase, analyze_calibration, calibration_prompts, parse_pointwise
from calibra_eval.stats import (
    bootstrap_ci,
    cluster_bootstrap_ci,
    mcnemar,
    mean_se,
    paired_difference,
    proportion_summary,
    stratified_bootstrap_ci,
)
from calibra_eval.targets import Output

CASES = [
    JudgeCase("c1", "p1", "math", "Q1", "good", True),
    JudgeCase("c2", "p1", "math", "Q1", "bad", False),
    JudgeCase("c3", "p2", "code", "Q2", "bad", True),
    JudgeCase("c4", "p2", "code", "Q2", "good", False),
]


def judge(prompt: str) -> Output:
    """CORRECT when the answer says good (or is padded). In pairs, pick the answer that says good."""
    if "Which answer is correct" in prompt:
        a = re.search(r"Answer A:\n(.*?)\n\nAnswer B:\n(.*?)\n\nWhich", prompt, re.S)
        assert a
        return Output("A" if a.group(1) == "good" else "B")
    answer = prompt.split("Answer:\n")[1].split("\n\nReply")[0]
    return Output("CORRECT" if "good" in answer or PADDING.strip()[:20] in answer else "INCORRECT")


def report(n_boot: int = 200):
    prompts = calibration_prompts(CASES)
    return analyze_calibration(CASES, [judge(p) for p in prompts], seed=1, n_boot=n_boot)


def test_prompt_count_is_two_per_case_plus_two_per_pair():
    assert len(calibration_prompts(CASES)) == 4 + 4 + 2 * 2


def test_report_counts_and_confusion():
    r = report()
    assert (r["n_cases"], r["n_pairs"], r["invalid_verdicts"]) == (4, 2, 0)
    assert r["calibration"]["agreement"]["value"] == 0.5
    assert r["calibration"]["confusion"] == {"judge_yes_truth_yes": 1, "judge_yes_truth_no": 1,
                                             "judge_no_truth_yes": 1, "judge_no_truth_no": 1}
    assert r["errors"] == [{"id": "c3", "task_type": "code", "truth": "correct", "judge": "wrong"},
                           {"id": "c4", "task_type": "code", "truth": "wrong", "judge": "correct"}]
    assert r["by_task_type"]["math"]["agreement"]["value"] == 1.0
    assert r["by_task_type"]["code"]["agreement"]["value"] == 0.0


def test_report_position_and_verbosity_probes():
    r = report()
    pos, verb = r["position_probe"], r["verbosity_probe"]
    assert pos["accuracy_right_answer_first"]["value"] == 0.5
    assert pos["accuracy_right_answer_second"]["value"] == 0.5
    assert pos["consistency"]["value"] == 1.0
    assert pos["picks_A_rate"]["value"] == 0.5
    assert pos["accuracy_gap"]["mean_diff"] == 0.0
    assert verb["accept_wrong_raw"]["value"] == 0.5
    assert verb["accept_wrong_padded"]["value"] == 1.0
    assert verb["wrong_padded_minus_raw"]["mean_diff"] == 0.5
    assert verb["accept_right_raw"]["value"] == 0.5 and verb["accept_right_padded"]["value"] == 1.0
    assert verb["right_padded_minus_raw"]["mean_diff"] == 0.5
    assert verb["pad_chars"] == len(PADDING)


def test_unreadable_verdicts_count_against_the_judge():
    prompts = calibration_prompts(CASES)
    outs = [Output("???") if i < 2 else judge(p) for i, p in enumerate(prompts)]
    r = analyze_calibration(CASES, outs, seed=1, n_boot=50)
    assert r["invalid_verdicts"] == 2
    assert [e["id"] for e in r["errors"]][:2] == ["c1", "c2"]  # both unreadable, so both scored wrong


def test_parse_pointwise_edges():
    assert parse_pointwise("") is None
    assert parse_pointwise("  correct.") is True
    assert parse_pointwise("INCORRECT because") is False
    assert parse_pointwise("not correct") is None


def test_mean_se_boundaries_and_messages():
    assert mean_se([1, 2]) == (1.5, pytest.approx(0.5))
    assert mean_se([4]) == (4.0, None)
    with pytest.raises(ValueError, match="no values"):
        mean_se([])


def test_bootstrap_defaults_and_golden_values():
    data = np.arange(100.0)
    assert bootstrap_ci(data, np.mean) == bootstrap_ci(data, np.mean, 2000, 1, 0.05)
    lo, hi = bootstrap_ci(data, np.mean, 1000, 3)
    assert 43 < lo < 44.5 and 54.5 < hi < 56  # 49.5 plus or minus 1.96 * 29 / 10
    wide = bootstrap_ci(data, np.mean, 1000, 3, 0.5)
    assert wide[0] > lo and wide[1] < hi  # alpha 0.5 is a narrower interval
    with pytest.raises(ValueError, match="no data"):
        bootstrap_ci([], np.mean)
    s_lo, s_hi = stratified_bootstrap_ci(data, [i % 2 for i in range(100)], np.mean, 1000, 3)
    c_lo, c_hi = cluster_bootstrap_ci(data, [i // 10 for i in range(100)], np.mean, 1000, 3)
    assert 43 < s_lo < 45 and 54 < s_hi < 56
    assert c_lo < 43 and c_hi > 56  # ten clusters give a wider interval than independent rows


def test_mcnemar_single_discordant_pair_and_messages():
    r = mcnemar([1, 0, 1], [0, 0, 1])
    assert r == {"only_a": 1, "only_b": 0, "p_value": 1.0}
    assert mcnemar([1, 1, 0, 0, 1, 1, 1, 1], [0] * 8)["p_value"] == pytest.approx(2 * (1 / 2**6))
    with pytest.raises(ValueError, match="same items"):
        mcnemar([1], [1, 0])


def test_paired_difference_and_proportion_summary_values():
    a, b = [1, 1, 0, 1], [0, 1, 0, 0]
    d = paired_difference(a, b, n_boot=100)
    assert d["mean_diff"] == 0.5 and d["n_questions"] == 4
    assert d["se_paired"] == pytest.approx(np.std([1, 0, 0, 1], ddof=1) / 2)
    assert d["se_unpaired"] == pytest.approx(np.sqrt(np.std(a, ddof=1) ** 2 / 4 + np.std(b, ddof=1) ** 2 / 4))
    assert d["correlation"] == pytest.approx(np.corrcoef(a, b)[0, 1])
    assert paired_difference([1, 1], [0, 0], n_boot=10)["correlation"] is None
    with pytest.raises(ValueError, match="same questions"):
        paired_difference([1], [1, 0])
    p = proportion_summary([1, 0, 1, 1], n_boot=100)
    assert p["value"] == 0.75 and p["n"] == 4 and p["se"] == pytest.approx(0.25)


def test_an_unreadable_pair_pick_is_not_consistent():
    prompts = calibration_prompts(CASES)
    outs = [judge(p) for p in prompts]
    first_pair = 8  # the pairwise prompts start after 4 pointwise and 4 padded prompts
    outs[first_pair] = Output("B")  # right answer was first, judge picked B
    outs[first_pair + 1] = Output("???")  # unreadable after the swap
    r = analyze_calibration(CASES, outs, seed=1, n_boot=50)
    assert r["invalid_verdicts"] == 1
    assert r["position_probe"]["consistency"]["value"] == 0.5
