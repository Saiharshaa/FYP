import ast

from verifier.analysis.original_tests import compare_labels, original_tests, outcome
from verifier.strategies.exec_based import extract_code

HE = {"entry_point": "f", "test": "\n\nMETADATA = {'a': 1}\n\n\ndef check(candidate):\n    import math\n    lst = [1, 2]\n    assert candidate({'p': 1, 5: 2}) == False, 'Error: ' + str(candidate({'p': 1}))\n"
                                  "    for i in range(3):\n        assert candidate(lst) == i\n    assert True\n"}


def test_check_body_becomes_top_level_asserts():
    t = ast.parse(original_tests(HE)); kinds = [type(n).__name__ for n in t.body]
    assert kinds == ["Import", "Assign", "Assert", "FunctionDef", "Assert"]
    assert t.body[3].name.startswith("test") and isinstance(t.body[3].body[0], ast.For)
    assert "candidate" not in {n.id for n in ast.walk(t) if isinstance(n, ast.Name)}
    assert "{'p': 1, 5: 2}" in original_tests(HE)  # the number stays a number


def test_loop_failure_is_a_failed_test():
    ns = {"f": lambda x: False}; exec(original_tests({**HE, "test": HE["test"].replace("    assert True\n", "")}), ns)
    try:
        ns["test_loop_3"]()
    except AssertionError:
        return
    raise SystemExit("the loop should fail for a wrong function")


def test_mbpp_assertions_are_kept():
    p = {"entry_point": "g", "assertion": "\nassert g((3, 4)) == (4,)\nassert g((1,)) == ()\n\n"}
    code = original_tests(p); assert code == "assert g((3, 4)) == (4,)\nassert g((1,)) == ()\n"
    assert extract_code(f"```python\n{code}```").strip() == code.strip()


def test_contradictions_are_listed():
    rec = lambda v, outs: outcome({"verdict": v, "response": "VERDICT: X\n" + __import__("json").dumps({"result": {"status": "ok", "outcomes": outs}})})
    rows = [{"problem_id": "p", "candidate_id": c, "correct": ok, "base_status": b, "failure_category": None} for c, ok, b in
            (("good", True, "pass"), ("bad", True, "pass"), ("subtle", False, "pass"), ("plain", False, "fail"))]
    x = compare_labels(rows, {("p", "good"): rec(True, ["pass"]), ("p", "bad"): rec(False, ["pass", "error"]), ("p", "subtle"): rec(True, ["pass"]), ("p", "plain"): rec(False, ["fail"])})
    assert x["labelled_correct_but_fails"] == [["p", "bad", {"pass": 1, "error": 1}]] and len(x["base_result_differs"]) == 1
    assert x["counts"] == {"candidates": 4, "labelled correct": 2, "labelled incorrect": 2}


def test_prepared_files_are_what_the_sandbox_job_looks_for(tmp_path, monkeypatch):
    import json

    from verifier.analysis import original_tests as o
    from verifier.corpus import labelling
    from verifier.strategies.exec_based import EXEC_STRATEGIES
    monkeypatch.setattr(o, "load_corpus", lambda results, corpus: ([{"problem_id": "HumanEval/1", "candidate_id": "a"}], {}))
    monkeypatch.setattr(labelling, "load_problems", lambda ex, ds=None: {"HumanEval/1": HE})
    assert o.prepare(str(tmp_path), ["c"]) == {"gen-orig-c": 1}
    d = tmp_path / "gen-orig-c"; rec = json.loads((d / "log.jsonl").read_text()); args = (d / "exec_args.txt").read_text().split()
    assert args[0] == "--strategies" and EXEC_STRATEGIES[args[1]].artefact_strategy == rec["strategy"]
