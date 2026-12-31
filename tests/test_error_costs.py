import numpy as np
import pytest

from verifier.analysis.error_costs import by_problem, cheapest_reading, one_set, spans, worth

KS = np.array([0.5, 1.0, 1.5, 4.0])
# problem x [tp, fn, fp, tn]: 6 correct and 4 incorrect candidates in all
REF = np.array([[3, 0, 0, 2], [2, 1, 1, 1]], float)
READ = np.array([[3, 0, 1, 1], [3, 0, 2, 0]], float)


def test_costs_by_hand():
    d = one_set(REF, {"CORRECT first": READ}, ks=KS, n=200)
    fixed = [min(k * 4, 6) for k in KS]  # accept all: 4 false accepts; reject all: 6 false rejects
    assert d["cost"]["reference"] == pytest.approx([(k * 1 + 1) / f for k, f in zip(KS, fixed)])
    assert d["cost"]["CORRECT first"] == pytest.approx([(k * 3 + 0) / f for k, f in zip(KS, fixed)])
    assert (d["problems"], d["candidates"], d["share_correct"]) == (2, 10, 0.6)
    assert d["cheapest"] == [[1.0, 4.0]]  # at 0.5 both cost 1.5


def test_far_plus_frr_is_one_value_of_k():
    k = 6 / 4
    d = one_set(REF, {"CORRECT first": READ}, ks=np.array([k]), n=50)
    assert d["cost"]["reference"][0] == pytest.approx(1 / 4 + 1 / 6)
    assert d["cost"]["CORRECT first"][0] == pytest.approx(3 / 4 + 0 / 6)


def test_worth_is_where_a_check_beats_both_fixed_answers():
    w = np.random.default_rng(0).multinomial(2, [0.5, 0.5], size=500)
    d = worth(REF, w)
    assert d["wrong_among_accepted"] == pytest.approx(1 / 6) and (d["from"], d["up_to"]) == (pytest.approx(1 / 3), pytest.approx(5.0))
    for k in (0.3, 0.4, 4.9, 5.1):
        assert (k * 1 + 1 < min(k * 4, 6)) == (d["from"] < k < d["up_to"])
    assert d["up_to_ci"][0] <= d["up_to"] and d["up_to_ci"][1] is None  # one problem alone has no false accept
    blind = worth(np.array([[3, 3, 2, 2]], float), np.ones((5, 1)))  # accepts half of each kind
    assert blind["from"] == pytest.approx(blind["up_to"])


def test_cheapest_reading_tries_every_cutoff():
    h = np.random.default_rng(3).integers(0, 4, size=(2, 2, 5)).astype(float)  # draws x (incorrect, correct) x level
    got = cheapest_reading(h, KS)
    for i in range(2):
        for j, k in enumerate(KS):
            assert got[i, j] == min(k * h[i, 0, c:].sum() + h[i, 1, :c].sum() for c in range(6))


def test_a_better_cutoff_can_take_the_lead_away():
    h = np.zeros((2, 2, 2))
    h[:, 0, 0], h[:, 1, 1] = [2, 2], [3, 3]  # the scores separate the two kinds perfectly
    d = one_set(REF, {"CORRECT first": READ}, {"any": h}, ks=KS, n=200)
    assert d["cost"]["best cut-off"] == [0, 0, 0, 0] and d["cheapest"] and d["cheapest_with_cutoff"] == [] == d["clearly_cheapest_with_cutoff"]


def test_spans_and_checks():
    assert spans(KS, np.array([True, False, True, True])) == [[0.5, 0.5], [1.5, 4.0]] and spans(KS, np.zeros(4, bool)) == []
    with pytest.raises(ValueError):
        one_set(REF, {"CORRECT first": READ + [1, 0, 0, 0]}, ks=KS, n=10)
    assert by_problem({"a:P/1": 1, "b:P/2": 2}) == {"P/1": 1, "P/2": 2}
    with pytest.raises(ValueError):
        by_problem({"a:P/1": 1, "b:P/1": 2})
