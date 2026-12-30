import json

import pytest

from verifier.analysis import statement_examples as se
from verifier.analysis.metrics import Item


def problem(doc, entry="f", before=""):
    return {"prompt": f'{before}def {entry}(x):\n    """{doc}\n    """\n', "entry_point": entry}


def test_doctest_form():
    p = problem("Add one.\n    >>> f(1)\n    2\n    >>> f(2) == 3\n    >>> f([])\n    >>> f('a')\n    'b'")
    assert se.by_script(p) == ["f(1) == 2", "f(2) == 3", "f([]) == None", "f('a') == 'b'"]


@pytest.mark.parametrize("line, want", [
    ("f([1, (2)], ')') => true", "f([1, (2)], ')') == True"), ("* f(5) ==> [2,3]", "f(5) == [2,3]"), ("f('a b') ➞ \"x\"", "f('a b') == \"x\""),
    ("f(3,4) -> 3 - 0 - 1 = 2", "f(3,4) == 2"), ("f(3) returns 'Hi'", "f(3) == 'Hi'"), ("f({1: 2}) should return False.", "f({1: 2}) == False"),
    ("f(15)   # returns \"db1\"", "f(15) == \"db1\""), ("f(5) returns [1, 5] # because of 5", "f(5) == [1, 5]"), ("f(-1) = -1", "f(-1) == -1")])
def test_other_forms(line, want):
    assert se.by_script(problem("Text.\n    " + line)) == [want]


def test_what_is_no_example():
    assert se.by_script(problem("Write a function f() that returns the 2nd smallest.\n    f(n) = f(n - 1) + 2, if n is odd.\n    f(a) => False")) == ["f(a) == False"]


def test_mbpp_statement_and_helpers_before_the_function():
    assert se.by_script({"prompt": '"""\nWrite a function.\nassert g((1, 2)) == (3,)\n"""\n', "entry_point": "g"}) == ["g((1, 2)) == (3,)"]
    assert se.by_script(problem("Doc.\n    f(2) == 5", before='def h(y):\n    """\n    >>> h(1)\n    9\n    """\n\n')) == ["f(2) == 5"]


def test_the_official_solution_is_asked_first():
    p = {"prompt": "def f(x):\n", "canonical_solution": "    return x + 1\n", "entry_point": "f"}
    assert se.fails_official(p, ["f(1) == 2", "f(1) == 3", "f('a') == 1", "math.isclose(f(1), 2.0)"]) == ["f(1) == 3", "f('a') == 1"]


def write(d, records, official):
    d.mkdir(parents=True)
    with (d / "exec_records.jsonl").open("w") as f:
        for p, c, v, o in records:
            f.write(json.dumps({"problem_id": p, "candidate_id": c, "verdict": v, "response": "VERDICT\n" + json.dumps({"result": {"outcomes": o} if o else None})}) + "\n")
    with (d / "artefact_checks.jsonl").open("w") as f:
        for p, o in official.items():
            f.write(json.dumps({"problem_id": p, "result": {"outcomes": o}}) + "\n")


def test_passed_with_and_without_the_wrong_examples(tmp_path):
    write(tmp_path / "gen-examples-c", [("P/1", "a", True, ["pass", "pass"]), ("P/1", "b", False, ["pass", "fail"]), ("P/2", "a", False, ["pass", "fail"]), ("P/2", "b", False, ["fail", "pass"]),
                                        ("P/2", "c", None, None), ("P/3", "a", False, ["fail"])], {"P/1": ["pass", "pass"], "P/2": ["pass", "fail"], "P/3": ["fail"]})
    assert se.passed(tmp_path, ["c"]) == {"P/1": {"a": True, "b": False}, "P/2": {"a": False, "b": False, "c": False}, "P/3": {"a": False}}
    assert se.passed(tmp_path, ["c"], only_right=True) == {"P/1": {"a": True, "b": False}, "P/2": {"a": True, "b": False, "c": False}}  # P/3 has no right example


