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


def test_code_with_emoji_is_not_broken():
    ref = REF.replace("return [(1, 1)", "return [('\U0001F600', 'a'), (1, 1)")
    assert "\U0001F600" in ref and "\\U" not in ref  # the character itself, not an escape
    assert decide("diffref", run_trusted("diffref", ADD_OK, ref)) is True
    assert decide("diffref", run_trusted("diffref", ADD_BAD, ref)) is False
    assert decide("selftest", run_trusted("selftest", ADD_OK + "# \U0001F600\n", TESTS + "assert add('\U0001F600', '') == '\U0001F600'\n")) is True


def test_strict_harness_separates_list_and_tuple():
    ref = "def reference(a, b):\n    return (a, [b])\ndef gen_inputs():\n    return [(1, 2)]\n"
    same, outer, inner = ("def add(a, b):\n    return " + x + "\n" for x in ("(a, [b])", "[a, [b]]", "(a, (b,))"))
    for sol, loose, strict in ((same, True, True), (outer, True, False), (inner, True, False)):
        for harness, want in ((2, loose), (3, strict)):
            nonce = "@@nonce123@@"
            p = subprocess.run([sys.executable, "-c", build_script("diffref", sol, ref, "add", nonce, harness=harness)], capture_output=True, text=True, timeout=60)
            assert decide("diffref", parse_result(p.stdout, nonce)) is want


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


def test_official_harness_replaces_the_reference_but_keeps_the_inputs():
    official = "def add(a, b):\n    return a + b\n"
    wrong_ref = "def reference(a, b):\n    return a - b\n\ndef gen_inputs():\n    return [(1, 2), (3, 4)]\n"
    no_ref = "def gen_inputs():\n    return [(1, 2)]\n"
    blind = "def reference(a, b):\n    return a + b\n\ndef gen_inputs():\n    return [(0, 0)]\n"
    no_inputs = "def reference(a, b):\n    return a + b\n"
    good, bad = "def add(a, b):\n    return b + a\n", "def add(a, b):\n    return a - b\n"
    for sol, art, own, off in ((good, wrong_ref, False, True), (bad, wrong_ref, True, False), (good, no_ref, None, True),
                               (bad, blind, True, True), (good, no_inputs, None, None)):
        for harness, want in ((2, own), (4, off)):
            nonce = "@@n@@"
            script = build_script("diffref", sol, art, "add", nonce, harness=harness, official=official)
            p = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, timeout=60)
            assert decide("diffref", parse_result(p.stdout, nonce)) is want, (sol, art, harness)
    with pytest.raises(ValueError):
        build_script("diffref", good, blind, "add", "@@n@@", harness=4)


def test_official_strict_harness_makes_both_changes():
    official = "def pair(a, b):\n    return (a, b)\n"
    art = "def reference(a, b):\n    return [b, a]\n\ndef gen_inputs():\n    return [(1, 2)]\n"  # a wrong reference
    for sol, usual, strict in (("def pair(a, b):\n    return (a, b)\n", True, True), ("def pair(a, b):\n    return [a, b]\n", True, False),
                               ("def pair(a, b):\n    return (b, a)\n", False, False)):
        for harness, want in ((4, usual), (5, strict)):
            p = subprocess.run([sys.executable, "-c", build_script("diffref", sol, art, "pair", "@@n@@", harness=harness, official=official)], capture_output=True, text=True, timeout=60)
            assert decide("diffref", parse_result(p.stdout, "@@n@@")) is want, (sol, harness)


