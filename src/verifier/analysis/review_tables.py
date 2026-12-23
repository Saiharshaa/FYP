"""Extra tables asked for by the 2026-12-22 review of the report, from logged results only (no model calls).

    python -m verifier.analysis.review_tables --out reports/review-tables

confusion   verifier x corpus sets that plan_checks does not list (7B held-out, LiveCodeBench, Haiku-written code)
votes       strict majority over seeds 0-2 against the same strategy's single calls
haiku_code  incorrect code accepted, by who wrote it, separately for HumanEval+ held-out and LiveCodeBench (seed 0), and
            for the HumanEval+ part without the candidates each labelling rule calls contested
overlap     of Haiku's incorrect candidates, how many every one of the four verifier-strategy pairs accepted
three_seeds reference minus reading over seeds 0-2, paired bootstrap over problems
Exploratory: designed after the results were known.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from verifier.harness.runlog import RunLog
from verifier.harness.verify import load_corpus
from verifier.strategies import PARSERS

READ, REF = "direct-swapped", "diffref-v2"
KEEP = ("direct", READ, "reason", "selftest-v2", REF, "diffref-perf")
CONFUSION = {
    "Qwen 7B, held-out": "verify-heldout-mac-x7b",
    "Qwen 7B, LiveCodeBench": "verify-lcb50-mac-x7b",
    "Claude Opus, LiveCodeBench": "verify-lcb50-claude",
    "Qwen 7B, held-out, code by Haiku": "verify-heldout-haiku-gen-x7b",
    "Claude Opus, held-out, code by Haiku": "verify-heldout-haiku-gen-xopus",
    "Qwen 7B, LiveCodeBench, code by Haiku": "verify-lcb50-haiku-gen-x7b",
    "Claude Opus, LiveCodeBench, code by Haiku": "verify-lcb50-haiku-gen-xopus",
}
VOTES = {"Qwen 7B, pilot": "verify-pilot-mac-x7b", "Qwen 7B, held-out": "verify-heldout-mac-x7b", "Qwen 7B, MBPP+": "verify-mbpp100-mac-x7b",
         "Qwen 14B, pilot": "verify-pilot-mac-x14b", "DeepSeek, held-out": "verify-heldout-mac-xds"}
SOURCES = {"HumanEval+ held-out": ("heldout-mac-x7b", "heldout-claude", "heldout-haiku-gen-x7b", "heldout-haiku-gen-xopus"),
           "LiveCodeBench": ("lcb50-mac-x7b", "lcb50-claude", "lcb50-haiku-gen-x7b", "lcb50-haiku-gen-xopus")}
SEEDS3 = {"Qwen 7B, held-out": "verify-heldout-mac-x7b", "Qwen 7B, MBPP+": "verify-mbpp100-mac-x7b",
          "Claude Haiku, held-out": "verify-heldout-claude-haiku", "Claude Sonnet, held-out": "verify-heldout-claude-sonnet",
          "Claude Opus, held-out": "verify-heldout-claude", "Claude Opus, MBPP+": "verify-mbpp100-claude"}


def verdicts(results: str, run: str) -> dict[str, dict[tuple, tuple[bool, bool]]]:
    """strategy -> (problem, candidate, seed) -> (is correct, was accepted). Complete seeds only; no verdict = reject."""
    corpus = json.loads((Path(results) / run / "verify_meta.json").read_text())["corpus_run"]
    rows, _ = load_corpus(results, corpus)
    ok = {(r["problem_id"], r["candidate_id"]): bool(r["correct"]) for r in rows}
    out = defaultdict(dict)
    for r in RunLog(run, results).records():
        k = (r.problem_id, r.candidate_id)
        if r.strategy in KEEP and k in ok:
            out[r.strategy][(*k, r.seed)] = (ok[k], PARSERS["v1"](r.response) is True)
    for s, d in out.items():
        n = Counter(k[2] for k in d)
        out[s] = {k: v for k, v in d.items() if n[k[2]] == len(ok)}
    return {s: d for s, d in out.items() if d}


def counts(vs) -> dict:
    c = Counter(vs)
    tp, fn, fp, tn = c[True, True], c[True, False], c[False, True], c[False, False]
    den = ((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn)) ** .5
    return {"tp": tp, "fp": fp, "tn": tn, "fn": fn, "accuracy": (tp + tn) / sum(c.values()), "precision": tp / (tp + fp) if tp + fp else None,
            "recall": tp / (tp + fn) if tp + fn else None, "far": fp / (fp + tn) if fp + tn else None,
            "frr": fn / (tp + fn) if tp + fn else None, "mcc": (tp * tn - fp * fn) / den if den else 0.0}


def majority(d: dict) -> list[tuple[bool, bool]] | None:
    g = defaultdict(list)
    for (p, c, _), v in d.items():
        g[p, c].append(v)
    if any(len(v) != 3 for v in g.values()):
        return None
    return [(v[0][0], sum(a for _, a in v) >= 2) for v in g.values()]


def paired(a: dict, b: dict, n_boot: int = 2000) -> dict:
    """Reference minus reading: MCC, FAR and FRR, resampling whole problems."""
    keys = a.keys() & b.keys()
    probs = sorted({k[0] for k in keys})
    ix = {p: i for i, p in enumerate(probs)}

    def table(d):
        m = np.zeros((len(probs), 4))
        for k in keys:
            ok, acc = d[k]
            m[ix[k[0]], (0 if acc else 1) if ok else (2 if acc else 3)] += 1
        return m

    def stats(m):
        tp, fn, fp, tn = (m[..., i] for i in range(4))
        den = np.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
        return {"mcc": (tp * tn - fp * fn) / np.where(den == 0, 1, den), "far": fp / (fp + tn), "frr": fn / (tp + fn)}
    ta, tb = table(a), table(b)
    w = np.random.default_rng(0).multinomial(len(probs), [1 / len(probs)] * len(probs), n_boot)
    A, B, a0, b0 = stats(w @ ta), stats(w @ tb), stats(ta.sum(0)), stats(tb.sum(0))
    return {m: {"reference": float(a0[m]), "reading": float(b0[m]), "diff": float(a0[m] - b0[m]),
                "ci": [float(q) for q in np.quantile(A[m] - B[m], [.025, .975])]} for m in ("mcc", "far", "frr")}


def label_rules(report_dir: Path) -> dict[str, dict[tuple, str]]:
    """Labels of Haiku's HumanEval+ failures by first rater, majority of three, and Sonnet's confident labels only."""
    d = report_dir / "label-agreement"
    cases = json.loads((d / "cases.json").read_text())
    raters = [{x["case"]: x for x in json.loads((d / f"rater_{n}.json").read_text())} for n in "ab"]
    out = {"first rater": {}, "majority": {}, "strictest": {}}
    for c in cases:
        if c["group"] != "heldout-haiku-gen":
            continue
        k = (c["problem"], c["suite"], c["index"])
        a, b = (r[c["case"]] for r in raters)
        three = Counter([c["rater1"], a["label"], b["label"]]).most_common(1)[0]
        out["first rater"][k] = c["rater1"]
        out["majority"][k] = three[0] if three[1] >= 2 else "contested"
        out["strictest"][k] = "genuine" if b["label"] == "contested" and b["confidence"] != "clear" else b["label"]
    return out


def haiku_code(results: str, reports: Path) -> tuple[dict, dict]:
    rate = lambda d, keep=None: (lambda xs: {"accepted": sum(xs), "n": len(xs)})([v[1] for k, v in d.items() if k[2] == 0 and not v[0] and (keep is None or k[:2] in keep)])
    out, overlap = {}, {}
    rules = label_rules(reports)
    for src, (q7, qo, h7, ho) in SOURCES.items():
        V = {r: verdicts(results, "verify-" + r) for r in (q7, qo, h7, ho)}
        out[src] = {f"{name} {lab}": {"code by the 1.5B": rate(V[q][s]), "code by Haiku": rate(V[h][s])}
                    for name, q, h in (("Qwen 7B", q7, h7), ("Claude Opus", qo, ho)) for s, lab in ((READ, "reading"), (REF, "reference"))}
        if src.startswith("HumanEval"):
            rows, _ = load_corpus(results, "heldout-haiku-gen")
            for rule, lab in rules.items():
                keep = {(r["problem_id"], r["candidate_id"]) for r in rows if not r["correct"]
                        and lab[(r["problem_id"], r["failing_suite"], r["failing_index"])] != "contested"}
                for name, h in (("Qwen 7B", h7), ("Claude Opus", ho)):
                    for s, l in ((READ, "reading"), (REF, "reference")):
                        out[src][f"{name} {l}"][f"code by Haiku, uncontested ({rule})"] = rate(V[h][s], keep)
        four = [V[h7][READ], V[h7][REF], V[ho][READ], V[ho][REF]]
        ks = [k for k, v in four[0].items() if k[2] == 0 and not v[0]]
        hits = {k: sum(d[k][1] for d in four) for k in ks}
        overlap[src] = {"incorrect": len(ks), "accepted_by_all_four": sum(h == 4 for h in hits.values()), "accepted_by_none": sum(h == 0 for h in hits.values()),
                        "problems_all_four": sorted({k[0] for k, h in hits.items() if h == 4})}
    return out, overlap


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.review_tables")
    ap.add_argument("--results", default="results")
    ap.add_argument("--reports", default="reports")
    ap.add_argument("--out", default="reports/review-tables")
    a = ap.parse_args(argv)
    rep = {"status": "exploratory, post hoc", "confusion": {}, "votes": {}, "three_seeds": {}}
    for name, run in CONFUSION.items():
        rep["confusion"][name] = {s: {"seeds": len({k[2] for k in d}), **counts(d.values())} for s, d in verdicts(a.results, run).items()}
    for name, run in VOTES.items():
        for s, d in verdicts(a.results, run).items():
            if (m := majority(d)) is not None:
                rep["votes"].setdefault(name, {})[s] = {"single": counts(d.values()), "vote": counts(m)}
    rep["haiku_code"], rep["overlap"] = haiku_code(a.results, Path(a.reports))
    for name, run in SEEDS3.items():
        V = verdicts(a.results, run)
        rep["three_seeds"][name] = paired(V[REF], V[READ])
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "review_tables.json").write_text(json.dumps(rep, indent=1) + "\n")
    for k in ("overlap", "haiku_code", "three_seeds"):
        print(k, json.dumps(rep[k], indent=None)[:3000])


if __name__ == "__main__":
    main()
