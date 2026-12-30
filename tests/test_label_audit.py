import json

from verifier.analysis.label_audit import RUNS, audit


def rec(p, c, seed=0, status="ok", valid=5, mism=0, slow=0, ex=None):
    r = {"status": status, "n_inputs": 8, "n_valid": valid, "mismatches": mism, "candidate_errors": 0, "candidate_timeouts": slow, "example": ex}
    return {"problem_id": p, "candidate_id": c, "seed": seed, "response": "VERDICT: X\n" + json.dumps({"result": r})}


def test_only_programs_labelled_correct_and_only_valid_differences():
    rows = [{"problem_id": "H/1", "candidate_id": c, "correct": ok} for c, ok in (("right", True), ("wrong label", True), ("slow", True), ("bug", False))]
    long, short = {"args": "[1, 2, 3]", "expected": "1", "how": "returned", "got": "2"}, {"args": "[]", "expected": "0", "how": "raised", "got": "ValueError"}
    a = audit(rows, {"g1": [rec("H/1", "right"), rec("H/1", "wrong label", mism=2, ex=long), rec("H/1", "slow", mism=1, slow=1), rec("H/1", "bug", mism=3, ex=short)],
                     "g2": [rec("H/1", "right", status="artefact_invalid"), rec("H/1", "wrong label", mism=1, ex=short), rec("H/1", "right", seed=1)]})
    assert a["labelled correct"] == 3 and a["differ"] == [["H/1", "wrong label", ["g1", "g2"]]] and a["only too slow"] == [["H/1", "slow"]]
    assert a["examples"]["H/1"]["args"] == "[]" and a["examples"]["H/1"]["run"] == "g2"
    assert a["inputs"] == {"g1": {"inputs": 8, "valid": 5}, "g2": {"inputs": 16, "valid": 10}}  # once per problem and seed, not once per program


def test_every_corpus_has_runs():
    assert len(RUNS) == 20 and len(set(RUNS.values())) == 6
