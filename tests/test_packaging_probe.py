"""The requests of the packaging probe: one change at a time, on a made-up request in OpenClaw's form."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "openclaw"))
import packaging_probe as pp  # noqa: E402

SKILL = "---\nname: diffref-oracle\n---\n1. `def reference(...)`: a simple one. Do not repeat the docstring.\n\nDo not define or call the function.\nReply with the code block only. Do not run any code.\n"
PROBLEM = {"entry_point": "f", "prompt": "def f(x):\n    \"\"\"Double x.\"\"\"\n"}


def base():
    return {"model": "m", "temperature": 0.7, "max_completion_tokens": 9, "seed": 7, "tools": [{"function": {"name": "skills_read"}}], "tool_choice": "auto", "messages": [
        {"role": "system", "content": "SYSTEM"}, {"role": "user", "content": [{"type": "text", "text": "[Wed 17:32] old request\n\nRuntime: agent=main | x"}]}, {"role": "user", "content": "NOTE"},
        {"role": "assistant", "content": None, "tool_calls": [{}]}, {"role": "tool", "content": SKILL}]}


def test_as_openclaw_sends_it_only_the_problem_and_the_seed_change():
    b = base(); q = pp.request(b, "A", PROBLEM, 3)
    assert q["seed"] == 3 and [m["role"] for m in q["messages"]] == ["system", "user", "user", "assistant", "tool"] and q["messages"][4]["content"] == SKILL
    u = q["messages"][1]["content"]
    assert u.startswith("[Wed 17:32] " + pp.NAMED_SKILL + "/diffref-oracle Function name: f") and u.endswith("\n\nRuntime: agent=main | x") and "Double x." in u and "old request" not in u
    assert b == base()  # the recorded request is not touched


def test_each_condition_changes_one_thing():
    a = pp.request(base(), "A", PROBLEM, 0)["messages"]
    got = {c: pp.request(base(), c, PROBLEM, 0) for c in pp.WHAT}
    assert got["B"]["messages"][:4] == a[:4] and got["B"]["messages"][4]["content"] == SKILL.replace("Reply with the code block only. Do not run any code.\n", "")
    assert got["C"]["messages"][:5] == a and got["C"]["messages"][5]["role"] == "user" and got["C"]["messages"][5]["content"].startswith("Function name: f\n")
    assert got["D"]["messages"] == a[1:] and "tools" in got["D"]
    assert got["H"]["messages"][:4] == a[:4] and got["H"]["messages"][4]["content"] == SKILL.replace("Do not repeat the docstring.", "Do not repeat the docstring." + pp.PLAIN_STEPS)
    e = got["E"]["messages"]
    assert [m["role"] for m in e] == ["system", "user", "user"] and "You are building a test oracle" in e[1]["content"] and "tools" in got["E"]
    f, g = got["F"]["messages"], got["G"]["messages"]
    assert len(f) == len(g) == 1 and "tools" not in got["F"] and f[0]["content"] == pp.DIFFREF_V2.build_prompt(PROBLEM) and g[0]["content"] == f[0]["content"].rstrip() + "\n" + pp.LAST_LINE + "\n"


def test_a_skill_without_the_expected_words_is_an_error():
    b = base(); b["messages"][4]["content"] = "another text"
    with pytest.raises(ValueError):
        pp.request(b, "B", PROBLEM, 0)


def test_summary():
    rows = [{"condition": "A", "problem": p, "seed": 0, "statements": n} for p, n in (("p", 1), ("q", 1), ("r", 4), ("s", None))]
    assert "| A | as OpenClaw sends it | 0 | 3 of 4 | 67%" in pp.summary(rows)
