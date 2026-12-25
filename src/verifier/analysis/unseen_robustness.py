"""How far B1g, B2g and B4g depend on the rater and on single problems (276 unused MBPP+ problems; exploratory, run after the registered tests).

    python -m verifier.analysis.unseen_robustness --out reports/mbpp276-unseen

Three label sets: the first rater (registered), the majority of three and the strict rule (both planned before the verdicts on mbpp126-rest were read).
Not planned: leaving out one problem at a time, the gap with every problem weighted equally, reference minus reading on genuine bugs, and everything
about the 14B's reference, which was run later for M1 and M2.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from verifier.analysis.by_category import _ci
from verifier.analysis.plan_checks import by_problem, rate
from verifier.analysis.screened_confirm import rows_for

R7 = ["verify-mbpp150-unseen-x7b", "verify-mbpp126-rest-x7b"]
R14 = ["verify-mbpp150-unseen-x14b", "verify-mbpp126-rest-x14b"]
CHECKS = {"B1g_7b_reading": (R7, "direct-swapped"), "B2g_7b_reference": (R7, "diffref-v2"), "B4g_14b_reading": (R14, "direct-swapped"),
          "14b_reference": (R14, "diffref-v2")}
LABELS = {"first": ["reports/mbpp150-unseen/labels.json", "reports/mbpp126-rest/labels.json"],
          "majority": ["reports/mbpp276-unseen/labels_majority.json"], "strict": ["reports/mbpp276-unseen/labels_strict.json"]}


def split(xs):
    return [x for x in xs if x["group"] == "genuine"], [x for x in xs if x["group"] == "obvious"]


def gap(xs):
    a, b = split(xs)
    return rate(a) - rate(b) if a and b else None


def gap_equal(xs):
    """Same gap with every problem weighted equally. `boot` marks repeated draws, so a problem drawn twice counts twice."""
    out = []
    for ys in split(xs):
        per: dict = {}
        for y in ys:
            per.setdefault(y["problem"], []).append(y["acc"])
        if not per:
            return None
        w = {p: v for p, v in per.items()}
        n = {p: len(v) / SIZE[(p, ys[0]["group"])] for p, v in w.items()}
        out.append(sum(n[p] * sum(v) / len(v) for p, v in w.items()) / sum(n.values()))
    return out[0] - out[1]


SIZE: dict = {}


def check(xs: list[dict]) -> dict:
    SIZE.clear()
    for x in xs:
        SIZE[(x["problem"], x["group"])] = SIZE.get((x["problem"], x["group"]), 0) + 1
    a, b = split(xs)
    out = {"genuine": len(a), "genuine_problems": len(by_problem(a)), "far_genuine": rate(a), "far_obvious": rate(b),
           "far_contested": rate([x for x in xs if x["group"] == "contested"]), "gap": gap(xs), "ci": _ci(by_problem(xs), gap),
           "equal_weight_gap": gap_equal(xs), "equal_weight_ci": _ci(by_problem(xs), gap_equal)}
    loo = {}
    for p in by_problem(a):
        ys = [x for x in xs if x["problem"] != p]
        loo[p] = {"gap": gap(ys), "ci": _ci(by_problem(ys), gap)}
    worst = min(loo, key=lambda p: loo[p]["ci"][0])
    out["leave_one_out"] = {"lowest_gap": min(v["gap"] for v in loo.values()), "worst_problem": worst, "worst": loo[worst],
                            "not_above_zero": sorted(p for p, v in loo.items() if v["ci"][0] <= 0)}
    return out


def paired(results: str, labels: dict, runs: list[str]) -> dict:
    """Reference minus reading on the same genuine bugs."""
    a = [x for r in runs for x in rows_for(results, r, "diffref-v2", labels)]
    b = [x for r in runs for x in rows_for(results, r, "direct-swapped", labels)]
    xs = [{**x, "s": s} for s, v in (("ref", a), ("read", b)) for x in v if x["group"] == "genuine"]
    d = lambda ys: rate([y for y in ys if y["s"] == "ref"]) - rate([y for y in ys if y["s"] == "read"])
    return {"diff": d(xs), "ci": _ci(by_problem(xs), d)}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.unseen_robustness")
    ap.add_argument("--out", default="reports/mbpp276-unseen"); ap.add_argument("--results", default="results")
    a = ap.parse_args(argv)
    rep = {}
    for name, files in LABELS.items():
        labels = {}
        for f in files:
            labels.update(json.loads(Path(f).read_text())["labels"])
        rep[name] = {k: check([x for r in runs for x in rows_for(a.results, r, s, labels)]) for k, (runs, s) in CHECKS.items()}
        rep[name]["reference_minus_reading_on_genuine"] = paired(a.results, labels, R7)
        rep[name]["reference_minus_reading_on_genuine_14b"] = paired(a.results, labels, R14)
    (Path(a.out) / "robustness.json").write_text(json.dumps(rep, indent=1))
    for name, r in rep.items():
        for k, v in r.items():
            print(name, k, json.dumps(v, default=str))


if __name__ == "__main__":
    main()
