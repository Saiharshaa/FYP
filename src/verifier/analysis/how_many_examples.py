"""How many examples does a problem need before running them does as well as a small verifier? (plan of 2026-12-31 in the notebook, before any number; exploratory)

Each problem keeps k of its printed examples, or all of them if it has fewer. Every choice of k examples counts the same, so a program that passes m of n
examples survives C(m, k) of the C(n, k) choices. FAR, FRR and MCC come from these expected counts, no random numbers are needed. "First k" keeps the order of
the statement instead. Two checks: the examples alone, and the 7B's checked reference (it has to pass the same k examples, otherwise it is ignored).
Added after the 7B's numbers were known: the same for the other five verifiers.

    python -m verifier.analysis.how_many_examples --out reports/statement-examples
"""
from __future__ import annotations

import argparse
import json
from math import comb
from pathlib import Path

import numpy as np

from verifier.analysis.checked_reference import split
from verifier.analysis.compare import load_items
from verifier.analysis.multiplicity import mcc
from verifier.analysis.open_models import REF, SWAPPED
from verifier.analysis.statement_examples import BOOT

CANDIDATES, REFERENCES, MOST = "gen-examples-heldout-mac-q15b", "gen-examples-refs-heldout", 8
VERIFIERS = {"7B": "mac-x7b", "14B": "mac-x14b", "DeepSeek": "mac-xds", "Claude Haiku": "claude-haiku", "Claude Sonnet": "claude-sonnet", "Claude Opus": "claude"}  # the runs are called gen-heldout-… and verify-heldout-…
KS = (0, 1, 2, 3, MOST)


def outcomes(results: str, run: str) -> dict[tuple[str, str], list[bool]]:
    """(problem, program) -> which of the examples it passes. A program that did not finish passes none."""
    d = Path(results) / run
    n = {r["problem_id"]: len(r["result"]["outcomes"]) for r in map(json.loads, (d / "artefact_checks.jsonl").open())}
    out = {}
    for r in map(json.loads, (d / "exec_records.jsonl").open()):
        got = (json.loads(r["response"].split("\n", 1)[1]).get("result") or {}).get("outcomes")
        out[r["problem_id"], r["candidate_id"]] = [o == "pass" for o in got] if got else [False] * n[r["problem_id"]]
    return out


def survives(passes: list[bool], k: int, first: bool = False) -> float:
    """The share of the choices of k examples of which all are passed (1 if there is no example)."""
    k = min(k, len(passes))
    return float(all(passes[:k])) if first else comb(sum(passes), k) / comb(len(passes), k)


def accepted(cand: list[bool], ref: list[bool] | None, agrees: bool | None, k: int, first: bool = False) -> tuple[float, float]:
    """How often a candidate is accepted: by k examples alone, and by k examples and the checked reference. agrees=None: the reference gives no verdict."""
    alone = survives(cand, k, first)
    if agrees is None or agrees:
        return alone, alone
    return alone, alone - survives([a and b for a, b in zip(cand, ref or [], strict=True)], k, first)  # the choices that both pass are the ones in which it is believed


def counts(rows: list[tuple[str, bool, float]]) -> dict[str, np.ndarray]:
    """problem -> expected true accepts, false rejects, false accepts, true rejects."""
    out: dict[str, np.ndarray] = {}
    for p, correct, a in rows:
        out.setdefault(p, np.zeros(4))[:] += [a, 1 - a, 0, 0] if correct else [0, 0, a, 1 - a]
    return out


def table(x: dict[str, np.ndarray]) -> np.ndarray:
    return np.array([x[p] for p in sorted(x)])


def rates(x: np.ndarray, w: np.ndarray) -> dict:
    t = x.sum(0)
    return {"far": float(t[2] / (t[2] + t[3])), "frr": float(t[1] / (t[0] + t[1])), "mcc": float(mcc(t)), "ci": [float(q) for q in np.percentile(mcc(w @ x), [2.5, 97.5])]}


def minus(a: np.ndarray, b: np.ndarray, w: np.ndarray) -> dict:
    return {"diff": float(mcc(a.sum(0)) - mcc(b.sum(0))), "ci": [float(q) for q in np.percentile(mcc(w @ a) - mcc(w @ b), [2.5, 97.5])]}


