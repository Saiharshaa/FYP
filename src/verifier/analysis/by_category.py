"""RQ3 + cost: reliability by failure category, pooled over several runs.

    python -m verifier.analysis.by_category --runs verify-pilot-mac-x7b verify-heldout-mac-x7b \
        --out reports/humaneval163-x7b

For each strategy present in every run (same verifier model), pools every
complete seed's single calls over the runs' corpora (distinct problems) and
reports, per failure category of the incorrect candidates (wrong_output, error,
timeout, slow), the false-accept rate with a 95% bootstrap CI over problems,
plus the overall FAR / FRR / MCC and the mean cost per candidate (output tokens
and latency; for execution strategies the shared artefact's cost is already
amortised per candidate in the log). Parser v1; no verdict = reject.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

from verifier.analysis.metrics import confusion, rates, Item
from verifier.harness.runlog import RunLog
from verifier.harness.verify import load_corpus
from verifier.strategies import PARSERS

CATEGORIES = ("wrong_output", "error", "timeout", "slow")


def _ci(groups: dict[str, list], stat, n_boot: int = 2000, seed: int = 0):
    keys = sorted(groups)
    rng = random.Random(seed)
    vals = []
    for _ in range(n_boot):
        pick = [x for _ in keys for x in groups[rng.choice(keys)]]
        v = stat(pick)
        if v is not None:
            vals.append(v)
    if not vals:
        return None
    vals.sort()
    return (vals[int(math.floor(0.025 * (len(vals) - 1)))], vals[int(math.ceil(0.975 * (len(vals) - 1)))])


def collect(results: str, runs: list[str], parser: str = "v1"):
    parse = PARSERS[parser]
    per_strategy: dict[str, list[dict]] = defaultdict(list)
    models, present = set(), None
    for run in runs:
        vmeta = json.loads((Path(results) / run / "verify_meta.json").read_text())
        models.add(vmeta["verifier_model"])
        rows, _ = load_corpus(results, vmeta["corpus_run"])
        row_of = {(r["problem_id"], r["candidate_id"]): r for r in rows}
        by = defaultdict(lambda: defaultdict(dict))
        for rec in RunLog(run, results).records():
            if (rec.problem_id, rec.candidate_id) in row_of:
                by[rec.strategy][rec.seed][(rec.problem_id, rec.candidate_id)] = rec
        strategies = set()
        for strat, seeds in by.items():
            complete = [s for s, d in seeds.items() if row_of.keys() <= d.keys()]
            if not complete:
                continue
            strategies.add(strat)
            for s in complete:
                for k, rec in seeds[s].items():
                    r = row_of[k]
                    per_strategy[strat].append({
                        "problem": f"{vmeta['corpus_run']}:{k[0]}", "correct": bool(r["correct"]),
                        "category": r.get("failure_category"), "verdict": parse(rec.response),
                        "out_tok": rec.output_tokens, "latency": rec.latency_s})
        present = strategies if present is None else present & strategies
    if len(models) != 1:
        raise ValueError(f"runs use different verifiers: {sorted(models)}")
    return {s: v for s, v in per_strategy.items() if s in (present or set())}, models.pop()


def summarise(items: list[dict], n_boot: int) -> dict:
    groups = defaultdict(list)
    for it in items:
        groups[it["problem"]].append(it)
    as_items = lambda xs: [Item(x["problem"], "", x["correct"], x["verdict"]) for x in xs]
    overall = rates(confusion(as_items(items)))
    out = {"n_calls": len(items), "n_problems": len(groups),
           "far": overall["far"], "frr": overall["frr"], "mcc": overall["mcc"],
           "mcc_ci95": _ci(groups, lambda xs: rates(confusion(as_items(xs)))["mcc"], n_boot),
           "mean_out_tokens": sum(x["out_tok"] for x in items) / len(items),
           "mean_latency_s": sum(x["latency"] for x in items) / len(items), "categories": {}}
    for cat in CATEGORIES:
        inc = [x for x in items if not x["correct"] and x["category"] == cat]
        if not inc:
            continue
        g = defaultdict(list)
        for x in inc:
            g[x["problem"]].append(x)
        far = lambda xs: (sum(x["verdict"] is True for x in xs) / len(xs)) if xs else None
        out["categories"][cat] = {"n": len(inc), "accepted": sum(x["verdict"] is True for x in inc),
                                  "far": far(inc), "far_ci95": _ci(g, far, n_boot)}
    return out


def to_markdown(rep: dict) -> str:
    pct = lambda x: "–" if x is None else f"{100 * x:.0f}%"
    ci = lambda c, f: "" if not c else f" [{f(c[0])}, {f(c[1])}]"
    L = [f"# Reliability by failure category: {', '.join(rep['runs'])}", "",
         f"Verifier `{rep['verifier_model']}`; single calls pooled over complete seeds and runs; "
         "FAR = share of incorrect candidates accepted; 95% CIs: bootstrap over problems.", "",
         "| Strategy | MCC | FAR | FRR | " + " | ".join(f"FAR: {c}" for c in CATEGORIES) +
         " | Out tokens / cand. | Latency / cand. |",
         "|---|---|---|---|" + "---|" * len(CATEGORIES) + "---|---|"]
    for s, r in rep["strategies"].items():
        cats = []
        for c in CATEGORIES:
            x = r["categories"].get(c)
            cats.append("–" if not x else f"{pct(x['far'])} ({x['accepted']}/{x['n']}){ci(x['far_ci95'], pct)}")
        L.append(f"| {s} | {r['mcc']:.2f}{ci(r['mcc_ci95'], lambda v: f'{v:.2f}')} | {pct(r['far'])} | "
                 f"{pct(r['frr'])} | " + " | ".join(cats) +
                 f" | {r['mean_out_tokens']:.0f} | {r['mean_latency_s']:.1f} s |")
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.by_category")
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--results", default="results")
    ap.add_argument("--parser", choices=sorted(PARSERS), default="v1")
    ap.add_argument("--n-boot", type=int, default=2000)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    per, model = collect(args.results, args.runs, args.parser)
    rep = {"runs": args.runs, "verifier_model": model, "parser": args.parser,
           "strategies": {s: summarise(v, args.n_boot) for s, v in sorted(per.items())}}
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "by_category.json").write_text(json.dumps(rep, indent=2))
    (out / "by_category.md").write_text(to_markdown(rep))
    print(to_markdown(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
