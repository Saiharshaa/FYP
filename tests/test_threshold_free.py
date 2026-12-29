"""The area under the ROC curve and the vote rules, on numbers small enough to follow by hand."""
import numpy as np
import pytest

from verifier.analysis.threshold_free import auc, compare, single, total

H = np.array([[2, 1, 1], [0, 1, 3]], float)  # incorrect candidates with 0, 1, 2 accepting verdicts, then correct ones


def test_auc():
    # correct with 1 accept: beats 2 of 4, ties 1 -> 2.5; correct with 2 accepts: beats 3, ties 1 -> 3.5 each. (2.5 + 3 * 3.5) / 16
    assert auc(H) == pytest.approx(13 / 16)
    assert auc(np.array([[4, 0, 0], [0, 0, 4]], float)) == 1.0 and auc(np.array([[1, 1, 1], [1, 1, 1]], float)) == 0.5


def test_vote_rules():
    assert total(H, 1) == pytest.approx(2 / 4 + 0 / 4) and total(H, 2) == pytest.approx(1 / 4 + 1 / 4)
    assert single(H) == pytest.approx((1 * 0.5 + 1) / 4 + (1 * 0.5) / 4)  # the mean over the two verdicts


def test_a_stricter_copy_is_not_better():
    # the second strategy ranks the candidates the same way, so the areas are equal although its rates differ
    a = np.array([[[2, 0, 0, 0], [0, 0, 0, 2]]] * 5, float)
    b = np.array([[[0, 0, 2, 0], [0, 0, 0, 2]]] * 5, float)
    d = compare(a, b)
    assert d["auc_difference"] == {"value": 0.0, "ci": [0.0, 0.0]}
    assert d["far_if_every_reading_accepts"] == 0.0
