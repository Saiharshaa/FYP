"""Do verifiers recognise the benchmark? Counts reference replies that name it (exploratory; logged replies only).

The prompt gives the problem text and no task number, so a reply that says "this is HumanEval/163" is recalling the
benchmark. A reply that does not say so may still be recalling it: the count is a lower bound. The second table repeats
the main comparison without every problem that the verifier named with any seed. No reply text is written to the report.

    python -m verifier.analysis.recall_scan --out reports/error-model
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from verifier.analysis import error_model as em
from verifier.analysis.strict_compare import _paired, rates

NAME = re.compile(r"human\s*-?eval|mbpp|evalplus|leetcode|livecodebench", re.I)
RUNS = {"Qwen 7B, held-out": "gen-heldout-mac-x7b", "Qwen 7B, MBPP+": "gen-mbpp100-mac-x7b", "Qwen 7B, LiveCodeBench": "gen-lcb50-mac-x7b",
        "DeepSeek, held-out": "gen-heldout-mac-xds", "Claude Haiku, held-out": "gen-heldout-claude-haiku", "Claude Sonnet, held-out": "gen-heldout-claude-sonnet",
        "Claude Opus, held-out": "gen-heldout-claude", "Claude Opus, MBPP+": "gen-mbpp100-claude", "Claude Opus, LiveCodeBench": "gen-lcb50-claude"}


def scan(path: Path, strategy: str = "diffref-v2") -> dict:
    n, hits = 0, []
    for line in path.open():
        r = json.loads(line)
        if r["strategy"] != strategy:
            continue
        n += 1
        if NAME.search(r["response"]):
            hits.append(r["problem_id"])
    return {"replies": n, "name_the_benchmark": len(hits), "problems": sorted(set(hits))}


def without_named(results, name: str, named: list[str]) -> dict:
    """Reading and the reference on the problems that no reply named (all seeds pooled)."""
    rows = em.load(results, *em.RUNS[name])
    per = {}
    for p, rs in rows.items():
        if p not in named:
            c = {}
            for r in rs:
                k = (r["strategy"], r["ok"], r["acc"])
                c[k] = c.get(k, 0) + 1
            per[p] = [c]
    total = em.add(x[0] for x in per.values())
    return {"problems": len(per), "rates": {s: rates(total, s) for s in (em.READING, em.REFERENCE)}, "reference_minus_reading": _paired(per, em.REFERENCE, em.READING)}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.recall_scan")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/error-model")
    a = ap.parse_args(argv)
    rep = {n: scan(Path(a.results) / g / "log.jsonl") for n, g in RUNS.items()}
    md = "# Reference replies that name the benchmark (exploratory)\n\nThe prompt never names it.\n\n| Verifier, problems | replies | name the benchmark | problems |\n|---|---|---|---|\n" + "".join(
        f"| {n} | {d['replies']} | {d['name_the_benchmark']} | {len(d['problems'])} |\n" for n, d in rep.items())
    for n, d in rep.items():
        if d["problems"] and n in em.RUNS:
            d["without_named_problems"] = without_named(a.results, n, d["problems"])
    md += "\n| Without the named problems | problems left | MCC reading | MCC reference | difference |\n|---|---|---|---|---|\n"
    for n, d in rep.items():
        if x := d.get("without_named_problems"):
            m = x["reference_minus_reading"]["mcc"]
            md += f"| {n} | {x['problems']} | {x['rates'][em.READING]['mcc']:.3f} | {x['rates'][em.REFERENCE]['mcc']:.3f} | {m[0]:+.3f} [{m[1]:+.3f}, {m[2]:+.3f}] |\n"
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "recall_scan.json").write_text(json.dumps(rep, indent=2)); (out / "recall_scan.md").write_text(md)
    print(md)


if __name__ == "__main__":
    main()
