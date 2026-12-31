"""What the second agent costs: output tokens per start for each way of checking (descriptive, written before a writer had answered in the long run).

A start costs the writer's answers up to the one that is accepted, or all of them, and with a checker the one reference that belongs to the start. The checker
gets the problem at the same time as the writer, so its reference is paid for even if no answer passes the printed examples. The rules are those of the
amended first step (team_as_it_stands).

    python -m verifier.analysis.team_cost he --out reports/team        -> he_cost.json, he_cost.md
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from verifier.analysis.team import NAMES
from verifier.analysis.team_as_it_stands import history
from verifier.harness.team import MODELS, REFERENCE, ROUNDS, SETS, WAYS, follow, jsonl, other, run_name

CHECKER = {"same model checks": lambda w: w, "other model checks": other}  # the other ways of checking need no model


def build(key: str, results: str = "results") -> dict:
    root, seeds, out = Path(results), SETS[key]["seeds"], {}
    reference = {(m, x["problem_id"], x["seed"]): x["output_tokens"] for m in MODELS for x in jsonl(root / SETS[key]["references"].format(m) / "log.jsonl") if x["strategy"] == REFERENCE}
    for w in MODELS:
        logs = [(r, root / run_name(w, key, r) / "log.jsonl") for r in range(ROUNDS)]  # no log if nobody was asked in a round
        answer = {(x["problem_id"], int(x["candidate_id"][1:]), r): x["output_tokens"] for r, f in logs if f.exists() for x in jsonl(f)}
        past = history(root, w, key)
        out[NAMES[w]] = {way: {"writer": float(np.mean([sum(answer[p, s, r] for r in range(follow(a, way)["answers"])) for (p, s), a in past.items()])),
                               "checker": float(np.mean([reference[CHECKER[way](w), p, seeds[s]] for p, s in past])) if way in CHECKER else 0.0} for way in WAYS if way != "perfect check"}
    both = {way: {part: float(np.mean([out[m][way][part] for m in out])) for part in ("writer", "checker")} for way in next(iter(out.values()))}
    return {"output tokens per start": {**out, "both writers": both}}


def markdown(d: dict) -> str:
    L = ["# What the second agent costs", "", "Output tokens per start: the writer's answers up to the accepted one, and the checker's reference.", "", "| who writes | what checks the answers | writer | checker | together |", "|---|---|---|---|---|"]
    L += [f"| {m} | {way} | {v['writer']:.0f} | {v['checker']:.0f} | {v['writer'] + v['checker']:.0f} |" for m, ways in d["output tokens per start"].items() for way, v in ways.items()]
    return "\n".join(L) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.team_cost")
    ap.add_argument("key", help="pilot or he"); ap.add_argument("--results", default="results"); ap.add_argument("--out", default="reports/team")
    a = ap.parse_args(argv)
    d, out = build(a.key, a.results), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{a.key}_cost.json").write_text(json.dumps(d, indent=1))
    (out / f"{a.key}_cost.md").write_text(text := markdown(d))
    print(text)


if __name__ == "__main__":
    main()
