"""The table of open verifiers on the older benchmarks (X3-X7, M3, M4)."""
import numpy as np
import pytest

from verifier.analysis.open_models import HE, MB, PLAIN, SWAPPED, decide, mean_gain


def cell(mcc_ci, far_ci=(-0.1, 0.1)):
    return {"mcc": {"ci": list(mcc_ci)}, "far": {"ci": list(far_ci)}}


def test_decisions_need_an_interval_clear_of_zero():
    cells = {("DeepSeek", MB, SWAPPED): cell((0.01, 0.2)), ("DeepSeek", MB, PLAIN): cell((-0.01, 0.2)), ("14B", HE, SWAPPED): cell((0.0, 0.3), (-0.3, -0.01))}
    assert decide(cells) == {"X3": True, "X4": False, "M3": False, "M4": True}
    other = {("7B", MB, PLAIN): cell((0.1, 0.3)), ("14B", MB, PLAIN): cell((-0.2, 0.1)), ("14B", HE, PLAIN): cell((0.02, 0.3)), ("7B", HE, PLAIN): cell((0.2, 0.5))}
    assert decide(other) == {"X5": True, "X6": False, "X7": True}  # the 7B's held-out pair was known and is only described


def test_mean_gain_weights_every_pair_equally():
    good, bad = [5, 0, 0, 5], [5, 0, 5, 0]                        # MCC 1, and 0 by convention
    better, same = np.array([good + bad] * 4), np.array([good + good] * 4)
    r = mean_gain({("A", "x"): better, ("B", "x"): same, ("A", "y"): np.array([good + bad] * 9), ("B", "y"): np.array([good + good] * 9)}, n=200)
    assert r["pairs"] == 4 and r["mean"] == pytest.approx(0.5) and r["ci"] == pytest.approx([0.5, 0.5])
    with pytest.raises(ValueError):
        mean_gain({("A", "x"): better, ("B", "x"): same[:3]}, n=10)
