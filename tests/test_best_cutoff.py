"""Reading at its best cut-off, against slow and simple versions of the same calculations."""
import math
import random

import numpy as np
import pytest

from verifier.analysis.best_cutoff import PLAIN, READERS, SWAPPED, captured, curve, drawn, fixed, levels, one_set, picks, replay, roc, server_number, tally, to_markdown
from verifier.analysis.threshold_free import auc


def slow_mcc(accept, correct):
    tp = sum(a and c for a, c in zip(accept, correct)); fp = sum(a and not c for a, c in zip(accept, correct))
    fn = sum(not a and c for a, c in zip(accept, correct)); tn = sum(not a and not c for a, c in zip(accept, correct))
    den = math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    return (tp * tn - fp * fn) / den if den else 0.0


def made_up(seed=1, problems=12, k=5):
    r = random.Random(seed)
    correct = {(f"P/{i}", str(j)): r.random() < 0.6 for i in range(problems) for j in range(k)}
    score = lambda: {c: round(r.gauss(1.0 if ok else 0.0, 1.0), 1) for c, ok in correct.items()}  # rounded, so that some are equal
    return correct, score


def test_every_cutoff_agrees_with_the_slow_way():
    correct, score = made_up()
    s, problems = score(), sorted({p for p, _ in correct})
    h, values = levels(s, correct, problems)
    keys, c = list(correct), curve(h.sum(0))
    assert len(values) < len(keys)  # equal scores share a level
    for v, m in zip(values, c):
        assert m == pytest.approx(slow_mcc([s[k] >= v for k in keys], [correct[k] for k in keys]))
        t = fixed(s, correct, problems, v).sum(0)
        assert t[0] + t[1] == sum(s[k] >= v for k in keys) and t[2] == sum(correct.values())
    good, bad = [s[k] for k in keys if correct[k]], [s[k] for k in keys if not correct[k]]
    assert auc(h.sum(0)) == pytest.approx(np.mean([(g > b) + 0.5 * (g == b) for g in good for b in bad]))


def test_the_curve_that_is_drawn():
    correct, score = made_up(5, problems=40)
    s, problems = score(), sorted({p for p, _ in correct})
    h = levels(s, correct, problems)[0].sum(0)
    c = roc(h, step=0.0)
    assert c[0] == [0.0, 0.0] and c[-1] == [1.0, 1.0] and all(a[0] <= b[0] and a[1] <= b[1] for a, b in zip(c, c[1:]))
    assert sum((b[0] - a[0]) * (a[1] + b[1]) / 2 for a, b in zip(c, c[1:])) == pytest.approx(auc(h), abs=1e-3)  # the area under it is the area reported
    assert len(roc(h, step=0.05)) < len(c)


def test_picks():
    correct = {("P/1", "a"): True, ("P/1", "b"): False, ("P/2", "a"): False, ("P/2", "b"): True, ("P/3", "a"): False, ("P/3", "b"): False}
    s = {("P/1", "a"): 2.0, ("P/1", "b"): 1.0, ("P/2", "a"): 1.0, ("P/2", "b"): 1.0, ("P/3", "a"): 0.0, ("P/3", "b"): 3.0}
    t = picks([s], correct, ["P/1", "P/2", "P/3"])
    assert t.tolist() == [[0.5, 1.0, 1.0], [0.5, 0.5, 1.0], [0.0, 0.0, 0.0]]
    assert captured(t.sum(0)) == pytest.approx(0.5)
    nothing = {k: False for k in correct}  # a verifier that accepts none picks at random
    assert picks([nothing], correct, ["P/1", "P/2", "P/3"])[:, 1].tolist() == [0.5, 0.5, 0.0]


def test_drawing_a_verdict():
    assert drawn(0.5, 0.5) == pytest.approx(0.5)
    assert drawn(0.96, 0.04) == 1.0 and drawn(0.04, 0.96) == 0.0  # top-p keeps one word
    assert 0.7 < drawn(0.7, 0.3) < 0.8  # a low temperature sharpens
    assert drawn(0.42, 0.18) == pytest.approx(drawn(0.7, 0.3))  # the rest of the probability does not matter


def test_the_servers_random_numbers():
    # The C++ standard fixes the 10,000th output of std::mt19937 with its default seed. numpy's generator must be the same one.
    assert np.random.RandomState(5489).randint(0, 2**32, size=10_000, dtype=np.uint32)[-1] == 4123659995
    assert server_number(0, 0) == pytest.approx((2357136044 + 2546248239 * 2**32) / 2**64)
    assert server_number(0, 4) == pytest.approx(0.6236, abs=1e-4) and server_number(1, 4) < 0.5 and server_number(2, 4) < 0.5


