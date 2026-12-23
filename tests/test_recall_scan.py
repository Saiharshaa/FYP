import json

from verifier.analysis.recall_scan import scan


def test_counts_only_replies_that_name_the_benchmark(tmp_path):
    p = tmp_path / "log.jsonl"
    rows = [("a", "diffref-v2", "This is HumanEval/163."), ("a", "diffref-v2", "def reference(x): ..."), ("b", "diffref-v2", "From MBPP."), ("c", "selftest-v2", "HumanEval")]
    p.write_text("".join(json.dumps({"problem_id": a, "strategy": s, "response": t}) + "\n" for a, s, t in rows))
    assert scan(p) == {"replies": 3, "name_the_benchmark": 2, "problems": ["a", "b"]}
