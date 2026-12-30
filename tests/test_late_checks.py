"""The arithmetic behind three later checks, on numbers small enough to follow by hand."""
import json
from collections import Counter

import pytest

from verifier.analysis.late_checks import captured_gain, crash_rates, gain_difference, lcb_margin, needed, reject_everything, shared_mistakes, three_seed_runs
from verifier.analysis.metrics import Item
from verifier.analysis.multiplicity import holm


def test_livecodebench_margin_from_counts_per_problem():
    # a right reference errs 1/4 + 0/4, a wrong one 2/4 + 4/4, reading 2/4 + 1/4; 1 of 4 references is right
    a = Counter({("n", "right"): 1, ("ref", "right", False, True): 1, ("ref", "right", False, False): 3, ("ref", "right", True, True): 4})
    b = Counter({("n", "wrong"): 2, ("n", "unusable"): 1, ("ref", "wrong", False, True): 2, ("ref", "wrong", False, False): 2, ("ref", "wrong", True, False): 4,
                 ("read", False, True): 2, ("read", False, False): 2, ("read", True, False): 1, ("read", True, True): 3})
    m = lcb_margin([a, b])
    assert m["share"] == 0.25 and m["needed"] == pytest.approx(1 - (0.75 - 0.25) / (1.5 - 0.25)) and m["margin"] == pytest.approx(0.25 - 0.6)
    assert lcb_margin([a]) is None  # no reading and no wrong reference in this resample


def test_share_of_right_references_needed():
    # right references leave a total error of 0.1, wrong ones 1.0: at a reading error of 0.55 half of them must be right
    assert needed(reading=0.55, right=0.1, wrong=1.0) == pytest.approx(0.5)
    assert needed(reading=0.1, right=0.1, wrong=1.0) == pytest.approx(1.0)  # reading is as good as a right reference: all must be right
    assert needed(reading=1.0, right=0.1, wrong=1.0) == pytest.approx(0.0)


def test_reject_everything_estimate(tmp_path):
    h = lambda *xs: [{"correct": bool(x)} for x in xs]
    # P1-P4: right at once; P5: fixed by the first repair; P6: by the second; P7: never. One of four repairs of correct code broke it.
    state = {"none": {**{f"P{i}": h(1) for i in range(1, 5)}, **{f"P{i}": h(0) for i in (5, 6, 7)}},
             "oracle": {**{f"P{i}": h(1) for i in range(1, 5)}, "P5": h(0, 1), "P6": h(0, 0, 1), "P7": h(0, 0, 0)},
             "strict": {"P1": h(1, 1), "P2": h(1, 1), "P3": h(1, 0), "P4": h(1, 1), "P5": h(0, 1), "P6": h(0, 0), "P7": h(0)}}
    (tmp_path / "loop").mkdir(); (tmp_path / "loop" / "state.json").write_text(json.dumps(state))
    r = reject_everything(tmp_path)
    assert (r["right_first"], r["wrong_first"], r["fixed_by_round"], r["right_sent"], r["broken"]) == (4, 3, [1, 1], 4, 1)
    assert r["solved_if_never_broken"] == 6
    assert r["solved_estimate"] == pytest.approx(4 * 0.75**2 + 0.75 + 1)


def test_shared_mistakes():
    # P1: a wrong reference accepts three wrong programs; P2: a right one misses one bug and catches another; P3: nothing wrong gets through
    counts = [{("ref", False, "wrong", True): 3}, {("ref", False, "right", True): 1, ("ref", False, "right", False): 1}, {("ref", False, "wrong", False): 5, ("ref", True, "right", True): 4}]
    r = shared_mistakes([Counter(c) for c in counts])
    assert (r["share"], r["false_accepts"], r["problems"]) == (0.75, 4, {"wrong": 1, "right": 1})
    assert shared_mistakes([Counter(counts[2])])["share"] is None


def test_holm():
    p = {"a": 0.001, "b": 0.02, "c": 0.03, "d": 0.5}
    adj = holm(p)
    assert adj == pytest.approx({"a": 0.004, "b": 0.06, "c": 0.06, "d": 0.5})  # 4 x 0.001, 3 x 0.02, then never below the one before


def test_crash_rates():
    xs = [("error", False, True), ("error", False, False), ("error", True, True), ("wrong_output", False, False), ("wrong_output", True, True), ("timeout", True, True)]
    r = crash_rates(xs)
    assert r["all"]["crash"] == {"n": 3, "far": pytest.approx(2 / 3)} and r["all"]["wrong_output"] == {"n": 2, "far": 0.5}  # timeouts are left out
    assert r["obvious"]["crash"]["far"] == 0.5 and r["obvious"]["wrong_output"]["far"] == 0.0  # obvious: already caught by the original tests
    assert r["subtle"]["crash"]["far"] == r["subtle"]["wrong_output"]["far"] == 1.0
    assert crash_rates([])["all"]["crash"] == {"n": 0, "far": None}


