"""Reading, reasoning, self-written tests and voting in OpenClaw against the same prompts in the harness (exploratory; the 7B on the 40 pilot problems).

Each strategy's text comes word for word from the harness. OpenClaw gives it to the 7B as a skill that the agent loads, or as the AGENTS.md of an agent of
its own (openclaw/run_strategies.py). Same candidates and seeds as in the harness, so the two are compared in pairs (95% bootstrap over problems). Voting is the
majority of three readings, in OpenClaw as in the harness. A turn without a verdict counts as a rejection, as everywhere.

    python -m verifier.analysis.openclaw_strategies --out reports/openclaw-strategies
"""
from __future__ import annotations

import argparse
import dataclasses
import json
from collections import defaultdict
from pathlib import Path

from verifier.analysis.compare import load_items, paired
from verifier.analysis.late_checks import slim

HARNESS, RUN = "verify-pilot-mac-x7b", "verify-pilot-mac-x7b-openclaw-{}"
#             the harness's strategy, its name in OpenClaw, seeds
STRATEGIES = {"reading": ("direct-swapped", "direct-swapped-openclaw-{}", [0, 1, 2]), "voting": ("direct-swapped", "direct-swapped-openclaw-{}", [0, 1, 2]),
              "reasoning": ("reason", "reason-openclaw-{}", [0]), "self-written tests": ("selftest-v2", "selftest-openclaw-{}", [0, 1, 2])}
WAYS = {"skill": "a skill that the agent loads", "agent": "an agent of its own"}


def vote(items: list) -> list:
    """One item per candidate: accepted if most of its readings accepted it."""
    by = defaultdict(list)
    for x in items:
        by[x.problem_id, x.candidate_id.split("#")[0]].append(x)
    return [dataclasses.replace(v[0], candidate_id=f"{c}#vote", verdict=sum(x.verdict is True for x in v) > len(v) / 2) for (_, c), v in by.items()]


def build(results: str = "results") -> dict:
    out = {}
    for way in WAYS:
        run = RUN.format(way)
        if not (Path(results) / run / "log.jsonl").exists():
            continue
        out[way] = {}
        for name, (harness, ours, seeds) in STRATEGIES.items():
            try:
                a = load_items(results, run, ours.format(way), seeds)
            except ValueError:  # not finished
                continue
            b = load_items(results, HARNESS, harness, seeds)
            silent = sum(x.verdict is None for x in a) / len(a)
            if name == "voting":
                a, b = vote(a), vote(b)
            out[way][name] = {**slim(paired(a, b)), "no verdict": silent, "seeds": seeds}
    return out


def markdown(d: dict) -> str:
    L = ["# The harness's strategies in OpenClaw (exploratory)", "", "Qwen2.5-Coder 7B, 40 pilot problems, 400 candidates. OpenClaw / harness, same candidates and seeds. The references have their own analysis (`../openclaw-skill`).", ""]
    for way, table in d.items():
        L += [f"## As {WAYS[way]}", "", "| strategy | seeds | no verdict | MCC | FAR | FRR | MCC difference [95% CI] |", "|---|---|---|---|---|---|---|"]
        L += [f"| {k} | {len(v['seeds'])} | {v['no verdict']:.1%} | " + " | ".join(f"{v[m]['reference']:.2f} / {v[m]['reading']:.2f}" for m in ("mcc", "far", "frr"))
              + f" | {v['mcc']['diff']:+.2f} [{v['mcc']['ci'][0]:.2f}, {v['mcc']['ci'][1]:.2f}] |" for k, v in table.items()] + [""]
    return "\n".join(L)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.openclaw_strategies")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/openclaw-strategies")
    a = ap.parse_args(argv)
    d, o = build(a.results), Path(a.out)
    o.mkdir(parents=True, exist_ok=True)
    (o / "openclaw_strategies.json").write_text(json.dumps(d, indent=1) + "\n")
    (o / "openclaw_strategies.md").write_text(markdown(d))
    print(markdown(d))


if __name__ == "__main__":
    main()
