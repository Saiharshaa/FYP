"""Do the main results survive removing contested labels? (post hoc)

    python -m verifier.analysis.label_sensitivity [--out reports/subtle-review]

Recomputes paired comparisons after dropping candidates whose failing label is contested
(reports/subtle-review/labels.json). For the 1.5B's code only subtle failures were reviewed; for Claude Haiku's
HumanEval+ code, all failures were. Bootstrap over problems, 2000 resamples.
"""
from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

from verifier.harness.runlog import RunLog
from verifier.harness.verify import load_corpus
from verifier.strategies import PARSERS

TESTS = {
    "H1/H2 7B held-out s0": (["verify-heldout-mac-x7b"], "diffref-v2", ["verify-heldout-mac-x7b"], "direct-swapped", [0]),
    "7B MBPP+ s0": (["verify-mbpp100-mac-x7b"], "diffref-v2", ["verify-mbpp100-mac-x7b"], "direct-swapped", [0]),
    "F1 Opus held-out s0": (["verify-heldout-claude"], "diffref-v2", ["verify-heldout-claude"], "direct-swapped", [0]),
    "S1 Haiku held-out s0": (["verify-heldout-claude-haiku"], "diffref-v2", ["verify-heldout-claude-haiku"], "direct-swapped", [0]),
    "S2 Sonnet held-out s0": (["verify-heldout-claude-sonnet"], "diffref-v2", ["verify-heldout-claude-sonnet"], "direct-swapped", [0]),
    "Opus MBPP+ s0": (["verify-mbpp100-claude"], "diffref-v2", ["verify-mbpp100-claude"], "direct-swapped", [0]),
    "F2 Opus vs 7B reference held-out": (["verify-heldout-claude"], "diffref-v2", ["verify-heldout-mac-x7b"], "diffref-v2", [0, 1, 2]),
    "R1 Opus vs 7B reference MBPP+": (["verify-mbpp100-claude"], "diffref-v2", ["verify-mbpp100-mac-x7b"], "diffref-v2", [0, 1, 2]),
    "G1 7B on Haiku's code": (["verify-heldout-haiku-gen-x7b", "verify-lcb50-haiku-gen-x7b"], "diffref-v2", ["verify-heldout-haiku-gen-x7b", "verify-lcb50-haiku-gen-x7b"], "direct-swapped", [0]),
    "G2 Opus on Haiku's code": (["verify-heldout-haiku-gen-xopus", "verify-lcb50-haiku-gen-xopus"], "diffref-v2", ["verify-heldout-haiku-gen-xopus", "verify-lcb50-haiku-gen-xopus"], "direct-swapped", [0]),
}


def label(row, corpus, L):
    if row["correct"]:
        return "correct"
    if corpus == "heldout-haiku-gen":
        return L["haiku_labels"][f"{row['problem_id']} {row['failing_suite']}#{row['failing_index']}"]["label"]
    if corpus.startswith("lcb"):
        return "slow" if row["failure_category"] == "timeout" else "genuine"
    if row["base_status"] != "pass":
        return "obvious"
    return L["labels"][f"{row['problem_id']}#{row['failing_index']}"]["label"]


def load(results, runs, strat, seeds, L):
    out = {}
    for run in runs:
        c = json.loads((Path(results) / run / "verify_meta.json").read_text())["corpus_run"]
        rows, _ = load_corpus(results, c)
        lab = {(r["problem_id"], r["candidate_id"]): label(r, c, L) for r in rows}
        for rec in RunLog(run, results).records():
            k = (rec.problem_id, rec.candidate_id)
            if rec.strategy == strat and rec.seed in seeds and k in lab:
                out[(c, *k, rec.seed)] = (lab[k], PARSERS["v1"](rec.response) is True)
    return out


def stats(rows):
    tp = fp = tn = fn = 0
    for ok, acc in rows:
        tp += ok and acc; fn += ok and not acc; fp += (not ok) and acc; tn += (not ok) and not acc
    d = ((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn)) ** .5
    return {"mcc": (tp * tn - fp * fn) / d if d else 0.0, "far": fp / (fp + tn) if fp + tn else None, "frr": fn / (tp + fn) if tp + fn else None}


def compare(a, b, drop):
    g = defaultdict(list)
    for k in a.keys() & b.keys():
        lab = a[k][0]
        if lab not in drop:
            g[k[:2]].append((lab == "correct", a[k][1], b[k][1]))
    ps, rng = sorted(g), random.Random(0)

    def f(ps_):
        xs = [x for p in ps_ for x in g[p]]
        A, B = stats([(x[0], x[1]) for x in xs]), stats([(x[0], x[2]) for x in xs])
        return A, B
    A, B = f(ps)
    bs = [f([rng.choice(ps) for _ in ps]) for _ in range(2000)]

    def ci(m):
        v = sorted(x[m] - y[m] for x, y in bs if x[m] is not None and y[m] is not None)
        return [v[int(.025 * (len(v) - 1))], v[int(.975 * (len(v) - 1))]]
    return {"n": sum(map(len, g.values())), "a": A, "b": B, "mcc_diff": A["mcc"] - B["mcc"], "mcc_ci": ci("mcc"), "far_diff": A["far"] - B["far"], "far_ci": ci("far")}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.label_sensitivity")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/subtle-review")
    a = ap.parse_args(argv)
    L = json.loads(Path(a.out, "labels.json").read_text())
    rep, by_label = {}, {}
    for name, (ra, sa, rb, sb, seeds) in TESTS.items():
        A, B = load(a.results, ra, sa, seeds, L), load(a.results, rb, sb, seeds, L)
        rep[name] = {"all": compare(A, B, ()), "without_contested": compare(A, B, ("contested",))}
        if name.startswith("G"):
            for tag, X in (("reference", A), ("reading", B)):
                t = defaultdict(lambda: [0, 0, set()])
                for k, (lab, acc) in X.items():
                    src = "LCB" if k[0].startswith("lcb") else "HumanEval+"
                    t[(src, lab)][0] += acc; t[(src, lab)][1] += 1; t[(src, lab)][2].add(k[1])
                by_label[f"{name} {tag}"] = {f"{s} {l}": [v[0], v[1], len(v[2])] for (s, l), v in sorted(t.items())}
    Path(a.out, "label_sensitivity.json").write_text(json.dumps({"comparisons": rep, "haiku_code_accepted_by_label": by_label}, indent=2))
    for n, r in rep.items():
        for k, x in r.items():
            print(f"{n:34} {k:18} n={x['n']:5} MCC {x['a']['mcc']:.2f} vs {x['b']['mcc']:.2f} diff {x['mcc_diff']:+.2f} [{x['mcc_ci'][0]:+.2f}, {x['mcc_ci'][1]:+.2f}]  FAR {100*x['a']['far']:.1f} vs {100*x['b']['far']:.1f} [{100*x['far_ci'][0]:+.1f}, {100*x['far_ci'][1]:+.1f}]")
    print(json.dumps(by_label, indent=1))


if __name__ == "__main__":
    main()
