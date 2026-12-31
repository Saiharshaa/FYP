"""The second calculation of the registered comparisons, on a result small enough to work out by hand."""
import importlib.util
import json
import math
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("independent_check", Path(__file__).parents[1] / "scripts/independent_check.py")
ic = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ic)


def test_the_last_verdict_in_the_reply_counts():
    assert ic.accepted("VERDICT: CORRECT\n{\"result\": {}}") and ic.accepted("CORRECT")
    assert not ic.accepted("VERDICT: CORRECT\nVERDICT: INCORRECT") and not ic.accepted("VERDICT: NONE") and not ic.accepted("") and not ic.accepted("I am not sure")


def test_counts_and_difference_by_hand(tmp_path, monkeypatch):
    monkeypatch.setattr(ic, "R", tmp_path)
    rows = [("p1", "a", True), ("p1", "b", False), ("p2", "a", True), ("p2", "b", False)]
    says = {"ref": "CORRECT INCORRECT CORRECT INCORRECT", "read": "CORRECT CORRECT CORRECT INCORRECT"}
    (tmp_path / "corpus").mkdir(); (tmp_path / "verify-x").mkdir()
    (tmp_path / "corpus/corpus.jsonl").write_text("\n".join(json.dumps({"problem_id": p, "candidate_id": c, "correct": ok}) for p, c, ok in rows))
    (tmp_path / "verify-x/verify_meta.json").write_text(json.dumps({"corpus_run": "corpus"}))
    (tmp_path / "verify-x/log.jsonl").write_text("\n".join(json.dumps({"problem_id": p, "candidate_id": c, "strategy": s, "seed": 0, "response": f"VERDICT: {w}"})
                                                              for s, ws in says.items() for (p, c, _), w in zip(rows, ws.split())))
    a, b = ic.counts(("verify-x",), "ref", (0,)), ic.counts(("verify-x",), "read", (0,))
    assert sorted(a.values()) == [[1, 0, 0, 1], [1, 0, 0, 1]] and sorted(b.values()) == [[1, 0, 0, 1], [1, 0, 1, 0]]
    assert ic.compare("mcc", a, b, 50)[0] == pytest.approx(1 - (2 * 1 - 1 * 0) / math.sqrt(2 * 2 * 3 * 1))
    assert ic.compare("far", a, b, 50)[0] == pytest.approx(-0.5)
    with pytest.raises(FileNotFoundError):  # seed 1 was not run
        ic.counts(("verify-x",), "ref", (0, 1))
