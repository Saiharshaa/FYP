"""Correction for the number of tests: Holm by hand, and the statistic for total errors."""
import subprocess
import sys

import numpy as np
import pytest

from verifier.analysis.multiplicity import STATS, holm, p_value


def test_holm_by_hand():
    p = holm({"a": 0.01, "b": 0.04, "c": 0.03})
    assert p == {"a": pytest.approx(0.03), "c": pytest.approx(0.06), "b": pytest.approx(0.06)}  # b: 1 x 0.04, raised to the value before it


def test_p_value_is_twice_the_smaller_tail():
    draws = np.array([-1.0] + [1.0] * 98)
    assert p_value(draws) == pytest.approx(2 * 2 / 100)
    assert p_value(np.array([-1.0, 1.0])) == 1.0


def test_total_error_reference_minus_reading():
    # incorrect code: 10 judged, 1 wrong; correct code: 20 judged, 2 wrong; then reading: 10 and 5, 20 and 4
    row = np.array([10, 1, 20, 2, 10, 5, 20, 4], dtype=float)
    assert STATS["total error"](row) == pytest.approx((0.1 + 0.1) - (0.5 + 0.2))
    assert np.isnan(STATS["total error"](np.zeros(8)))  # a resample without solved problems is dropped


def test_a_share_is_measured_from_its_own_limit():
    turns = np.array([[17, 20]], dtype=float)
    assert STATS["share"](turns)[0] == pytest.approx(-0.05) and STATS["share 80"](turns)[0] == pytest.approx(0.05)


@pytest.mark.parametrize("name", ["statement_examples", "multiplicity", "shared_mistakes", "team"])
def test_the_modules_around_the_register_can_be_imported_first(name):
    """The register's module reads the results of these, and some of them use its helpers. Each must still work when it is the first one to be imported."""
    assert subprocess.run([sys.executable, "-c", f"import verifier.analysis.{name}"], capture_output=True).returncode == 0
