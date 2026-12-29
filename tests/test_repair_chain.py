"""The repair pipeline: what the coder is told, which answers are sent back, and where each verifier stops."""
import json

import pytest

from verifier.analysis import repair_pipeline as rp
from verifier.harness import repair_chain as rc

PROBLEM = {"prompt": "def f(x):\n    \"\"\"Double x.\"\"\"\n", "entry_point": "f"}


def test_the_prompt_is_the_one_of_the_first_experiment_plus_the_fact():
    plain = rc.repair_prompt(PROBLEM, "def f(x):\n    return x\n")
    assert plain.endswith("\nYour previous solution:\n```python\ndef f(x):\n    return x\n```\n\nA reviewer checked this solution and judged it incorrect. Write a corrected, complete solution in a markdown code block.\n")
    told = rc.repair_prompt(PROBLEM, "def f(x):\n    return x\n", rc.fact("f", {"status": "ok", "example": {"args": "3", "expected": "6", "how": "returned", "got": "3"}}))
    assert "judged it incorrect. The call f(3) returned 3, but the correct result is 6. Write a corrected" in told
    assert rc.fact("f", {"status": "artefact_invalid"}) == "" == rc.fact("f", None)
    assert rc.fact("f", {"status": "ok", "example": {"args": "3", "expected": "6", "how": "timeout", "got": ""}}) == "The call f(3) did not finish within 2 seconds, but the correct result is 6."
    assert rc.fact("f", {"status": "candidate_error", "error": "NameError"}) == "It could not be run (NameError)."


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def test_only_rejected_answers_are_sent_back_with_a_fact(tmp_path):
    row = lambda s, v, res: {"problem_id": "P", "candidate_id": s, "verdict": v, "response": "VERDICT\n" + json.dumps({"result": res})}
    write(tmp_path / "pipe-first-he/corpus.jsonl", [{"problem_id": "P", "candidate_id": f"s{i}", "solution": f"def f(x): return {i}"} for i in range(3)])
    write(tmp_path / "gen-pipe-first-he-x7b/exec_records.jsonl", [row("s0", True, {"status": "ok", "example": None}), row("s1", False, {"status": "ok", "example": {"args": "1", "expected": "2", "how": "returned", "got": "1"}}),
                                                               row("s2", None, {"status": "artefact_invalid"})])
    plain, told = rc.tasks(tmp_path, "again1", "he", {"P": PROBLEM}), rc.tasks(tmp_path, "told1", "he", {"P": PROBLEM})
    assert [(t.candidate_id, t.seed) for t in plain] == [("s0", 10), ("s1", 11), ("s2", 12)] and [t.candidate_id for t in told] == ["s1", "s2"]
    assert "The call f(1) returned 1" in told[0].prompt and told[1].prompt == plain[2].prompt  # an unusable reference has nothing to tell


CASE = {"start": "s0", "ok": {"first": False, "again1": True, "again2": False, "told1": True, "told2": True}, "reading": {"first": True, "again1": True}, "reference": {"first": None, "again1": False, "told1": True}}


@pytest.mark.parametrize("pipe, solved, calls, fixed, broken", [
    ("no verifier", False, 1, 0, 0), ("every answer rejected", False, 3, 1, 1), ("7B, reading", False, 1, 0, 0), ("7B, reference", False, 3, 1, 1),
    ("7B, reference or else reading", False, 1, 0, 0), ("7B, reference, failing call told", True, 2, 1, 0), ("perfect verifier", True, 2, 1, 0)])
def test_where_each_pipeline_stops(pipe, solved, calls, fixed, broken):
    assert rp.follow(CASE, pipe) == {"solved": solved, "calls": calls, "fixed": fixed, "broken": broken}


def test_the_registered_differences_by_hand():
    good = {"start": "s0", "ok": {"first": True, "again1": True, "again2": True}, "reading": {"first": True, "again1": True}, "reference": {"first": True, "again1": True}}
    cases = {("he", f"P{i}"): [CASE] for i in range(3)} | {("mb", f"Q{i}"): [good] for i in range(5)}
    d = rp.analyse(cases, {p: {"s0": 0.5} for p in cases}, {p: True for p in cases})
    assert d["pipelines"]["no verifier"]["solved"]["all"]["share"] == pytest.approx(5 / 8) and d["pipelines"]["perfect verifier"]["solved"]["all"]["share"] == 1
    assert d["registered"]["L5"]["diff"] == 0 and d["registered"]["L7"]["diff"] == pytest.approx(3 / 8) and d["registered"]["L7"]["by_benchmark"]["MBPP+ unused"]["diff"] == 0
    r = d["repairs"]
    assert r["wrong answers that the repair fixes"]["share"] == 1 and r["repair minus fresh answer"]["share"] == 0.5 and r["right answers that stay right"]["of"] == 5
    assert "L7 (confirmed)" in rp.markdown(d) or "L7 (not confirmed)" in rp.markdown(d)
