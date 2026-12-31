"""Generate, verify, repair with a small local coder (registered on 2026-12-29: L5 to L7).

The coder is the 1.5B that wrote the corpora. Every problem has three starts: the coder's first three answers at temperature 0.8, which are labelled and
judged already. A rejected answer goes back to the coder at most twice, and the last answer counts.

Every verifier sends the same sentence, so the coder's next answer does not depend on who rejected the last one. One chain of three answers per start
therefore serves all pipelines, and a verifier only decides where the chain stops. The pipelines differ in nothing else, not even in the coder's luck.
Only the pipeline in which the coder is told a failing call needs answers of its own.

    pipe-first-KEY     the first answers, copied from the finished corpora
    pipe-again1-KEY    the answers after one rejection      pipe-again2-KEY    after two
    pipe-told1-KEY     the same for the answers that the 7B's reference rejected, with a call on which the two programs differ (pipe-told2-KEY likewise)

    python -m verifier.harness.repair_chain first he mb               # no model call
    python -m verifier.harness.repair_chain write again1 he mb        # the coder answers (llama-server with the 1.5B)
    python -m verifier.harness.repair_chain references first he mb    # the 7B's saved references, ready for the sandbox run on GitHub

Nothing that a model wrote is executed here.
"""
from __future__ import annotations

import argparse
import json
import os
from dataclasses import asdict, replace
from pathlib import Path

from verifier.corpus.build import STRATEGY, build_prompt, extract_solution
from verifier.harness.exec_verify import ARTEFACT
from verifier.harness.runlog import RunLog, Task, execute

STARTS, TEMPERATURE, MAX_TOKENS = 3, 0.8, 1024  # as in the corpora
CODER = "qwen2.5-coder-1.5b-instruct-q4km"
REFERENCE, WITH_EXAMPLE = "diffref-v2", "diffref-v2-example"
KEYS = {
    "he": {"config": "configs/heldout_local.toml", "corpora": ["heldout-mac-q15b"], "references": ["gen-heldout-mac-x7b"], "reading": ["verify-heldout-mac-x7b"]},
    "mb": {"config": "configs/mbpp_unseen.toml", "corpora": ["mbpp150-unseen-q15b", "mbpp126-rest-q15b"],  # the configuration holds all 276 unused problems
           "references": ["gen-mbpp150-unseen-x7b", "gen-mbpp126-rest-x7b"], "reading": ["verify-mbpp150-unseen-x7b", "verify-mbpp126-rest-x7b"]},
}
BEFORE = {"again1": "first", "again2": "again1", "told1": "first", "told2": "told1"}  # which answers are sent back
# The sentences of the first repair experiment (2026-12-15). The fact in between is new and only the "told" runs have it.
REJECTED, REWRITE = "A reviewer checked this solution and judged it incorrect.", "Write a corrected, complete solution in a markdown code block."


def run_name(step: str, key: str) -> str:
    return f"pipe-{step}-{key}"


def fact(entry_point: str, result: dict | None) -> str:
    """What the coder is told about the failure: a call, what its program did, and what the reference returned. Empty if nothing is known."""
    result = result or {}
    if result.get("status") == "candidate_error":
        return f"It could not be run ({result.get('error')})."
    x = result.get("example")
    if not x:
        return ""
    did = {"returned": f"returned {x['got']}", "raised": f"raised {x['got']}", "timeout": "did not finish within 2 seconds"}[x["how"]]
    return f"The call {entry_point}({x['args']}) {did}, but the correct result is {x['expected']}."


def repair_prompt(problem: dict, previous: str, told: str = "") -> str:
    message = " ".join(x for x in (REJECTED, told, REWRITE) if x)
    return f"{build_prompt(problem)}\nYour previous solution:\n```python\n{previous.strip()}\n```\n\n{message}\n"


def jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def first(root: Path, key: str) -> int:
    """The three starts of every problem as a corpus of their own."""
    rows = [r for c in KEYS[key]["corpora"] for r in jsonl(root / c / "corpus.jsonl") if r["candidate_id"] in {f"T{TEMPERATURE:g}-{s}" for s in range(STARTS)}]
    out = root / run_name("first", key)
    out.mkdir(parents=True, exist_ok=True)
    (out / "corpus.jsonl").write_text("".join(json.dumps({**r, "candidate_id": "s" + r["candidate_id"].rsplit("-", 1)[1]}, ensure_ascii=False) + "\n" for r in rows))
    (out / "corpus_meta.json").write_text(json.dumps({"run_id": out.name, "models": sorted({r["model"] for r in rows}), "copied_from": KEYS[key]["corpora"]}, indent=1))
    return len(rows)


