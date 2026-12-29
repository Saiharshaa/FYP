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
