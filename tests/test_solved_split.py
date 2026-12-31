"""Reading against the reference on solved and unsolved problems, on a case small enough to follow by hand."""
import pytest

from verifier.analysis.solved_split import split, table


def _rows(seed, state, read_ok, read_bad, ref_ok, ref_bad):
    """One correct and one incorrect candidate; the last four say whether each strategy accepts them."""
    r = lambda strategy_state, ok, acc: {"id": ("P", "ok" if ok else "bad"), "seed": seed, "ok": ok, "acc": acc, "state": strategy_state}
    return [r(None, True, read_ok), r(None, False, read_bad), r(state, True, ref_ok), r(state, False, ref_bad)]


def test_split_by_the_state_of_the_own_reference():
    problems = {"P1": _rows(0, "right", True, True, True, False),     # solved: reading lets the bug through, the reference does not
                "P2": _rows(0, "wrong", True, False, False, True),    # not solved: reading is right twice, the reference wrong twice
                "P3": _rows(0, "unusable", True, False, False, False)}  # an unusable reference rejects both and counts as not solved
    d = split(table(problems), n=200)
    assert (d["solved"]["reading"], d["solved"]["reference"], d["solved"]["diff"]) == (1.0, 0.0, -1.0)
    assert (d["not_solved"]["reading"], d["not_solved"]["reference"]) == (0.0, pytest.approx(1.5))  # FAR 1/2 + FRR 2/2
    assert d["reading_solved_minus_not"]["diff"] == 1.0
    assert (d["problems"], d["problems_with_an_unsolved_seed"]) == (3, 2)
    assert (d["solved"]["judgements"], d["not_solved"]["judgements"]) == (2, 4)


def test_only_seeds_with_both_strategies_count():
    rows = _rows(0, "right", True, True, True, False) + [r for r in _rows(1, "wrong", True, True, False, True) if r["state"]]  # seed 1: no reading
    x = table({"P1": rows})
    assert x[:, :, 1].sum() == 0 and x[0, 1, 0, :, 0].tolist() == [1, 1]
