"""Amendment of 2026-12-22 (ec84916): B1g, B2g, B4g. The B tests with genuine subtle bugs only.

    python -m verifier.analysis.screened_confirm --run7 V7 [V7b] [--run14 V14 [V14b]] --labels FILE [FILE] --out DIR

FILE holds labels for the new corpus under the rule in reports/subtle-review/labels.json, fixed before any verdict on
it is read. Seed 0. Gap = FAR(genuine subtle) - FAR(obvious); 95% bootstrap over problems. Problem-weighted rates and
the problems that supply the accepts are reported next to the candidate-weighted ones. Several runs are pooled (disjoint problems).
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

from verifier.analysis.by_category import _ci
from verifier.analysis.plan_checks import by_problem, rate
from verifier.analysis.subtle_review import label_of
from verifier.harness.runlog import RunLog
from verifier.harness.verify import load_corpus
from verifier.strategies import PARSERS

MIN_CANDIDATES, MIN_PROBLEMS = 30, 10


def rows_for(results: str, run: str, strategy: str, labels: dict) -> list[dict]:
    corpus = json.loads((Path(results) / run / "verify_meta.json").read_text())["corpus_run"]
    rows, _ = load_corpus(results, corpus)
    bad = {(r["problem_id"], r["candidate_id"]): label_of(r, labels) for r in rows if not r["correct"]}
    got = {}
    for rec in RunLog(run, results).records():
        k = (rec.problem_id, rec.candidate_id)
        if rec.strategy == strategy and rec.seed == 0 and k in bad:
            got[k] = PARSERS["v1"](rec.response) is True
    if set(got) != set(bad):
        raise ValueError(f"{run} {strategy}: {len(got)} of {len(bad)} incorrect candidates judged")
    return [{"problem": k[0], "group": bad[k], "acc": a} for k, a in got.items()]


def summarise(xs: list[dict]) -> dict:
    out = {}
    for g in ("obvious", "genuine", "slow", "contested"):
        ys = [x for x in xs if x["group"] == g]
        if not ys:
            continue
        per = {p: rate(v) for p, v in by_problem(ys).items()}
        top = defaultdict(int)
        for y in ys:
            top[y["problem"]] += y["acc"]
        out[g] = {"candidates": len(ys), "problems": len(per), "far": rate(ys), "ci": _ci(by_problem(ys), rate),
                  "far_problem_weighted": sum(per.values()) / len(per),
                  "accepts_by_problem": {p: n for p, n in sorted(top.items(), key=lambda kv: -kv[1]) if n}}

    def gap(ys):
        a, b = [y for y in ys if y["group"] == "genuine"], [y for y in ys if y["group"] == "obvious"]
        return rate(a) - rate(b) if a and b else None
    ci = _ci(by_problem(xs), gap)
    n = out.get("genuine", {"candidates": 0, "problems": 0})
    powered = n["candidates"] >= MIN_CANDIDATES and n["problems"] >= MIN_PROBLEMS
    out["gap"] = {"diff": gap(xs), "ci": ci, "powered": powered, "confirmed": bool(ci and ci[0] > 0)}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.screened_confirm")
    ap.add_argument("--run7", nargs="+", required=True)
    ap.add_argument("--run14", nargs="+")
    ap.add_argument("--labels", nargs="+", required=True)
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    labels = {}
    for f in a.labels:
        new = json.loads(Path(f).read_text())["labels"]
        if labels.keys() & new.keys():
            raise ValueError("the label files overlap")
        labels.update(new)
    pool = lambda runs, s: [x for run in runs for x in rows_for(a.results, run, s, labels)]
    rep = {"B1g_7b_reading": summarise(pool(a.run7, "direct-swapped")),
           "B2g_7b_reference": summarise(pool(a.run7, "diffref-v2"))}
    if a.run14:
        rep["B4g_14b_reading"] = summarise(pool(a.run14, "direct-swapped"))
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "screened_confirm.json").write_text(json.dumps(rep, indent=2))
    print(json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