def test_contract_harness_only_counts_valid_inputs():
    from verifier.strategies.exec_based import with_contract
    he = {"entry_point": "half", "prompt": 'def half(n):\n    """Half of an even number."""\n', "contract": '\n    assert n % 2 == 0, "invalid inputs"\n', "canonical_solution": "    return n // 2\n"}
    mb = {"entry_point": "half", "prompt": '"""Half of an even number."""\n', "contract": '\n  assert n % 2 == 0, "invalid inputs"\n', "canonical_solution": "\ndef half(n):\n  return n // 2\n"}
    art = "def reference(n):\n    return 'wrong'\n\ndef gen_inputs():\n    return [(3,), (100,), (4,)]\n"
    odd_differs, even_differs = "def half(n):\n    return n / 2\n", "def half(n):\n    return n // 2 if n < 10 else 0\n"
    for prob in (he, mb):
        for sol, want, example in ((odd_differs, True, None), (even_differs, False, {"args": "100", "expected": "50", "how": "returned", "got": "0"})):
            script = build_script("diffref", sol, art, "half", "@@n@@", harness=7, official=with_contract(prob))
            r = parse_result(subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, timeout=60).stdout, "@@n@@")
            assert decide("diffref", r) is want and r["example"] == example and (r["n_inputs"], r["n_valid"]) == (3, 2), (sol, r)


def test_contract_harness_compares_as_the_benchmark_does():
    """EvalPlus compares some problems by special rules and numbers with a tolerance. Harness 4 does not, harness 7 must."""
    from evalplus.data import get_human_eval_plus, get_mbpp_plus
    from evalplus.eval import _special_oracle as oracle
    from verifier.strategies import exec_based
    names = {p["entry_point"] for p in [*get_mbpp_plus().values(), *get_human_eval_plus().values()]}
    rules = {}; exec(exec_based._SAME.split("def _near")[0], rules)
    assert rules["_SETS"] == set(oracle.MBPP_OUTPUT_SET_EQ_TASKS) and rules["_SOME"] == set(oracle.MBPP_OUTPUT_NOT_NONE_TASKS)
    assert {"surface_Area", "digit_distance_nums", "find_zero"} <= names  # are_equivalent and sum_div are no longer part of MBPP+
    cases = [  # entry point, official answer, tolerance, answer of the program, inputs, equal by the benchmark's rule?
        ("Diff", "[1, 2, 2]", 0, "(2, 1)", "(0,)", True), ("Diff", "[1, 2]", 0, "[1]", "(0,)", False), ("other", "[1, 2]", 0, "[2, 1]", "(0,)", False),
        ("check_str", "__import__('re').search('a', 'a')", 0, "__import__('re').search('a', 'a')", "(0,)", True), ("check_str", "None", 0, "False", "(0,)", True),
        ("check_str", "None", 0, "True", "(0,)", False), ("sum_div", "5", 0, "0", "(0,)", True), ("sum_div", "5", 0, "4", "(0,)", False),
        ("are_equivalent", "True", 0, "False", "(0,)", True), ("surface_Area", "33", 0, "40", "(4, 2)", False), ("surface_Area", "1", 0, "39", "(4, 2)", True),
        ("digit_distance_nums", "0", 0, "6", "(1, 25)", True), ("digit_distance_nums", "0", 0, "5", "(1, 25)", False),
        ("find_zero", "-0.5", 1e-4, "-0.50001", "([1, 2],)", True), ("find_zero", "-0.5", 1e-4, "-0.6", "([1, 2],)", False),
        ("other", "1.0", 0, "1.0000009", "(0,)", True), ("other", "1.0", 0, "1.00005", "(0,)", False), ("other", "[1.0]", 1e-4, "[1.00005]", "(0,)", True),
        ("other", "0", 0, "False", "(0,)", True), ("other", "'a'", 0, "'b'", "(0,)", False), ("other", "{'a': 1}", 0, "{'a': 1.0}", "(0,)", True)]
    for name, official, tol, got, inputs, want in cases:
        prob = {"entry_point": name, "prompt": "", "contract": "\n  assert True\n", "canonical_solution": f"\ndef {name}(*a):\n  return {official}\n", "atol": tol}
        script = build_script("diffref", f"def {name}(*a):\n    return {got}\n", f"def reference(*a):\n    return 0\n\ndef gen_inputs():\n    return [{inputs}]\n", name, "@@n@@",
                              harness=7, official=exec_based.with_contract(prob))
        r = parse_result(subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, timeout=60).stdout, "@@n@@")
        assert decide("diffref", r) is want, (name, official, got, r)


