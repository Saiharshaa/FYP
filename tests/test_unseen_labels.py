from verifier.analysis import unseen_labels as ul


def c(r1, a, b, clear=True):
    return {"r1": r1, "a": a, "b": b, "b_clear": clear}


def test_majority_and_strict_rules():
    assert ul.majority(c("genuine", "contested", "genuine")) == "genuine"
    assert ul.majority(c("genuine", "contested", "slow")) == "contested"  # no majority: the cautious choice
    assert ul.strict(c("contested", "contested", "contested")) == "contested"
    assert ul.strict(c("contested", "contested", "contested", clear=False)) == "genuine"
    assert ul.strict(c("contested", "contested", "slow")) == "slow"
