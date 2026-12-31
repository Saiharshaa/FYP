"""Agents in OpenClaw work on the same problem: a writer writes a program, and a checker writes a reference to compare it with.

Two models take both roles, Qwen 7B and DeepSeek. So every writer is checked by an agent of its own model, as in many published systems, and by an agent of
the other model. All agents get the same problem. The writers have their instructions in AGENTS.md (openclaw/workspace-coder), the checkers load the verifier
skill in its third version (openclaw/workspace-steps). None of them sees what another wrote. This script passes the messages and checks every answer in two steps:

    1. it must pass the examples printed in the problem
    2. it must agree with the checker's reference on the checker's inputs, but only if the reference passes the examples itself

A checker's reply may have at most 1,536 tokens, as in the harness. DeepSeek often fills them with inputs. Such a list is closed after its last whole input
(`whole`), because the reference before it is complete. A rejected answer is thrown away and the writer gets the same message again, at most twice. Every start has one reference of each checker, which serves all
its rounds. The writer is asked until every way of checking has accepted an answer or three answers exist, so all ways are compared on the same answers.
For a perfect check (the hidden tests) a wrong answer that both checkers accept is asked again as well. The agents do not learn of it.

    team-x7b-he-r0                                                    the 7B's answers of round 0 (held-out problems), then their labels
    gen-examples-team-x7b-he-r0, gen-team-x7b-he-r0-x7b and -xds      the two steps for these answers, run on GitHub
    gen-examples-refs-team-he                                         the examples on all references

    python openclaw/run_team.py team-x7b-he-r0             # a writer's turns
    python -m verifier.harness.team references he          # files for the sandbox: the examples on the references
    python -m verifier.harness.team checks team-x7b-he-r0  # files for the sandbox: the two steps for one round

Nothing that a model wrote is executed here.
"""
from __future__ import annotations

import argparse
import ast
import io
import json
import re
import tokenize
from pathlib import Path

from verifier.strategies.exec_based import extract_code

ROUNDS, REFERENCE = 3, "diffref-openclaw-skill"
MODELS = {"x7b": "qwen2.5-coder-7b-instruct-q4km", "xds": "deepseek-coder-v2-lite-instruct-q4km"}
SETS = {"pilot": {"corpus": "pilot-mac-q15b", "config": "configs/pilot_local.toml", "references": "gen-pilot-mac-{}-openclaw-steps", "seeds": [0]},  # a rehearsal: one start per problem
        "he": {"corpus": "heldout-mac-q15b", "config": "configs/heldout_local.toml", "references": "gen-heldout-mac-{}-openclaw-steps", "seeds": [6, 7, 8]}}  # one seed per start
WAYS = {  # when an answer is accepted, given the outcomes of its checks
    "writer alone": lambda c: True,
    "examples": lambda c: c["examples"],
    "same model checks": lambda c: c["examples"] and c["same"] is not False,
    "other model checks": lambda c: c["examples"] and c["other"] is not False,
    "perfect check": lambda c: c["ok"],
}


def jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def other(model: str) -> str:
    return next(m for m in MODELS if m != model)


def run_name(writer: str, key: str, r: int) -> str:
    return f"team-{writer}-{key}-r{r}"


def parts(run: str) -> tuple[str, str, int]:
    """The writer, the problem set and the round that a run's name stands for."""
    m = re.fullmatch(rf"team-({'|'.join(MODELS)})-({'|'.join(SETS)})-r([0-{ROUNDS - 1}])", run)
    if not m:
        raise ValueError(f"not a round of a writer: {run}")
    return m[1], m[2], int(m[3])


