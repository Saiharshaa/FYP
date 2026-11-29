"""RQ4 selection experiment: how much of the achievable gain does a verifier capture?

    python -m verifier.analysis.selection --run-id verify-pilot-mac-x7b --out reports/pilot-mac-x7b

Each problem has k candidates. Three policies pick one candidate per problem:
  random    uniform over all k               -> expected success = share correct
  verifier  uniform over the candidates the verifier ACCEPTS; if it accepts
            none, uniform over all k (fallback) -> share correct among accepted
  oracle    a correct candidate if one exists -> 1 if any correct, else 0
Success rates are exact expectations (no sampling), averaged over problems.

  gain captured = (verifier - random) / (oracle - random)

i.e. 0 = no better than picking at random, 1 = as good as the oracle, < 0 = worse
than random. 95% CIs: bootstrap over problems (resampling whole problems),
like the reliability report. Verdicts are re-derived from the logged raw
responses with the chosen parser. For "single call" each complete seed is a
separate verifier run and the policies are averaged over seeds; "vote" uses the
strict-majority verdict over the complete seeds.
Writes selection.json + selection.md next to the log (and to --out).
"""
from __future__ import annotations

import argparse
import json
import math
import random
import shutil
import statistics
import sys
from collections import defaultdict
from pathlib import Path

from verifier.analysis.metrics import majority_vote
from verifier.harness.runlog import RunLog
from verifier.harness.verify import load_corpus
from verifier.strategies import PARSERS

Key = tuple[str, str]


def problem_outcome(correct: list[bool], accepted: list[bool]) -> dict:
    """Expected success of each policy on one problem (lists are per candidate)."""
    k = len(correct)
    rand = sum(correct) / k
    pool = [c for c, a in zip(correct, accepted) if a]
    ver = sum(pool) / len(pool) if pool else rand
    return {"random": rand, "verifier": ver, "oracle": float(any(correct)),
            "n_accepted": len(pool), "fallback": not pool}


def summarise(outcomes: list[dict]) -> dict:
    n = len(outcomes)
    r = sum(o["random"] for o in outcomes) / n
    v = sum(o["verifier"] for o in outcomes) / n
    o_ = sum(o["oracle"] for o in outcomes) / n
    return {"random": r, "verifier": v, "oracle": o_, "lift": v - r,
            "gain_captured": (v - r) / (o_ - r) if o_ > r else None,
            "fallback_rate": sum(o["fallback"] for o in outcomes) / n,
            "mean_accepted": sum(o["n_accepted"] for o in outcomes) / n}


def bootstrap(per_problem: dict[str, list[dict]], n_boot: int = 2000, seed: int = 0,
              alpha: float = 0.05) -> dict[str, tuple[float, float] | None]:
    """per_problem: problem -> list of outcomes (one per verifier run); resample problems."""
    keys = sorted(per_problem)
    rng = random.Random(seed)
    vals: dict[str, list[float]] = defaultdict(list)
    for _ in range(n_boot):
        sample = [o for _ in keys for o in per_problem[rng.choice(keys)]]
        s = summarise(sample)
        for m in ("verifier", "lift", "gain_captured"):
            if s[m] is not None:
                vals[m].append(s[m])
    ci = {}
    for m in ("verifier", "lift", "gain_captured"):
        xs = sorted(vals[m])
        ci[m] = (xs[int(math.floor(alpha / 2 * (len(xs) - 1)))],
                 xs[int(math.ceil((1 - alpha / 2) * (len(xs) - 1)))]) if xs else None
    return ci


def evaluate(rows: list[dict], verdict_sets: list[dict[Key, bool | None]],
             n_boot: int) -> dict:
    """verdict_sets: one {candidate key: verdict} per verifier run."""
    by_problem: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_problem[r["problem_id"]].append(r)
    per_problem: dict[str, list[dict]] = defaultdict(list)
    for verdicts in verdict_sets:
        for pid, cands in by_problem.items():
            per_problem[pid].append(problem_outcome(
                [bool(c["correct"]) for c in cands],
                [verdicts[(pid, c["candidate_id"])] is True for c in cands]))
    flat = [o for v in per_problem.values() for o in v]
    return {**summarise(flat), "ci95": bootstrap(per_problem, n_boot),
            "n_problems": len(by_problem), "n_runs": len(verdict_sets)}


