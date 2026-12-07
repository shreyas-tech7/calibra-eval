"""Pin the exact behaviour of the statistics helpers: output keys, defaults, edge cases and the
percentile rule. Written after a mutmut run showed these lines could change without a test failing."""

import math

import numpy as np
import pytest

from calibra_eval import stats

NOISY = [0.1, 0.9, 0.4, 0.7, 0.2, 0.8, 0.3, 0.6, 0.5, 1.0, 0.0, 0.45]


def reference_bootstrap(data, statistic, n_boot, seed, alpha=0.05):
    rows = np.asarray(data)
    rng = np.random.default_rng(seed)
    vals = [statistic(rows[rng.integers(0, len(rows), len(rows))]) for _ in range(n_boot)]
    return [float(x) for x in np.quantile(vals, [alpha / 2, 1 - alpha / 2])]


def test_mean_se_edges():
    with pytest.raises(ValueError, match="^no values$"):
        stats.mean_se([])
    assert stats.mean_se([0.4]) == (0.4, None)
    mean, se = stats.mean_se([0.0, 1.0])
    assert mean == 0.5 and se == pytest.approx(0.5)
    _, se3 = stats.mean_se([0.0, 1.0, 1.0])
    assert se3 is not None


def test_normal_ci_is_symmetric():
    lo, hi = stats.normal_ci(0.5, 0.1)
    assert lo == pytest.approx(0.5 - stats.Z95 * 0.1) and hi == pytest.approx(0.5 + stats.Z95 * 0.1)
    assert stats.normal_ci(0.5, None) is None


def test_bootstrap_matches_reference_and_defaults():
    got = stats.bootstrap_ci(NOISY, np.mean)
    assert got == pytest.approx(reference_bootstrap(NOISY, np.mean, 2000, 1), abs=0)
    assert stats.bootstrap_ci(NOISY, np.mean, 500, 3, alpha=0.2) == pytest.approx(
        reference_bootstrap(NOISY, np.mean, 500, 3, alpha=0.2), abs=0)
    with pytest.raises(ValueError, match="^no data$"):
        stats.bootstrap_ci([], np.mean)


def test_bootstrap_can_draw_the_first_row():
    data = [1.0] + [0.0] * 4
    drawn = []
    stats.bootstrap_ci(data, lambda r: drawn.append(r.max()) or 0.0, n_boot=50)
    assert max(drawn) == 1.0


def test_one_row_bootstrap_is_fine():
    assert stats.bootstrap_ci([0.3], np.mean, 20) == pytest.approx([0.3, 0.3])


def test_pass_at_k_contract():
    with pytest.raises(ValueError, match="^need 0 <= c <= n and 1 <= k <= n, got n=3 c=4 k=1$"):
        stats.pass_at_k(3, 4, 1)
    assert stats.pass_at_k(5, 3, 3) == 1.0
    assert stats.pass_at_k(5, 1, 2) == pytest.approx(1 - math.comb(4, 2) / math.comb(5, 2))
    s = stats.pass_at_k_summary([(5, 1), (5, 4), (5, 0), (5, 2), (5, 5)], 2)
    assert set(s) == {"k", "value", "se", "ci95_normal", "ci95_bootstrap", "n_questions"}
    per_q = [stats.pass_at_k(5, c, 2) for c in (1, 4, 0, 2, 5)]
    assert s["k"] == 2 and s["n_questions"] == 5
    assert s["ci95_normal"] == stats.normal_ci(s["value"], s["se"])
    assert s["ci95_bootstrap"] == reference_bootstrap(per_q, np.mean, 2000, 1)


def test_paired_difference_contract():
    a = NOISY
    b = [x * 0.5 + 0.1 * (i % 3) for i, x in enumerate(NOISY)]
    p = stats.paired_difference(a, b)
    assert set(p) >= {"ci95_paired", "ci95_unpaired", "ci95_bootstrap", "correlation", "n_questions"}
    assert p["n_questions"] == len(a)
    assert p["correlation"] == pytest.approx(float(np.corrcoef(a, b)[0, 1]))
    d = np.asarray(a) - np.asarray(b)
    assert p["ci95_bootstrap"] == reference_bootstrap(d, np.mean, 2000, 1)
    with pytest.raises(ValueError, match="^a and b must score the same questions$"):
        stats.paired_difference([1, 0], [1])