def judged(root: Path, writer: str, key: str, r: int) -> dict[tuple[str, int], dict]:
    """(problem, start) -> the hidden label of this round's answer, whether it passes the examples, and what every saved reference of each checker says about it
    (seed -> verdict). A verdict is None if the reference gave none or failed an example itself. A check that is missing is an error."""
    run, v = run_name(writer, key, r), SETS[key]
    shown = {x["problem_id"] for x in jsonl(root / f"gen-examples-{v['corpus']}" / "log.jsonl")}  # four statements have no example
    passes = {(x["problem_id"], x["candidate_id"]): x["verdict"] is True for x in jsonl(root / f"gen-examples-{run}" / "exec_records.jsonl")}
    good = {(x["problem_id"], x["candidate_id"]): x["verdict"] is True for x in jsonl(root / f"gen-examples-refs-team-{key}" / "exec_records.jsonl")}
    said = {(m, x["problem_id"], x["candidate_id"], x["seed"]): x["verdict"] for m in MODELS for x in jsonl(root / f"gen-{run}-{m}" / "exec_records.jsonl")}
    out, rows = {}, jsonl(root / run / "corpus.jsonl")
    if {p for p, _ in passes} != {x["problem_id"] for x in rows} & shown:
        raise ValueError(f"{run}: the examples were run on other problems")
    for x in rows:
        p, c = x["problem_id"], x["candidate_id"]
        verdict = {m: {s: said[m, p, c, s] if p not in shown or good[p, f"{m}-s{s}"] else None for s in v["seeds"]} for m in MODELS}
        out[p, int(c[1:])] = {"ok": bool(x["correct"]), "examples": p not in shown or passes[p, c], "same": verdict[writer], "other": verdict[other(writer)]}
    return out


def outcomes(root: Path, writer: str, key: str, r: int) -> dict[tuple[str, int], dict]:
    """The same with one verdict per checker: that of the reference that belongs to the start."""
    seeds = SETS[key]["seeds"]
    return {(p, s): {**c, "same": c["same"][seeds[s]], "other": c["other"][seeds[s]]} for (p, s), c in judged(root, writer, key, r).items()}


def history(root: Path, writer: str, key: str, rounds: int = ROUNDS) -> dict[tuple[str, int], list[dict]]:
    """(problem, start) -> the outcomes of its answers, one after the other."""
    out: dict[tuple[str, int], list[dict]] = {}
    for r in range(rounds):
        for k, c in outcomes(root, writer, key, r).items():
            if len(out.setdefault(k, [])) != r:
                raise ValueError(f"{run_name(writer, key, r)}: {k} has an answer in this round but not in the one before")
            out[k].append(c)
    return out


def ended(answers: list[dict]) -> bool:
    """Whether every way of checking has accepted one of these answers, so that no further answer is needed."""
    return all(any(map(accepts, answers)) for accepts in WAYS.values())


def todo(root: Path, writer: str, key: str, r: int) -> list[tuple[str, int]]:
    """The (problem, start) pairs for which the writer is asked in round r."""
    if r == 0:
        return [(p, s) for s in range(len(SETS[key]["seeds"])) for p in dict.fromkeys(x["problem_id"] for x in jsonl(root / SETS[key]["corpus"] / "corpus.jsonl"))]
    return [k for k, answers in history(root, writer, key, r).items() if len(answers) == r and not ended(answers)]


def follow(answers: list[dict], way: str) -> dict:
    """One start under one way of checking: whether the last answer is right, whether it was accepted, and how many answers were needed."""
    for n, c in enumerate(answers, 1):
        if WAYS[way](c):
            return {"right": c["ok"], "accepted": True, "answers": n}
    if len(answers) < ROUNDS:
        raise ValueError(f"{way}: {len(answers)} answers and none accepted, so a round is missing")
    return {"right": answers[-1]["ok"], "accepted": False, "answers": len(answers)}


def write_run(root: Path, name: str, log: list[dict], meta: dict, args: str, config: str) -> None:
    """A folder that the sandbox job on GitHub can run."""
    d = root / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "log.jsonl").write_text("".join(json.dumps({**x, "run_id": name}, ensure_ascii=False) + "\n" for x in log), encoding="utf-8")
    (d / "verify_meta.json").write_text(json.dumps({**meta, "run_id": name}, indent=1))
    (d / "exec_args.txt").write_text(args + "\n")
    (d / "verifier_config.txt").write_text(config)


def examples_for(root: Path, key: str, corpus: str, problems: set[str]) -> None:
    source = root / f"gen-examples-{SETS[key]['corpus']}"
    write_run(root, f"gen-examples-{corpus}", [x for x in jsonl(source / "log.jsonl") if x["problem_id"] in problems], {**json.loads((source / "verify_meta.json").read_text()), "corpus_run": corpus},
              (source / "exec_args.txt").read_text().strip(), (source / "verifier_config.txt").read_text())


CUT = "\n\u26a0\ufe0f Reply truncated at the model's output token limit"  # OpenClaw's note under a reply that ran into the limit


