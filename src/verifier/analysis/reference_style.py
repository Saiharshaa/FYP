"""How short are the references that a model writes, and are the short ones right? (exploratory, added after the first OpenClaw test of 2026-12-30)

The same model with the same instructions wrote one-line references far more often as an OpenClaw skill than in the harness. This counts the statements in
the body of `reference` (docstring left out, inner statements included) and sets them beside what the sandbox found: a reference is right if the benchmark's
official solution agrees with it on all its inputs. Logs only, nothing is run.

    PYTHONPATH=src python -m verifier.analysis.reference_style --out reports/openclaw-skill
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
    "7B, OpenClaw after the skill is loaded, pilot": ("gen-pilot-mac-x7b-openclaw-loaded", "diffref-openclaw-skill"),
    "7B, OpenClaw after the skill is loaded, plain steps asked for, pilot": ("gen-pilot-mac-x7b-openclaw-steps", "diffref-openclaw-skill"),
    "7B, OpenClaw agent with AGENTS.md, pilot": ("gen-pilot-mac-x7b-openclaw-agent-awake", "diffref-openclaw-agent"),  # the first run, with the turns asked again that were lost while the Mac slept
    "7B, OpenClaw agent with AGENTS.md, pilot, first run": ("gen-pilot-mac-x7b-openclaw-agent", "diffref-openclaw-agent"),
    "7B, OpenClaw agent with AGENTS.md, pilot, the task's function name accepted": ("gen-pilot-mac-x7b-openclaw-agent-renamed", "diffref-openclaw-agent"),  # openclaw/accept_name.py, exploratory
    "7B, OpenClaw skill, third version, held-out": ("gen-heldout-mac-x7b-openclaw-steps", "diffref-openclaw-skill"),
    "7B, OpenClaw agent with AGENTS.md, held-out": ("gen-heldout-mac-x7b-openclaw-agent-renamed", "diffref-openclaw-agent"),  # the task's function name accepted (O11)
}
PAIR = ("7B, harness, held-out", "7B, OpenClaw skill, held-out")
COMPARE = [("7B, OpenClaw agent with AGENTS.md, pilot", "7B, OpenClaw after the skill is loaded, pilot"), ("7B, OpenClaw agent with AGENTS.md, pilot, first run", "7B, OpenClaw after the skill is loaded, pilot"),
           ("7B, OpenClaw agent with AGENTS.md, pilot", "7B, harness, pilot"),
           *(("7B, OpenClaw agent with AGENTS.md, pilot, the task's function name accepted", x) for x in ("7B, OpenClaw after the skill is loaded, pilot", "7B, OpenClaw after the skill is loaded, plain steps asked for, pilot", "7B, harness, pilot")),
           ("7B, OpenClaw after the skill is loaded, plain steps asked for, pilot", "7B, OpenClaw after the skill is loaded, pilot"), ("7B, OpenClaw after the skill is loaded, plain steps asked for, pilot", "7B, harness, pilot"), ("7B, OpenClaw after the skill is loaded, pilot", "7B, harness, pilot"),
           ("7B, OpenClaw skill, third version, held-out", "7B, OpenClaw skill, second version, held-out"), ("7B, OpenClaw skill, third version, held-out", "7B, harness, held-out"),
           ("7B, OpenClaw agent with AGENTS.md, held-out", "7B, OpenClaw skill, third version, held-out"), ("7B, OpenClaw agent with AGENTS.md, held-out", "7B, harness, held-out")]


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


def rows(results: str, run: str, strategy: str, checks: str = "artefact_checks.jsonl", every: bool = False) -> list[dict]:
    """One row per reference that could be read, or with `every` one per turn: problem, seed, statements, and whether it was right (None: it could not be
    used). A reference without a check is an error, not a wrong reference."""
    d = Path(results) / run
    lines = lambda name: [r for r in map(json.loads, (d / name).read_text().splitlines()) if r["strategy"] == strategy]
    right = {(r["problem_id"], r["seed"]): r["canonical_accepted"] for r in lines(checks)}
    out = [{"problem": r["problem_id"], "seed": r["seed"], "statements": statements(r["response"]), "right": right[r["problem_id"], r["seed"]]} for r in lines("log.jsonl")]
    return [r for r in out if every or r["statements"]]


def right_share(x: list[dict]) -> dict[str, float]:
    """Per problem, the share of turns with a right reference (`rows` with `every`)."""
    per: dict[str, list[bool]] = {}
    for r in x:
        per.setdefault(r["problem"], []).append(r["right"] is True)
    return {p: mean(v) for p, v in per.items()}


def difference(a: list[dict], b: list[dict], n: int = 10_000, seed: int = 0) -> dict:
    """How much more often a turn gives a right reference in run a than in run b. Every turn counts, so an unusable reply is not right. The interval
    resamples problems, which both runs must share; their seeds may differ."""
    x, y = right_share(a), right_share(b)
    if x.keys() != y.keys():
        raise ValueError("the runs cover different problems")
    d = np.array([x[p] - y[p] for p in sorted(x)])
    ci = np.percentile(d[np.random.default_rng(seed).integers(0, len(d), (n, len(d)))].mean(axis=1), [2.5, 97.5])
    return {"a": mean(x.values()), "b": mean(y.values()), "diff": float(d.mean()), "ci": [float(v) for v in ci], "turns": [len(a), len(b)]}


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
        one, more, every = (lambda r: r["statements"] == 1), (lambda r: r["statements"] > 1), rows(results, *where, every=True)
        out[name] = {"references": len(x), "median": median(r["statements"] for r in x), "mean": mean(r["statements"] for r in x), "one statement": share(x, one),
                     "right, one statement": share(x, lambda r: r["right"] is True, one), "right, more": share(x, lambda r: r["right"] is True, more), "right": share(x, lambda r: r["right"] is True),
                     "turns": {"turns": len(every), "usable": sum(r["right"] is not None for r in every), "right": sum(r["right"] is True for r in every)}}
    if PAIR[0] in read and PAIR[1] in read:  # seed 1 of the first version hardly ever loaded the skill
        out["same problem and seed"] = pairs(read[PAIR[0]], [r for r in read[PAIR[1]] if r["seed"] != 1])
    if ready := [(a, b) for a, b in COMPARE if a in read and b in read]:
        out["right, of all turns"] = [{"first": a, "second": b, **difference(*(rows(results, *RUNS[k], every=True) for k in (a, b)))} for a, b in ready]
    return out


def markdown(d: dict) -> str:
    both, turns, d = d.get("same problem and seed"), d.get("right, of all turns"), {k: v for k, v in d.items() if k not in ("same problem and seed", "right, of all turns")}
    p = lambda s: "-" if s["share"] is None else f"{s['share']:.0%} [{100 * s['ci'][0]:.0f}, {100 * s['ci'][1]:.0f}] of {s['n']}"
    L = ["# How short are the references, and are the short ones right? (exploratory)", "", "Statements in the body of `reference`. Right: the official solution agrees with it on all its inputs. 95% bootstrap over problems.", "",
         "| run | references read | median statements | only one statement | right, if one statement | right, if more | right | usable and right, of all turns |", "|---|---|---|---|---|---|---|---|"]
    L += [f"| {k} | {v['references']} | {v['median']:g} | {p(v['one statement'])} | {p(v['right, one statement'])} | {p(v['right, more'])} | {p(v['right'])} | {v['turns']['usable']} and {v['turns']['right']} of {v['turns']['turns']} |" for k, v in d.items()]
    if both:
        L += ["", f"The same problem and seed: {PAIR[0]}, then {PAIR[1]} (seeds 0 and 2).", "", "| statements | references | right in the first | right in the second | lost |", "|---|---|---|---|---|"]
        L += [f"| {k} | {v['references']} | {v['right in the first']} | {v['right in the second']} | {v['lost']} |" for k, v in both.items()]
    if turns:
        L += ["", "Right references out of all turns, an unusable reply counted as not right.", "", "| first | second | right in the first | right in the second | difference |", "|---|---|---|---|---|"]
        L += [f"| {t['first']} | {t['second']} | {t['a']:.0%} | {t['b']:.0%} | {100 * t['diff']:+.0f} points [{100 * t['ci'][0]:.0f}, {100 * t['ci'][1]:.0f}] |" for t in turns]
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
