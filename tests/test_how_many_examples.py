import numpy as np
import pytest

from verifier.analysis.how_many_examples import accepted, counts, survives


def test_every_choice_of_examples_counts_the_same():
    assert survives([True, True, False], 1) == pytest.approx(2 / 3)
    assert survives([True, True, False], 2) == pytest.approx(1 / 3)  # one of the three pairs
    assert survives([True, True, False], 8) == 0  # all of them
    assert survives([], 3) == 1 and survives([False], 0) == 1  # nothing to fail
    assert survives([True, False], 1, first=True) == 1 and survives([True, False], 2, first=True) == 0


def test_the_reference_is_believed_only_if_it_passes_the_same_examples():
    cand, ref = [True, True, True], [True, False, True]
    assert accepted(cand, ref, True, 1) == (1, 1)
    assert accepted(cand, ref, None, 1) == (1, 1)  # a reference without a verdict is ignored
    assert accepted(cand, ref, False, 1) == (1, pytest.approx(1 / 3))  # rejected whenever one of the two examples that the reference passes is drawn
    assert accepted(cand, ref, False, 3) == (1, 1)  # with all three the reference is ignored
    assert accepted(cand, ref, False, 0) == (1, 0)  # without an example nothing speaks against the reference
    assert accepted([], [], False, 2) == (1, 0)


def test_expected_counts():
    x = counts([("a", True, 0.75), ("a", False, 0.5), ("b", False, 1.0)])
    assert np.allclose(x["a"], [0.75, 0.25, 0.5, 0.5]) and np.allclose(x["b"], [0, 0, 1, 0])
