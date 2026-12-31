"""One start of the two agents step by step, for the report. The rule that picks it was fixed before any writer had answered (notebook, 2026-12-31, 04:15).

It is the first start, by problem number and then by start, that meets all of these:

    the 7B writes, and its first answer passes the examples as it stands but is labelled wrong
    the reference of the same model does not stop this answer, that of the other model does
    the start ends with a right answer

If there is none, the same with DeepSeek as the writer, and if there is none either, both again without the last condition. The report also needs the number
of starts that meet the rule and of the two opposite cases, so that one good example is not taken for the usual course.

    python -m verifier.analysis.team_example he --out reports/team        -> he_example.json, he_example.md
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from verifier.analysis.team import NAMES
from verifier.analysis.team_as_it_stands import history
from verifier.corpus.labelling import load_problems
from verifier.harness.team import MODELS, SETS, follow, jsonl, other, run_name, written
from verifier.strategies.exec_based import extract_code

WAY = "other model checks"


def meets(answers: list[dict], to_the_end: bool = True) -> bool:
    first, last = answers[0], follow(answers, WAY)
    return first["examples"] and not first["ok"] and first["same"] is not False and first["other"] is False and (not to_the_end or last["accepted"] and last["right"])


def order(start: tuple[str, int]) -> tuple[int, int]:
    return int(start[0].split("/")[1]), start[1]


def choose(past: dict[str, dict]) -> tuple[str, str, int] | None:
    for to_the_end in (True, False):
        for w in MODELS:  # the 7B comes first
            if hits := sorted((k for k, a in past[w].items() if meets(a, to_the_end)), key=order):
                return w, *hits[0]
    return None


def counts(past: dict[str, dict]) -> dict:
    """How often the course of the example occurs, and how often the opposite."""
    ends = {w: {k: follow(a, WAY) for k, a in past[w].items()} for w in MODELS}
    n = lambda test: {NAMES[w]: sum(test(a, ends[w][k]) for k, a in past[w].items()) for w in MODELS}
    return {"starts": n(lambda a, e: True), "meet the rule": n(lambda a, e: meets(a)), "stopped only by the other model, without a right answer in the end": n(lambda a, e: meets(a, False) and not meets(a)),
            "wrong first answer stopped only by the same model": n(lambda a, e: a[0]["examples"] and not a[0]["ok"] and a[0]["same"] is False and a[0]["other"] is not False),
            "right first answer stopped by the other model": n(lambda a, e: a[0]["examples"] and a[0]["ok"] and a[0]["other"] is False),
            "ends with a wrong answer that the other model let through": n(lambda a, e: e["accepted"] and not e["right"]),
            "of these, the other model's reference could not be used": n(lambda a, e: e["accepted"] and not e["right"] and a[e["answers"] - 1]["other"] is None)}


def steps(root: Path, key: str, w: str, p: str, s: int, answers: list[dict]) -> list[dict]:
    """The answers up to the one that is accepted, each with what the two checkers' references found."""
    seed, out = SETS[key]["seeds"][s], []
    for r, a in enumerate(answers[:follow(answers, WAY)["answers"]]):
        run = run_name(w, key, r)
        code = next(x["solution"] for x in jsonl(root / run / "corpus.jsonl") if (x["problem_id"], x["candidate_id"]) == (p, f"s{s}"))
        found = {}
        for m in MODELS:
            x = next(x for x in jsonl(root / f"gen-{run}-{m}" / "exec_records.jsonl") if (x["problem_id"], x["candidate_id"], x["seed"]) == (p, f"s{s}", seed))
            found["same" if m == w else "other"] = json.loads(x["response"].split("\n", 1)[1])["result"]
        out.append({"code": code, **{k: a[k] for k in ("ok", "examples", "same", "other")}, "found": found})
    return out


def build(key: str, results: str = "results") -> dict:
    root = Path(results)
    past = {w: history(root, w, key) for w in MODELS}
    d = {"counts": counts(past), "example": None}
    if hit := choose(past):
        w, p, s = hit
        reply = {m: next(x["response"] for x in written(root, m, key) if (x["problem_id"], x["seed"]) == (p, SETS[key]["seeds"][s])) for m in MODELS}
        d["example"] = {"writer": NAMES[w], "checker": NAMES[other(w)], "problem_id": p, "start": s, "statement": load_problems([], "humaneval")[p]["prompt"],
                        "references": {("same" if m == w else "other"): extract_code(x) for m, x in reply.items()}, "steps": steps(root, key, w, p, s, past[w][p, s])}
    return d


def markdown(d: dict) -> str:
    L = ["# The two agents: one start step by step", "", "The rule that picks it was fixed before any writer had answered.", "", "| starts | " + " | ".join(NAMES.values()) + " |", "|---|---|---|"]
    L += [f"| {k} | " + " | ".join(str(n) for n in v.values()) + " |" for k, v in d["counts"].items()]
    if e := d["example"]:
        L += ["", f"## {e['problem_id']}, start {e['start']}: {e['writer']} writes, {e['checker']} checks", "", "```python", e["statement"].rstrip("\n"), "```"]
        for n, x in enumerate(e["steps"], 1):
            L += ["", f"**Answer {n}**, {'right' if x['ok'] else 'wrong'} by the hidden tests. Examples: {'passed' if x['examples'] else 'failed'}. Same model's reference: {x['found']['same']}. Other model's reference: {x['found']['other']}.", "", "```python", x["code"].rstrip("\n"), "```"]
        for k, name in (("other", e["checker"]), ("same", e["writer"])):
            L += ["", f"**Reference of {name}**", "", "```python", e["references"][k].rstrip("\n"), "```"]
    return "\n".join(L) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.team_example")
    ap.add_argument("key", help="pilot or he"); ap.add_argument("--results", default="results"); ap.add_argument("--out", default="reports/team")
    a = ap.parse_args(argv)
    d, out = build(a.key, a.results), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{a.key}_example.json").write_text(json.dumps(d, indent=1))
    (out / f"{a.key}_example.md").write_text(text := markdown(d))
    print(text)


if __name__ == "__main__":
    main()
