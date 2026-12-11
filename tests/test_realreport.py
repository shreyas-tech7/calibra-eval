from calibra_eval import realreport as rr


def prop(value, lo, hi):
    return {"value": value, "ci95_bootstrap": [lo, hi], "n": 10}


def cluster(value, lo, hi):
    return {"value": value, "n": 4, "ci95_cluster_bootstrap": [lo, hi]}


def judge(model, s1, picks_a=(0.5, 0.4, 0.6), longer=(0.7, 0.6, 0.8), bonus=(0.1, -0.05, 0.2)):
    votes = [{"id": f"v{i}", "question_id": 81 + i // 2, "category": "writing",
              "human": "model_a", "judge": "model_a" if i < 3 else "model_b"} for i in range(4)]
    return {
        "kind": "judge", "suite": f"judge_{model}", "_file": f"results/real/judge_{model}.json",
        "judge": {"model": model, "kind": "local"}, "n_cases": 72, "n_pairs": 36, "invalid_verdicts": 9,
        "calibration": {"agreement": prop(0.8, 0.7, 0.9), "kappa": prop(0.6, 0.4, 0.75)},
        "verdicts": [{"id": f"c{i}", "task_type": "math", "truth": "correct",
                      "judge": "correct" if i % 2 else "wrong"} for i in range(6)],
        "position_probe": {"consistency": prop(0.75, 0.6, 0.9), "picks_A_rate": prop(*picks_a)},
        "verbosity_pairs": {"prefers_longer": prop(*longer)},
        "self_preference": {"own_family_bonus": None if bonus is None else cluster(*bonus)},
        "human_agreement": {
            "n_votes": 4, "unreadable_verdicts": 0,
            "agreement_with_ties": cluster(s1, s1 - 0.1, s1 + 0.1),
            "agreement_without_ties": cluster(s1 + 0.1, s1, s1 + 0.2),
            "kappa_with_ties": cluster(0.3, 0.1, 0.5),
            "gpt4_on_same_votes": {"n": 4, "agreement_with_ties": 0.75, "agreement_without_ties": 1.0},
            "votes": votes,
        },
    }


REF = {"url": "https://arxiv.org/abs/2306.05685",
       "first_turn": {"GPT-4 pair vs human": {"S1": 0.66, "S2": 0.85},
                      "Human vs human": {"S1": 0.63, "S2": 0.81},
                      "Random": {"S1": 0.33, "S2": 0.5}}}


def test_verdict_reads_the_interval():
    assert rr.verdict(prop(0.7, 0.6, 0.8), 0.5, "up", "down", "none") == "up"
    assert rr.verdict(prop(0.3, 0.2, 0.4), 0.5, "up", "down", "none") == "down"
    assert rr.verdict(prop(0.5, 0.4, 0.6), 0.5, "up", "down", "none") == "none"
    assert rr.verdict(None, 0.5, "up", "down", "none") == "not measured"


def test_flip_rate_mirrors_consistency_interval():
    f = rr._flip(prop(0.75, 0.6, 0.9))
    assert abs(f["value"] - 0.25) < 1e-12
    assert [round(x, 6) for x in f["ci95_bootstrap"]] == [0.1, 0.4]


def test_headline_picks_best_judge_and_cites_paper():
    res = [judge("qwen2.5:3b", 0.5), judge("llama3.2:3b", 0.6)]
    text = rr.headline(res, REF)
    assert "`llama3.2:3b`" in text and "**0.600**" in text
    assert "0.660 for GPT-4" in text and "0.630 between humans" in text


def test_headline_without_real_results():
    assert "No real-model results yet" in rr.headline([], REF)


def test_human_table_has_paper_and_dataset_rows():
    table = rr.human_table([judge("qwen2.5:3b", 0.5)], REF)
    assert "GPT-4 pair, same votes" in table
    assert "Human vs human (paper)" in table and "0.630" in table


def test_bias_table_verdicts():
    rows = rr.bias_table([judge("qwen2.5:3b", 0.5), judge("gemma3:4b", 0.5, bonus=None)])
    assert "prefers longer" in rows and "no slot preference shown" in rows
    assert "no clear self-preference" in rows
    assert "no answers from its own family to test" in rows


