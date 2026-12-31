"""Two agents in OpenClaw work on the same problem: a coder writes a program, and a verifier writes a reference to check it with.

Both agents get the same message, the problem, and neither sees what the other wrote. They differ in their standing instructions (openclaw/workspace-coder
and openclaw/workspace-agent) and, in team a, in the model. They have no tools. This script passes the messages and checks every answer in two steps:

    1. it must pass the examples printed in the problem
    2. it must agree with the verifier's reference on the verifier's inputs, but only if the reference passes the examples itself

A rejected answer is thrown away and the coder gets the same message again, at most twice. Every start has its own reference, which serves all its rounds.

    team a    coder 1.5B, verifier 7B        team b    coder 7B, verifier 7B: one model in both roles, as in many published systems

The same answers show what less checking would have done, because the examples alone accept whatever both steps accept. For a perfect check (the hidden
tests), a wrong answer that the team accepts is asked again as well. The team does not learn of it.

    team-b-he-r0                                       the coder's answers of round 0 (team b, held-out problems), then their labels
    gen-examples-team-b-he-r0, gen-team-b-he-r0-x7b    the two steps for these answers, run on GitHub
    gen-examples-refs-team-he                          the examples on the verifier's references

    python openclaw/run_coder.py skill --corpus heldout-mac-q15b --run-id team-b-he-r0     # the coder's turns
    python -m verifier.harness.team references he                                          # files for the sandbox: the examples on the references
    python -m verifier.harness.team checks team-b-he-r0                                    # files for the sandbox: the two steps for one round

Nothing that a model wrote is executed here.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from verifier.strategies.exec_based import extract_code

STARTS, ROUNDS = 3, 3
CODERS = {"a": "qwen2.5-coder-1.5b-instruct-q4km", "b": "qwen2.5-coder-7b-instruct-q4km"}
REFERENCE = "diffref-openclaw-agent"
SETS = {"pilot": {"corpus": "pilot-mac-q15b", "verifier": "gen-pilot-mac-x7b-openclaw-agent", "seeds": [0, 1, 2]},
        "he": {"corpus": "heldout-mac-q15b", "verifier": "gen-heldout-mac-x7b-openclaw-agent", "seeds": [6, 7, 8]}}
WAYS = {  # when an answer is accepted, given the outcomes of its checks
    "coder alone": lambda c: True,
    "examples": lambda c: c["examples"],
    "team": lambda c: c["examples"] and c["reference"] is not False,
    "perfect check": lambda c: c["ok"],
}


def jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def run_name(team: str, key: str, r: int) -> str:
    return f"team-{team}-{key}-r{r}"


def parts(run: str) -> tuple[str, str, int]:
    """The team, the problem set and the round that a run's name stands for."""
    m = re.fullmatch(rf"team-([{''.join(CODERS)}])-({'|'.join(SETS)})-r([0-{ROUNDS - 1}])", run)
    if not m:
        raise ValueError(f"not a round of a team: {run}")
    return m[1], m[2], int(m[3])


def outcomes(root: Path, team: str, key: str, r: int) -> dict[tuple[str, int], dict]:
    """(problem, start) -> the hidden label of this round's answer and what the two steps say. The reference's verdict is None if it gave none or if it
    failed an example itself. A check that is missing is an error."""
    run, v = run_name(team, key, r), SETS[key]
    shown = {x["problem_id"] for x in jsonl(root / f"gen-examples-{v['corpus']}" / "log.jsonl")}  # four statements have no example
    passes = {(x["problem_id"], x["candidate_id"]): x["verdict"] is True for x in jsonl(root / f"gen-examples-{run}" / "exec_records.jsonl")}
    good = {(x["problem_id"], x["candidate_id"]): x["verdict"] is True for x in jsonl(root / f"gen-examples-refs-team-{key}" / "exec_records.jsonl")}
    said = {(x["problem_id"], x["candidate_id"], x["seed"]): x["verdict"] for x in jsonl(root / f"gen-{run}-x7b" / "exec_records.jsonl")}
    out = {}
    for x in jsonl(root / run / "corpus.jsonl"):
        p, c = x["problem_id"], x["candidate_id"]
        seed = v["seeds"][int(c[1:])]
        usable = p not in shown or good[p, f"s{seed}"]
        out[p, int(c[1:])] = {"ok": bool(x["correct"]), "examples": p not in shown or passes[p, c], "reference": said[p, c, seed] if usable else None, "plain": said[p, c, seed]}
    return out


def history(root: Path, team: str, key: str, rounds: int = ROUNDS) -> dict[tuple[str, int], list[dict]]:
    """(problem, start) -> the outcomes of its answers, one after the other."""
    out: dict[tuple[str, int], list[dict]] = {}
    for r in range(rounds):
        for k, c in outcomes(root, team, key, r).items():
            if len(out.setdefault(k, [])) != r:
                raise ValueError(f"{run_name(team, key, r)}: {k} has an answer in this round but not in the one before")
            out[k].append(c)
    return out


