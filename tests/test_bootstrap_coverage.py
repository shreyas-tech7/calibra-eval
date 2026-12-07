"""Interval coverage on synthetic data with a known answer.

Each example draws many data sets from a model whose true difference is known, builds the 95%
interval for each, and counts how often the interval holds the truth. Percentile bootstraps run a
little narrow on small samples, so the bound is 85%, not 95%."""

import numpy as np
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from calibra_eval.diff import cluster_rate_diff, paired_accuracy

REPS = 120
N_BOOT = 300


@settings(max_examples=6, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(p_a=st.floats(0.3, 0.9), gap=st.floats(-0.2, 0.2), sizes=st.sampled_from([(30, 30), (60, 20)]),
       seed=st.integers(0, 10_000))
def test_stratified_interval_covers_true_accuracy_gap(p_a, gap, sizes, seed):
    rng = np.random.default_rng(seed)
    p_b = min(max(p_a - gap, 0.05), 0.95)
    strata = ["math"] * sizes[0] + ["code"] * sizes[1]
    # The second stratum is harder for both systems, so the truth depends on the stratum mix.
    shift = np.array([0.0] * sizes[0] + [-0.1] * sizes[1])
    truth = float(np.mean(np.clip(p_a + shift, 0, 1) - np.clip(p_b + shift, 0, 1)))
    hits = 0
    for _ in range(REPS):
        a = rng.random(len(strata)) < np.clip(p_a + shift, 0, 1)
        b = rng.random(len(strata)) < np.clip(p_b + shift, 0, 1)
        lo, hi = paired_accuracy(a.tolist(), b.tolist(), strata, "stratified",
                                 int(rng.integers(1 << 30)), N_BOOT)["ci95"]
        hits += lo - 1e-9 <= truth <= hi + 1e-9
    assert hits / REPS >= 0.85


@settings(max_examples=6, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(base=st.floats(0.3, 0.8), gap=st.floats(-0.15, 0.15), samples=st.sampled_from([3, 5]),
       seed=st.integers(0, 10_000))
def test_cluster_interval_covers_true_pass_rate_gap(base, gap, samples, seed):
    """Each case has its own difficulty, so samples of one case are correlated."""
    rng = np.random.default_rng(seed)
    n_cases = 40
    hits = 0
    for _ in range(REPS):
        difficulty = rng.normal(0, 1.0, n_cases)
        pa = 1 / (1 + np.exp(-(np.log(base / (1 - base)) + difficulty)))
        pb = np.clip(pa - gap, 0, 1)
        truth = float(np.mean(pa - pb))  # expected gap for this draw of cases
        rows_a = [(int(rng.binomial(samples, p)), samples) for p in pa]
        rows_b = [(int(rng.binomial(samples, p)), samples) for p in pb]
        lo, hi = cluster_rate_diff(rows_a, rows_b, int(rng.integers(1 << 30)), N_BOOT)["ci95"]
        hits += lo - 1e-9 <= truth <= hi + 1e-9
    assert hits / REPS >= 0.85


def test_cluster_interval_is_wider_than_pretending_samples_are_independent():
    rng = np.random.default_rng(3)
    pa = rng.choice([0.0, 1.0], 30)  # every case all right or all wrong: samples add no information
    rows = [(int(p * 5), 5) for p in pa]
    zero = [(0, 5)] * 30
    clustered = cluster_rate_diff(rows, zero, 1, 1000)["ci95"]
    flat_a = [r for p in pa for r in [p] * 5]
    naive = paired_accuracy([bool(x) for x in flat_a], [False] * 150, ["all"] * 150, "stratified",
                            1, 1000)["ci95"]
    assert clustered[1] - clustered[0] > 1.8 * (naive[1] - naive[0])