def build_selection(results: str | Path, run_id: str, parser: str = "v1",
                    n_boot: int = 2000) -> dict:
    vdir = Path(results) / run_id
    vmeta = json.loads((vdir / "verify_meta.json").read_text())
    rows, _ = load_corpus(results, vmeta["corpus_run"])
    parse = PARSERS[parser]
    keys = {(r["problem_id"], r["candidate_id"]) for r in rows}
    by: dict[str, dict[int, dict[Key, object]]] = defaultdict(lambda: defaultdict(dict))
    for rec in RunLog(run_id, results).records():
        by[rec.strategy][rec.seed][(rec.problem_id, rec.candidate_id)] = rec
    out: dict = {"verify_run": run_id, "corpus_run": vmeta["corpus_run"],
                 "verifier_model": vmeta["verifier_model"], "parser": parser,
                 "strategies": {}}
    for strat, seeds in sorted(by.items()):
        complete = sorted(s for s, d in seeds.items() if keys <= d.keys())
        if not complete:
            continue
        verdicts = [{k: parse(seeds[s][k].response) for k in keys} for s in complete]
        entry = {"seeds": complete, "single_call": evaluate(rows, verdicts, n_boot)}
        if len(complete) >= 2:
            vote = {k: majority_vote([v[k] for v in verdicts]) for k in keys}
            entry["vote"] = evaluate(rows, [vote], n_boot)
        out["strategies"][strat] = entry
    first = next(iter(out["strategies"].values()), None)
    if first:
        s = first["single_call"]
        out["baselines"] = {"random": s["random"], "oracle": s["oracle"]}
    return out


def _pct(x) -> str:
    return "–" if x is None else f"{100 * x:.1f}%"


def _ci(c, pct=True) -> str:
    if not c:
        return ""
    f = (lambda x: f"{100 * x:.1f}%") if pct else (lambda x: f"{x:.2f}")
    return f" [{f(c[0])}, {f(c[1])}]"


def _pp_ci(c) -> str:
    return f" [{100 * c[0]:+.1f}, {100 * c[1]:+.1f}]" if c else ""


def to_markdown(rep: dict) -> str:
    b = rep.get("baselines", {})
    L = [f"# Selection experiment (RQ4): `{rep['verify_run']}`", "",
         f"Corpus `{rep['corpus_run']}`; verifier `{rep['verifier_model']}`; parser {rep['parser']}.", "",
         "One candidate is picked per problem. **random**: uniform over all candidates; "
         "**verifier**: uniform over accepted candidates (all, if none accepted); "
         "**oracle**: a correct one if any exists. Success = expected share of problems "
         "solved. **Gain captured** = (verifier − random) / (oracle − random): 0 = no "
         "better than random, 1 = oracle. 95% CIs: bootstrap over problems.", "",
         f"Baselines: random **{_pct(b.get('random'))}**, oracle **{_pct(b.get('oracle'))}**.", "",
         "| Strategy | runs | Verifier success | Lift over random | Gain captured | No candidate accepted | Mean accepted / problem |",
         "|---|---|---|---|---|---|---|"]
    for strat, e in rep["strategies"].items():
        for kind in ("single_call", "vote"):
            if kind not in e:
                continue
            s = e[kind]
            label = f"{strat} — {'single call, mean over seeds ' + str(e['seeds']) if kind == 'single_call' else 'majority vote'}"
            gc = s["gain_captured"]
            L.append(f"| {label} | {s['n_runs']} | {_pct(s['verifier'])}{_ci(s['ci95']['verifier'])} | "
                     f"{100 * s['lift']:+.1f} pp{_pp_ci(s['ci95']['lift'])} | "
                     f"{'–' if gc is None else f'{gc:.2f}'}{_ci(s['ci95']['gain_captured'], pct=False)} | "
                     f"{_pct(s['fallback_rate'])} | {s['mean_accepted']:.1f} |")
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.selection")
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--results", default="results")
    ap.add_argument("--parser", choices=sorted(PARSERS), default="v1")
    ap.add_argument("--out", help="also copy selection.json/selection.md here (tracked)")
    ap.add_argument("--n-boot", type=int, default=2000)
    args = ap.parse_args(argv)
    rep = build_selection(args.results, args.run_id, args.parser, args.n_boot)
    vdir = Path(args.results) / args.run_id
    suffix = "" if args.parser == "v1" else f"_{args.parser}"
    (vdir / f"selection{suffix}.json").write_text(json.dumps(rep, indent=2))
    (vdir / f"selection{suffix}.md").write_text(to_markdown(rep))
    if args.out:
        Path(args.out).mkdir(parents=True, exist_ok=True)
        for ext in ("json", "md"):
            shutil.copy(vdir / f"selection{suffix}.{ext}", Path(args.out) / f"selection{suffix}.{ext}")
    print(to_markdown(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