def test_runs_that_hold_three_seeds():
    ds, q7 = three_seed_runs("xds"), three_seed_runs("x7b")
    assert ds["HumanEval+ held-out"] == ["verify-heldout-mac-xds", "verify-heldout-mac-xds-s12"] and q7["HumanEval+ held-out"] == ["verify-heldout-mac-x7b"]
    assert all(len(r["MBPP+ unused"]) == 4 and sum(x.endswith("-s12") for x in r["MBPP+ unused"]) == 2 for r in (ds, q7))


def test_gain_difference():
    # every problem has one right and one wrong candidate. Perfect verdicts have MCC 1; accepting both, or only the wrong one, 0 and -1
    items = lambda right, wrong: [Item(f"P{i}", c, c == "right", v) for i in range(4) for c, v in (("right", right), ("wrong", wrong))]
    perfect, accepts_all, reversed_ = items(True, False), items(True, True), items(False, True)
    r = gain_difference(perfect, perfect, perfect, accepts_all)  # the larger model gains 0, the smaller one 1
    assert r["diff"] == pytest.approx(-1) and r["ci"] == pytest.approx([-1, -1])
    assert gain_difference(perfect, reversed_, perfect, accepts_all)["diff"] == pytest.approx(2 - 1)


@pytest.mark.parametrize("answers, listed", [(4, True), (3, False)])
def test_the_other_reading_prompt_counts_only_when_its_run_is_complete(tmp_path, answers, listed):
    # two problems with one right (a) and one wrong (b) candidate; the reference is perfect, INCORRECT first accepts all, CORRECT first is perfect too
    keys = [(p, c) for p in ("P0", "P1") for c in ("a", "b")]
    (tmp_path / "corpus").mkdir(); (tmp_path / "gen").mkdir(); (tmp_path / "verify").mkdir()
    (tmp_path / "corpus" / "corpus.jsonl").write_text("".join(json.dumps({"problem_id": p, "candidate_id": c, "correct": c == "a"}) + "\n" for p, c in keys))
    (tmp_path / "gen" / "artefact_checks.jsonl").write_text("")
    say = lambda s, p, c, ok: json.dumps({"run_id": "verify", "problem_id": p, "candidate_id": c, "strategy": s, "seed": 0, "prompt": "", "response": f"VERDICT: {'CORRECT' if ok else 'INCORRECT'}",
                                          "verdict": ok, "input_tokens": 1, "output_tokens": 1, "latency_s": 1.0, "timestamp": "", "model": "m", "temperature": 0.7, "max_tokens": 16, "finish_reason": "stop"}) + "\n"
    (tmp_path / "verify" / "log.jsonl").write_text("".join([say("diffref-v2", p, c, c == "a") for p, c in keys] + [say("direct-swapped", p, c, True) for p, c in keys]
                                                           + [say("direct", p, c, c == "a") for p, c in keys[:answers]]))
    d = captured_gain(str(tmp_path), ("corpus",), {"X": [("verify", "gen", "corpus")]})["X"]
    assert d["reference"]["gain_captured"] == pytest.approx(1) and d["reading"]["gain_captured"] == pytest.approx(0)
    assert ("reading_correct_first" in d) == listed and (not listed or d["reading_correct_first"]["gain_captured"] == pytest.approx(1))


def test_size_reports_the_other_prompt_only_when_both_models_have_it(monkeypatch):
    from verifier.analysis import late_checks
    good, bad = lambda c: c, lambda c: True  # a perfect verdict, and one that accepts everything
    items = lambda f: [Item(p, f"{p}{c}", c, f(c)) for p in "abc" for c in (True, False)]
    verdicts = {("14B", "direct-swapped"): bad, ("7B", "direct-swapped"): bad, ("14B", "diffref-v2"): good, ("7B", "diffref-v2"): good, ("14B", "direct"): good}
    monkeypatch.setattr(late_checks, "load_items", lambda results, runs, s, seeds: items(verdicts[runs[0], s]) if (runs[0], s) in verdicts else [])
    r = late_checks.size("results", {"14B": ["14B"], "7B": ["7B"]})
    assert set(r) == {"reading", "reference", "gain"} and r["gain"]["diff"] == pytest.approx(0)
    verdicts["7B", "direct"] = bad
    r = late_checks.size("results", {"14B": ["14B"], "7B": ["7B"]})
    assert r["reading, CORRECT first"]["mcc"]["diff"] == pytest.approx(1) and r["gain, CORRECT first"]["diff"] == pytest.approx(-1)  # the 14B gains nothing over it, the 7B everything