def whole(reply: str) -> str:
    """The same reply, but if it was cut off in its list of inputs, the list is closed after the last whole input. Everything before is the model's own. A
    reply that was cut off anywhere else stays as it is and cannot be used."""
    if CUT not in reply:
        return reply
    before, fence, code = reply.split(CUT)[0].partition("```python\n")
    lines, opened, end, closer = code.splitlines(keepends=True), [], (0, 0), ""
    try:
        for t in tokenize.generate_tokens(io.StringIO(code).readline):
            if t.type == tokenize.NEWLINE:
                end, closer = t.start, ""  # a whole statement
            elif t.type == tokenize.OP and t.string in "([{":
                opened.append({"(": ")", "[": "]", "{": "}"}[t.string])
            elif t.type == tokenize.OP and t.string in ")]}":
                opened.pop()
            elif t.string == "," and len(opened) == 1:
                end, closer = t.start, opened[0]  # a whole entry of a list that is still open
    except (tokenize.TokenError, SyntaxError, IndexError):
        pass  # the place where the reply was cut off
    code = "".join(lines[:max(end[0] - 1, 0)]) + (lines[end[0] - 1][:end[1]] if end[0] else "") + closer + "\n"
    try:
        f = next(n for n in ast.parse(code).body if isinstance(n, ast.FunctionDef) and n.name == "gen_inputs")
        if not any(isinstance(n, ast.Return) for n in ast.walk(f)):  # the list has a name, and the line that returns it was cut off
            last = f.body[-1]
            name = last.targets[0].id if isinstance(last, ast.Assign) else last.value.func.value.id
            code += " " * last.col_offset + f"return {name}\n"
            ast.parse(code)
    except (SyntaxError, StopIteration, AttributeError):
        return reply
    return f"{before}{fence}{code}```"


def written(root: Path, model: str, key: str) -> list[dict]:
    """A checker's replies for the seeds of this problem set, one per problem and seed. A list of inputs that was cut off is closed (`whole`)."""
    run, seeds = SETS[key]["references"].format(model), SETS[key]["seeds"]
    log = [x for x in jsonl(root / run / "log.jsonl") if x["strategy"] == REFERENCE and x["seed"] in seeds]
    have, want = {(x["problem_id"], x["seed"]) for x in log}, {(p, seeds[s]) for p, s in todo(root, model, key, 0)}
    if have != want or len(log) != len(want):
        raise ValueError(f"{run}: {len(log)} replies for {len(want)} turns")
    return [{**x, "response": whole(x["response"])} for x in log]


def references(root: Path, key: str) -> str:
    """All references as programs of their own, and the examples for them."""
    from verifier.analysis.recall_similarity import official
    name, entry = f"refs-team-{key}", {p: v[1] for p, v in official().items()}
    rows = [{"problem_id": x["problem_id"], "candidate_id": f"{m}-s{x['seed']}", "solution": f"{extract_code(x['response'])}\n\n{entry[x['problem_id']]} = reference\n"} for m in MODELS for x in written(root, m, key)]
    (root / name).mkdir(parents=True, exist_ok=True)
    (root / name / "corpus.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
    examples_for(root, key, name, {x["problem_id"] for x in rows})
    return name


def checks(root: Path, run: str) -> list[str]:
    """The two steps for one labelled round: the examples, and the saved references of both checkers."""
    _, key, _ = parts(run)
    problems = {x["problem_id"] for x in jsonl(root / run / "corpus.jsonl")}
    examples_for(root, key, run, problems)
    for m in MODELS:
        source = root / SETS[key]["references"].format(m)
        write_run(root, f"gen-{run}-{m}", [x for x in written(root, m, key) if x["problem_id"] in problems], {**json.loads((source / "verify_meta.json").read_text()), "corpus_run": run, "copied_from": source.name},
                  f"--strategies {REFERENCE}", SETS[key]["config"] + "\n")
    return [f"gen-examples-{run}", *(f"gen-{run}-{m}" for m in MODELS)]


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m verifier.harness.team")
    ap.add_argument("what", choices=["references", "checks", "todo"])
    ap.add_argument("name", help="a problem set (references), or a round such as team-x7b-he-r0")
    ap.add_argument("--results", default="results")
    a = ap.parse_args(argv)
    root = Path(a.results)
    if a.what == "references":
        print(references(root, a.name))
    elif a.what == "checks":
        print("\n".join(checks(root, a.name)))
    else:
        print(len(todo(root, *parts(a.name))), "answers to ask for in", a.name)


if __name__ == "__main__":
    main()
