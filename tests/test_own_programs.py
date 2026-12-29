"""A verifier's reference turned into an answer to its problem (parsing only, nothing is run)."""
import ast

import pytest

from verifier.corpus.build import extract_solution
from verifier.corpus.own_programs import as_answer, convert

PROMPT = "from typing import List\n\ndef top(xs: List[int]) -> int:\n    \"\"\"Largest item.\"\"\"\n"
PROGRAM = "def helper(xs):\n    return sorted(xs)\n\ndef reference(xs: List[int]) -> int:\n    return helper(xs)[-1]\n"


def _functions(reply):
    tree = ast.parse(extract_solution(as_answer(reply, PROMPT, "top"), "top"))
    return [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]


def test_the_program_is_kept_and_the_inputs_are_not():
    assert _functions(f"```python\n{PROGRAM}\ndef gen_inputs():\n    return [([1, 2],)]\n```") == ["helper", "reference", "top"]


def test_a_reply_cut_off_in_its_inputs_still_has_a_program():
    assert _functions(f"```python\n{PROGRAM}\ndef gen_inputs():\n    return [([1, 2],), ([3,") == ["helper", "reference", "top"]


def test_a_reply_that_uses_the_problems_own_name():
    assert _functions("```python\ndef top(xs):\n    return max(xs)\n```") == ["top"]


def test_one_program_per_problem_and_seed():
    r = {"problem_id": "P", "candidate_id": "*", "strategy": "diffref-v2", "seed": 1, "response": f"```python\n{PROGRAM}```"}
    problems = {"P": {"prompt": PROMPT, "entry_point": "top"}}
    out = convert([r, {**r, "strategy": "selftest-v2"}], problems, "own-x")
    assert [(x["run_id"], x["strategy"], x["candidate_id"]) for x in out] == [("own-x", "generate", "own-s1")]
    with pytest.raises(ValueError):
        convert([r, r], problems, "own-x")
