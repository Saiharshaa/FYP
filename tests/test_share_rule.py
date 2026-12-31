"""The one-number rule on cases small enough to follow by hand."""
from collections import Counter

import pytest

from verifier.analysis.share_rule import better, coin, fit, from_a_sample, off_by, outcome, share


def test_a_wrong_reference_as_good_as_a_coin_leaves_only_the_right_ones():
    # eight right references that never err, one wrong one that accepts half of everything, one unusable one that rejects everything
    right = Counter({("n", "right"): 8, ("ref", True, "right", True): 80, ("ref", False, "right", False): 80})
    wrong = Counter({("n", "wrong"): 1, ("ref", True, "wrong", True): 5, ("ref", True, "wrong", False): 5, ("ref", False, "wrong", True): 5, ("ref", False, "wrong", False): 5})
    unusable = Counter({("n", "unusable"): 1, ("ref", True, "unusable", False): 10, ("ref", False, "unusable", False): 10})
    counts = [right, wrong, unusable]
    assert share(sum(counts, Counter())) == pytest.approx(0.8)
    assert coin(counts) == pytest.approx(1.0)
    assert off_by(1.0)(counts) == pytest.approx(0.0)  # FAR 0.05 + FRR 0.15 = 1 - 0.8
    assert off_by(0.9)(counts) == pytest.approx(-0.08)


def test_fit_goes_through_the_origin():
    assert fit([(0.5, 0.45), (1.0, 0.9)]) == pytest.approx(0.9)


def test_outcomes_fixed_in_advance():
    assert outcome(0.05, (-0.02, 0.12)) == "held" and outcome(-0.03, (-0.05, -0.01)) == "held"  # close enough, whatever the interval
    assert outcome(0.08, (0.01, 0.15)) == "failed"
    assert outcome(-0.08, (-0.2, 0.04)) == "inconclusive"
    assert better({"reading": 0.4, "predicted": 0.3, "observed": 0.5}) == {"by_rule": "reference", "observed": "reading"}


def test_a_sample_of_identical_problems_predicts_the_rest_exactly():
    # every problem has one right reference, one correct and one incorrect candidate, and no error: r = 1 and total error 0 everywhere
    per = {f"P{i}": [Counter({("n", "right"): 1, ("ref", True, "right", True): 1, ("ref", False, "right", False): 1})] for i in range(8)}
    assert from_a_sample(per, 1.0, 4, draws=20) == {"rule": pytest.approx(0.0), "direct": pytest.approx(0.0)}
    assert from_a_sample(per, 0.9, 4, draws=20)["rule"] == pytest.approx(0.1)  # a wrong constant is off by 0.1 on every draw
    assert from_a_sample(per, 1.0, 5) is None  # a sample must not be larger than the rest
