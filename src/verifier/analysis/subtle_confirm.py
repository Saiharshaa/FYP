"""Pre-registered confirmation of the subtle-bug finding (B1-B4, 2026-12-22).

    python -m verifier.analysis.subtle_confirm --run7 V7 [--run14 V14] --out reports/mbpp150-unseen

Subtle = incorrect but passes the benchmark's original tests; obvious = fails them. Seed 0 only.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from verifier.analysis.by_category import _ci
from verifier.analysis.plan_checks import by_problem, confusion_counts, items, rate, subtle

MIN_SUBTLE, MIN_PROBLEMS = 30, 10


def reference_minus_reading(read, ref):
    bad = [dict(x, arm="read") for x in read if not x["ok"] and x["subtle"]] + \
          [dict(x, arm="ref") for x in ref if not x["ok"] and x["subtle"]]

    def d(ys):
        a, b = [y for y in ys if y["arm"] == "ref"], [y for y in ys if y["arm"] == "read"]
        return rate(a) - rate(b) if a and b else None
    return {"diff": d(bad), "ci": _ci(by_problem(bad), d)}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.subtle_confirm")
    ap.add_argument("--run7", required=True)
    ap.add_argument("--run14")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    s0 = lambda run: {s: [x for x in xs if x["seed"] == 0] for s, xs in items(a.results, [run]).items()}
    q7, rep = s0(a.run7), {}
    n = subtle(q7["direct-swapped"])
    rep["powered"] = n["n_subtle"] >= MIN_SUBTLE and n["n_subtle_problems"] >= MIN_PROBLEMS
    up = lambda x: {**x, "confirmed": x["diff_ci"][0] > 0}
    rep["B1_7b_reading"] = up(n)
    if "diffref-v2" in q7:
        rep["B2_7b_reference"] = up(subtle(q7["diffref-v2"]))
        b3 = reference_minus_reading(q7["direct-swapped"], q7["diffref-v2"])
        rep["B3_reference_minus_reading_on_subtle"] = {**b3, "confirmed": b3["ci"][1] < 0}
    if a.run14:
        rep["B4_14b_reading"] = up(subtle(s0(a.run14)["direct-swapped"]))
    rep["confusion_7b"] = {s: confusion_counts(xs) for s, xs in q7.items()}
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "subtle_confirm.json").write_text(json.dumps(rep, indent=2))
    print(json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