@pytest.mark.parametrize("a,b", [([1, 1, 1], [0, 1, 0]), ([0, 1, 0], [1, 1, 1]), ([2, 2, 2], [2, 2, 2])])
def test_paired_difference_correlation_needs_spread_on_both_sides(a, b):
    assert stats.paired_difference(a, b)["correlation"] is None


def test_paired_difference_correlation_with_small_spread():
    a, b = [0.1, 0.2, 0.3, 0.25], [0.3, 0.1, 0.2, 0.2]
    assert stats.paired_difference(a, b)["correlation"] == pytest.approx(float(np.corrcoef(a, b)[0, 1]))


def test_proportion_summary_contract():
    s = stats.proportion_summary(NOISY)
    assert set(s) == {"value", "se", "ci95_normal", "ci95_bootstrap", "n"}
    assert s["ci95_normal"] == stats.normal_ci(s["value"], s["se"])
    assert s["ci95_bootstrap"] == reference_bootstrap(NOISY, np.mean, 2000, 1)


def test_agreement_report_contract():
    j = [1, 0, 1, 1, 0, 0, 1, 0, 1, 1]
    t = [1, 0, 0, 1, 0, 1, 1, 0, 1, 0]
    r = stats.agreement_report(j, t)
    assert r["n"] == 10
    pairs = np.stack([j, t], axis=1)
    assert r["agreement"]["ci95_bootstrap"] == reference_bootstrap(
        pairs, lambda x: stats.percent_agreement(x[:, 0], x[:, 1]), 2000, 1)
    assert r["kappa"]["ci95_bootstrap"] == reference_bootstrap(
        pairs, lambda x: stats.cohen_kappa(x[:, 0], x[:, 1]), 2000, 1)


def reference_percentile(vals, alpha=0.05):
    v = np.asarray(vals, dtype=float)
    v = v[~np.isnan(v)]
    return [float(x) for x in np.quantile(v, [alpha / 2, 1 - alpha / 2])]


def test_cluster_bootstrap_matches_reference_and_defaults():
    clusters = [0, 0, 1, 2, 2, 2, 3, 4, 4, 5, 6, 6]
    x = np.asarray(NOISY)
    got = stats.cluster_bootstrap_ci(clusters, lambda idx: float(x[idx].mean()))
    groups = [np.flatnonzero(np.asarray(clusters) == c) for c in dict.fromkeys(clusters)]
    rng = np.random.default_rng(1)
    vals = []
    for _ in range(2000):
        picks = rng.integers(0, len(groups), len(groups))
        vals.append(float(x[np.concatenate([groups[g] for g in picks])].mean()))
    assert got == reference_percentile(vals)
    with pytest.raises(ValueError, match="^no data$"):
        stats.cluster_bootstrap_ci([], np.mean)


def test_stratified_bootstrap_matches_reference_and_defaults():
    strata = ["a"] * 6 + ["b"] * 6
    x = np.asarray(NOISY)
    got = stats.stratified_bootstrap_ci(strata, lambda idx: float(x[idx].mean()))
    groups = [np.flatnonzero(np.asarray(strata) == s) for s in ("a", "b")]
    rng = np.random.default_rng(1)
    vals = [float(x[np.concatenate([g[rng.integers(0, g.size, g.size)] for g in groups])].mean())
            for _ in range(2000)]
    assert got == reference_percentile(vals)
    assert stats.stratified_bootstrap_ci(["a"], lambda idx: 0.5, 10) == [0.5, 0.5]
    with pytest.raises(ValueError, match="^no data$"):
        stats.stratified_bootstrap_ci([], np.mean)


def test_mcnemar_exact_values():
    a = [True] * 8 + [False] * 2
    b = [False] * 8 + [True] * 2
    r = stats.mcnemar_exact(a, b)
    assert (r["a_only"], r["b_only"]) == (8, 2)
    assert r["p_value"] == pytest.approx(2 * (1 + 10 + 45) / 2**10)
    assert stats.mcnemar_exact([True], [True])["p_value"] == 1.0
    with pytest.raises(ValueError, match="^a and b must score the same items$"):
        stats.mcnemar_exact([True], [True, False])
