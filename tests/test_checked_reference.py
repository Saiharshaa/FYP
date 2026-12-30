import pytest

from verifier.analysis import checked_reference as cr
from verifier.analysis.metrics import Item

OK = {"P/1": {"a": True, "b": True, "c": False}, "P/2": {"a": True, "b": False}}


def items(seed, v1, v2, v3=(True, False)):
    rows = [("P/1", c, y, v) for c, y, v in zip("abc", (True, False, False), v1)] + [("P/2", c, y, v) for c, y, v in zip("ab", (True, False), v2)] + [("P/3", c, y, v) for c, y, v in zip("ab", (True, False), v3)]
    return [Item(f"set:{p}", f"{c}#s{seed}", y, v) for p, c, y, v in rows]


def test_a_reference_that_fails_the_examples_is_ignored():
    x = items(0, (False, True, True), (False, True))
    assert [i.verdict for i in cr.checked(x, OK, {"P/1": True, "P/2": False})] == [False, True, False, True, False, True, False]


def test_no_usable_verdict_means_the_examples_decide():
    x = items(0, (None, None, None), (True, True), (None, None))
    assert [i.verdict for i in cr.checked(x, OK, {"P/1": True, "P/2": True})] == [True, True, False, True, False, True, True]


def test_first_attempt_that_passes_is_used():
    by = [items(0, (False, True, True), (None, None)), items(1, (True, False, True), (None, None)), items(2, (True, True, True), (True, False))]
    got, found, n = cr.attempts(by, [{"P/1": False, "P/2": True}, {"P/1": True, "P/2": True}, {"P/1": True, "P/2": True}])
    assert n == {"P/1": 2, "P/2": 3, "P/3": 1} and all(found.values())
    assert {(i.problem_id, i.candidate_id): i.verdict for i in got}["set:P/1", "a"] is True
    _, found, n = cr.attempts(by, [{"P/1": False, "P/2": True}] * 3)
    assert found["P/1"] is False and n["P/1"] == 3


def test_picking_falls_back_level_by_level():
    top, base = items(0, (False, False, False), (False, False), (True, False)), items(0, (True, True, False), (False, False), (True, True))
    assert cr.solved([top, base]) == {"P/1": 0.5, "P/2": 0.5, "P/3": 1.0}
    assert cr.solved([top])["P/1"] == pytest.approx(1 / 3)
    s = cr.shares(cr.solved([top, base]), cr.solved([base]))
    assert s["solved"] == pytest.approx(2 / 3) and s["minus examples"] == pytest.approx(0.5 / 3)
