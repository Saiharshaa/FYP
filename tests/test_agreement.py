import json
import subprocess
import sys

import pytest

from verifier.analysis.agreement import gains, pick_accepted, pick_largest
from verifier.analysis.subtle_confirm import reference_minus_reading
from verifier.strategies.exec_based import EXEC_STRATEGIES, build_script, decide, parse_result


def test_pick_largest_group_ties_and_missing():
    ok = {"a": True, "b": True, "c": False, "d": False}
    assert pick_largest({"a": (1,), "b": (1,), "c": (2,), "d": None}, ok) == 1.0
    assert pick_largest({"a": (1,), "b": (1,), "c": (2,), "d": (2,)}, ok) == 0.5
    assert pick_largest(dict.fromkeys(ok), ok) == 0.5  # nothing ran: random
    assert pick_accepted({"a": True, "b": False, "c": False, "d": True}, ok) == 0.5
    assert pick_accepted(dict.fromkeys(ok, False), ok) == 0.5


def test_gains():
    g = gains([{"random": .5, "oracle": 1.0, "agree": .75, "diffref": 1.0}])
    assert (g["gain_agree"], g["gain_diffref"], g["diff"]) == (.5, 1.0, .5)


def test_reference_minus_reading_uses_subtle_incorrect_only():
    x = lambda ok, sub, acc: {"problem": "p", "ok": ok, "subtle": sub, "acc": acc}
    read = [x(False, True, True), x(False, False, False), x(True, True, True)]
    ref = [x(False, True, False), x(False, False, True), x(True, True, True)]
    assert reference_minus_reading(read, ref)["diff"] == -1.0


ART = "import random\ndef reference(n): return n\ndef gen_inputs():\n    return [(random.randint(0, 99),) for _ in range(5)] + [(0,)]\n"


def _run(solution):  # trusted, hand-written snippets only
    s = EXEC_STRATEGIES["agree-v2"]
    out = subprocess.run([sys.executable, "-c", build_script(s.kind, solution, ART, "f", "@@t@@", harness=s.harness)],
                         capture_output=True, text=True, timeout=60).stdout
    return parse_result(out, "@@t@@")


def test_agree_script_groups_equal_outputs():
    a, b = _run("def f(n): return [n, 1.0]"), _run("def f(n): return (n, 1)")
    c, e = _run("def f(n): return [n + 1, 1]"), _run("def f(n): return 1 // n")
    assert a["n_inputs"] == 6 and a["outputs"] == b["outputs"]  # seeded inputs; list == tuple, 1.0 == 1
    assert a["outputs"] != c["outputs"] and e["status"] == "ok"
    assert _run("def g(n): return n")["status"] == "candidate_error"
    assert decide("agree", a) is None and json.dumps(a)
