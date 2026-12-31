"""The public copy of the logs: the same verdicts, and no text."""
import importlib.util
import json
from pathlib import Path

import pytest

from verifier.strategies.judge import parse_verdict, parse_verdict_v2

spec = importlib.util.spec_from_file_location("export_verdicts", Path(__file__).parents[1] / "scripts" / "export_verdicts.py")
ex = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ex)

REPLIES = ["VERDICT: CORRECT", "The loop is off by one.\nVERDICT: INCORRECT", "correct, I think", r"so the answer is \boxed{\text{INCORRECT}}", r"Correct? No: \boxed{INCORRECT}", "def f(x):\n    return x", "",
           'VERDICT: CORRECT\n{"result": {"status": "ok", "n_inputs": 20, "mismatches": 0}, "timed_out": false}', 'NO VERDICT\n{"result": {"status": "artefact_invalid", "why": "SyntaxError"}, "timed_out": false}']


@pytest.mark.parametrize("text", REPLIES)
def test_short_replies_are_read_like_the_full_ones(text):
    out = ex.answer(text)
    assert (parse_verdict(out), parse_verdict_v2(out)) == (parse_verdict(text), parse_verdict_v2(text))
    assert "def " not in out and "loop" not in out


def test_text_in_a_named_field_stops_the_export():
    assert ex.plain({"status": "ok", "n": [1, 2.5, None, True], "why": "no evaluable input"})["n"] == [1, 2.5, None, True]
    for text in ("return x\n", 'print("a")', "x = 1", "a" * 101):
        with pytest.raises(ValueError):
            ex.plain({"why": text})


def test_only_named_fields_are_copied(tmp_path):
    (tmp_path / "r" / "verify-a").mkdir(parents=True)
    row = {"problem_id": "LCB/1", "candidate_id": "*", "strategy": "direct", "seed": 0, "prompt": "Problem: secret", "response": "secret VERDICT: CORRECT", "note": "secret", "verdict": True}
    (tmp_path / "r" / "verify-a" / "log.jsonl").write_text(json.dumps(row) + "\n")
    (tmp_path / "r" / "verify-a" / "log.before-emoji-fix.jsonl").write_text(json.dumps(row) + "\n")
    (tmp_path / "r" / "verify-a" / "batches.json").write_text('{"text": "secret"}')
    assert ex.export(tmp_path / "r", tmp_path / "out") == {"log": 1}
    files = [f for f in (tmp_path / "out").rglob("*") if f.is_file()]
    assert [f.name for f in files] == ["log.jsonl"] and "secret" not in files[0].read_text()


def test_reference_answers_become_codes_that_keep_equality():
    said = lambda o: ex.slim("exec_records.refs.jsonl", {"case": "HumanEval/5 base#0", "model": "claude-opus-5-5", "seed": 1, "match": False, "output": o, "note": "secret"})
    a, b, c = said("[1, 'secret']"), said("[1, 'secret']"), said("[2]")
    assert a == b and a["output"] != c["output"] and a["output"].startswith("answer ") and "secret" not in json.dumps(a)
    assert said(None)["output"] is None and said("raised ValueError")["output"] == "raised ValueError"
    assert "output" not in ex.slim("exec_records.refs.jsonl", {"case": "HumanEval/5 base#0", "match": True})


def test_a_failing_call_keeps_only_how_it_failed():
    full = {"result": {"status": "ok", "mismatches": 1, "example": {"args": "('secret',)", "expected": "'secret'", "how": "returned", "got": "None"}}, "timed_out": False}
    out = ex.answer("VERDICT: INCORRECT\n" + json.dumps(full))
    assert "secret" not in out and json.loads(out.split("\n", 1)[1])["result"]["example"] == {"how": "returned"}
    assert "secret" not in json.dumps(ex.slim("artefact_checks.jsonl", {"problem_id": "HumanEval/5", **full}))


def test_probabilities_keep_only_the_words_of_the_verdict():
    from verifier.analysis.best_cutoff import replay
    from verifier.harness.verdict_odds import chances
    row = {"problem_id": "HumanEval/1", "candidate_id": "T0.2-0", "strategy": "direct", "reply": " VERDICT: CORRECT", "at": 4, "input_tokens": 400, "latency_s": 0.4,
           "top": [[" COR", -0.2], [" IN", -2.0], [' "return', -5.0], ["Correct", -6.0], ["\n", -9.0]]}
    out = ex.slim("odds.jsonl", row)
    assert out["top"] == [["COR", -0.2], ["IN", -2.0], ["-", -5.0], ["Correct", -6.0], ["-", -9.0]] and chances(out["top"]) == chances(row["top"])
    near = {**row, "top": [[" COR", -1.0], [" IN", -1.1], [" The", -1.2]]}  # a word that is no verdict can be drawn, so its probability has to stay
    assert all(replay(ex.slim("odds.jsonl", x)["top"], s, 4) == replay(x["top"], s, 4) for x in (row, near) for s in (0, 1, 2))
    assert out["reply"] == "VERDICT: CORRECT" and out["at"] == 4
    assert ex.slim("odds.jsonl", {**row, "top": [], "at": None, "reply": "the code"})["top"] == []