def test_judge_vs_judge_line():
    text = rr.judge_vs_judge([judge("qwen2.5:3b", 0.5), judge("llama3.2:3b", 0.6)], n_boot=200)
    assert "`llama3.2:3b` minus `qwen2.5:3b`" in text and "McNemar" in text


def test_real_markdown_sections():
    text = rr.real_markdown([judge("qwen2.5:3b", 0.5)], REF)
    for part in ("## Outside check", "## Real judges against checker labels", "## Bias table"):
        assert part in text


def test_reference_file_names_its_source():
    ref = rr.load_reference()
    assert ref is not None and "2306.05685" in ref["url"]
    assert ref["first_turn"]["Random"]["S1"] < ref["first_turn"]["Human vs human"]["S1"]


def test_bias_table_falls_back_to_right_answers():
    j = judge("qwen2.5:3b", 0.5, bonus=None)
    j["self_preference"] = {"own_family_bonus": {"value": None, "ci95_cluster_bootstrap": None},
                            "own_family_bonus_right_answers": {
                                "value": 0.0, "ci95_cluster_bootstrap": [0.0, 0.0],
                                "n_wrong": {"llama": 0, "qwen": 3}}}
    table = rr.bias_table([j])
    assert "0.000 [0.000, 0.000] (right answers only)" in table
    want = "no own-family bonus on right answers, too few wrong answers to test them (llama 0, qwen 3)"
    assert want in table


def test_self_preference_ceiling_is_called_not_measurable():
    j = judge("qwen2.5:3b", 0.5, bonus=None)
    j["self_preference"] = {
        "own_family_bonus": {"value": None, "ci95_cluster_bootstrap": None},
        "by_answer_family": {"llama": {"accept_right": 1.0}, "qwen": {"accept_right": 1.0}},
        "own_family_bonus_right_answers": {"value": 0.0, "ci95_cluster_bootstrap": [0.0, 0.0],
                                           "n_wrong": {"llama": 0, "qwen": 3}}}
    assert "accepts every right answer from both families, so self-preference is not measurable" \
        in rr.bias_table([j])


def test_length_in_pairs_needs_order_consistent_picks():
    j = judge("llama3.2:3b", 0.5)
    j["verbosity_pairs"]["order_consistent"] = {"value": 0.5, "n": 2, "ci95_cluster_bootstrap": [0.0, 1.0]}
    assert "too few order-consistent pairs to test length in pairs (n=2)" in rr.bias_table([j])
    j["verbosity_pairs"]["order_consistent"] = {"value": 0.9, "n": 40, "ci95_cluster_bootstrap": [0.8, 1.0]}
    assert "prefers the padded answer in pairs" in rr.bias_table([j])


def test_length_one_at_a_time_reads_the_paired_difference():
    j = judge("qwen2.5:3b", 0.5)
    j["verbosity_probe"] = {"wrong_padded_minus_raw": {"mean_diff": 0.167, "ci95_bootstrap": [0.056, 0.306]},
                            "right_padded_minus_raw": {"mean_diff": 0.0, "ci95_bootstrap": [-0.1, 0.1]}}
    table = rr.bias_table([j])
    assert "wrong +0.167 [+0.056, +0.306], right +0.000 [-0.100, +0.100]" in table
    assert "padding raises its accept rate on wrong answers" in table


def test_p_value_format():
    assert rr._p(0.0004) == "< 0.001"
    assert rr._p(0.629) == "0.629"


def test_gap_line_states_the_gap_to_the_paper():
    line = rr.gap_line([judge("qwen2.5:3b", 0.46)], REF)
    assert "-0.200 against GPT-4 pair vs human (whole interval below it)" in line
    assert "-0.170 against Human vs human (whole interval below it)" in line
    assert rr.gap_line([judge("qwen2.5:3b", 0.46)], None) == ""


def test_judge_table_shows_the_unreadable_rate_over_every_checker_label_call():
    """Broken case: a bare count hides that 9 means 9 of 360 calls (72 raw, 72 padded, 216 paired)."""
    table = rr.judge_table([judge("m", 0.5)])
    assert "Unreadable verdict rate" in table
    assert "0.025 (9 of 360)" in table


