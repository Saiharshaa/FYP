"""The five strategies in OpenClaw (openclaw/run_strategies.py): the texts are the harness's, and only the message or the workspace changes."""
import re
import sys
from pathlib import Path

import pytest

OPENCLAW = Path(__file__).resolve().parents[1] / "openclaw"
sys.path.insert(0, str(OPENCLAW))
import run_local_skill as runner  # noqa: E402
import run_strategies as rs  # noqa: E402
import tool_adapter  # noqa: E402

from verifier.strategies.exec_based import DIFFREF_V2_TEMPLATE, EXEC_STRATEGIES, SELFTEST_TEMPLATE  # noqa: E402
from verifier.strategies.judge import DIRECT_SWAPPED_TEMPLATE, REASON_TEMPLATE  # noqa: E402

PROBLEM = {"entry_point": "f", "prompt": 'def f(x):\n    """Double x."""\n'}
ROWS = [{"problem_id": "HumanEval/0", "candidate_id": c, "solution": f"def f(x):\n    return {c}\n"} for c in ("a", "b")]


@pytest.fixture(autouse=True)
def untouched(monkeypatch):
    """prepare() changes the runner. The changes are undone after each test."""
    for name in ("CONFIG", "LOCAL_WORKSPACE", "STRATEGY", "MAX_TOKENS", "settings", "turns"):
        monkeypatch.setattr(runner, name, getattr(runner, name))
    monkeypatch.setattr(runner.server_up, "__defaults__", runner.server_up.__defaults__)


def words(text: str) -> str:
    return " ".join(text.split())


def body(skill: str) -> str:
    return (rs.SKILLS / "skills" / skill / "SKILL.md").read_text().split("---\n", 2)[2].strip()


def test_the_skills_say_what_the_harness_says():
    sentence = "The solution is correct only if it returns the right result for every valid input described by the problem, not just the examples in the docstring."
    for skill, template in (("read-verdict", DIRECT_SWAPPED_TEMPLATE), ("reason-verdict", REASON_TEMPLATE)):
        text, task = words(body(skill)), words(template.split("```\n")[-1])
        assert text.endswith(task) and sentence in text and sentence in words(template)
        assert text == f"You are reviewing a candidate solution to a programming problem. The user message gives the problem and the candidate solution. {sentence} {task}"
    text = words(body("selftest-oracle"))
    task = words(SELFTEST_TEMPLATE.split("```\n", 1)[1]).replace("call `{entry_point}` directly", "call the function directly").replace("define `{entry_point}`.", "define the function named in the user message. Do not run any code.")
    assert text.endswith(task) and "You have not seen any implementation." in text
    assert (rs.SKILLS / "skills/diffref-oracle/SKILL.md").read_bytes() == (OPENCLAW / "workspace/skills/diffref-oracle/SKILL.md").read_bytes()
    assert words(DIFFREF_V2_TEMPLATE).count("Prefer brute force and clarity over speed.") == words(body("diffref-oracle")).count("Prefer brute force and clarity over speed.") == 1


def test_every_skill_has_its_name_and_a_description_and_an_agent_with_the_same_text():
    note = (OPENCLAW / "workspace-local/AGENTS.md").read_text().split("\n\n", 1)[1]
    more = {"reasoning": "Write this reasoning out in your reply, before the verdict. "}  # without it the 7B gave only the verdict in 8 of 9 turns: its instructions stand before the problem
    for strategy, (skill, *_) in rs.STRATEGIES.items():
        head = (rs.SKILLS / "skills" / skill / "SKILL.md").read_text().split("---\n", 2)[1]
        assert re.search(rf"^name: {skill}$", head, re.M) and re.search(r"^description: .{40,}$", head, re.M)
        agents = (OPENCLAW / rs.AGENTS[strategy] / "AGENTS.md").read_text()
        assert agents.count(more.get(strategy, "# Verifier agent")) == 1
        assert words(agents.replace(more.get(strategy, "\0"), "")) == words(f"# Verifier agent {body(skill)} {note}") and not (OPENCLAW / rs.AGENTS[strategy] / "skills").exists()


@pytest.mark.parametrize("strategy", list(rs.STRATEGIES))
def test_a_skill_is_named_and_an_agent_gets_only_the_problem(strategy):
    skill, _, limit, judges = rs.STRATEGIES[strategy]
    mode = rs.prepare(strategy, "skill")
    turns = runner.turns(mode, ROWS, {"HumanEval/0": PROBLEM}, [3, 4])
    assert [(t[0], t[2]) for t in turns] == ([(3, "a"), (3, "b"), (4, "a"), (4, "b")] if judges else [(3, "*"), (4, "*")])
    text = turns[0][3]
    assert text.startswith(tool_adapter.NAMED) and f"- {skill}\n" in text and f"\n/{skill} " in text and "Double x." in text and ("return a" in text) == judges
    s = runner.settings(3)["agents"]["defaults"]
    assert s["skills"] == [skill] and list(s["models"].values())[0]["params"]["maxTokens"] == limit and list(s["models"].values())[0]["params"]["extra_body"]["seed"] == 3
    assert "127.0.0.1:8081" in runner.CONFIG.read_text() and runner.server_up.__defaults__ == ("http://127.0.0.1:8081/health",)


@pytest.mark.parametrize("strategy", list(rs.STRATEGIES))
def test_the_agents_log_is_ready_for_the_sandbox_or_holds_verdicts(strategy):
    _, harness, _, judges = rs.STRATEGIES[strategy]
    mode = rs.prepare(strategy, "agent")
    seed, pid, cid, text = runner.turns(mode, ROWS, {"HumanEval/0": PROBLEM}, [0])[0]
    assert text.startswith("Problem:\n```python\ndef f(x):" if judges else "Function name: f\n") and "/" not in text.splitlines()[0]
    assert "skills" not in runner.settings(0)["agents"]["defaults"] and "supportsTools: false" in runner.CONFIG.read_text()
    r = runner.record(mode, "g", seed, pid, cid, text, {"ok": True, "final": "Fine.\nVERDICT: INCORRECT"}, "", 1.0)
    assert r.strategy == f"{harness}-openclaw-agent" and r.verdict == (False if judges else None)
    if not judges:
        assert EXEC_STRATEGIES[r.strategy].kind == harness and EXEC_STRATEGIES[r.strategy].harness == 2 and EXEC_STRATEGIES[f"{harness}-openclaw-skill"].kind == harness


def test_the_judges_see_the_harness_blocks():
    text = rs.message("reading", PROBLEM, ROWS[0]["solution"])
    prompt = DIRECT_SWAPPED_TEMPLATE.format(problem=PROBLEM["prompt"].strip(), solution=ROWS[0]["solution"].strip())
    assert text in prompt
