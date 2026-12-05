"""Property tests for the verdict parsers and the statistics."""

import math
import string

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from calibra_eval.diff import paired_accuracy
from calibra_eval.human import combine, parse_tri
from calibra_eval.judge import parse_pairwise, parse_pointwise
from calibra_eval.stats import cohen_kappa, mcnemar_exact, pass_at_k, percent_agreement

# Text that holds no standalone letter A, B or C and no "correct"-like first word.
NOISE = st.text(alphabet=string.digits + " .,:;!?-\n", max_size=40)
SEP = st.sampled_from(" .,:;!?\n")  # a letter followed by a digit is not a standalone letter
CASE = st.sampled_from([str.upper, str.lower, str.title])
bools = st.lists(st.booleans(), min_size=1, max_size=60)


@given(lead=st.text(alphabet=" *\"'`-:#\n", max_size=5), case=CASE, rest=NOISE)
def test_pointwise_reads_only_the_first_word(lead, case, rest):
    assert parse_pointwise(lead + case("correct") + rest) is True
    assert parse_pointwise(lead + case("incorrect") + rest) is False
    assert parse_pointwise(lead + case("not") + " correct" + rest) is None


@given(letter=st.sampled_from("AB"), case=st.booleans(), sep=SEP, rest=NOISE)
def test_pairwise_finds_the_letter(letter, case, sep, rest):
    text = (letter if case else letter.lower()) + sep + rest
    assert parse_pairwise(text) == letter
    assert parse_pairwise(rest) is None


@given(letter=st.sampled_from("ABC"), before=st.sampled_from(["", "B is long. ", "A or C? "]), rest=NOISE)
def test_tri_prefers_the_bracketed_verdict(letter, before, rest):
    assert parse_tri(before + f"[[{letter}]]" + rest) == letter


SWAP = {"A": "B", "B": "A", "C": "C"}
ROLE = {"model_a": "model_b", "model_b": "model_a", "tie": "tie", None: None}


@given(first=st.sampled_from(["A", "B", "C", None]), swapped=st.sampled_from(["A", "B", "C", None]))
def test_combine_is_order_symmetric(first, swapped):
    out = combine(first, swapped)
    assert out in {"model_a", "model_b", "tie", None}
    # Swapping which answer is "a" must swap the winner and nothing else.
    assert combine(swapped, first) == ROLE[out]
    if first is not None and swapped == SWAP[first] and first != "C":
        assert out == ("model_a" if first == "A" else "model_b")


@given(a=bools, data=st.data())
def test_mcnemar_is_symmetric_and_a_probability(a, data):
    b = data.draw(st.lists(st.booleans(), min_size=len(a), max_size=len(a)))
    ab, ba = mcnemar_exact(a, b), mcnemar_exact(b, a)
    assert 0.0 <= ab["p_value"] <= 1.0
    assert ab["p_value"] == ba["p_value"] and ab["a_only"] == ba["b_only"]
    assert mcnemar_exact(a, a)["p_value"] == 1.0


@given(x=st.lists(st.sampled_from(["y", "n", "m"]), min_size=2, max_size=50), data=st.data())
def test_agreement_and_kappa_ranges(x, data):
    y = data.draw(st.lists(st.sampled_from(["y", "n", "m"]), min_size=len(x), max_size=len(x)))
    assert 0.0 <= percent_agreement(x, y) <= 1.0
    k = cohen_kappa(x, y)
    assert math.isnan(k) or -1.0 - 1e-9 <= k <= 1.0 + 1e-9
    if len(set(x)) > 1:
        assert cohen_kappa(x, x) == 1.0


@given(n=st.integers(1, 30), data=st.data())
def test_pass_at_k_is_a_monotone_probability(n, data):
    c = data.draw(st.integers(0, n))
    values = [pass_at_k(n, c, k) for k in range(1, n + 1)]
    assert all(0.0 <= v <= 1.0 for v in values)
    assert all(v2 >= v1 - 1e-12 for v1, v2 in zip(values, values[1:], strict=False))
    assert values[0] == pytest.approx(c / n)


@settings(max_examples=30, deadline=None)
@given(a=bools, data=st.data())
def test_paired_accuracy_is_antisymmetric(a, data):
    b = data.draw(st.lists(st.booleans(), min_size=len(a), max_size=len(a)))
    groups = data.draw(st.lists(st.sampled_from("xyz"), min_size=len(a), max_size=len(a)))
    ab = paired_accuracy(a, b, groups, "cluster", 1, 200)
    ba = paired_accuracy(b, a, groups, "cluster", 1, 200)
    assert ab["diff"] == -ba["diff"]
    lo, hi = ab["ci95"]
    assert -1.0 <= lo <= hi <= 1.0
