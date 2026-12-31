"""The vote across different models, on made-up verdicts."""
import pytest

from verifier.analysis import model_vote as mv
from verifier.analysis.metrics import Item


def says(*verdicts, seed=0):
    return [Item("set:P/1", f"c{n}#s{seed}", n % 2 == 0, v) for n, v in enumerate(verdicts)]


def test_two_of_three_decide_and_no_verdict_is_a_reject():
    a, b, c = says(True, True, None, True), says(True, False, True, None, seed=1), says(False, False, True, None, seed=2)
    v = mv.vote([a, b, c])
    assert [i.verdict for i in v] == [True, False, True, False] and [i.correct for i in v] == [True, False, True, False] and v[0].candidate_id == "c0"
    assert [i.verdict for i in mv.vote([a, b])] == [True, False, False, False]  # of two, both have to accept


def test_the_members_must_have_judged_the_same_candidates():
    with pytest.raises(ValueError):
        mv.vote([says(True, True), says(True, True, True)])


def test_the_table_names_the_best_member_and_the_vote():
    r, c = {"far": 0.2, "frr": 0.1, "mcc": 0.7}, {"diff": 0.01, "ci": [-0.05, 0.07]}
    way = {"members": {m: r for m in mv.OPEN}, "vote": r, "best member": "14B", "vote minus best member": c, "vote minus examples": c, "vote minus 7B": c}
    text = mv.markdown({"open models, X": {"models": list(mv.OPEN), "examples": r, "ways": {"reference": way}, "7B, vote over three seeds": {"reference": r, "three models minus three seeds": c}}})
    assert "| reference | 20% / 10% / 0.70 |" in text and "+0.01 [-0.05, +0.07] (14B)" in text and "voting over three seeds: 20% / 10% / 0.70" in text
