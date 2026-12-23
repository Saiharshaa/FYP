"""Do C1, C2, B1g and B2g hold over three seeds of the 7B? (276 unused MBPP+ problems; plan of 2026-12-22, seed 0 known.)

    python -m verifier.analysis.mbpp_seeds --out reports/mbpp276-unseen

Pools the seed-0 runs with the seed 1-2 runs. D1: MCC(reference) - MCC(reading) > 0. D2: FAR difference < 0. Benchmark labels, no verdict = reject,
95% bootstrap over problems. D3 (reading) and D4 (reference): FAR(genuine subtle) - FAR(obvious) > 0 with the first rater's labels, also reported for
the majority of three and the strict rule. The new seeds on their own are descriptive.
Not planned, added after the results ("unplanned" in the output): D1-D2 without contested candidates and with the earlier 100 MBPP+ problems (376 in
all), and D3-D4 with every problem weighted equally and with one problem left out at a time.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from verifier.analysis.by_category import _ci
from verifier.analysis.plan_checks import by_problem, rate
from verifier.analysis.review_tables import READ, REF, counts, paired, verdicts
from verifier.analysis.subtle_review import label_of
from verifier.analysis.unseen_robustness import LABELS, check, gap
from verifier.harness.verify import load_corpus

RUNS = {"mbpp150-unseen-q15b": ("verify-mbpp150-unseen-x7b", "verify-mbpp150-unseen-x7b-s12"),
        "mbpp126-rest-q15b": ("verify-mbpp126-rest-x7b", "verify-mbpp126-rest-x7b-s12")}
EARLIER = "verify-mbpp100-mac-x7b"


def load(results: str) -> dict[str, dict]:
    out = {READ: {}, REF: {}}
    for runs in RUNS.values():
        for run in runs:
            v = verdicts(results, run)
            for s in out:
                if out[s].keys() & v.get(s, {}).keys():
                    raise ValueError(f"{run}: verdicts counted twice")
                out[s].update(v.get(s, {}))
    for s, d in out.items():
        n = {k[:2] for k in d}
        if len(d) != 3 * len(n):
            raise ValueError(f"{s}: {len(d)} verdicts for {len(n)} candidates, expected three seeds each")
    if out[READ].keys() != out[REF].keys():
        raise ValueError("the two strategies judged different candidates")
    return out


def compare(v: dict, seeds=(0, 1, 2)) -> dict:
    a, b = ({k: x for k, x in v[s].items() if k[2] in seeds} for s in (REF, READ))
    return {"calls": len(a), "reference": counts(a.values()), "reading": counts(b.values()), "difference": paired(a, b)}


def incorrect(v: dict, group: dict) -> dict[str, list[dict]]:
    return {name: [{"problem": k[0], "group": group[k[:2]], "acc": acc} for k, (ok, acc) in v[s].items() if not ok]
            for name, s in (("D3_reading", READ), ("D4_reference", REF))}


def gaps(v: dict, group: dict) -> dict:
    out = {}
    for name, xs in incorrect(v, group).items():
        far = {g: rate([x for x in xs if x["group"] == g]) for g in ("obvious", "genuine", "contested")}
        out[name] = {"far": far, "gap": gap(xs), "ci": _ci(by_problem(xs), gap)}
    return out


def unplanned(v: dict, earlier: dict, groups: dict) -> dict:
    """`groups`: labelling rule -> candidate -> failure group."""
    e = {s: earlier[s] for s in (REF, READ)}
    if {k[0] for k in e[READ]} & {k[0] for k in v[READ]} or {k[2] for k in e[READ]} != {0, 1, 2} or e[READ].keys() != e[REF].keys():
        raise ValueError("the earlier sample must have other problems and the same three seeds")
    keep = {s: {k: x for k, x in v[s].items() if groups["first"].get(k[:2]) != "contested"} for s in (REF, READ)}
    return {"without_contested": compare(keep), "with_the_earlier_sample": compare({s: {**v[s], **e[s]} for s in e}),
            "gaps": {rule: {name: check(xs) for name, xs in incorrect(v, g).items()} for rule, g in groups.items()}}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.mbpp_seeds")
    ap.add_argument("--out", default="reports/mbpp276-unseen"); ap.add_argument("--results", default="results")
    a = ap.parse_args(argv)
    v = load(a.results)
    rep = {"three_seeds": compare(v), "each_seed": {s: compare(v, (s,))["difference"] for s in (0, 1, 2)}, "seeds_1_2": compare(v, (1, 2)), "gaps": {}}
    d = rep["three_seeds"]["difference"]
    rep["D1_confirmed"], rep["D2_confirmed"] = d["mcc"]["ci"][0] > 0, d["far"]["ci"][1] < 0
    bad = [r for c in RUNS for r in load_corpus(a.results, c)[0] if not r["correct"]]
    groups = {}
    for name, files in LABELS.items():
        labels = {k: x for f in files for k, x in json.loads(Path(f).read_text())["labels"].items()}
        groups[name] = {(r["problem_id"], r["candidate_id"]): label_of(r, labels) for r in bad}
        rep["gaps"][name] = gaps(v, groups[name])
    rep["unplanned"] = unplanned(v, verdicts(a.results, EARLIER), groups)
    (Path(a.out) / "three_seeds.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
