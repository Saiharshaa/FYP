"""The table of open verifiers on the older benchmarks (X3-X7, M3, M4)."""
import numpy as np
import pytest

from verifier.analysis.open_models import HE, MB, PLAIN, SWAPPED, better_prompt, decide, error_gain, mean_gain, total_error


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


def test_better_prompt_is_the_one_that_reads_better():
    reference, good, bad = [5, 0, 0, 5], [5, 0, 0, 5], [5, 0, 5, 0]  # MCC 1, 1 and 0
    a, b = np.array([reference + good] * 3), np.array([reference + bad] * 3)
    assert better_prompt(a, b) is a and better_prompt(b, a) is a
    assert mean_gain({("A", "x"): better_prompt(a, b)}, n=50)["mean"] == pytest.approx(0)  # the reference gains 1 over the worse prompt, 0 over the better
    with pytest.raises(ValueError):
        better_prompt(a, np.array([bad + bad] * 3))  # another reference


def test_total_error_ignores_the_share_of_correct_code():
    few, many = np.array([8, 2, 3, 7]), np.array([80, 20, 3, 7])  # FRR 20% and FAR 30% in both, with ten times as much correct code in the second
    assert total_error(few) == pytest.approx(0.5) and total_error(many) == pytest.approx(0.5)
    r = error_gain(np.array([[5, 0, 0, 5, 4, 1, 2, 3]] * 6), n=50)  # the reference makes no mistake, reading 20% + 40%
    assert r["reference"] == 0 and r["reading"] == pytest.approx(0.6) and r["diff"] == pytest.approx(-0.6) and r["ci"] == pytest.approx([-0.6, -0.6])
