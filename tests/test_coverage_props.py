"""Interval coverage on synthetic data with a known answer, and property tests for the statistics."""

import numpy as np
from hypothesis import given, settings
from hypothesis import strategies as st

from calibra_eval.stats import (
    bootstrap_ci,
    cluster_bootstrap_ci,
    cohen_kappa,
    mcnemar,
    pass_at_k,
    stratified_bootstrap_ci,
)


def coverage(method, reps: int = 300, n: int = 60, true_diff: float = 0.1) -> float:
    """Share of simulated studies whose 95% interval holds the true mean difference."""
    rng = np.random.default_rng(7)
    hit = 0
    for r in range(reps):
        # Each question has its own difficulty. Model A beats model B by true_diff on average.
        base = rng.uniform(0.2, 0.8, n)
        a = (rng.random(n) < base + true_diff / 2).astype(float)
        b = (rng.random(n) < base - true_diff / 2).astype(float)
        lo, hi = method(a - b, r)
        hit += lo <= true_diff <= hi
    return hit / reps


def test_paired_bootstrap_covers_the_truth():
    assert 0.90 <= coverage(lambda d, r: bootstrap_ci(d, np.mean, 300, r)) <= 0.995


def test_stratified_bootstrap_covers_the_truth():
    strata = [f"s{i % 4}" for i in range(60)]
    assert 0.90 <= coverage(lambda d, r: stratified_bootstrap_ci(d, strata, np.mean, 300, r)) <= 0.995


def test_cluster_bootstrap_covers_the_truth_with_repeated_samples():
    """Three samples per question share the question's difficulty. Naive resampling of samples is too
    narrow. Resampling questions as clusters keeps the nominal coverage."""
    rng = np.random.default_rng(11)
    true_diff, n, k, reps, hit = 0.1, 50, 3, 300, 0
    clusters = [q for q in range(n) for _ in range(k)]
    for r in range(reps):
        base = np.repeat(rng.uniform(0.1, 0.9, n), k)
        a = (rng.random(n * k) < np.clip(base + true_diff / 2, 0, 1)).astype(float)
        b = (rng.random(n * k) < np.clip(base - true_diff / 2, 0, 1)).astype(float)
        lo, hi = cluster_bootstrap_ci(a - b, clusters, np.mean, 300, r)
        hit += lo <= true_diff <= hi
    assert 0.90 <= hit / reps <= 0.995


bits = st.lists(st.booleans(), min_size=2, max_size=40)


@given(st.lists(st.floats(-1, 1), min_size=2, max_size=30), st.integers(0, 50))
@settings(max_examples=40, deadline=None)
def test_bootstrap_interval_is_ordered_and_inside_the_data_range(values, seed):
    lo, hi = bootstrap_ci(values, np.mean, 100, seed)
    assert lo <= hi and min(values) - 1e-9 <= lo and hi <= max(values) + 1e-9


@given(st.floats(-1, 1), st.integers(2, 12), st.integers(0, 20))
@settings(max_examples=30, deadline=None)
def test_constant_data_gives_a_zero_width_interval(value, n, seed):
    clusters = [i // 2 for i in range(n)]
    lo, hi = cluster_bootstrap_ci([value] * n, clusters, np.mean, 50, seed)
    assert abs(lo - value) < 1e-9 and abs(hi - value) < 1e-9


@given(bits, bits)
def test_mcnemar_is_symmetric_and_a_probability(a, b):
    n = min(len(a), len(b))
    r1, r2 = mcnemar(a[:n], b[:n]), mcnemar(b[:n], a[:n])
    assert r1["p_value"] == r2["p_value"] and 0 <= r1["p_value"] <= 1
    assert (r1["only_a"], r1["only_b"]) == (r2["only_b"], r2["only_a"])


@given(bits, bits)
def test_kappa_is_symmetric_and_bounded(x, y):
    n = min(len(x), len(y))
    k = cohen_kappa(x[:n], y[:n])
    assert -1.0 - 1e-9 <= k <= 1.0 + 1e-9
    assert abs(k - cohen_kappa(y[:n], x[:n])) < 1e-12


@given(st.integers(1, 30), st.data())
def test_pass_at_k_is_monotone_in_k(n, data):
    c = data.draw(st.integers(0, n))
    vals = [pass_at_k(n, c, k) for k in range(1, n + 1)]
    assert all(0 <= v <= 1 for v in vals) and vals == sorted(vals)
