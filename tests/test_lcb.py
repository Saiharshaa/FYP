"""LiveCodeBench adapter. The grader script is run with the plain interpreter
here because every solution below is a trusted fixture in this file; model
output only ever runs in the sandbox."""
import base64
import json
import pickle
import subprocess
import sys
import zlib

import pytest

from verifier.corpus import lcb


def test_unwrap_starter():
    st = "class Solution:\n    def findXSum(self, nums: List[int], k: int, x: int) -> List[int]:\n        "
    assert lcb.unwrap_starter(st, "findXSum") == "def findXSum(nums: List[int], k: int, x: int) -> List[int]:"
    assert lcb.unwrap_starter("class Solution:\n    def f(self) -> int:\n", "f") == "def f() -> int:"
    assert lcb.unwrap_starter("class Solution:\n    def g(self, a):\n", "missing") is None


def _private(obj) -> str:
    return base64.b64encode(zlib.compress(pickle.dumps(obj))).decode()


def test_decode_tests_public_and_private():
    tests = [{"input": "[1,2]\n3", "output": "6", "testtype": "functional"}]
    assert lcb.decode_tests(json.dumps(tests)) == tests
    assert lcb.decode_tests(_private(json.dumps(tests))) == tests


class _Evil:
    def __reduce__(self):
        return (print, ("pwned",))


def test_private_decoder_refuses_globals():
    with pytest.raises(pickle.UnpicklingError):
        lcb.decode_tests(_private(_Evil()))


def test_private_decoder_refuses_non_string():
    with pytest.raises(ValueError):
        lcb.decode_tests(_private([1, 2, 3]))


PROB = {"task_id": "LCB/1", "entry_point": "addAll", "n_public": 1,
        "tests": [{"input": "[1,2]\n3", "output": "6"},
                  {"input": "[]\n0", "output": "0"},
                  {"input": "[5]\n-5", "output": "0"}]}


def grade(solution, prob=PROB, limit=2.0):
    nonce = "@@n@@"
    p = subprocess.run([sys.executable, "-c", lcb.grader_script(prob, solution, nonce, limit)],
                       capture_output=True, text=True, timeout=60)
    return lcb.to_label(prob, lcb.parse_grade(p.stdout, nonce), False)


def test_correct_top_level_function():
    lab = grade("def addAll(xs, k):\n    return sum(xs) + k\n")
    assert lab.correct and lab.n_plus_passed == 2


def test_correct_solution_class_like_lcb():
    lab = grade("class Solution:\n    def addAll(self, xs: List[int], k: int) -> int:\n        return sum(xs) + k\n")
    assert lab.correct


def test_wrong_on_private_test():
    lab = grade("def addAll(xs, k):\n    return sum(xs) + k if xs else 1\n")
    assert not lab.correct and lab.failure_category == "wrong_output"
    assert lab.failing_suite == "plus" and lab.failing_index == 0 and lab.base_status == "pass"


def test_error_and_timeout_and_mutation():
    assert grade("def addAll(xs, k):\n    raise ValueError\n").failure_category == "error"
    assert grade("def addAll(xs, k):\n    while True:\n        pass\n", limit=0.5).failure_category == "timeout"
    # mutating the input must not leak into later tests (deepcopy per call)
    assert grade("def addAll(xs, k):\n    s = sum(xs) + k\n    xs.append(99)\n    return s\n").correct


def test_tuple_result_compared_as_list():
    prob = {"task_id": "LCB/2", "entry_point": "pair", "n_public": 1,
            "tests": [{"input": "1\n2", "output": "[1, 2]"}]}
    assert grade("def pair(a, b):\n    return (a, b)\n", prob).correct


def test_missing_entry_point_is_error():
    assert grade("def other(xs, k):\n    return 0\n").failure_category == "error"


def test_killed_process_is_reject():
    lab = lcb.to_label(PROB, None, True)
    assert not lab.correct and lab.failure_category == "timeout"


def test_has_float():
    assert lcb._has_float([1, [2.5]]) and not lcb._has_float([1, "2.5", {"a": 3}])
