import json

from verifier.analysis.label_audit import RUNS, audit, by_original_tests, reading_of


def rec(p, c, seed=0, status="ok", valid=5, mism=0, slow=0, ex=None, crash=0):
    r = {"status": status, "n_inputs": 8, "n_valid": valid, "mismatches": mism, "candidate_errors": crash, "candidate_timeouts": slow, "example": ex}
    return {"problem_id": p, "candidate_id": c, "seed": seed, "response": "VERDICT: X\n" + json.dumps({"result": r})}


def test_only_programs_labelled_correct_and_only_valid_differences():
    rows = [{"problem_id": "H/1", "candidate_id": c, "correct": ok} for c, ok in (("right", True), ("wrong label", True), ("slow", True), ("bug", False))]
    long, short = {"args": "[1, 2, 3]", "expected": "1", "how": "returned", "got": "2"}, {"args": "[]", "expected": "0", "how": "raised", "got": "ValueError"}
    a = audit(rows, {"g1": [rec("H/1", "right"), rec("H/1", "wrong label", mism=2, ex=long), rec("H/1", "slow", mism=1, slow=1), rec("H/1", "bug", mism=3, ex=short)],
                     "g2": [rec("H/1", "right", status="artefact_invalid"), rec("H/1", "wrong label", mism=1, ex=short), rec("H/1", "right", seed=1)]})
    assert a["labelled correct"] == 3 and a["only too slow"] == [["H/1", "slow"]]
    assert a["differ"] == [{"problem": "H/1", "program": "wrong label", "runs": ["g1", "g2"], "example": {**short, "run": "g2"}}]
    assert a["inputs"] == {"g1": {"inputs": 8, "valid": 5}, "g2": {"inputs": 16, "valid": 10}}  # once per problem and seed, not once per program


def test_a_problem_without_a_short_example_is_still_listed():
    rows = [{"problem_id": p, "candidate_id": "x", "correct": True} for p in ("H/1", "H/2")]
    a = audit(rows, {"g": [rec("H/1", "x", mism=2, crash=2), rec("H/2", "x", mism=2, crash=1)]})
    assert {d["problem"]: (d["example"]["args"], d["example"]["how"]) for d in a["differ"]} == {"H/1": ("too long to show", "raised"), "H/2": ("too long to show", "returned")}


def test_a_programs_own_reading_comes_first():
    r = {"H/1": ["official", "why"], "H/1 T0.8-4": ["wrong", "why"]}
    assert [reading_of(r, "H/1", c) for c in ("T0.2-0", "T0.8-4")] == ["official", "wrong"] and reading_of(r, "H/2", "x") == "unread"


def test_every_corpus_has_runs():
    assert len(RUNS) == 20 and len(set(RUNS.values())) == 6


def test_only_the_file_format_counts_from_the_original_tests(tmp_path):
    f = tmp_path / "original_tests.json"; assert by_original_tests(f) == {}
    f.write_text(json.dumps({"corpora": {"part": {"labelled_correct_but_fails": [["M/1", "a", {"fail": 3}, "file format"], ["M/2", "a", {"fail": 3}, "EvalPlus ignores the order"]]}}}))
    assert by_original_tests(f) == {"part": {("M/1", "a")}}
