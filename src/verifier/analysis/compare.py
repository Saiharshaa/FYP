"""Paired comparison of two strategies in one verification run.

    python -m verifier.analysis.compare --run-id verify-heldout-mac-x7b \
        --a diffref-v2 --b direct-swapped --seed 0

Both strategies are scored on the same candidates (one seed each); the 95% CI
of the metric difference (a - b) comes from a paired bootstrap over problems:
each resample draws whole problems and recomputes both metrics on them.
No verdict counts as reject, as in the reliability report.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

from verifier.analysis.metrics import Item, confusion, rates
from verifier.harness.runlog import RunLog
from verifier.harness.verify import load_corpus
from verifier.strategies import PARSERS

METRICS = ("mcc", "accuracy", "far", "frr")


def paired(items_a: list[Item], items_b: list[Item], n_boot: int = 2000, seed: int = 0,
           alpha: float = 0.05) -> dict:
    by_a, by_b = defaultdict(list), defaultdict(list)
    for it in items_a:
        by_a[it.problem_id].append(it)
    for it in items_b:
        by_b[it.problem_id].append(it)
    keys = sorted(by_a)
    if keys != sorted(by_b):
        raise ValueError("strategies cover different problems")
    ra, rb = rates(confusion(items_a)), rates(confusion(items_b))
    out = {m: {"a": ra[m], "b": rb[m],
               "diff": None if ra[m] is None or rb[m] is None else ra[m] - rb[m]} for m in METRICS}
    rng = random.Random(seed)
    diffs = defaultdict(list)
    for _ in range(n_boot):
        pick = [rng.choice(keys) for _ in keys]
        sa = rates(confusion([i for k in pick for i in by_a[k]]))
        sb = rates(confusion([i for k in pick for i in by_b[k]]))
        for m in METRICS:
            if sa[m] is not None and sb[m] is not None:
                diffs[m].append(sa[m] - sb[m])
    for m in METRICS:
        xs = sorted(diffs[m])
        out[m]["diff_ci95"] = ((xs[int(math.floor(alpha / 2 * (len(xs) - 1)))],
                                xs[int(math.ceil((1 - alpha / 2) * (len(xs) - 1)))]) if xs else None)
    out["n_problems"], out["n_items"] = len(keys), len(items_a)
    return out


def load_items(results: str, run_ids: str | list[str], strategy: str, seeds: int | list[int],
               parser: str = "v1", category: str | None = None) -> list[Item]:
    """Items for one strategy, pooled over runs (distinct corpora) and seeds.
    category: keep only candidates with that failure_category (e.g. "timeout")."""
    run_ids = [run_ids] if isinstance(run_ids, str) else list(run_ids)
    seeds = [seeds] if isinstance(seeds, int) else list(seeds)
    parse = PARSERS[parser]
    items: list[Item] = []
    for run_id in run_ids:
        vmeta = json.loads((Path(results) / run_id / "verify_meta.json").read_text())
        rows, _ = load_corpus(results, vmeta["corpus_run"])
        if category is not None:
            rows = [r for r in rows if r.get("failure_category") == category]
        recs = {(r.seed, r.problem_id, r.candidate_id): r for r in RunLog(run_id, results).records()
                if r.strategy == strategy and r.seed in seeds}
        for seed in seeds:
            missing = [r for r in rows if (seed, r["problem_id"], r["candidate_id"]) not in recs]
            if missing:
                raise ValueError(f"{run_id}: {strategy} seed {seed}: {len(missing)} candidates have no record")
            items += [Item(f"{vmeta['corpus_run']}:{r['problem_id']}", f"{r['candidate_id']}#s{seed}",
                           bool(r["correct"]),
                           parse(recs[(seed, r["problem_id"], r["candidate_id"])].response))
                      for r in rows]
    return items


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.compare")
    ap.add_argument("--run-id", nargs="+", required=True, help="one or more verification runs (pooled)")
    ap.add_argument("--a", required=True)
    ap.add_argument("--b", required=True)
    ap.add_argument("--seed", type=int, help="single seed (default 0)")
    ap.add_argument("--seeds", type=int, nargs="+", help="several seeds, pooled")
    ap.add_argument("--category", help="only candidates with this failure_category, e.g. timeout")
    ap.add_argument("--parser", choices=sorted(PARSERS), default="v1")
    ap.add_argument("--results", default="results")
    ap.add_argument("--n-boot", type=int, default=2000)
    ap.add_argument("--out", help="write the JSON result here")
    ap.add_argument("--run-id-b", nargs="+",
                    help="take --b from these runs instead (e.g. another verifier on the same corpus)")
    args = ap.parse_args(argv)
    seeds = args.seeds or [args.seed if args.seed is not None else 0]
    runs_b = args.run_id_b or args.run_id
    res = paired(load_items(args.results, args.run_id, args.a, seeds, args.parser, args.category),
                 load_items(args.results, runs_b, args.b, seeds, args.parser, args.category),
                 args.n_boot)
    res.update(run_id=args.run_id, a=args.a, b=args.b, seeds=seeds, category=args.category,
               parser=args.parser)
    if args.run_id_b:
        res["run_id_b"] = args.run_id_b
    text = json.dumps(res, indent=2)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
