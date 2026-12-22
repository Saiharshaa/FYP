from math import isclose

from verifier.analysis.plan_checks import binom_upper, confusion_counts, independent, selection, subtle


def x(problem, ok, acc, subtle_=False, seed=0):
    return {"problem": problem, "seed": seed, "ok": ok, "acc": acc, "subtle": subtle_, "timeout": False, "pass_rate": .5}


def test_independent_matches_limits():
    assert isclose(independent(3, 10, 1.0, 0.0), 1.0)      # perfect verifier
    assert isclose(independent(3, 10, 1.0, 1.0), 0.3)      # accepts all = random
    assert isclose(independent(3, 10, 0.0, 0.0), 0.3)      # rejects all = random
    assert abs(independent(3, 10, 0.4, 0.4) - 0.3) < 1e-9  # J = 0 gives no gain


def test_subtle_split_and_selection():
    xs = [x("a", False, True, True), x("a", False, False, False), x("a", True, True, True),
          x("b", False, True, True), x("b", False, False, False), x("b", True, True, True)]
    s = subtle(xs)
    assert (s["far_subtle"], s["far_obvious"], s["n_subtle"], s["n_obvious"]) == (1.0, 0.0, 2, 2)
    assert isclose(selection(xs)["youden_j"], 0.5)
    assert isclose(selection(xs)["gain_observed"], (0.5 - 1 / 3) / (1 - 1 / 3))


def test_confusion_and_binomial():
    c = confusion_counts([x("a", True, True), x("a", False, True), x("a", False, False), x("a", True, False)])
    assert (c["tp"], c["fp"], c["tn"], c["fn"], c["mcc"]) == (1, 1, 1, 1, 0.0)
    assert abs(binom_upper(0, 100) - 0.0362) < 5e-4        # known Clopper-Pearson value