def ended(answers: list[dict]) -> bool:
    """Whether every way of checking has accepted one of these answers, so that no further answer is needed."""
    return all(any(map(accepts, answers)) for accepts in WAYS.values())


def todo(root: Path, team: str, key: str, r: int) -> list[tuple[str, int]]:
    """The (problem, start) pairs for which the coder is asked in round r."""
    if r == 0:
        return [(p, s) for s in range(STARTS) for p in dict.fromkeys(x["problem_id"] for x in jsonl(root / SETS[key]["corpus"] / "corpus.jsonl"))]
    return [k for k, answers in history(root, team, key, r).items() if len(answers) == r and not ended(answers)]


def follow(answers: list[dict], way: str) -> dict:
    """One start under one way of checking: whether the last answer is right, whether it was accepted, and how many answers were needed."""
    for n, c in enumerate(answers, 1):
        if WAYS[way](c):
            return {"right": c["ok"], "accepted": True, "answers": n}
    if len(answers) < ROUNDS:
        raise ValueError(f"{way}: {len(answers)} answers and none accepted, so a round is missing")
    return {"right": answers[-1]["ok"], "accepted": False, "answers": len(answers)}


def write_run(root: Path, name: str, log: list[dict], meta: dict, args: str, key: str) -> None:
    """A folder that the sandbox job on GitHub can run."""
    d = root / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "log.jsonl").write_text("".join(json.dumps({**x, "run_id": name}, ensure_ascii=False) + "\n" for x in log), encoding="utf-8")
    (d / "verify_meta.json").write_text(json.dumps({**meta, "run_id": name}, indent=1))
    (d / "exec_args.txt").write_text(args + "\n")
    (d / "verifier_config.txt").write_text((root / f"gen-examples-{SETS[key]['corpus']}" / "verifier_config.txt").read_text())


def examples_for(root: Path, key: str, corpus: str, problems: set[str]) -> None:
    source = root / f"gen-examples-{SETS[key]['corpus']}"
    write_run(root, f"gen-examples-{corpus}", [x for x in jsonl(source / "log.jsonl") if x["problem_id"] in problems], {**json.loads((source / "verify_meta.json").read_text()), "corpus_run": corpus}, "--strategies selftest-v2", key)


def written(root: Path, key: str) -> list[dict]:
    """The verifier's replies: one per problem and seed."""
    v = SETS[key]
    log = [x for x in jsonl(root / v["verifier"] / "log.jsonl") if x["strategy"] == REFERENCE and x["seed"] in v["seeds"]]
    have, want = {(x["problem_id"], x["seed"]) for x in log}, {(p, s) for p, _ in todo(root, "a", key, 0) for s in v["seeds"]}
    if have != want or len(log) != len(want):
        raise ValueError(f"{v['verifier']}: {len(log)} replies for {len(want)} turns")
    return log


def references(root: Path, key: str) -> str:
    """The verifier's references as programs of their own, and the examples for them."""
    from verifier.analysis.recall_similarity import official
    name, right = f"refs-team-{key}", {(x["problem_id"], x["seed"]): x["canonical_accepted"] is True for x in jsonl(root / SETS[key]["verifier"] / "artefact_checks.jsonl") if x["strategy"] == REFERENCE}
    entry = {p: v[1] for p, v in official().items()}
    rows = [{"problem_id": x["problem_id"], "candidate_id": f"s{x['seed']}", "solution": f"{extract_code(x['response'])}\n\n{entry[x['problem_id']]} = reference\n", "correct": right[x["problem_id"], x["seed"]]} for x in written(root, key)]
    (root / name).mkdir(parents=True, exist_ok=True)
    (root / name / "corpus.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
    examples_for(root, key, name, {x["problem_id"] for x in rows})
    return name


def checks(root: Path, run: str) -> None:
    """The two steps for one labelled round: the examples, and the verifier's saved references."""
    _, key, _ = parts(run)
    problems = {x["problem_id"] for x in jsonl(root / run / "corpus.jsonl")}
    examples_for(root, key, run, problems)
    meta = json.loads((root / SETS[key]["verifier"] / "verify_meta.json").read_text())
    write_run(root, f"gen-{run}-x7b", [x for x in written(root, key) if x["problem_id"] in problems], {**meta, "corpus_run": run, "copied_from": SETS[key]["verifier"]}, f"--strategies {REFERENCE}", key)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m verifier.harness.team")
    ap.add_argument("what", choices=["references", "checks", "todo"])
    ap.add_argument("name", help="a problem set (references), or a round such as team-b-he-r0")
    ap.add_argument("--results", default="results")
    a = ap.parse_args(argv)
    root = Path(a.results)
    if a.what == "references":
        print(references(root, a.name))
    elif a.what == "checks":
        checks(root, a.name)
        print("ready:", a.name)
    else:
        print(len(todo(root, *parts(a.name))), "answers to ask for in", a.name)


if __name__ == "__main__":
    main()
