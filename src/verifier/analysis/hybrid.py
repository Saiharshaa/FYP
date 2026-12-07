"""Exploratory hybrid verifiers built from existing verdicts (no new model calls).

    python -m verifier.analysis.hybrid --run-id verify-heldout-mac-x7b --out reports/heldout-mac-x7b

Combines, per candidate and seed, verdicts already logged for one verifier:
  and(diffref, selftest)       accept only if both accept
  diffref with fallback       diffref's verdict; if it gave no verdict, direct-swapped's
  vote(swapped, selftest, diffref)  strict majority of the three
Seeds: diffref-v2 and selftest-v2 use the same seed s; direct-swapped uses seed s
when logged, else seed 0. Designed after seeing results (2026-12-05): exploratory,
reported as such. Parser v1; no verdict = reject (except where the fallback applies).
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

from verifier.analysis.metrics import Item, majority_vote, score_with_ci
from verifier.analysis.selection import evaluate
from verifier.harness.runlog import RunLog
from verifier.harness.verify import load_corpus
from verifier.strategies import PARSERS

Key = tuple[str, str]


def load_verdicts(results: str, run_id: str, parser: str = "v1"):
    vmeta = json.loads((Path(results) / run_id / "verify_meta.json").read_text())
    rows, _ = load_corpus(results, vmeta["corpus_run"])
    keys = {(r["problem_id"], r["candidate_id"]) for r in rows}
    parse = PARSERS[parser]
    by: dict[str, dict[int, dict[Key, bool | None]]] = defaultdict(lambda: defaultdict(dict))
    for rec in RunLog(run_id, results).records():
        k = (rec.problem_id, rec.candidate_id)
        if k in keys:
            by[rec.strategy][rec.seed][k] = parse(rec.response)
    complete = {s: {seed: v for seed, v in d.items() if keys <= v.keys()} for s, d in by.items()}
    return rows, keys, complete, vmeta


HYBRIDS = {
    "and(diffref-v2, selftest-v2)": lambda d, t, w: (d is True and t is True),
    "diffref-v2, fallback to direct-swapped": lambda d, t, w: (w is True) if d is None else d,
    "vote(direct-swapped, selftest-v2, diffref-v2)": lambda d, t, w: majority_vote([w, t, d]),
}


def build(results: str, run_id: str, parser: str = "v1", n_boot: int = 2000) -> dict:
    rows, keys, v, vmeta = load_verdicts(results, run_id, parser)
    need = ("diffref-v2", "selftest-v2", "direct-swapped")
    missing = [s for s in need if not v.get(s)]
    if missing:
        raise ValueError(f"{run_id}: no complete seeds for {missing}")
    seeds = sorted(set(v["diffref-v2"]) & set(v["selftest-v2"]))
    out = {"verify_run": run_id, "corpus_run": vmeta["corpus_run"],
           "verifier_model": vmeta["verifier_model"], "parser": parser, "seeds": seeds,
           "swapped_seeds": sorted(v["direct-swapped"]), "hybrids": {}}
    for name, f in HYBRIDS.items():
        verdict_sets, items = [], []
        for s in seeds:
            w = v["direct-swapped"].get(s, v["direct-swapped"][min(v["direct-swapped"])])
            vs = {k: f(v["diffref-v2"][s][k], v["selftest-v2"][s][k], w[k]) for k in keys}
            verdict_sets.append(vs)
            items += [Item(r["problem_id"], r["candidate_id"], bool(r["correct"]),
                           vs[(r["problem_id"], r["candidate_id"])]) for r in rows]
        sc = score_with_ci(items, n_boot)
        sel = evaluate(rows, verdict_sets, n_boot)
        out["hybrids"][name] = {"mcc": sc["mcc"], "far": sc["far"], "frr": sc["frr"],
                                "ci95": sc["ci95"], "gain_captured": sel["gain_captured"],
                                "gain_ci95": sel["ci95"]["gain_captured"]}
    return out


def to_markdown(rep: dict) -> str:
    f2 = lambda c: "" if not c else f" [{c[0]:.2f}, {c[1]:.2f}]"
    L = [f"# Hybrid verifiers (exploratory): `{rep['verify_run']}`", "",
         f"Verifier `{rep['verifier_model']}`; seeds {rep['seeds']} (direct-swapped seeds "
         f"{rep['swapped_seeds']}); parser {rep['parser']}. Built from logged verdicts after "
         "seeing results: exploratory.", "",
         "| Hybrid | MCC [95% CI] | FAR | FRR | Gain captured |", "|---|---|---|---|---|"]
    for name, h in rep["hybrids"].items():
        L.append(f"| {name} | {h['mcc']:.3f}{f2(h['ci95']['mcc'])} | {100 * h['far']:.1f}% | "
                 f"{100 * h['frr']:.1f}% | {h['gain_captured']:.2f}{f2(h['gain_ci95'])} |")
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.hybrid")
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--results", default="results")
    ap.add_argument("--parser", choices=sorted(PARSERS), default="v1")
    ap.add_argument("--n-boot", type=int, default=2000)
    ap.add_argument("--out", help="also write hybrid.json/hybrid.md here")
    args = ap.parse_args(argv)
    rep = build(args.results, args.run_id, args.parser, args.n_boot)
    md = to_markdown(rep)
    if args.out:
        Path(args.out).mkdir(parents=True, exist_ok=True)
        (Path(args.out) / "hybrid.json").write_text(json.dumps(rep, indent=2))
        (Path(args.out) / "hybrid.md").write_text(md)
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
