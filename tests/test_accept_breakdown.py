from verifier.analysis.accept_breakdown import tally


def test_counts_accepts_by_label_and_names_the_top_problem():
    kind = {("P/1", "0"): "contested", ("P/1", "1"): "contested", ("P/2", "0"): "contested", ("P/3", "0"): "genuine"}
    v = {(*k, 0): (False, True) for k in kind} | {("P/4", "0", 0): (True, True)}
    t = tally(v, kind)
    assert t["accepted"] == 4 and t["far"] == 1
    assert t["by_label"]["contested"] == {"accepted": 3, "of": 3, "problems": 2, "top": ["P/1", 2]}
    assert t["without_contested"] == {"accepted": 1, "incorrect": 1, "far": 1.0}
