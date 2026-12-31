import numpy as np
import pytest

from verifier.analysis import recall_similarity as rs

A = '''
from typing import List
def reference(numbers: List[int], limit: int = 3) -> int:
    """Count them."""
    # a comment
    total: int = 0
    for n in numbers:
        if n > limit:
            total += 1
    return total
def gen_inputs():
    return [([1, 2],)]
'''
B = '''
def count_big(xs, k=3):
    c = 0
    for y in xs:
        if y > k:
            c += 1
    return c
'''


def test_names_comments_hints_and_inputs_do_not_matter():
    a, b = rs.tokens(A, "reference"), rs.tokens(B, "count_big")
    assert a == b and rs.similarity(a, b) == 1.0
    assert not {"gen_inputs", "List", "int", "Count them."} & set(a) and a[:3] == ["def", "f", "("]
    assert rs.similarity(rs.tokens(A, "reference", rename=False), rs.tokens(B, "count_big", rename=False)) < 0.8


def test_helpers_and_constants_that_are_used_belong_to_the_program():
    code = "LIMIT = 5\nUNUSED = 7\ndef other(): return 1\ndef small(x): return x < LIMIT\ndef reference(xs): return [x for x in xs if small(x)]\n"
    t = rs.tokens(code, "reference")
    assert "5" in t and "7" not in t and t.count("def") == 2
    assert rs.tokens("def reference(x):\n    return reference(x - 1) if x else 0", "reference").count("f") == 2


def test_builtins_modules_and_constants_keep_their_names():
    t = rs.tokens("import math\ndef reference(x):\n    return math.sqrt(sum(x)) + 'a'.count('b')", "reference")
    assert {"math", "sqrt", "sum", "count", "'a'"} <= set(t) and "import" not in t


def test_what_cannot_be_parsed_has_no_similarity():
    assert rs.tokens("def reference(x) return x", "reference") is None
    assert rs.tokens("def something(x): return x", "reference") is None
    assert rs.similarity(None, ["a"]) is None
    assert rs.tokens("def reference(x):\n    'only a docstring'", "reference")[-1] == "pass"


def test_distance_against_the_textbook_version():
    def slow(a, b):
        d = [[i + j if i * j == 0 else 0 for j in range(len(b) + 1)] for i in range(len(a) + 1)]
        for i in range(1, len(a) + 1):
            for j in range(1, len(b) + 1):
                d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
        return d[-1][-1]
    rng = np.random.default_rng(1)
    for _ in range(200):
        a, b = (list(rng.choice(list("abcd"), rng.integers(0, 12))) for _ in "ab")
        if a or b:
            assert rs.distance(a, b) == slow(a, b)
    assert rs.similarity(list("kitten"), list("sitting")) == pytest.approx(1 - 3 / 7)


def test_near_copies_are_left_out_per_problem_and_seed():
    good, bad = np.array([5, 0, 0, 5, 3, 2, 2, 3.]), np.array([1, 4, 4, 1, 5, 0, 0, 5.])
    tables = {0: {"p": good, "q": bad, "r": good, "s": bad}, 1: {"p": good, "q": bad, "r": good, "s": bad}}
    out = rs.split(tables, {("q", 0), ("q", 1), ("s", 0), ("s", 1)})
    assert out["without"]["problems"] == 2 and out["without"]["candidates"] == 40 and out["without"]["reference"] == 1.0
    assert out["copies only"]["diff"] == pytest.approx(-1.6)
    part = rs.split(tables, {("q", 0), ("s", 0)})
    assert part["without"]["problems"] == 4 and part["without"]["candidates"] == 60  # q and s stay for seed 1
    assert rs.split(tables, set())["copies only"] is None


def test_a_near_copy_that_matches_no_problem_is_an_error():
    row = np.ones(8)
    with pytest.raises(KeyError):
        rs.split({0: {"heldout:HumanEval/1": row, "heldout:HumanEval/2": row}}, {("HumanEval/1", 0)})
    named = rs.by_problem({"set-a:HumanEval/1": [1, 0, 0, 1], "set-a:HumanEval/2": [1, 1, 0, 1]}, {"set-a:HumanEval/1": [1, 0, 1, 0], "set-a:HumanEval/2": [2, 0, 1, 0]})
    assert list(named) == ["HumanEval/1", "HumanEval/2"] and list(named["HumanEval/2"]) == [1, 1, 0, 1, 2, 0, 1, 0]
    assert rs.split({0: named}, {("HumanEval/1", 0)})["without"] is None  # one problem left: no interval
    with pytest.raises(ValueError):
        rs.by_problem(*({"a:P/1": [1, 0, 0, 1], "b:P/1": [1, 0, 0, 1]} for _ in "ab"))


def test_markdown_marks_the_main_number():
    g = {"problems": 100, "candidates": 1000, "reference": 0.7, "reading": 0.5, "diff": 0.2, "ci": [0.1, 0.3]}
    lim = {str(t): {"without": g, "copies only": None} for t in rs.LIMITS}
    d = {"problems": 123, "seeds": [0], "right": 99, "not parsed": 0, "near-copies": {str(t): 20 for t in rs.LIMITS}, "near-copies, names kept": {str(t): 5 for t in rs.LIMITS}, "near-copies that are right": 19,
         "median similarity": 0.5, "median tokens of the official solution": {"near-copies": 20.0, "others": 60.0}, "INCORRECT first": {"all": g, **lim}, "CORRECT first": {"all": g, **lim},
         "how alike": {"Claude's right references": {"official": 0.5, "other": 0.6, "official minus other": {"problems": 90, "mean": -0.1, "ci": [-0.2, 0.0]}}}}
    m = {"problems": 100, "mean": 0.23, "ci": [0.15, 0.31]}
    md = rs.to_markdown({"limit": 0.8, "pairs": {f"7B, {rs.HE}": d}, "others": {rs.HE: {"7B": {"near-copies": m, "7B minus this": None}, "Claude Opus": {"near-copies": m, "7B minus this": m}}}})
    assert "| Claude Opus | 100 | 23% [15, 31] | 23% [15, 31] (100) |" in md
    assert md.count("**+0.20 [+0.10, +0.30] (100)**") == 1 and "| without near-copies | 100 | 0.50 | 0.70 | +0.20 [+0.10, +0.30] |" in md and "20 (16%)" in md and "-0.100 [-0.200, +0.000]" in md