def answers(root: Path, run: str, problems: dict) -> dict[tuple[str, str], str]:
    """(problem, start) -> program. Taken out of the reply in the same way as when it is labelled."""
    log = root / run / "log.jsonl"
    if log.exists():
        return {(r["problem_id"], r["candidate_id"]): extract_solution(r["response"], problems[r["problem_id"]]["entry_point"]) for r in jsonl(log)}
    return {(r["problem_id"], r["candidate_id"]): r["solution"] for r in jsonl(root / run / "corpus.jsonl")}


def executed(root: Path, step: str, key: str) -> dict[tuple[str, str], tuple[bool | None, dict | None]]:
    """(problem, start) -> the verdict of the 7B's reference on that answer, and the sandbox's result."""
    return {(r["problem_id"], r["candidate_id"]): (r["verdict"], json.loads(r["response"].split("\n", 1)[1])["result"]) for r in jsonl(root / f"gen-{run_name(step, key)}-x7b" / "exec_records.jsonl")}


def tasks(root: Path, step: str, key: str, problems: dict) -> list[Task]:
    """The coder's calls for one step. The seed depends on the round and the start only, so the same prompt gets the same answer in every run."""
    before, turn = BEFORE[step], int(step[-1])
    known = executed(root, before, key) if step.startswith("told") else {}
    out = []
    for (pid, start), previous in sorted(answers(root, run_name(before, key), problems).items()):
        verdict, result = known.get((pid, start), (None, None))
        if step.startswith("told") and verdict is True:
            continue  # accepted: this pipeline has stopped
        out.append(Task(problem_id=pid, candidate_id=start, strategy=STRATEGY, seed=10 * turn + int(start[1:]), prompt=repair_prompt(problems[pid], previous, fact(problems[pid]["entry_point"], result))))
    return out


def references(root: Path, step: str, key: str) -> str:
    """A run for exec-verify: the 7B's saved seed-0 references against the answers of one step."""
    run, corpus = f"gen-{run_name(step, key)}-x7b", run_name(step, key)
    wanted = {r["problem_id"] for r in jsonl(root / corpus / "corpus.jsonl")}
    out = root / run
    out.mkdir(parents=True, exist_ok=True)
    saved = [r for g in KEYS[key]["references"] for r in RunLog(g, root).records() if r.strategy == REFERENCE and r.seed == 0 and r.candidate_id == ARTEFACT and r.problem_id in wanted]
    if {r.problem_id for r in saved} != wanted or len(saved) != len(wanted):
        raise ValueError(f"{run}: {len(saved)} references for {len(wanted)} problems")
    (out / "log.jsonl").write_text("".join(json.dumps(asdict(replace(r, run_id=run)), ensure_ascii=False) + "\n" for r in saved))
    meta = json.loads((root / KEYS[key]["references"][0] / "verify_meta.json").read_text())
    (out / "verify_meta.json").write_text(json.dumps({**meta, "run_id": run, "corpus_run": corpus, "strategies": {REFERENCE: meta["strategies"][REFERENCE]}, "copied_from": KEYS[key]["references"]}, indent=1))
    (out / "exec_args.txt").write_text(f"--strategies {WITH_EXAMPLE}\n")
    (out / "verifier_config.txt").write_text(KEYS[key]["config"] + "\n")
    return run


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m verifier.harness.repair_chain")
    ap.add_argument("what", choices=["first", "write", "references"])
    ap.add_argument("names", nargs="+", help="a step (write, references), then the keys: he, mb")
    ap.add_argument("--results", default="results")
    ap.add_argument("--limit", type=int, help="first N calls only (smoke test)")
    a = ap.parse_args(argv)
    root = Path(a.results)
    step, keys = (None, a.names) if a.what == "first" else (a.names[0], a.names[1:])
    for key in keys:
        os.environ["VERIFIER_CONFIG"] = KEYS[key]["config"]
        if a.what == "first":
            print(run_name("first", key), first(root, key), "answers")
        elif a.what == "references":
            print(references(root, step, key))
        else:
            from verifier.corpus.labelling import load_problems
            from verifier.harness.client import make_client
            client = make_client("openai")
            if client.model != CODER:
                raise SystemExit(f"the coder is {CODER}, but VERIFIER_MODEL is {client.model}")
            run = run_name(step, key)
            todo = tasks(root, step, key, load_problems())[:a.limit]
            made = execute(RunLog(run, root), todo, client, temperature=TEMPERATURE, max_tokens=MAX_TOKENS)
            (root / run / "verifier_config.txt").write_text(KEYS[key]["config"] + "\n")
            print(run, len(todo), "answers,", made, "new")


if __name__ == "__main__":
    main()
