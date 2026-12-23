"""Post-hoc check of the subtle-bug result: are subtle "bugs" genuine, slow, or contested benchmark labels?

    python -m verifier.analysis.subtle_review [--out reports/subtle-review]

Labels: reports/subtle-review/labels.json (one per problem and first failing test; rule and rater inside).
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

from verifier.analysis.by_category import _ci
from verifier.analysis.plan_checks import SETS, by_problem, rate
from verifier.harness.runlog import RunLog
from verifier.harness.verify import load_corpus
from verifier.strategies import PARSERS

GROUPS = ("obvious", "subtle", "genuine", "slow", "contested")


def label_of(row: dict, labels: dict) -> str:
    if row["base_status"] != "pass":
        return "obvious"
    return labels[f"{row['problem_id']}#{row['failing_index']}"]["label"]


def collect(results: str, runs: list[str], labels: dict) -> dict[str, list[dict]]:
    out = defaultdict(list)
    for run in runs:
        corpus = json.loads((Path(results) / run / "verify_meta.json").read_text())["corpus_run"]
        rows, _ = load_corpus(results, corpus)
        bad = {(r["problem_id"], r["candidate_id"]): label_of(r, labels) for r in rows if not r["correct"]}
        seen = {}
        for rec in RunLog(run, results).records():
            k = (rec.problem_id, rec.candidate_id)
            if k in bad and rec.strategy in ("direct-swapped", "diffref-v2"):
                seen[(rec.strategy, rec.seed, k)] = PARSERS["v1"](rec.response) is True
        for (s, seed, k), acc in seen.items():
            out[s].append({"problem": f"{corpus}:{k[0]}", "cand": k, "group": bad[k], "acc": acc})
    return out


def summarise(xs: list[dict]) -> dict:
    out = {}
    for g in GROUPS:
        ys = [x for x in xs if (x["group"] != "obvious" if g == "subtle" else x["group"] == g)]
        if ys:
            out[g] = {"candidates": len({(y["problem"], y["cand"]) for y in ys}), "problems": len(by_problem(ys)),
                      "far": rate(ys), "ci": _ci(by_problem(ys), rate)}

    def gap(ys):
        a, b = [y for y in ys if y["group"] == "genuine"], [y for y in ys if y["group"] == "obvious"]
        return rate(a) - rate(b) if a and b else None
    out["genuine_minus_obvious"] = {"diff": gap(xs), "ci": _ci(by_problem(xs), gap)}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.subtle_review")
    ap.add_argument("--results", default="results")
    ap.add_argument("--labels", default="reports/subtle-review/labels.json")
    ap.add_argument("--out", default="reports/subtle-review")
    a = ap.parse_args(argv)
    labels = json.loads(Path(a.labels).read_text())["labels"]
    names = [n for n in SETS if n.startswith(("Qwen 7B", "Claude"))]
    rep = {n: {s: summarise(xs) for s, xs in sorted(collect(a.results, SETS[n], labels).items())} for n in names}
    Path(a.out, "subtle_review.json").write_text(json.dumps(rep, indent=2))
    P = lambda x: f"{100 * x:.1f}"
    L = ["# Subtle bugs after reviewing the benchmark's labels (exploratory)", "",
         "| Verifier | Strategy | obvious | subtle (all) | genuine | slow | contested | genuine − obvious |", "|---|---|---|---|---|---|---|---|"]
    for n, d in rep.items():
        for s, r in d.items():
            c = lambda g: "–" if g not in r else f"{P(r[g]['far'])} [{P(r[g]['ci'][0])}, {P(r[g]['ci'][1])}] ({r[g]['candidates']}/{r[g]['problems']}p)"
            x = r["genuine_minus_obvious"]
            L.append(f"| {n} | {s} | " + " | ".join(c(g) for g in GROUPS) + f" | {P(x['diff'])} [{P(x['ci'][0])}, {P(x['ci'][1])}] |")
    Path(a.out, "subtle_review.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
