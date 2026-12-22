"""Rater-free check of the labels (plan of 2026-12-22, second pass; exploratory).

    python -m verifier.analysis.auto_labels items  --first results/refprobe --out results/refprobe2     # further failing tests to probe
    python -m verifier.analysis.auto_labels report --dirs results/refprobe results/refprobe2 --out reports/reference-probe

A test is *supported* if at least half of the references written from the problem text alone are usable on it and more than half of
those give the benchmark's answer. An incorrect candidate is a *supported* failure if it fails at least one supported test, otherwise
*unsupported*. Slow programs (all raters agree on them) stay a group of their own. Rule "frontier" uses the Claude references; rule
"either" also accepts support from the 7B's, so it calls fewer candidates unsupported.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from verifier.analysis.label_sensitivity import TESTS, compare
from verifier.analysis.reference_probe import FULL, REFS, _first_labels
from verifier.harness.runlog import RunLog
from verifier.harness.verify import load_corpus
from verifier.strategies import PARSERS

CORPORA = {"heldout-mac-q15b": "HumanEval+ held-out, 1.5B", "mbpp100-mac-q15b": "MBPP+, 1.5B", "heldout-haiku-gen": "HumanEval+ held-out, Haiku"}
FAMILY = {"frontier": lambda m: m.startswith("claude"), "7B": lambda m: m.startswith("qwen")}
FURTHER = 20


def support(dirs: list[str]) -> dict[str, dict[str, bool]]:
    """"Mbpp/3 plus#4" -> {"frontier": supported?, "7B": supported?}"""
    by = defaultdict(list)
    for d in dirs:
        for line in Path(d, REFS).open():
            r = json.loads(line)
            by[r["case"]].append(r)
    usable = lambda r: r["match"] or (r["output"] is not None and not r["output"].startswith("raised "))
    out = {}
    for case, rs in by.items():
        out[case] = {}
        for f, is_f in FAMILY.items():
            xs = [r for r in rs if is_f(r["model"])]
            us = [r for r in xs if usable(r)]
            out[case][f] = bool(us) and 2 * len(us) >= len(xs) and 2 * sum(r["match"] for r in us) > len(us)
    return out


def solutions(folder: str) -> list[dict]:
    out = []
    for line in Path(folder, FULL).open():
        r = json.loads(line)
        r["candidates"] = [c for c in r["candidates"] if c[0] in CORPORA]
        if r["candidates"]:
            out.append(r)
    return out


def items(first: str, out: str) -> None:
    sup, old = support([first]), json.loads(Path(first, "items.json").read_text())
    cases = {}
    for r in solutions(first):
        keys = [f"{r['problem']} {t}" for t in r["failing"]]
        if any(sup.get(k, {}).get("frontier") for k in keys):
            continue
        for k in keys[:FURTHER]:
            if k not in sup:
                suite, i = k.split(" ")[1].split("#")
                cases[k] = {"dataset": "mbpp" if k.startswith("Mbpp") else "humaneval", "problem": r["problem"], "suite": suite, "index": int(i)}
    o = Path(out); o.mkdir(parents=True, exist_ok=True)
    refs = {p: old["refs"][p] for p in {c["problem"] for c in cases.values()}}
    (o / "items.json").write_text(json.dumps({"cases": cases, "refs": refs, "solutions": []}))
    print(f"{len(cases)} further tests on {len(refs)} problems, {sum(len(refs[c['problem']]) for c in cases.values())} runs")


def candidate_labels(first: str, sup: dict, rule: str) -> dict[tuple, str]:
    """(corpus, problem, candidate) -> supported / unsupported / slow, for every reviewed candidate."""
    rater, out = _first_labels(), {}
    ok = lambda k: sup.get(k, {}).get("frontier", False) or (rule == "either" and sup.get(k, {}).get("7B", False))
    for r in solutions(first):
        good = any(ok(f"{r['problem']} {t}") for t in r["failing"])
        for corpus, cid, suite, i in r["candidates"]:
            slow = rater.get(f"{r['problem']} {suite}#{i}") == "slow"
            out[corpus, r["problem"], cid] = "slow" if slow else "supported" if good else "unsupported"
    return out


def load(results, runs, strat, seeds, labels):
    out = {}
    for run in runs:
        c = json.loads((Path(results) / run / "verify_meta.json").read_text())["corpus_run"]
        rows, _ = load_corpus(results, c)
        lab = {(r["problem_id"], r["candidate_id"]): "correct" if r["correct"] else labels.get((c, r["problem_id"], r["candidate_id"]), "obvious") for r in rows}
        for rec in RunLog(run, results).records():
            k = (rec.problem_id, rec.candidate_id)
            if rec.strategy == strat and rec.seed in seeds and k in lab:
                out[(c, *k, rec.seed)] = (lab[k], PARSERS["v1"](rec.response) is True)
    return out


def report(dirs: list[str], out: str, results: str = "results") -> dict:
    sup, rater = support(dirs), _first_labels()
    rep = {"tests_probed": len(sup), "rules": {}}
    for rule in ("frontier", "either"):
        lab = candidate_labels(dirs[0], sup, rule)
        share, cross = {}, defaultdict(Counter)
        for c, name in CORPORA.items():
            n = Counter(v for k, v in lab.items() if k[0] == c)
            share[name] = {**n, "problems_with_unsupported": len({k[1] for k, v in lab.items() if k[0] == c and v == "unsupported"})}
        for r in solutions(dirs[0]):
            for corpus, cid, suite, i in r["candidates"]:
                cross[rater[f"{r['problem']} {suite}#{i}"]][lab[corpus, r["problem"], cid]] += 1
        res = {}
        for name in ("H1/H2 7B held-out s0", "7B MBPP+ s0", "F1 Opus held-out s0", "S1 Haiku held-out s0", "S2 Sonnet held-out s0", "Opus MBPP+ s0"):
            ra, sa, rb, sb, seeds = TESTS[name]
            A, B = load(results, ra, sa, seeds, lab), load(results, rb, sb, seeds, lab)
            acc = Counter(l for l, a in B.values() if a and l != "correct")
            res[name] = {**compare(A, B, ("unsupported",)), "reading_accepts": dict(acc)}
        hk = {}
        for who, run in (("7B", "verify-heldout-haiku-gen-x7b"), ("Opus", "verify-heldout-haiku-gen-xopus")):
            for s, sl in (("direct-swapped", "reading"), ("diffref-v2", "reference")):
                t = defaultdict(lambda: [0, 0])
                for l, a in load(results, [run], s, [0], lab).values():
                    if l != "correct":
                        t[l][0] += a; t[l][1] += 1
                hk[f"{who} {sl}"] = dict(t)
        rep["rules"][rule] = {"share": share, "first_rater_vs_rule": {k: dict(v) for k, v in cross.items()}, "main_results": res, "haiku_code_accepted": hk}
    o = Path(out); o.mkdir(parents=True, exist_ok=True)
    (o / "auto_labels.json").write_text(json.dumps(rep, indent=1))
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.auto_labels")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("items"); a.add_argument("--first", default="results/refprobe"); a.add_argument("--out", default="results/refprobe2")
    b = sub.add_parser("report"); b.add_argument("--dirs", nargs="+", default=["results/refprobe", "results/refprobe2"]); b.add_argument("--out", default="reports/reference-probe")
    x = ap.parse_args(argv)
    if x.cmd == "items":
        items(x.first, x.out)
    else:
        print(json.dumps(report(x.dirs, x.out), indent=1))


if __name__ == "__main__":
    main()