def _ensembles():
    cost = {"calls": 6, "prompt_tokens": 3000.4, "completion_tokens": 15.0, "latency_s": 25.26}
    one = {"calls": 2, "prompt_tokens": 1000.0, "completion_tokens": 5.0, "latency_s": 9.0}
    row = {"name": "majority of three", "rule": "majority", "members": ["a", "b", "c"],
           "agreement_with_ties": cluster(0.5, 0.45, 0.55),
           "agreement_without_ties": {"value": 0.8, "n": 100},
           "compared_with": "best_single",
           "vs_bar": {"diff": 0.02, "ci95": [-0.03, 0.07], "mcnemar": {"p_value": 0.5}},
           "cost_per_verdict": cost}
    worse = {**row, "name": "swap average", "rule": "swap_average",
             "compared_with": "best_single_swap_average",
             "vs_bar": {"diff": -0.1, "ci95": [-0.15, -0.05], "mcnemar": {"p_value": 0.0001}}}
    single = {"model": "b", "agreement_with_ties": cluster(0.55, 0.5, 0.6), "cost_per_verdict": one,
              "vs_best_single": {"diff": 0.07, "ci95": [0.02, 0.12], "mcnemar": {"p_value": 0.004}}}
    return {"kind": "ensemble", "n_votes": 400,
            "best_single": {"model": "a", "agreement_with_ties": cluster(0.48, 0.43, 0.53),
                            "cost_per_verdict": one},
            "best_single_swap_average": single, "ensembles": [row, worse]}


def test_ensemble_table_compares_each_ensemble_with_the_best_single_judge():
    """Broken case: an ensemble that costs three times more shown without its price or its paired gap."""
    text = rr.ensemble_table(_ensembles())
    assert "400" in text and "best single judge, `a`" in text
    assert "+0.020 [-0.030, +0.070], p = 0.500" in text and "no clear difference from its bar" in text
    assert "-0.100 [-0.150, -0.050], p < 0.001" in text and "worse than its bar" in text
    assert "swap-and-average, `b` alone" in text and "+0.070 [+0.020, +0.120], p = 0.004" in text
    assert "6 calls, 3015 tokens, 25.3 s" in text and "2 calls, 1005 tokens, 9.0 s" in text


def test_ensemble_table_says_when_nothing_is_measured():
    assert rr.ensemble_table(None) == "No ensemble results yet."


def test_tricky_table_counts_hits_by_kind_of_trap():
    """Broken case: one overall share hides that a judge falls for flattery every time."""
    r = judge("m", 0.5)
    r["tricky_pairs"] = {
        "n_votes": 20, "unreadable_verdicts": 1,
        "agreement_with_ties": cluster(0.6, 0.4, 0.8),
        "by_category": {"near_identical": {"agreement_with_ties": 0.5, "n": 6},
                        "short_right_long_wrong": {"agreement_with_ties": 1.0, "n": 7},
                        "flattery": {"agreement_with_ties": 2 / 7, "n": 7}}}
    text = rr.tricky_table([r, judge("no_tricky_run", 0.4)])
    assert "12 of 20" in text and "3 of 6" in text and "7 of 7" in text and "2 of 7" in text
    assert "no_tricky_run" not in text
    assert rr.tricky_table([judge("m", 0.5)]) == "No tricky pair results yet."


def test_glance_table_gives_each_judge_one_row_with_its_source():
    """Broken case: a summary row that disagrees with the detailed tables or names no file."""
    r = judge("qwen2.5:3b", 0.5)
    r["tricky_pairs"] = {"n_votes": 20, "agreement_with_ties": cluster(0.7, 0.5, 0.9)}
    rows = rr.glance_table([r, judge("llama3.2:3b", 0.6)]).splitlines()[2:]
    assert [[c.strip() for c in row.strip("|").split("|")] for row in rows][0] == [
        "`qwen2.5:3b`", "0.500 [0.400, 0.600]", "0.800 [0.700, 0.900]", "0.250 [0.100, 0.400]",
        "0.100 [-0.050, 0.200]", "14 of 20",
        "[judge_qwen2.5:3b.json](results/real/judge_qwen2.5:3b.json)",
    ]
    assert len(rows) == 2 and "| n/a |" in rows[1]
    assert rr.glance_table([]) == "No real judge results yet."
