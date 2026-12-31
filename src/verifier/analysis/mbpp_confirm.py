"""Pre-registered 2026-12-22 (C1, C2): does the 7B's reference beat its reading on unused MBPP+ problems?

    python -m verifier.analysis.mbpp_confirm --runs V7 [V7b] --labels FILE [FILE] --out DIR [--earlier verify-mbpp100-mac-x7b]

Seed 0, benchmark labels, no verdict = reject, runs pooled (disjoint problems), 95% bootstrap over problems.
C1 (primary): MCC(reference) - MCC(reading) > 0. C2: FAR(reference) - FAR(reading) < 0. The rest is descriptive.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from verifier.analysis.review_tables import READ, REF, counts, paired, verdicts
from verifier.analysis.subtle_review import label_of
from verifier.harness.verify import load_corpus


def seed0(results: str, runs: list[str], read: str = READ) -> dict[str, dict]:
    out = {read: {}, REF: {}}
    for run in runs:
        v = verdicts(results, run)
        for s in out:
            new = {k: x for k, x in v.get(s, {}).items() if k[2] == 0}
            if not new:
                raise ValueError(f"{run}: no complete seed 0 for {s}")
            if {k[0] for k in new} & {k[0] for k in out[s]}:
                raise ValueError("the runs share problems")
            out[s].update(new)
    if out[read].keys() != out[REF].keys():
        raise ValueError("the two strategies judged different candidates")
    return out


def contested(results: str, runs: list[str], labels: dict) -> set[tuple]:
    bad = set()
    for run in runs:
        corpus = json.loads((Path(results) / run / "verify_meta.json").read_text())["corpus_run"]
        rows, _ = load_corpus(results, corpus)
        bad |= {(r["problem_id"], r["candidate_id"]) for r in rows if not r["correct"] and label_of(r, labels) == "contested"}
    return bad


def compare(v: dict, drop: set = frozenset(), read: str = READ) -> dict:
    a, b = ({k: x for k, x in v[s].items() if k[:2] not in drop} for s in (REF, read))
    return {"problems": len({k[0] for k in a}), "candidates": len(a), "reference": counts(a.values()), "reading": counts(b.values()), "difference": paired(a, b)}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.mbpp_confirm")
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--labels", nargs="+", required=True)
    ap.add_argument("--earlier", nargs="*", default=[])
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    labels = {}
    for f in a.labels:
        labels.update(json.loads(Path(f).read_text())["labels"])
    v = seed0(a.results, a.runs)
    rep = {"runs": a.runs, "registered": compare(v), "without_contested": compare(v, contested(a.results, a.runs, labels))}
    d = rep["registered"]["difference"]
    rep["C1_confirmed"], rep["C2_confirmed"] = d["mcc"]["ci"][0] > 0, d["far"]["ci"][1] < 0
    if a.earlier:
        rep["with_the_earlier_sample"] = compare(seed0(a.results, a.runs + a.earlier))
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "mbpp_confirm.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