def test_rule_accepts_without_an_example_and_rejects_after_a_failure():
    items = [Item("c:P/1", "T0.2-0#s0", True, True), Item("c:P/1", "T0.2-1#s0", False, True), Item("c:P/2", "T0.2-0#s0", False, True), Item("c:P/1", "T0.2-2#s0", True, None)]
    ok = {"P/1": {"T0.2-0": True, "T0.2-1": False, "T0.2-2": True}}
    assert [i.verdict for i in se.after(items, ok)] == [True, False, True, None]
    assert [i.verdict for i in se.alone(items, ok)] == [True, False, True, True]
    r = se.rates(se.alone(items, ok))
    assert r["far"] == 0.5 and r["frr"] == 0.0


def test_a_candidate_that_was_not_run_is_an_error():
    with pytest.raises(KeyError):
        se.alone([Item("c:P/1", "T0.2-9#s0", True, True)], {"P/1": {"T0.2-0": True}})


def test_versus_is_zero_against_itself_and_counts_problems():
    items = [Item(f"c:P/{p}", c, c == "a", (c == "a") != (p == 3)) for p in range(8) for c in "ab"]
    same = se.versus(items, items)
    assert same["diff"] == 0 and same["ci"] == [0, 0]
    worse = [Item(i.problem_id, i.candidate_id, i.correct, True) for i in items]
    assert se.versus(items, worse)["diff"] > 0.5


def test_which_examples_are_also_tests():
    p = {"entry_point": "f", "base_input": [[[1, 2]], ["a", 3]], "plus_input": [[[1, 2]], [{"1": (5,)}]]}
    assert se._in_tests(p, ["f((1, 2)) == 3", "f('a', 3) == 1", "f({1: [5]}) == 0", "math.isclose(f(9), 1.0)"]) == (4, 2, 1)
    assert se._in_tests(p, []) == (0, 0, 0)


def test_labels_that_do_not_hang_on_an_example():
    row = lambda p, c, correct, plus: {"problem_id": p, "candidate_id": c, "correct": correct, "plus_status": plus}
    rows = [row("P/1", "a", False, "fail"), row("P/1", "b", False, "pass"), row("P/1", "c", False, "fail"), row("P/1", "d", True, "pass"), row("P/2", "a", False, "timeout"), row("P/3", "a", False, "fail")]
    ok = {"P/1": {"a": False, "b": False, "c": True, "d": False}, "P/2": {"a": False}}  # P/3 prints no example
    assert se._also_fail(rows, ok, {"P/2"}) == {"incorrect that fail an example": 3, "also fail another test": 1, "not known": 1}


def test_the_first_mbpp_sample_drops_the_same_candidates_on_both_sides(monkeypatch):
    """Without a contested candidate, both the verifier and the examples are scored on what is left."""
    rows = [("Mbpp/1", "a", True, True), ("Mbpp/1", "b", False, True), ("Mbpp/2", "a", True, False), ("Mbpp/2", "b", False, False)]

    def load(results, runs, strategy, seed):
        if seed or strategy != se.SWAPPED:
            raise ValueError("not run")
        return [Item(f"mbpp100:{p}", f"{c}#s0", ok, v) for p, c, ok, v in rows]

    monkeypatch.setattr(se, "load_items", load)
    monkeypatch.setattr(se, "passed", lambda *a, **k: {"Mbpp/1": {"a": True, "b": True}, "Mbpp/2": {"a": True, "b": False}})
    monkeypatch.setattr(se, "disputed", lambda *a: {"rule": {("Mbpp/1", "b")}})
    out = se.first_mbpp_sample()
    assert out["left out"] == {"all labels": 0, "rule": 1}
    assert (out["examples alone"]["all labels"]["far"], out["examples alone"]["rule"]["far"]) == (0.5, 0) and out["examples alone"]["rule"]["mcc"] == 1
    a, b = (out["minus the examples"][f"Claude Opus, reading, INCORRECT first, seed 0, {k}"] for k in ("all labels", "rule"))
    assert (a["far"], a["frr"]) == (0.5, 0.5) and (b["far"], b["frr"]) == (0, 0.5) and b["diff"] == pytest.approx(b["mcc"] - 1)
    assert out["incorrect let through"]["Claude Opus"] == {"verifier": 1, "examples": 1, "both": 1, "contested, rule": {"verifier": 1, "examples": 1}}