def one(results: str, name: str, cand: dict, every: dict) -> dict:
    """The table of one verifier. cand and every: `outcomes` of the candidates and of all references."""
    refs, run = {p: v for (p, c), v in every.items() if c == f"gen-heldout-{name}-s0"}, f"verify-heldout-{name}"
    fixed = {"reading": load_items(results, run, SWAPPED, 0), "reference": load_items(results, run, REF, 0)}
    ref = [(*split(i), i.correct, i.verdict) for i in fixed["reference"]]
    T = {name: table(counts([(split(i)[0], i.correct, float(i.verdict is True)) for i in items])) for name, items in fixed.items()}
    n = len(T["reference"])
    w = np.random.default_rng(2026).multinomial(n, np.full(n, 1 / n), size=BOOT)
    per = {p: len(v) for (p, _), v in cand.items()}
    out = {"problems": n, "problems with an example": len(per), "examples": sum(per.values()), "problems by number of examples": {str(k): sum(v == k for v in per.values()) for k in sorted(set(per.values()))},
           "without examples": {name: rates(x, w) for name, x in T.items()}}
    for view, first in (("any k", False), ("first k", True)):
        out[view] = {}
        for k in KS:
            both = [(p, c, accepted(cand.get((p, cid), []), refs.get(p, []), v, k, first)) for p, cid, c, v in ref]
            alone, checked = (table(counts([(p, c, a[j]) for p, c, a in both])) for j in (0, 1))
            out[view]["all" if k == MOST else str(k)] = {
                "examples used": sum(min(k, m) for m in per.values()) / n, "examples": rates(alone, w), "checked reference": rates(checked, w), "examples minus reading": minus(alone, T["reading"], w),
                "examples minus reference": minus(alone, T["reference"], w), "checked minus examples": minus(checked, alone, w), "checked minus reference": minus(checked, T["reference"], w)}
    return out


def build(results: str = "results") -> dict:
    cand, every = outcomes(results, CANDIDATES), outcomes(results, REFERENCES)
    first, *others = VERIFIERS
    return {**one(results, VERIFIERS[first], cand, every), "other verifiers": {v: one(results, VERIFIERS[v], cand, every) for v in others}}


def markdown(d: dict) -> str:
    r = lambda x: f"{x['far']:.0%} / {x['frr']:.0%} / {x['mcc']:.2f} [{x['ci'][0]:.2f}, {x['ci'][1]:.2f}]"
    m = lambda x: f"{x['diff']:+.2f} [{x['ci'][0]:+.2f}, {x['ci'][1]:+.2f}]"
    L = ["# How many examples does a problem need? (exploratory)", "", f"{d['problems']} held-out problems, of which {d['problems with an example']} print an example ({d['examples']} in all). Cells: incorrect code accepted / correct code "
         "rejected / MCC [95% CI over problems]. Seed 0 of the 7B.", "", "Without the examples: " + "; ".join(f"{k} {r(v)}" for k, v in d["without examples"].items()) + "."]
    for view, text in (("any k", "k examples of each statement, every choice counted the same"), ("first k", "The first k examples of each statement")):
        L += ["", f"## {text}", "", "| k | examples alone | minus the 7B's reading | minus its reference | the 7B's checked reference | minus the examples | minus its plain reference |", "|---|---|---|---|---|---|---|"]
        L += [f"| {k} | {r(v['examples'])} | {m(v['examples minus reading'])} | {m(v['examples minus reference'])} | {r(v['checked reference'])} | {m(v['checked minus examples'])} | {m(v['checked minus reference'])} |" for k, v in d[view].items()]
    ks = [k for k in d["any k"] if k != "0"]
    L += ["", "## The checked reference of the other verifiers (added after the numbers above): MCC, and minus the k examples alone", "", "| verifier | " + " | ".join(f"k = {k}" for k in ks) + " |", "|---|" + "---|" * len(ks)]
    L += [f"| {v} | " + " | ".join(f"{x['any k'][k]['checked reference']['mcc']:.2f}, {m(x['any k'][k]['checked minus examples'])}" for k in ks) + " |" for v, x in d["other verifiers"].items()]
    return "\n".join(L) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results"); ap.add_argument("--out", default="reports/statement-examples")
    a = ap.parse_args(argv)
    d, o = build(a.results), Path(a.out)
    o.mkdir(parents=True, exist_ok=True)
    (o / "how_many.json").write_text(json.dumps(d, indent=1))
    (o / "how_many.md").write_text(markdown(d))
    print(markdown(d))


if __name__ == "__main__":
    main()
