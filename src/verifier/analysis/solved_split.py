"""Does the reference win where the verifier could solve the problem itself, and lose where it could not?

A verifier's reference is its own solution. For each seed a problem counts as solved if that reference is right (it agrees with the official
solution on all of its own inputs) and as not solved if it is wrong or unusable. The total error (FAR + FRR) of reading and of the reference is
then compared on each part, with the reading verdicts of the same seed. 95% bootstrap over problems.

On solved problems a reference makes few errors partly by definition: it was selected for being right. What the comparison tests is how badly the
same verifier reads code for a problem that it can solve.

Registered on 2026-12-29 for two runs whose references had not been executed yet (seed 0): K1, DeepSeek on the 276 unused MBPP+ problems, and K2,
the 14B on the 123 held-out HumanEval+ problems. On the solved part the total error of the reference is lower than that of reading (interval below
zero). The other part is reported, not counted. The finished runs, and the idea, were known before.

DeepSeek reads much better with CORRECT listed first than with the registered prompt, so its split is also given with that prompt (descriptive).

    python -m verifier.analysis.solved_split --out reports/error-model
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from verifier.analysis.error_model import RUNS, load
from verifier.analysis.late_checks import LATER, UNUSED

ALL = {**{k: [v] for k, v in RUNS.items()}, **UNUSED, **LATER}
NEW = {"DeepSeek, MBPP+ unused": "K1", "Qwen 14B, held-out": "K2"}
READING, REFERENCE, SOLVED, UNSOLVED = 0, 1, 0, 1


def table(problems: dict[str, list[dict]]) -> np.ndarray:
    """problem x strategy x part x (incorrect, correct) x (judgements, errors). Seeds with only one of the two strategies are left out."""
    out = np.zeros((len(problems), 2, 2, 2, 2))
    for i, rows in enumerate(problems.values()):
        state = {r["seed"]: r["state"] for r in rows if r["state"]}
        read = {r["seed"] for r in rows if not r["state"]}
        for r in rows:
            if r["seed"] in state and r["seed"] in read:
                part = SOLVED if state[r["seed"]] == "right" else UNSOLVED
                cell = out[i, REFERENCE if r["state"] else READING, part, int(r["ok"])]
                cell += (1, r["acc"] != r["ok"])
    return out


def error(x: np.ndarray, strategy: int, part: int) -> np.ndarray:
    """FAR + FRR. x: [..., strategy, part, class, (judgements, errors)], summed over problems."""
    with np.errstate(invalid="ignore", divide="ignore"):
        return (x[..., strategy, part, :, 1] / x[..., strategy, part, :, 0]).sum(-1)


def draws(x: np.ndarray, n: int, seed: int) -> np.ndarray:
    w = np.random.default_rng(seed).multinomial(len(x), np.full(len(x), 1 / len(x)), size=n)
    return np.tensordot(w, x, axes=(1, 0))


STATS = {"solved": lambda x: error(x, REFERENCE, SOLVED) - error(x, READING, SOLVED),
         "not_solved": lambda x: error(x, REFERENCE, UNSOLVED) - error(x, READING, UNSOLVED),
         "reading_solved_minus_not": lambda x: error(x, READING, SOLVED) - error(x, READING, UNSOLVED)}


def split(x: np.ndarray, n: int = 10_000, seed: int = 0) -> dict:
    s, boot = x.sum(0), draws(x, n, seed)
    out = {"problems": len(x), "problems_with_an_unsolved_seed": int((x[:, REFERENCE, UNSOLVED, :, 0].sum(1) > 0).sum())}
    for k, f in STATS.items():
        v = f(boot)
        out[k] = {"diff": float(f(s)), "ci": [float(q) for q in np.percentile(v[np.isfinite(v)], [2.5, 97.5])]}
    for name, part in (("solved", SOLVED), ("not_solved", UNSOLVED)):
        out[name] |= {"reading": float(error(s, READING, part)), "reference": float(error(s, REFERENCE, part)),
                      "far": {k: float(s[a, part, 0, 1] / s[a, part, 0, 0]) for k, a in (("reading", READING), ("reference", REFERENCE))},
                      "judgements": int(s[REFERENCE, part, :, 0].sum())}
    return out


def rows_of(results: str, parts, **options) -> dict[str, list[dict]]:
    out = defaultdict(list)  # one problem can be spread over runs with different seeds
    for part in parts:
        for p, rs in load(results, *part, **options).items():
            out[p] += rs
    return out


def analyse(results: str) -> dict:
    ready = {n: parts for n, parts in ALL.items() if all((Path(results) / g / "artefact_checks.jsonl").exists() for _, g, _ in parts)}
    out = {n: split(table(rows_of(results, parts))) for n, parts in ready.items()}
    for n, k in NEW.items():
        if n in out:
            out[n] |= {"id": k, "confirmed": out[n]["solved"]["ci"][1] < 0}
    for n in out:
        if n.startswith("DeepSeek"):
            rows = rows_of(results, ALL[n], reading="direct")
            read, ref = ({(r["id"], r["seed"]) for rs in rows.values() for r in rs if bool(r["state"]) == s} for s in (False, True))
            if {k for k in ref if k[1] == 0} <= read:  # the run is finished
                out[n]["correct_first"] = split(table(rows))
    return out


def to_markdown(rep: dict) -> str:
    iv = lambda d: f"{d['diff']:+.2f} [{d['ci'][0]:+.2f}, {d['ci'][1]:+.2f}]"
    f = lambda d: f"{d['reading']:.2f} | {d['reference']:.2f} | {iv(d)}"
    L = ["# Reading against the reference, by whether the verifier's own solution was right", "", "Total error (FAR + FRR). Seeds with both strategies only.", "",
         "| Verifier, problems | solved: reading | reference | difference | not solved: reading | reference | difference | reading: solved minus not solved | judgements solved / not | problems with an unsolved seed |", "|" + "---|" * 10]
    L += [f"| {n}{' (' + d['id'] + ')' if 'id' in d else ''} | {f(d['solved'])} | {f(d['not_solved'])} | {iv(d['reading_solved_minus_not'])} | {d['solved']['judgements']} / {d['not_solved']['judgements']} | "
          f"{d['problems_with_an_unsolved_seed']} of {d['problems']} |" for n, d in rep.items()]
    plain = {n: d["correct_first"] for n, d in rep.items() if "correct_first" in d}
    if plain:
        L += ["", "With CORRECT listed first in the reading prompt (descriptive):", "", "| Verifier, problems | solved: reading | reference | difference | not solved: reading | reference | difference |", "|" + "---|" * 7]
        L += [f"| {n} | {f(d['solved'])} | {f(d['not_solved'])} |" for n, d in plain.items()]
    new = [d for d in rep.values() if "id" in d]
    return "\n".join([*L, "", "Registered: " + (", ".join(f"{d['id']} {'confirmed' if d['confirmed'] else 'not confirmed'}" for d in new) if new else "K1 and K2 not run yet") + "."]) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.solved_split")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/error-model")
    a = ap.parse_args(argv)
    rep = analyse(a.results)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "solved_split.json").write_text(json.dumps(rep, indent=2))
    (out / "solved_split.md").write_text(to_markdown(rep))
    print(to_markdown(rep))


if __name__ == "__main__":
    main()