def test_other_harnesses_ignore_the_official_solution():
    for kind, h in (("diffref", 1), ("diffref", 2), ("diffref", 3), ("selftest", 2), ("diffperf", 2), ("agree", 2)):
        assert build_script(kind, "s", "a", "f", "n", harness=h, official="secret") == build_script(kind, "s", "a", "f", "n", harness=h)


# ---------------------------------------------------------------- harness 2
from verifier.strategies.exec_based import EXEC_STRATEGIES, problem_imports  # noqa: E402


def run_trusted_v(kind, solution, artefact, harness, imports=""):
    nonce = "@@nonce123@@"
    p = subprocess.run([sys.executable, "-c", build_script(kind, solution, artefact, "add", nonce,
                                                           harness=harness, imports=imports)],
                       capture_output=True, text=True, timeout=60)
    return parse_result(p.stdout, nonce)


PYTEST_STYLE = ("import pytest\n\ndef test_basic():\n    assert add(1, 1) == 2\n    assert add(2, 5) == 7\n\n"
                "def test_zero():\n    assert add(0, 0) == 0\n")


def test_v1_unchanged_ignores_pytest_style():
    assert run_trusted_v("selftest", ADD_OK, PYTEST_STYLE, 1)["status"] == "artefact_invalid"


def test_v2_runs_pytest_style_functions():
    ok = run_trusted_v("selftest", ADD_OK, PYTEST_STYLE, 2)
    assert ok["status"] == "ok" and ok["n_test_functions"] == 2 and decide("selftest", ok) is True
    bad = run_trusted_v("selftest", ADD_BAD, PYTEST_STYLE, 2)
    assert bad["outcomes"] == ["fail", "pass"] and decide("selftest", bad) is False


def test_v2_mixed_asserts_and_functions():
    art = "assert add(1, 2) == 3\n" + PYTEST_STYLE
    r = run_trusted_v("selftest", ADD_OK, art, 2)
    assert r["n"] == 3 and r["n_asserts"] == 1 and decide("selftest", r) is True


def test_v2_entry_point_redefinition_ignored():
    art = "def add(a, b):\n    return a + b\nassert add(2, 5) == 7\n"
    assert decide("selftest", run_trusted_v("selftest", ADD_BAD, art, 2)) is False


REF_TYPED = ("def reference(a: List[int], b: int) -> int:\n    return sum(a) + b\n"
             "def gen_inputs():\n    return [([1, 2], 3), ([], 0)]\n")
SUM_OK = "from typing import List\ndef add(a, b):\n    return sum(a) + b\n"


def test_v2_provides_problem_imports_to_reference():
    assert run_trusted_v("diffref", SUM_OK, REF_TYPED, 1)["why"] == "NameError"
    r = run_trusted_v("diffref", SUM_OK, REF_TYPED, 2, imports="from typing import List")
    assert r["status"] == "ok" and decide("diffref", r) is True


def test_v1_ignores_imports_argument():
    r = run_trusted_v("diffref", SUM_OK, REF_TYPED, 1, imports="from typing import List")
    assert r["status"] == "artefact_invalid"


def test_problem_imports():
    prompt = "from typing import List, Tuple\nimport math\n\ndef f(x: List[int]):\n    \"\"\"doc\"\"\"\n"
    assert problem_imports(prompt) == "from typing import List, Tuple\nimport math"
    assert problem_imports("def f(:\n") == ""


SUMSQ_REF = ("def reference(xs):\n    return sum(x * x for x in xs)\n"
             "def gen_inputs():\n    return [([1, 2, 3],), ([],), ([5],)]\n")
