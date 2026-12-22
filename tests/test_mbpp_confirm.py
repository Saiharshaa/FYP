import pytest

from verifier.analysis import mbpp_confirm as mc


def fake(problems, seed=0):
    # reading accepts everything; the reference is always right
    key = lambda p, c: (p, c, seed)
    read = {key(p, c): (c == "0", True) for p in problems for c in "01"}
    ref = {key(p, c): (c == "0", c == "0") for p in problems for c in "01"}
    return {mc.READ: read, mc.REF: ref}


def test_pools_runs_and_drops_candidates(monkeypatch):
    runs = {"a": fake(["P/1", "P/2"]), "b": fake(["P/3"])}
    monkeypatch.setattr(mc, "verdicts", lambda results, run: runs[run])
    v = mc.seed0("results", ["a", "b"])
    r = mc.compare(v)
    assert (r["problems"], r["candidates"]) == (3, 6)
    assert r["difference"]["mcc"]["diff"] == 1 and r["difference"]["far"]["diff"] == -1
    assert mc.compare(v, {("P/1", "1")})["reading"]["fp"] == 2


def test_refuses_shared_problems_and_missing_seed(monkeypatch):
    runs = {"a": fake(["P/1"]), "b": fake(["P/1"]), "c": fake(["P/2"], seed=1)}
    monkeypatch.setattr(mc, "verdicts", lambda results, run: runs[run])
    with pytest.raises(ValueError, match="share"):
        mc.seed0("results", ["a", "b"])
    with pytest.raises(ValueError, match="seed 0"):
        mc.seed0("results", ["c"])
