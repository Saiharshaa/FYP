from verifier.analysis import unseen_robustness as ur


def x(p, g, acc):
    return {"problem": p, "group": g, "acc": acc}


def test_equal_weight_gap_counts_each_problem_once():
    xs = [x("a", "genuine", True)] * 9 + [x("b", "genuine", False)] + [x("c", "obvious", False)] * 4
    ur.SIZE.clear()
    ur.SIZE.update({("a", "genuine"): 9, ("b", "genuine"): 1, ("c", "obvious"): 4})
    assert abs(ur.gap(xs) - 0.9) < 1e-9
    assert abs(ur.gap_equal(xs) - 0.5) < 1e-9
    # A problem drawn twice by the bootstrap counts twice.
    assert abs(ur.gap_equal(xs + [x("a", "genuine", True)] * 9) - 2 / 3) < 1e-9


def test_leave_one_out_names_the_problem_that_carries_the_gap():
    xs = [x("a", "genuine", True)] * 5 + [x(f"g{i}", "genuine", False) for i in range(5)] + [x(f"o{i}", "obvious", False) for i in range(9)]
    r = ur.check(xs)
    assert "a" in r["leave_one_out"]["not_above_zero"] and r["leave_one_out"]["lowest_gap"] == 0