STRESS = "def gen_stress_inputs():\n    return [(list(range(200000)),)]\n"
SUMSQ_FAST = "def add(xs):\n    return sum(x * x for x in xs)\n"
SUMSQ_SLOW = ("def add(xs):\n    t = 0\n    for i in range(len(xs)):\n"
              "        for j in range(len(xs)):\n            if i == j:\n                t += xs[i] * xs[j]\n"
              "    return t\n")


def run_perf(sol, art):
    nonce = "@@nonce123@@"
    p = subprocess.run([sys.executable, "-c", build_script("diffperf", sol, art, "add", nonce, harness=2)],
                       capture_output=True, text=True, timeout=120)
    return parse_result(p.stdout, nonce)


def test_diffperf_rejects_slow_candidate_on_stress_input():
    fast, slow = run_perf(SUMSQ_FAST, SUMSQ_REF + STRESS), run_perf(SUMSQ_SLOW, SUMSQ_REF + STRESS)
    assert fast["stress_n"] == 1 and fast["stress_timeouts"] == 0 and decide("diffperf", fast) is True
    assert slow["mismatches"] == 0 and slow["stress_timeouts"] == 1 and decide("diffperf", slow) is False
    assert decide("diffref", slow) is True  # plain diffref misses it: the blind spot


def test_diffperf_ignores_crash_on_stress_and_missing_generator():
    crashing_stress = "def gen_stress_inputs():\n    return [('not a list',)]\n"
    r = run_perf(SUMSQ_FAST, SUMSQ_REF + crashing_stress)
    assert r["stress_timeouts"] == 0 and decide("diffperf", r) is True
    r2 = run_perf(SUMSQ_FAST, SUMSQ_REF)  # no gen_stress_inputs -> plain diffref
    assert r2["stress_n"] == 0 and decide("diffperf", r2) is True


def test_diffperf_registry():
    s = EXEC_STRATEGIES["diffref-perf"]
    assert s.kind == "diffperf" and s.harness == 2 and "gen_stress_inputs" in s.template


def test_v2_registry():
    s2, d2 = EXEC_STRATEGIES["selftest-v2"], EXEC_STRATEGIES["diffref-v2"]
    assert s2.artefact_strategy == "selftest" and s2.harness == 2
    assert s2.template_sha256 == EXEC_STRATEGIES["selftest"].template_sha256
    assert d2.artefact_strategy == "diffref-v2" and d2.harness == 2 and d2.max_tokens == 1536
    assert "never the expected result" in d2.template.replace("\\\n", "")


def test_example_harness_gives_the_same_verdicts_and_the_shortest_failing_call():
    art = "def reference(xs, k):\n    return sorted(xs)[:k]\ndef gen_inputs():\n    return [([5, 4, 3, 2, 1], 2), ([1, 2], 1), ([3, 1], 1), ([2, 2, 1], 3)]\n"
    want = {
        "def f(xs, k):\n    return sorted(xs)[:k]\n": None,
        "def f(xs, k):\n    return xs[:k]\n": {"args": "[3, 1], 1", "expected": "[1]", "how": "returned", "got": "[3]"},
        "def f(xs, k):\n    return sorted(xs)[k]\n": {"args": "[1, 2], 1", "expected": "[1]", "how": "returned", "got": "2"},
        "def f(xs, k):\n    return 1 / (len(xs) - 2)\n": {"args": "[1, 2], 1", "expected": "[1]", "how": "raised", "got": "ZeroDivisionError"},
        "def f(xs, k):\n    while xs[0] == 3: pass\n    return sorted(xs)[:k]\n": {"args": "[3, 1], 1", "expected": "[1]", "how": "timeout", "got": ""},
    }
    for sol, example in want.items():
        out = {}
        for harness in (2, 6):
            p = subprocess.run([sys.executable, "-c", build_script("diffref", sol, art, "f", "@@n@@", harness=harness)], capture_output=True, text=True, timeout=60)
            out[harness] = parse_result(p.stdout, "@@n@@")
        assert out[6].pop("example") == example and out[2] == out[6], sol
        assert decide("diffref", out[2]) == decide("diffref", out[6]) == (example is None)
