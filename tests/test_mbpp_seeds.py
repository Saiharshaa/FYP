import pytest

from verifier.analysis import mbpp_seeds as ms


def fake(problem, seeds):
    keys = [(problem, c, s) for c in "01" for s in seeds]
    return {ms.READ: {k: (k[1] == "0", True) for k in keys}, ms.REF: {k: (k[1] == "0", k[1] == "0") for k in keys}}


def test_pools_three_seeds(monkeypatch):
    runs = {"a": fake("P/1", [0]), "b": fake("P/1", [1, 2]), "c": fake("P/2", [0]), "d": fake("P/2", [1, 2])}
    monkeypatch.setattr(ms, "RUNS", {"x": ("a", "b"), "y": ("c", "d")})
    monkeypatch.setattr(ms, "verdicts", lambda results, run: runs[run])
    v = ms.load("results")
    assert ms.compare(v)["calls"] == 12 and ms.compare(v, (1, 2))["calls"] == 8
    assert ms.compare(v)["difference"]["mcc"]["diff"] == 1
    g = ms.gaps(v, {("P/1", "1"): "genuine", ("P/2", "1"): "obvious"})
    assert g["D3_reading"]["gap"] == 0 and g["D4_reference"]["far"]["genuine"] == 0


def test_refuses_an_unfinished_seed(monkeypatch):
    runs = {"a": fake("P/1", [0]), "b": fake("P/1", [1])}
    monkeypatch.setattr(ms, "RUNS", {"x": ("a", "b")})
    monkeypatch.setattr(ms, "verdicts", lambda results, run: runs[run])
    with pytest.raises(ValueError, match="three seeds"):
        ms.load("results")
