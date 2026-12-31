"""Models from three other makers. All data here is made up."""
import numpy as np
import pytest

from verifier.analysis import more_makers as mm
from verifier.analysis.metrics import Item

P = 12  # problems with two right and two wrong programs each; the last one prints no example


def fake(monkeypatch, says, ref_ok=lambda x, s, p: True, examples_stop=lambda p, c: False, gone=()):
    """says(x, strategy, seed, problem, right) -> verdict"""
    def load_items(results, runs, strategy, seed):
        x = runs[0].removeprefix("verify-heldout-mac-")
        return [Item(f"heldout:P/{p}", f"c{c}#s{seed}", c < 2, says(x, strategy, seed, p, c < 2)) for p in range(P) for c in range(4)]

    def passed(results, corpora):
        if corpora == [mm.CORPUS]:
            return {f"P/{p}": {f"c{c}": not examples_stop(p, c) for c in range(4)} for p in range(P - 1)}
        return {f"P/{p}": {f"gen-heldout-mac-{x}-s{s}": ref_ok(x, s, p) for x in mm.MODELS.values() for s in (0, 1)} for p in range(P - 1)}
    monkeypatch.setattr(mm, "load_items", load_items)
    monkeypatch.setattr(mm, "passed", passed)
    monkeypatch.setattr(mm, "left_out", lambda results, models=mm.MODELS: {m: "why" for m in gone})


def good_reference(x, strategy, seed, p, right):
    if strategy == mm.REF:
        return right
    return True if strategy == mm.PLAIN else (right or p % 2 == 0)  # CORRECT first accepts all, INCORRECT first misses half of the wrong ones


def test_the_mean_counts_every_model_once(monkeypatch):
    def says(x, strategy, seed, p, right):  # only one of the three has a reference that finds the wrong programs
        return right if strategy == mm.REF and x == "xphi" else (True if strategy == mm.REF else good_reference(x, strategy, seed, p, right))
    fake(monkeypatch, says)
    t = mm.tables("r", mm.MODELS, [0], mm.REFS)
    d = mm.compare(t, *mm.TESTS["V1"])
    one = [d["by model"][m]["diff"] for m in mm.MODELS]
    assert d["diff"] == pytest.approx(np.mean(one)) and one[2] > 0 > one[0] == one[1]


def test_all_five_hold_when_the_reference_is_perfect(monkeypatch):
    fake(monkeypatch, good_reference, examples_stop=lambda p, c: c == 3)  # the examples stop one of the two wrong programs
    t = mm.tables("r", mm.MODELS, [0], mm.REFS)
    got = {k: mm.compare(t, *v) for k, v in mm.TESTS.items()}
    assert got["V1"]["holds"] and got["V2"]["holds"] and got["V5"]["holds"]
    assert got["V3"]["diff"] == pytest.approx(0.5) and got["V3"]["holds"]
    x = mm.levels(t)["Gemma"]
    assert x["checked"] == {"far": 0, "frr": 0, "mcc": 1} and x[mm.BETTER] == x[mm.FIRST] and x[mm.SECOND]["far"] == 1


def test_the_better_order_is_chosen_for_each_model(monkeypatch):
    def says(x, strategy, seed, p, right):
        better = mm.PLAIN if x == "xgemma" else mm.SWAPPED
        return right if strategy in (better, mm.REF) else True
    fake(monkeypatch, says)
    t = mm.tables("r", mm.MODELS, [0], mm.REFS)
    assert (t["Gemma"][mm.BETTER] == t["Gemma"][mm.SECOND]).all() and (t["Phi-4"][mm.BETTER] == t["Phi-4"][mm.FIRST]).all()
    assert not mm.compare(t, *mm.TESTS["V4"])["holds"]  # the examples stop nothing here, reading in the better order is perfect


def test_a_reference_that_fails_an_example_is_ignored(monkeypatch):
    def says(x, strategy, seed, p, right):
        return False if strategy == mm.REF and p < 3 else good_reference(x, strategy, seed, p, right)
    fake(monkeypatch, says, ref_ok=lambda x, s, p: p >= 3)
    x = mm.levels(mm.tables("r", mm.MODELS, [0], mm.REFS))["Gemma"]
    assert x["reference"]["frr"] == pytest.approx(3 / P) and x["checked"]["frr"] == 0 and x["checked"]["far"] == pytest.approx(3 / P)


def test_both_seeds_keep_the_rules_comparable(monkeypatch):
    def says(x, strategy, seed, p, right):
        return right if strategy != mm.REF or seed == 0 else True
    fake(monkeypatch, says)
    t = mm.tables("r", mm.MODELS, [0, 1], mm.REFS)["Gemma"]
    assert len({r.sum() for r in t.values()}) == 1 and mm.levels({"Gemma": t})["Gemma"]["reference"]["far"] == 0.5


def test_a_reference_without_example_results_is_an_error(monkeypatch):
    fake(monkeypatch, good_reference)
    was = mm.passed
    monkeypatch.setattr(mm, "passed", lambda r, c: {p: v for p, v in was(r, c).items() if c == [mm.CORPUS] or p != "P/4"})
    with pytest.raises(ValueError, match="P/4"):
        mm.tables("r", mm.MODELS, [0], mm.REFS)


def test_what_the_register_takes(monkeypatch):
    fake(monkeypatch, good_reference, gone=("Phi-4",))
    sign, stat, x = mm.registered("r", "V3")
    assert (sign, stat, x.shape) == (1, "mean far", (P, 16)) and mm.MEAN["far"](x.sum(axis=0)) == pytest.approx(0.5)
