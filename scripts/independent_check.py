"""The registered comparisons between two verification methods, worked out a second time without the project's own analysis code.

It uses only Python's standard library and imports nothing from `verifier`, so a fault in the shared loading, scoring or bootstrap code would show up
as a difference. It reads the saved replies and labels, takes the verdict from the reply itself, and resamples whole problems with its own random numbers.
Estimates must be equal; the ends of the intervals may differ by a little.

    python scripts/independent_check.py            # needs results/, which is not public; a comparison whose run does not exist is skipped
"""
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

R = Path("results")
REF, READ, PLAIN = "diffref-v2", "direct-swapped", "direct"
UNSEEN = lambda v: (f"verify-mbpp150-unseen-{v}", f"verify-mbpp126-rest-{v}")
TESTS = {  # id: (measure, runs and method of the first side, runs and method of the second side, seeds)
    "H1": ("mcc", ("verify-heldout-mac-x7b",), REF, None, READ, (0,)), "H2": ("far", ("verify-heldout-mac-x7b",), REF, None, READ, (0,)),
    "C1": ("mcc", UNSEEN("x7b"), REF, None, READ, (0,)), "C2": ("far", UNSEEN("x7b"), REF, None, READ, (0,)),
    "M1": ("mcc", UNSEEN("x14b"), REF, None, READ, (0,)), "M2": ("far", UNSEEN("x14b"), REF, None, READ, (0,)),
    "M3": ("mcc", ("verify-heldout-mac-x14b",), REF, None, READ, (0,)), "M4": ("far", ("verify-heldout-mac-x14b",), REF, None, READ, (0,)),
    "X1": ("mcc", ("verify-heldout-mac-xds",), REF, None, READ, (0,)), "X2": ("far", ("verify-heldout-mac-xds",), REF, None, READ, (0,)),
    "X3": ("mcc", UNSEEN("xds"), REF, None, READ, (0,)), "X4": ("mcc", UNSEEN("xds"), REF, None, PLAIN, (0,)),
    "F1": ("mcc", ("verify-heldout-claude",), REF, None, READ, (0,)), "S1": ("mcc", ("verify-heldout-claude-haiku",), REF, None, READ, (0,)),
    "S2": ("mcc", ("verify-heldout-claude-sonnet",), REF, None, READ, (0,)),
    "G1": ("mcc", ("verify-heldout-haiku-gen-x7b", "verify-lcb50-haiku-gen-x7b"), REF, None, READ, (0,)),
    "F2": ("far", ("verify-heldout-claude",), REF, ("verify-heldout-mac-x7b",), REF, (0, 1, 2)), "R1": ("far", ("verify-mbpp100-claude",), REF, ("verify-mbpp100-mac-x7b",), REF, (0, 1, 2)),
    "R2": ("far", ("verify-lcb50-claude",), REF, ("verify-lcb50-mac-x7b",), REF, (0, 1, 2)),
}


def accepted(reply: str) -> bool:
    """The last line that names a verdict decides; no verdict means reject."""
    said = [w for line in reply.splitlines() if "VERDICT:" in line.upper() for w in [line.upper().split("VERDICT:")[-1].strip(" *`.")]]
    word = said[-1] if said else reply.strip().upper()
    return word.startswith("CORRECT")


def counts(runs: tuple, method: str, seeds: tuple) -> dict[str, list[int]]:
    """problem -> [correct accepted, correct rejected, incorrect accepted, incorrect rejected]"""
    out, seen = defaultdict(lambda: [0, 0, 0, 0]), set()
    for run in runs:
        corpus = json.loads((R / run / "verify_meta.json").read_text())["corpus_run"]
        good = {}
        with open(R / corpus / "corpus.jsonl") as f:
            for line in f:
                c = json.loads(line)
                good[c["problem_id"], c["candidate_id"]] = c["correct"]
        with open(R / run / "log.jsonl") as f:
            for line in f:
                d = json.loads(line)
                if d["strategy"] == method and d["seed"] in seeds:
                    key = (d["problem_id"], d["candidate_id"])
                    assert (run, *key, d["seed"]) not in seen, "a verdict counted twice"
                    seen.add((run, *key, d["seed"]))
                    out[run.split("-")[1] + d["problem_id"]][(0 if good[key] else 2) + (0 if accepted(d["response"]) else 1)] += 1
        if len({k for k in seen if k[0] == run}) != len(good) * len(seeds):
            raise FileNotFoundError(f"{run} is not finished for {method}")
    return dict(out)


def measure(name: str, t: list[int]) -> float:
    tp, fn, fp, tn = t
    if name == "far":
        return fp / (fp + tn)
    return (tp * tn - fp * fn) / math.sqrt((tp + fn) * (fp + tn) * (tp + fp) * (fn + tn)) if (tp + fp) * (fn + tn) else 0.0


def compare(name: str, a: dict, b: dict, n: int = 2000) -> tuple[float, float, float]:
    assert a.keys() == b.keys(), "the two sides cover different problems"
    rng, keys = random.Random(7), sorted(a)
    total = lambda d, ks: [sum(d[k][i] for k in ks) for i in range(4)]
    diff = lambda ks: measure(name, total(a, ks)) - measure(name, total(b, ks))
    draws = sorted(diff(rng.choices(keys, k=len(keys))) for _ in range(n))
    return diff(keys), draws[int(0.025 * n)], draws[int(0.975 * n) - 1]


def main() -> int:
    saved = Path("reports/multiplicity/multiplicity.json")
    saved = json.loads(saved.read_text()) if saved.exists() else {}
    bad = 0
    print("| test | second calculation | the project's analysis | largest difference |\n|---|---|---|---|")
    for k, (name, runs, method, other_runs, other, seeds) in TESTS.items():
        try:
            d, lo, hi = compare(name, counts(runs, method, seeds), counts(other_runs or runs, other, seeds))
        except FileNotFoundError:
            continue
        s = saved.get(k)
        gap = max(abs(d - s["estimate"]) * 1e6, abs(lo - s["ci"][0]), abs(hi - s["ci"][1])) if s else 0  # the estimate has to be the same to the sixth digit
        bad += gap > 0.02
        print(f"| {k} | {d:+.3f} [{lo:+.3f}, {hi:+.3f}] | " + (f"{s['estimate']:+.3f} [{s['ci'][0]:+.3f}, {s['ci'][1]:+.3f}] | {gap:.3f} |" if s else "not in the correction (no direction predicted) | - |"))
    print("\nAll agree." if not bad else f"\n{bad} differ.")
    return bad


if __name__ == "__main__":
    sys.exit(main())
