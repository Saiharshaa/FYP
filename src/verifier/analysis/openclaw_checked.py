"""The recommended rule with references written inside OpenClaw (plan in the notebook, 2026-12-31, 05:06, before the examples' results on them; exploratory)

Rule, as in `checked_reference`: reject a candidate that fails a printed example, then compare it with the 7B's reference, but only if that reference can be used
and passes the examples itself. 123 held-out problems.

    1. the rule with OpenClaw's references minus the examples alone, in MCC (main question)
    2. the rule with OpenClaw's references minus the rule with the harness's references (seeds 0 to 2)
    3. how many right and wrong references pass the examples

    python -m verifier.analysis.openclaw_checked --out reports/openclaw-skill        -> checked.json, checked.md
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from verifier.analysis.checked_reference import SEEDS, pooled
from verifier.analysis.open_models import HE
from verifier.analysis.openclaw_skill import AGENT, GEN3, GEN4, LAST3, OWN3, RUN3, RUN4, SKILL
from verifier.analysis.statement_examples import passed, versus

CANDIDATES, HARNESS = "heldout-mac-q15b", "the harness"
# name -> one part of `checked_reference.pooled`
WAYS = {HARNESS: SEEDS[HE][0],
        "the skill, third version": (GEN3, RUN3, SKILL, LAST3, "refs-team-he", "x7b-s{}"),
        "an agent of its own": (GEN4, RUN4, AGENT, OWN3, "refs-agent-he", "x7b-s{}")}


def build(results: str = "results") -> dict:
    ok = passed(results, [CANDIDATES])
    there = lambda w: (Path(results) / w[1] / "log.jsonl").exists() and (Path(results) / f"gen-examples-{w[4]}" / "exec_records.jsonl").exists()
    got = {name: pooled(results, ok, [w]) for name, w in WAYS.items() if there(w)}
    return {name: d | ({} if name == HARNESS else {"checked minus the harness's": versus(items, got[HARNESS][1])}) for name, (d, items) in got.items()}


def markdown(d: dict) -> str:
    q = lambda x: f"{x['far']:.0%} / {x['frr']:.0%} / {x['mcc']:.2f}"
    c = lambda x: f"{x['diff']:+.2f} [{x['ci'][0]:+.2f}, {x['ci'][1]:+.2f}]"
    n = lambda x: f"{x['pass the examples']} of {x['all']}"
    L = ["# The recommended rule with references written inside OpenClaw", "", "The 7B, 123 held-out problems, exploratory, planned before any number. Cells: incorrect code accepted / correct code rejected / MCC.", "",
         "| references from | seeds | right ones that pass the examples | wrong ones that pass | examples alone | reference alone | checked reference | checked minus examples, MCC [95% CI] | minus the harness's checked reference |", "|---|---|---|---|---|---|---|---|---|"]
    L += [f"| {name} | {x['seeds'][0]}-{x['seeds'][-1]} | {n(x['references']['right'])} | {n(x['references']['wrong'])} | {q(x['rates']['examples'])} | {q(x['rates']['reference'])} | {q(x['rates']['checked'])} | {c(x['checked minus examples'])} | "
          + (c(y) if (y := x.get("checked minus the harness's")) else "-") + " |" for name, x in d.items()]
    return "\n".join(L) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.openclaw_checked")
    ap.add_argument("--results", default="results"); ap.add_argument("--out", default="reports/openclaw-skill")
    a = ap.parse_args(argv)
    d, out = build(a.results), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "checked.json").write_text(json.dumps(d, indent=1))
    (out / "checked.md").write_text(text := markdown(d))
    print(text)


if __name__ == "__main__":
    main()
