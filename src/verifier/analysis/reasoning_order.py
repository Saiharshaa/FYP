"""Reasoning before the verdict with INCORRECT listed first, 7B, 123 held-out problems, seed 0 (plan B of 2026-12-30 in the notebook, fixed before any number; exploratory)

On the pilot, reasoning was tried with CORRECT first only. This is the same prompt with the two answers in the other order.
Main number: MCC of the reference minus MCC of reasoning, 95% bootstrap over problems. Also reasoning against reading with either order, and what reasoning adds
to the examples in the statement (`statement_examples`). An answer without a verdict counts as a reject.

Added after reading answers (31 December): how often an answer holds a changed version of the program it judges (`changed_version`). The programs are only parsed, never run.

    python -m verifier.analysis.reasoning_order --out reports/reasoning-order
"""
from __future__ import annotations

import argparse
import ast
import json
import re
from pathlib import Path

import numpy as np

from verifier.analysis.compare import load_items
from verifier.analysis.open_models import HE, PLAIN, REF, RUNS, SWAPPED
from verifier.analysis.statement_examples import after, alone, passed, rates, versus

RUN, STRATEGY, CORPUS = "verify-heldout-mac-x7b-reason", "reason-swapped", "heldout-mac-q15b"


def functions(source: str) -> dict[str, str]:
    """name -> program tree of every function, without its docstring; empty if the source cannot be parsed"""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return {}
    found = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.FunctionDef):
            for f in ast.walk(n):
                if isinstance(f, ast.FunctionDef) and ast.get_docstring(f, clean=False) is not None:
                    f.body = f.body[1:] or [ast.Pass()]
            found[n.name] = ast.dump(n)
    return found


def changed_version(answer: str, candidate: str) -> bool:
    """does a code block of the answer define one of the candidate's functions with another body?"""
    own = functions(candidate)
    blocks = [functions(b) for b in re.findall(r"```(?:python)?[ \t]*\n(.*?)```", answer, re.S)]
    return any(n in own and t != own[n] for b in blocks for n, t in b.items())


def versions(results: str, run: str, think: list, read: list) -> dict:
    """share of answers with a changed version of the program, by what reasoning did to the verdict of reading"""
    key = lambda x: (x["problem_id"], x["candidate_id"])
    short = lambda i: (i.problem_id.split(":", 1)[-1], i.candidate_id.rsplit("#s", 1)[0])  # load_items adds the corpus and the seed
    log = {key(r): r["response"] for r in map(json.loads, (Path(results) / run / "log.jsonl").open()) if r["strategy"] == STRATEGY}
    code = {key(r): r["solution"] for r in map(json.loads, (Path(results) / CORPUS / "corpus.jsonl").open())}
    said = {short(i): i.verdict is True for i in read}
    out = {}
    for name, keep in (("incorrect code, accepted only by reasoning", lambda i, k: not i.correct and i.verdict is True and not said[k]), ("incorrect code, rejected by reasoning", lambda i, k: not i.correct and i.verdict is False),
                       ("correct code, rejected only by reasoning", lambda i, k: i.correct and i.verdict is False and said[k]), ("correct code, accepted by reasoning", lambda i, k: i.correct and i.verdict is True)):
        ks = [k for i in think if keep(i, k := short(i))]
        out[name] = {"answers": len(ks), "problems": len({p for p, _ in ks}), "with a changed version": sum(changed_version(log[k], code[k]) for k in ks)}
    return out


def analyse(results: str = "results", run: str = RUN, only_right: bool = False) -> dict:
    think = load_items(results, [run], STRATEGY, 0)
    ref, reads = load_items(results, RUNS["7B", HE], REF, 0), {n: load_items(results, RUNS["7B", HE], s, 0) for n, s in (("INCORRECT first", SWAPPED), ("CORRECT first", PLAIN))}
    if len(think) != len(ref):
        raise ValueError(f"{len(think)} of {len(ref)} answers with reasoning are saved")
    ok = passed(results, [CORPUS], only_right)
    log = [r for r in map(json.loads, (Path(results) / run / "log.jsonl").open()) if r["strategy"] == STRATEGY]
    E, T = alone(ref, ok), after(think, ok)
    return {"problems": len({i.problem_id for i in think}), "answers": len(think), "without a verdict": sum(i.verdict is None for i in think),
            "output tokens": float(np.mean([r["output_tokens"] for r in log])), "seconds": float(np.mean([r["latency_s"] for r in log])),
            "changed versions": versions(results, run, think, reads["INCORRECT first"]),
            "rates": {"reasoning, INCORRECT first": rates(think), "reference": rates(ref), **{f"reading, {n}": rates(x) for n, x in reads.items()}, "examples": rates(E), "examples, then reasoning": rates(T),
                      **{f"examples, then reading, {n}": rates(after(x, ok)) for n, x in reads.items()}},
            "reference minus reasoning": versus(ref, think), **{f"reasoning minus reading, {n}": versus(think, x) for n, x in reads.items()},
            "examples, then reasoning, minus examples": versus(T, E), **{f"examples, then reasoning, minus examples, then reading, {n}": versus(T, after(x, ok)) for n, x in reads.items()}}


def to_markdown(r: dict) -> str:
    c = lambda x: f"{x['diff']:+.2f} [{x['ci'][0]:+.2f}, {x['ci'][1]:+.2f}]"
    md = ["# Reasoning with INCORRECT listed first (7B, 123 held-out problems, exploratory, planned before any number)", "",
          f"{r['answers']} answers, {r['without a verdict']} without a verdict, {r['output tokens']:.0f} output tokens and {r['seconds']:.1f} seconds for each.", "",
          "| check | incorrect accepted | correct rejected | MCC |", "|---|---|---|---|"]
    md += [f"| {k} | {x['far']:.1%} | {x['frr']:.1%} | {x['mcc']:.2f} |" for k, x in r["rates"].items()]
    md += ["", "| difference in MCC | [95% CI] |", "|---|---|"]
    md += [f"| {'**' + k + '**' if k == 'reference minus reasoning' else k} | {c(x)} |" for k, x in r.items() if isinstance(x, dict) and "diff" in x]
    md += ["", "How many answers hold a changed version of the program they judge (reasoning against reading with INCORRECT first):", "", "| answers | number | with a changed version |", "|---|---|---|"]
    md += [f"| {k} | {x['answers']} on {x['problems']} problems | {x['with a changed version']} ({x['with a changed version'] / max(x['answers'], 1):.0%}) |" for k, x in r["changed versions"].items()]
    return "\n".join(md) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.reasoning_order")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/reasoning-order")
    a = ap.parse_args(argv)
    if not (Path(a.results) / RUN / "log.jsonl").exists():
        print("no run with reasoning yet")
        return
    rep, right = analyse(a.results), analyse(a.results, only_right=True)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    text = to_markdown(rep) + "\n# Without the examples that the official solution fails\n" + to_markdown(right).split("\n", 3)[3]
    (out / "reasoning_order.json").write_text(json.dumps({"as stated": rep, "without wrong examples": right}, indent=2))
    (out / "reasoning_order.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
