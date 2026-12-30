"""How short are the references that a model writes, and are the short ones right? (exploratory, added after the first OpenClaw test of 2026-12-30)

The same model with the same instructions wrote one-line references far more often as an OpenClaw skill than in the harness. This counts the statements in
the body of `reference` (docstring left out, inner statements included) and sets them beside what the sandbox found: a reference is right if the benchmark's
official solution agrees with it on all its inputs. Logs only, nothing is run.

    python -m verifier.analysis.reference_style --out reports/openclaw-skill
"""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
from statistics import mean, median

import numpy as np

from verifier.strategies.exec_based import extract_code

RUNS = {  # name: (run with the references, strategy, and the file with the checks if it has another name)
    "7B, harness, held-out": ("gen-heldout-mac-x7b", "diffref-v2"),
    "7B, OpenClaw skill, held-out": ("gen-heldout-mac-x7b-openclaw-skill", "diffref-openclaw-skill"),
    "7B, OpenClaw skill, second version, held-out": ("gen-heldout-mac-x7b-openclaw-skill2", "diffref-openclaw-skill"),
    "Haiku, OpenClaw skill, held-out": ("gen-heldout-haiku-openclaw-skill", "diffref-openclaw-skill"),
    "7B, harness, pilot": ("gen-pilot-mac-x7b", "diffref-v2", "artefact_checks.v2.jsonl"),
    "7B, OpenClaw with the prompt in the message, pilot": ("gen-pilot-mac-x7b-openclaw", "diffref-openclaw"),
}


PAIR = ("7B, harness, held-out", "7B, OpenClaw skill, held-out")


def statements(response: str) -> int | None:
    """How many statements the body of `reference` has, or None if the reply holds no such function."""
    try:
        tree = ast.parse(extract_code(response))
    except (SyntaxError, ValueError):
        return None
    for f in tree.body:
        if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) and f.name == "reference":
            body = [n for n in f.body if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant))]
            return sum(isinstance(n, ast.stmt) for b in body for n in ast.walk(b))
    return None


def rows(results: str, run: str, strategy: str, checks: str = "artefact_checks.jsonl") -> list[dict]:
    """One row per reference that could be read: problem, seed, statements, and whether it was right (None: it could not be used). A reference without a
    check is an error, not a wrong reference."""
    d = Path(results) / run
    lines = lambda name: [r for r in map(json.loads, (d / name).read_text().splitlines()) if r["strategy"] == strategy]
    right = {(r["problem_id"], r["seed"]): r["canonical_accepted"] for r in lines(checks)}
    out = [{"problem": r["problem_id"], "seed": r["seed"], "statements": statements(r["response"]), "right": right[r["problem_id"], r["seed"]]} for r in lines("log.jsonl")]
    return [r for r in out if r["statements"]]


def pairs(a: list[dict], b: list[dict]) -> dict:
    """The same problem and seed in two runs: by the length of each reference, how many there are and how many are right in the one and in the other."""
    first, out = {(r["problem"], r["seed"]): r for r in a}, {}
    size = lambda r: "one" if r["statements"] == 1 else "more"
    for r in b:
        if h := first.get((r["problem"], r["seed"])):
            c = out.setdefault(f"{size(h)}, then {size(r)}", {"references": 0, "right in the first": 0, "right in the second": 0, "lost": 0})
            c["references"] += 1
            c["right in the first"] += h["right"] is True
            c["right in the second"] += r["right"] is True
            c["lost"] += h["right"] is True and r["right"] is not True
    return dict(sorted(out.items()))


def share(x: list[dict], what, of=lambda r: True, n: int = 10_000, seed: int = 0) -> dict:
    """The share of `what` among the rows that count (`of`), with a 95% bootstrap interval over problems."""
    per: dict[str, list[int]] = {}
    for r in x:
        c = per.setdefault(r["problem"], [0, 0])
        if of(r):
            c[0] += bool(what(r))
            c[1] += 1
    t = np.array(list(per.values()), dtype=float)
    if not t[:, 1].sum():
        return {"share": None, "ci": None, "n": 0}
    s = t[np.random.default_rng(seed).integers(0, len(t), (n, len(t)))].sum(axis=1)
    with np.errstate(invalid="ignore"):
        ci = np.nanpercentile(s[:, 0] / s[:, 1], [2.5, 97.5])
    return {"share": float(t[:, 0].sum() / t[:, 1].sum()), "ci": [float(v) for v in ci], "n": int(t[:, 1].sum())}


def build(results: str = "results") -> dict:
    out, read = {}, {}
    for name, where in RUNS.items():
        if not (Path(results) / where[0] / "artefact_checks.jsonl").exists():
            continue
        read[name] = x = rows(results, *where)
        one, more = (lambda r: r["statements"] == 1), (lambda r: r["statements"] > 1)
        out[name] = {"references": len(x), "median": median(r["statements"] for r in x), "mean": mean(r["statements"] for r in x), "one statement": share(x, one),
                     "right, one statement": share(x, lambda r: r["right"] is True, one), "right, more": share(x, lambda r: r["right"] is True, more), "right": share(x, lambda r: r["right"] is True)}
    if PAIR[0] in read and PAIR[1] in read:  # seed 1 of the first version hardly ever loaded the skill
        out["same problem and seed"] = pairs(read[PAIR[0]], [r for r in read[PAIR[1]] if r["seed"] != 1])
    return out


def markdown(d: dict) -> str:
    both, d = d.get("same problem and seed"), {k: v for k, v in d.items() if k != "same problem and seed"}
    p = lambda s: "-" if s["share"] is None else f"{s['share']:.0%} [{100 * s['ci'][0]:.0f}, {100 * s['ci'][1]:.0f}] of {s['n']}"
    L = ["# How short are the references, and are the short ones right? (exploratory)", "", "Statements in the body of `reference`. Right: the official solution agrees with it on all its inputs. 95% bootstrap over problems.", "",
         "| run | references read | median statements | only one statement | right, if one statement | right, if more | right |", "|---|---|---|---|---|---|---|"]
    L += [f"| {k} | {v['references']} | {v['median']:g} | {p(v['one statement'])} | {p(v['right, one statement'])} | {p(v['right, more'])} | {p(v['right'])} |" for k, v in d.items()]
    if both:
        L += ["", f"The same problem and seed: {PAIR[0]}, then {PAIR[1]} (seeds 0 and 2).", "", "| statements | references | right in the first | right in the second | lost |", "|---|---|---|---|---|"]
        L += [f"| {k} | {v['references']} | {v['right in the first']} | {v['right in the second']} | {v['lost']} |" for k, v in both.items()]
    return "\n".join(L) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.reference_style")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/openclaw-skill")
    a = ap.parse_args(argv)
    d, o = build(a.results), Path(a.out)
    o.mkdir(parents=True, exist_ok=True)
    (o / "reference_style.json").write_text(json.dumps(d, indent=1) + "\n")
    (o / "reference_style.md").write_text(markdown(d))
    print(markdown(d))


if __name__ == "__main__":
    main()
