"""Build the demo's "Two agents" tab: real starts of the agents' run in OpenClaw (src/verifier/harness/team.py), step by step.

The page follows a start with the other model as the checker. Its starts are drawn at random from groups of outcomes, so that every kind of ending is seen,
the bad ones too. For each answer: the program, whether it passes the printed examples as it stands, what the checker's reference says, and the hidden label.

    .venv/bin/python web/build_team.py        -> web/team.json (then run web/build_data.py, which puts it into the page)
"""
from __future__ import annotations

import ast
import json
import random
import sys
from pathlib import Path

from verifier.analysis import team_as_it_stands as amended
from verifier.corpus.labelling import load_problems
from verifier.harness import team
from verifier.strategies.exec_based import extract_code

WEB = Path(__file__).resolve().parent
GROUPS = {  # group: (test on the answers of a start, how many starts per writer)
    "caught": (lambda a: not a[0]["ok"] and a[0]["examples"] and a[0]["other"] is False and a[0]["same"] is not False and end(a) == "right", 1),
    "examples": (lambda a: not a[0]["ok"] and not a[0]["examples"] and end(a) == "right", 1),
    "at once": (lambda a: a[0]["ok"] and taken(a) == 0, 1),
    "missed": (lambda a: end(a) == "wrong", 1),
    "thrown away": (lambda a: a[0]["ok"] and a[0]["examples"] and a[0]["other"] is False, 1),
    "none": (lambda a: end(a) == "none", 1),
}
PASSES = team.WAYS["other model checks"]


def taken(answers: list[dict]) -> int | None:
    """The answer that the start ends with, counted from 0."""
    return next((n for n, a in enumerate(answers) if PASSES(a)), None)


def end(answers: list[dict]) -> str:
    n = taken(answers)
    return "none" if n is None else "right" if answers[n]["ok"] else "wrong"


def without_docstrings(code: str) -> str:
    """The program without the problem's text, which most answers repeat. A function that has nothing else keeps it."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return code
    lines, gone = code.split("\n"), set()
    for f in ast.walk(tree):
        if isinstance(f, ast.FunctionDef) and len(f.body) > 1 and isinstance(f.body[0], ast.Expr) and isinstance(f.body[0].value, ast.Constant) and isinstance(f.body[0].value.value, str) and f.body[1].lineno > f.body[0].end_lineno:
            gone |= set(range(f.body[0].lineno - 1, f.body[0].end_lineno))
    return "\n".join(x for n, x in enumerate(lines) if n not in gone)


def build(root: Path, key: str) -> list[dict]:
    seeds, out, rng = team.SETS[key]["seeds"], [], random.Random(2026)
    reply = {(m, x["problem_id"], x["seed"]): extract_code(x["response"]) for m in team.MODELS for x in team.written(root, m, key)}
    probs = load_problems([], "humaneval")
    for group, (test, n) in GROUPS.items():
        for writer in team.MODELS:
            past, checker = amended.history(root, writer, key), team.other(writer)
            pool = sorted(k for k, a in past.items() if test(a))
            for p, s in rng.sample(pool, min(n, len(pool))):
                steps = []
                for r, a in enumerate(past[p, s][:1 + (taken(past[p, s]) if taken(past[p, s]) is not None else team.ROUNDS)]):
                    run = team.run_name(writer, key, r)
                    program = next(x for x in team.jsonl(root / run / "corpus.jsonl") if (x["problem_id"], x["candidate_id"]) == (p, f"s{s}"))
                    seen = next(x for x in team.jsonl(root / f"gen-{run}-{checker}" / "exec_records.jsonl") if (x["problem_id"], x["candidate_id"], x["seed"]) == (p, f"s{s}", seeds[s]))
                    found = json.loads(seen["response"].split("\n", 1)[1]).get("result") or {}
                    steps.append({"code": without_docstrings(program["solution"]).strip("\n"), "right": a["ok"], "examples": a["examples"], "checker": a["other"], "own": a["same"], "inputs": found.get("n_valid"), "differ": found.get("mismatches"),
                                  "slow": found.get("candidate_timeouts") or 0, "fails": found.get("candidate_errors") or 0})
                q = probs[p]
                out.append({"group": group, "problem_id": p, "entry_point": q["entry_point"], "prompt": q["prompt"].strip("\n"), "writer": writer, "checker": checker, "start": s, "pool": len(pool),
                            "reference": without_docstrings(reply[checker, p, seeds[s]]).strip("\n"), "end": end(past[p, s]), "steps": steps})
            print(f"{group}, {writer} writes: {len(pool)} of {len(past)} starts", file=sys.stderr)
    return out


if __name__ == "__main__":
    runs = build(Path("results"), sys.argv[1] if len(sys.argv) > 1 else "he")
    (WEB / "team.json").write_text(json.dumps(runs, indent=1) + "\n")