EVEN = [[" COR", math.log(0.5)], [" IN", math.log(0.5)]]


def test_replaying_a_verdict():
    lean = lambda c: [[" COR", math.log(c)], [" INC", math.log(1 - c)]]  # seed 0 draws 0.62 at the fifth token, seed 1 draws 0.24
    assert replay(lean(0.9), 0, 4) and not replay(lean(0.1), 0, 4)
    assert replay(lean(0.55), 1, 4) and not replay(lean(0.45), 1, 4)  # below one half: always the most likely word
    assert not replay(lean(0.55), 0, 4) and replay(lean(0.45), 0, 4)  # above it: the other word when the model is unsure
    assert not replay(lean(0.04), 0, 4) and replay(lean(0.96), 0, 4)  # top-p leaves one word
    assert not replay([], 0, None)  # no verdict = reject
    n = 4000
    assert np.mean([replay(lean(0.7), s, 4) for s in range(n)]) == pytest.approx(drawn(0.7, 0.3), abs=0.03)  # over many seeds: the planned check


def test_the_whole_comparison():
    correct, score = made_up(3, problems=30)
    a, b = score(), score()
    data = {"correct": correct, "score": {SWAPPED: a, PLAIN: b}, "p": {s: {k: (0.5, 0.5) for k in correct} for s in (SWAPPED, PLAIN)}, "at": {s: {k: (EVEN, 4) for k in correct} for s in (SWAPPED, PLAIN)}, "lost": 0}
    perfect = {s: dict(correct) for s in (0, 1)}
    r = one_set(data, perfect, data, {SWAPPED: {0: dict(correct)}, PLAIN: {}}, n=300)
    q = r["numbers"]
    assert q["reference"]["value"] == pytest.approx(1.0) and q["area, reference"]["value"] == pytest.approx(1.0) and q["gain, reference"]["value"] == pytest.approx(1.0)
    assert q["best"]["value"] == pytest.approx(max(q[f"best, {x}"]["value"] for x in READERS)) and q["reference - best"]["value"] == pytest.approx(1 - q["best"]["value"])
    lo, hi = q["reference - best"]["ci"]
    assert 0 < lo <= hi < 1
    for x in READERS:  # tuned on the same problems, the cut-off is the best one, and no cut-off beats it
        assert q[f"set elsewhere, {x}"]["value"] == pytest.approx(q[f"best, {x}"]["value"]) and q[f"even odds, {x}"]["value"] <= q[f"best, {x}"]["value"] + 1e-12
        assert r["at_best"][x]["mcc"] == pytest.approx(q[f"best, {x}"]["value"])
    assert r["chosen_elsewhere"] in READERS and q["chosen elsewhere"]["value"] == pytest.approx(q["best"]["value"])  # the other problems are the same ones here
    assert set(r["roc"]) == set(READERS)
    good = sum(correct.values())
    assert r["check"][SWAPPED] == {"implied": 0.5, "saved": pytest.approx(good / len(correct)), "seeds": [0], "verdicts": len(correct), "replayed": len(correct) - good}  # seed 0 rejects at even odds
    assert PLAIN not in r["check"]
    assert "| made up |" in to_markdown({"made up": r})


def test_a_copy_of_reading_has_no_advantage():
    correct, score = made_up(5, problems=30)
    s = score()
    data = {"correct": correct, "score": {SWAPPED: s, PLAIN: s}, "p": {o: {k: (0.5, 0.5) for k in correct} for o in (SWAPPED, PLAIN)}, "at": {o: {k: (EVEN, 4) for k in correct} for o in (SWAPPED, PLAIN)}, "lost": 0}
    q = one_set(data, {0: {k: v >= 0.5 for k, v in s.items()}}, None, {}, n=300)["numbers"]
    assert q["reference - best"]["value"] <= 0 and q["reference - best"]["ci"][1] <= 1e-12  # the best cut-off is at least as good in every resample
    assert q["area, CORRECT first - INCORRECT first"]["value"] == 0.0


def test_tally_pools_the_seeds():
    correct = {("P/1", "a"): True, ("P/1", "b"): False}
    assert tally([{("P/1", "a"): True, ("P/1", "b"): True}, {("P/1", "a"): False, ("P/1", "b"): True}], correct, ["P/1"]).tolist() == [[1, 2, 2, 2]]
