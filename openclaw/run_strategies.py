"""The five strategies of the harness in OpenClaw, behind one command (the first objective of the approved plan).

    reading     skills/read-verdict        one turn per candidate      a verdict line, INCORRECT named first
    reasoning   skills/reason-verdict      one turn per candidate      a text that ends in a verdict line
    selftest    skills/selftest-oracle     one turn per problem        assert statements for the CI sandbox
    reference   skills/diffref-oracle      one turn per problem        a reference and inputs for the CI sandbox
    voting      skills/read-verdict        reading with three seeds    the majority, counted from the saved verdicts as in the harness

Each strategy has one text, taken word for word from the harness's prompt, and the 7B gets it in one of two ways:

    --as skill    the user names the skill, and the agent loads it with a tool call (through likeliest_call.py on port 8081)
    --as agent    an agent of its own without tools, with the same text in its AGENTS.md (the model server is asked directly)

The user's message holds only the problem, and the candidate where one is judged. Turns, log and handling of errors are those of run_local_skill.py.
Nothing that a model writes is run here.

    .venv/bin/python openclaw/run_strategies.py reading --as skill --corpus pilot-mac-q15b --run-id verify-pilot-mac-x7b-skills --seeds 0 1 2 --jobs 4
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import run_local_skill as runner

SKILLS = runner.HERE / "workspace-strategies"
#            skill               the harness's strategy   longest reply      judges a candidate
STRATEGIES = {"reading": ("read-verdict", "direct-swapped", 64, True), "reasoning": ("reason-verdict", "reason", 768, True),
              "selftest": ("selftest-oracle", "selftest", 768, False), "reference": ("diffref-oracle", "diffref", 1536, False)}
AGENTS = {"reading": "workspace-agent-reading", "reasoning": "workspace-agent-reasoning", "selftest": "workspace-agent-selftest", "reference": "workspace-agent"}


def name(strategy: str, way: str) -> str:
    """The strategy's name in the log: that of the harness, and how OpenClaw gave the text."""
    return f"{STRATEGIES[strategy][1]}-openclaw-{way}"


def message(strategy: str, problem: dict, solution: str | None) -> str:
    """Only what changes from turn to turn, in the words of the harness's prompts."""
    if STRATEGIES[strategy][3]:
        return f"Problem:\n```python\n{problem['prompt'].strip()}\n```\n\nCandidate solution:\n```python\n{solution.strip()}\n```\n"
    return runner.skill_message(problem).removeprefix("/diffref-oracle ")


def prepare(strategy: str, way: str) -> str:
    """Sets the shared runner up. Returns its mode."""
    skill, _, limit, judges = STRATEGIES[strategy]
    mode = "reading" if judges else "skill"
    start = runner.NAMED_SKILL.replace("diffref-oracle", skill) + f"/{skill} " if way == "skill" else ""
    runner.MAX_TOKENS, runner.STRATEGY = limit, {mode: name(strategy, way)}
    runner.CONFIG = runner.HERE / ("openclaw-local-skill.json5" if way == "skill" else "openclaw.json5")
    runner.LOCAL_WORKSPACE = SKILLS if way == "skill" else runner.HERE / AGENTS[strategy]
    runner.server_up.__defaults__ = (f"http://127.0.0.1:{8081 if way == 'skill' else 8080}/health",)
    given = runner.settings

    def settings(seed: int) -> dict:
        s = given(seed)
        if way == "skill":  # only this skill is offered
            s["agents"]["defaults"]["skills"] = [skill]
        return s

    def turns(mode: str, rows: list[dict], problems: dict, seeds: list[int], limit: int | None = None) -> list[tuple[int, str, str, str]]:
        pids = list(dict.fromkeys(r["problem_id"] for r in rows))[:limit]
        if judges:
            return [(s, r["problem_id"], r["candidate_id"], start + message(strategy, problems[r["problem_id"]], r["solution"])) for s in seeds for r in rows if r["problem_id"] in pids]
        return [(s, p, "*", start + message(strategy, problems[p], None)) for s in seeds for p in pids]

    runner.settings, runner.turns = settings, turns
    return mode


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("strategy", choices=list(STRATEGIES))
    ap.add_argument("--as", dest="way", choices=["skill", "agent"], required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--results", default="results")
    a, rest = ap.parse_known_args()
    mode = prepare(a.strategy, a.way)
    sys.argv = [sys.argv[0], mode, "--run-id", a.run_id, "--results", a.results, *rest]
    runner.main()
    meta_path = Path(a.results) / a.run_id / "verify_meta.json"  # the runner's note names the harness's template; the text that was used is this file
    meta, text = json.loads(meta_path.read_text()), SKILLS / "skills" / STRATEGIES[a.strategy][0] / "SKILL.md" if a.way == "skill" else runner.LOCAL_WORKSPACE / "AGENTS.md"
    meta["strategies"][name(a.strategy, a.way)].update(template_sha256=hashlib.sha256(text.read_bytes()).hexdigest(), text=str(text.relative_to(runner.HERE)))
    meta_path.write_text(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
