import json

import pytest

from verifier.analysis import reader_checks as rc
from verifier.analysis.metrics import Item


def test_a_lower_bar_accepts_more():
    rows = [(Item("s:P/1", "a#s0", True, None), 0.8), (Item("s:P/1", "b#s0", False, None), 0.5), (Item("s:P/1", "c#s0", True, None), 0.0)]
    assert [i.verdict for i in rc.at_bar(rows, 0.8)] == [True, False, False] and [i.verdict for i in rc.at_bar(rows, 0.5)] == [True, True, False]


def test_the_share_of_passed_tests_is_read_from_the_record(tmp_path):
    def write(path, rows):
        path.parent.mkdir(parents=True, exist_ok=True); path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    write(tmp_path / "set" / "corpus.jsonl", [{"problem_id": "P/1", "candidate_id": c, "solution": "", "correct": c == "a"} for c in "abc"])
    (tmp_path / "v").mkdir(); (tmp_path / "v" / "verify_meta.json").write_text(json.dumps({"corpus_run": "set"}))
    rest = {"run_id": "v", "prompt": "", "input_tokens": 0, "output_tokens": 0, "latency_s": 0, "timestamp": "", "model": "m", "temperature": 0, "max_tokens": 1, "finish_reason": "stop", "strategy": rc.TESTS, "seed": 0, "problem_id": "P/1"}
    said = {"a": 'VERDICT: INCORRECT\n{"result": {"n": 8, "passed": 7}, "timed_out": false}', "b": 'VERDICT: INCORRECT\n{"result": null, "timed_out": true}', "c": "no usable tests"}
    write(tmp_path / "v" / "log.jsonl", [{**rest, "candidate_id": c, "verdict": None, "response": r} for c, r in said.items()])
    assert {i.candidate_id: s for i, s in rc.shares(str(tmp_path), "v", (0,))} == {"a#s0": 7 / 8, "b#s0": 0, "c#s0": 0}


def test_missed_errors_are_counted_by_problem():
    items = [Item("s:P/1", c, False, v) for c, v in zip("abcd", (True, True, True, False))] + [Item("s:P/2", "a", False, False), Item("s:P/2", "b", True, True), Item("s:P/3", "a", True, False)]
    m = rc.missed(items)
    assert (m["missed"], m["wrong"], m["problems"], m["problems where some are caught"]) == (3, 5, 2, 2) and m["share"] == pytest.approx(0.6) and m["ci"] == pytest.approx([0, 0.75])


def test_choosing_draws_from_the_accepted_programs_or_from_all():
    items = [Item("s:P/1", "a", True, True), Item("s:P/1", "b", False, False), Item("s:P/2", "a", True, False), Item("s:P/2", "b", False, False), Item("s:P/3", "a", False, True), Item("s:P/3", "b", False, False)]
    x = rc.chosen(items)
    assert (x["right"], x["random"], x["best"]) == pytest.approx((0.5, 1 / 3, 2 / 3)) and x["minus random"] == pytest.approx(1 / 6) and x["problems with right and wrong programs"] == 2


def test_obvious_bugs_that_a_reference_accepts(tmp_path, monkeypatch):
    (tmp_path / "heldout-mac-q15b").mkdir()
    (tmp_path / "heldout-mac-q15b" / "corpus.jsonl").write_text("".join(json.dumps({"problem_id": p, "candidate_id": c, "correct": False, "base_status": b}) + "\n" for p, c, b in (("HumanEval/148", "a", "fail"), ("HumanEval/2", "a", "fail"), ("HumanEval/2", "b", "pass"))))
    monkeypatch.setattr(rc, "load_items", lambda *_: [Item("s:HumanEval/148", "a#s0", False, True), Item("s:HumanEval/2", "a#s0", False, False), Item("s:HumanEval/2", "b#s0", False, True)])
    assert rc.obvious(str(tmp_path))["Claude Opus"] == {"obvious bugs": 6, "all": 1, "HumanEval/148": 1}
