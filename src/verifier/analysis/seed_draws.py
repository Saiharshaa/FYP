"""What does a seed change? (exploratory, 2026-12-29; written after the check of the method in `best_cutoff` failed)

All requests of a local run were sent with the same seed, so the model server used the same random number at the same place of every reply.

1. Reading gives a one-word verdict. Reported: the share of candidates that get different verdicts from two seeds, for every pair of seeds.
2. A reference is a long reply. Reported: the share of problems whose reference is right, by seed. If each reference were an independent draw for its
   problem, this share would still differ a little between seeds, by an amount that follows from how much the seeds disagree on single problems. `ratio` is
   the observed variance between seeds over that amount, with all sets together, and 95% of the ratios that independent draws give lie in `chance`.

    python -m verifier.analysis.seed_draws --out reports/best-cutoff
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

from verifier.analysis.best_cutoff import REF, SWAPPED, verdicts

READ = [("7B", "x7b", b) for b in ("HumanEval+ pilot", "HumanEval+ held-out", "MBPP+ first 100", "MBPP+ unused")]  # the runs of reading with three seeds
# verifier, set -> the runs that hold its references; the 7B's pilot keeps version 2 in a second file
REFERENCES = {
    "7B, HumanEval+ pilot": [("gen-pilot-mac-x7b", "artefact_checks.v2.jsonl")],
    "7B, HumanEval+ held-out": [("gen-heldout-mac-x7b", "artefact_checks.jsonl")],
    "7B, MBPP+ first 100": [("gen-mbpp100-mac-x7b", "artefact_checks.jsonl")],
    "7B, MBPP+ unused": [(f"gen-{p}-x7b{s}", "artefact_checks.jsonl") for p in ("mbpp150-unseen", "mbpp126-rest") for s in ("", "-s12")],
    "14B, HumanEval+ pilot": [("gen-pilot-mac-x14b", "artefact_checks.jsonl"), ("gen-pilot-mac-x14b-ef", "artefact_checks.jsonl")],
    "DeepSeek, HumanEval+ held-out": [("gen-heldout-mac-xds", "artefact_checks.jsonl")],
}


def differ(by_seed: dict[int, dict]) -> dict[str, float]:
    """"0 and 1" -> the share of candidates with another verdict."""
    return {f"{a} and {b}": sum(by_seed[a][k] != by_seed[b][k] for k in by_seed[a]) / len(by_seed[a]) for a, b in combinations(sorted(by_seed), 2)}


def right(results, runs) -> dict[int, dict[str, bool]]:
    """seed -> {problem: is its reference right}. Unusable counts as not right."""
    out = defaultdict(dict)
    for run, name in runs:
        f = Path(results) / run / name
        for r in map(json.loads, f.read_text().splitlines()) if f.exists() else ():
            if r["strategy"] == REF:
                assert r["problem_id"] not in out[r["seed"]], (run, r["problem_id"], r["seed"])
                out[r["seed"]][r["problem_id"]] = r["canonical_accepted"] is True
    return dict(out)


def spread(by_seed: dict[int, dict[str, bool]]) -> dict:
    """The share of right references by seed, how much it varies, and how much it would if every reference were drawn for itself."""
    problems = sorted(set.intersection(*(set(v) for v in by_seed.values())))
    m = np.array([[by_seed[s][p] for p in problems] for s in sorted(by_seed)], float)
    share = m.mean(1)
    return {"problems": len(problems), "right": [float(x) for x in share], "between_seeds": float(share.var(ddof=1)), "chance": float(m.var(0, ddof=1).mean() / len(problems))}


def together(sets: dict[str, dict], draws: int = 200_000) -> dict:
    dof = [len(x["right"]) - 1 for x in sets.values()]
    chi = sum(d * x["between_seeds"] / x["chance"] for d, x in zip(dof, sets.values()))
    q = np.quantile(np.random.default_rng(1).chisquare(sum(dof), draws) / sum(dof), [0.025, 0.975])
    return {"ratio": chi / sum(dof), "chance": [float(x) for x in q], "degrees_of_freedom": sum(dof), "sets": len(sets)}


def analyse(results: str = "results") -> dict:
    read = {f"{name}, {b}": v for name, x, b in READ if len(v := verdicts(results, b, x, SWAPPED)) >= 2}
    sets = {n: spread(v) for n, runs in REFERENCES.items() if len(v := right(results, runs)) >= 3}
    return {"reading": {n: differ(v) for n, v in read.items()}, "references": sets, "together": together(sets)}


def to_markdown(r: dict) -> str:
    t = r["together"]
    pct = lambda x: f"{100 * x:.1f}%"
    return "\n".join([
        "# What a seed changes (exploratory)", "",
        "Reading, INCORRECT listed first: candidates that get another verdict from another seed.", "",
        "| Verifier, problems | " + " | ".join(f"seeds {k}" for k in next(iter(r["reading"].values()))) + " |", "|---" * (1 + len(next(iter(r["reading"].values())))) + "|",
        *(f"| {n} | " + " | ".join(pct(x) for x in v.values()) + " |" for n, v in r["reading"].items()), "",
        "References: the share that is right, by seed.", "",
        "| Verifier, problems | problems | right, seed by seed | standard deviation between seeds | from independent draws |", "|---|---|---|---|---|",
        *(f"| {n} | {x['problems']} | {', '.join(pct(s) for s in x['right'])} | {pct(x['between_seeds'] ** 0.5)} | {pct(x['chance'] ** 0.5)} |" for n, x in r["references"].items()), "",
        f"All {t['sets']} sets together: the variance between seeds is {t['ratio']:.2f} times that of independent draws (95% of independent draws give {t['chance'][0]:.2f} to {t['chance'][1]:.2f}).", ""])


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.seed_draws")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    r, out = analyse(a.results), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "seed_draws.json").write_text(json.dumps(r, indent=2))
    (out / "seed_draws.md").write_text(to_markdown(r))
    print(to_markdown(r))


if __name__ == "__main__":
    main()
