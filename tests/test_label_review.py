import json

from verifier.analysis.label_sensitivity import compare, label
from verifier.analysis.subtle_review import label_of, summarise

L = json.load(open("reports/subtle-review/labels.json"))


def row(**k):
    return {"correct": False, "base_status": "pass", "problem_id": "Mbpp/806", "failing_index": 4, "failing_suite": "plus", "failure_category": "wrong_output", **k}


def test_labels():
    assert label_of(row(), L["labels"]) == "contested"
    assert label_of(row(base_status="fail"), L["labels"]) == "obvious"
    assert label(row(correct=True), "mbpp100-mac-q15b", L) == "correct"
    assert label(row(problem_id="HumanEval/141", failing_index=104), "heldout-haiku-gen", L) == "contested"
    assert label(row(failure_category="timeout"), "lcb50-haiku-gen", L) == "slow"


def test_compare_drops_contested():
    a = {("c", "p", "1", 0): ("correct", True), ("c", "p", "2", 0): ("obvious", False), ("c", "p", "3", 0): ("contested", True)}
    x = compare(a, a, ("contested",))
    assert (x["n"], x["a"]["mcc"], x["mcc_diff"]) == (2, 1.0, 0.0)
    assert compare(a, a, ())["a"]["far"] == 0.5


def test_summary_groups():
    mk = lambda g, acc, c: {"problem": "p" + c, "cand": c, "group": g, "acc": acc}
    s = summarise([mk("genuine", True, "1"), mk("contested", True, "2"), mk("obvious", False, "3")])
    assert s["subtle"]["candidates"] == 2 and s["genuine_minus_obvious"]["diff"] == 1.0


def test_screened_gap_and_power():
    from verifier.analysis.screened_confirm import summarise as s
    xs = [{"problem": f"p{i}", "group": "genuine", "acc": True} for i in range(3)] + \
         [{"problem": f"q{i}", "group": "obvious", "acc": False} for i in range(3)]
    r = s(xs)
    assert r["gap"]["diff"] == 1.0 and r["gap"]["confirmed"] and not r["gap"]["powered"]
    assert r["genuine"]["far_problem_weighted"] == 1.0 and len(r["genuine"]["accepts_by_problem"]) == 3
