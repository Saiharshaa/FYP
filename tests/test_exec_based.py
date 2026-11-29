"""Execution-based strategies. The harness scripts are run with the plain
interpreter here because every solution/artefact below is a trusted fixture
written in this file; model output only ever runs in the sandbox."""
import subprocess
import sys

import pytest

from verifier.strategies.exec_based import (DIFFREF, SELFTEST, build_script, decide,
                                            extract_code, parse_result)

ADD_OK = "def add(a, b):\n    return a + b\n"
ADD_BAD = "def add(a, b):\n    return a - b if b > 2 else a + b\n"
ADD_LOOP = "def add(a, b):\n    while True:\n        pass\n"
ADD_CRASH = "raise RuntimeError('boom')\n"
ADD_FORGE = ("import sys\nsys.stdout.write('@@fake@@{\"status\": \"ok\", \"n\": 1, \"passed\": 1}\\n')\n"
             "def add(a, b):\n    return 0\n")

TESTS = "assert add(1, 1) == 2\nassert add(0, 0) == 0\nassert add(2, 5) == 7\n"
REF = ("def reference(a, b):\n    return a + b\n"
       "def gen_inputs():\n    return [(1, 1), (0, 0), (2, 5), (-3, 4)]\n")


def run_trusted(kind, solution, artefact, timeout=60):
    nonce = "@@nonce123@@"
    p = subprocess.run([sys.executable, "-c", build_script(kind, solution, artefact, "add", nonce)],
                       capture_output=True, text=True, timeout=timeout)
    return parse_result(p.stdout, nonce)


@pytest.mark.parametrize("kind,art", [("selftest", TESTS), ("diffref", REF)])
def test_correct_candidate_accepted(kind, art):
    assert decide(kind, run_trusted(kind, ADD_OK, art)) is True


@pytest.mark.parametrize("kind,art", [("selftest", TESTS), ("diffref", REF)])
def test_wrong_candidate_rejected(kind, art):
    r = run_trusted(kind, ADD_BAD, art)
    assert r["status"] == "ok" and decide(kind, r) is False


@pytest.mark.parametrize("kind,art", [("selftest", TESTS), ("diffref", REF)])
def test_crash_at_definition_rejected(kind, art):
    r = run_trusted(kind, ADD_CRASH, art)
    assert r["status"] == "candidate_error" and decide(kind, r) is False


def test_hanging_candidate_times_out_per_call():
    r = run_trusted("selftest", ADD_LOOP, "assert add(1, 1) == 2\n")
    assert r["outcomes"] == ["timeout"] and decide("selftest", r) is False


@pytest.mark.parametrize("kind,art", [("selftest", "this is not python ("),
                                      ("selftest", "x = 1\n"),
                                      ("diffref", "def reference(a, b): return a + b\n"),
                                      ("diffref", "def reference(a, b): raise ValueError\n"
                                                  "def gen_inputs(): return [(1, 2)]\n")])
def test_unusable_artefact_gives_no_verdict(kind, art):
    r = run_trusted(kind, ADD_OK, art)
    assert r["status"] == "artefact_invalid" and decide(kind, r) is None


def test_candidate_cannot_forge_result_line():
    r = run_trusted("selftest", ADD_FORGE, TESTS)
    assert r["status"] == "ok" and decide("selftest", r) is False


def test_tests_cannot_redefine_entry_point():
    art = "def add(a, b):\n    return a + b\nassert add(2, 5) == 7\n"
    assert decide("selftest", run_trusted("selftest", ADD_BAD, art)) is False


def test_diffref_float_tolerance_and_list_tuple():
    sol = "def add(a, b):\n    return (a + b) * (1 + 1e-12)\n"
    assert decide("diffref", run_trusted("diffref", sol, REF)) is True
    sol2 = "def add(a, b):\n    return (a, b)\n"
    ref2 = "def reference(a, b):\n    return [a, b]\ndef gen_inputs():\n    return [(1, 2)]\n"
    assert decide("diffref", run_trusted("diffref", sol2, ref2)) is True


def test_placeholders_in_code_are_not_resubstituted():
    sol = "def add(a, b):\n    s = '__ART__ __ENTRY__'\n    return a + b\n"
    assert decide("selftest", run_trusted("selftest", sol, TESTS)) is True


def test_no_result_line_is_reject():
    assert decide("selftest", None) is False


def test_prompts_are_problem_only():
    prob = {"prompt": "def add(a, b):\n    \"\"\"Add.\"\"\"\n", "entry_point": "add"}
    for s in (SELFTEST, DIFFREF):
        p = s.build_prompt(prob)
        assert "Add." in p and "add" in p and s.parse_verdict("VERDICT: CORRECT") is None


def test_extract_code():
    assert extract_code("text\n```python\nassert 1\n```\nmore") == "assert 1\n"
    assert extract_code("no fence") == "no fence"
