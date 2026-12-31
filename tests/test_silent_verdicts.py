"""Verdicts that Claude gave without hidden reasoning: which calls count, and how they are compared."""
import numpy as np
import pytest

from verifier.analysis import silent_verdicts as sv


def call(text, tokens, verdict):
    return {"response": text, "output_tokens": tokens, "verdict": verdict}


def test_silent_means_that_the_output_is_only_the_visible_answer():
    assert sv.silent(call("VERDICT: CORRECT", 13, True))
    assert sv.silent(call("VERDICT: INCORRECT\n", 14, False))
    assert not sv.silent(call("VERDICT: CORRECT", 14, True))
    assert not sv.silent(call("VERDICT: INCORRECT", 436, False))
    assert not sv.silent(call("It fails. VERDICT: INCORRECT", 13, False))


@pytest.fixture
def small(monkeypatch):
    """Four problems, two programs each (a right, b wrong). The big model is silent on a and reasons on b; the 7B accepts everything."""
    probs = [f"P/{i}" for i in range(4)]
    rows = [{"problem_id": p, "candidate_id": c, "correct": c == "a"} for p in probs for c in "ab"]
    big = {(p, "a", 0): call("VERDICT: CORRECT", 13, True) for p in probs} | {(p, "b", 0): call("VERDICT: INCORRECT", 90, False) for p in probs}
    big["P/0", "a", 1] = call("VERDICT: INCORRECT", 50, False)  # judged both ways, wrong with reasoning
    low = {k: call("VERDICT: CORRECT", 8, True) for k in big}
    monkeypatch.setattr(sv, "load_corpus", lambda results, corpus: (rows, None))
    monkeypatch.setattr(sv, "calls", lambda results, run: big if run == "big" else low)
    monkeypatch.setattr(sv, "BOOT", 200)
    return big, low


def test_shares_rates_and_the_mixture(small):
    x = sv.analyse("-", {"Big": ("big", "small", "-")})["Big"]
    assert (x["verdicts"], x["silent"], x["problems with a silent verdict"]) == (9, 4, 4)
    assert x["rates"]["silent"]["frr"] == 0 and x["rates"]["with reasoning"] == {"far": 0.0, "frr": 1.0, "mcc": 0.0, "n": 5}
    assert x["rates"]["7B on the others"]["far"] == 1.0
    assert x["rates"]["silent verdicts, 7B elsewhere"] == x["rates"]["7B, all"]  # the silent verdicts agree with the 7B here
    assert x["mixture minus 7B"] == {"diff": 0.0, "ci": [0.0, 0.0]}
    assert x["programs judged both ways"] == {"programs": 1, "right when silent": 1.0, "right with reasoning": 0.0}
    assert "| Big | 9 | 44% |" in sv.to_markdown({"Big": x})


def test_a_missing_partner_is_an_error(small):
    small[1].pop(("P/3", "b", 0))
    with pytest.raises(ValueError, match="1 verdicts have no partner"):
        sv.analyse("-", {"Big": ("big", "small", "-")})


def test_mcc_of_a_table():
    m = np.array([[8, 2, 1, 9]])
    assert sv.stats(m.sum(0))["mcc"] == pytest.approx((8 * 9 - 1 * 2) / (9 * 10 * 10 * 11) ** .5)
