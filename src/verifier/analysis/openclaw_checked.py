"""The recommended rule with references written inside OpenClaw (plan in the notebook, 2026-12-31, 05:06, before the examples' results on them; exploratory)

Rule, as in `checked_reference`: reject a candidate that fails a printed example, then compare it with the 7B's reference, but only if that reference can be used
and passes the examples itself. 123 held-out problems.

    1. the rule with OpenClaw's references minus the examples alone, in MCC (main question)
    2. the rule with OpenClaw's references minus the rule with the harness's references (seeds 0 to 2)
    3. how many right and wrong references pass the examples

    python -m verifier.analysis.openclaw_checked prepare refs-oc1-he        -> results/refs-oc1-he/ and results/gen-examples-refs-oc1-he/
    scripts/chains/examples_chain.sh push | fetch refs-oc1-he               CI only, no model calls
    python -m verifier.analysis.openclaw_checked score --out reports/openclaw-skill        -> checked.json, checked.md
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from verifier.analysis.checked_reference import SEEDS, pooled
from verifier.analysis.open_models import HE
from verifier.analysis.openclaw_skill import AGENT, GEN, GEN2, GEN3, GEN4, LAST3, NEW3, OWN3, RUN, RUN2, RUN3, RUN4, S3, SKILL, lines
from verifier.analysis.statement_examples import passed, versus

CANDIDATES, HARNESS = "heldout-mac-q15b", "the harness"
# name -> one part of `checked_reference.pooled`
WAYS = {HARNESS: SEEDS[HE][0],
        "the skill, first version": (GEN, RUN, SKILL, S3, "refs-oc1-he", "x7b-s{}"),
        "the skill, second version": (GEN2, RUN2, SKILL, NEW3, "refs-oc2-he", "x7b-s{}"),
        "the skill, third version": (GEN3, RUN3, SKILL, LAST3, "refs-team-he", "x7b-s{}"),
        "the agent of its own": (GEN4, RUN4, AGENT, OWN3, "refs-agent-he", "x7b-s{}")}


def prepare(results: str, name: str) -> int:
    """The references of one package as programs of their own, and the examples for them. The third version's were prepared with the two agents (`harness/team.py`)."""
    from verifier.analysis.recall_similarity import official
    from verifier.harness.team import examples_for
    from verifier.strategies.exec_based import extract_code
    (gen, _, strategy, seeds, _, tag), = [w for w in WAYS.values() if w[4] == name]
    entry = {p: v[1] for p, v in official().items()}
    rows = [{"problem_id": r["problem_id"], "candidate_id": tag.format(r["seed"]), "solution": f"{extract_code(r['response'])}\n\n{entry[r['problem_id']]} = reference\n"}
            for r in lines(Path(results) / gen / "log.jsonl") if r["strategy"] == strategy and r["seed"] in seeds]
    (Path(results) / name).mkdir(parents=True, exist_ok=True)
    (Path(results) / name / "corpus.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    examples_for(Path(results), "he", name, {r["problem_id"] for r in rows})
    return len(rows)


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
    ap.add_argument("mode", choices=["prepare", "score"]); ap.add_argument("names", nargs="*")
    ap.add_argument("--results", default="results"); ap.add_argument("--out", default="reports/openclaw-skill")
    a = ap.parse_args(argv)
    if a.mode == "prepare":
        print({n: prepare(a.results, n) for n in a.names})
        return
    d, out = build(a.results), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "checked.json").write_text(json.dumps(d, indent=1))
    (out / "checked.md").write_text(text := markdown(d))
    print(text)


if __name__ == "__main__":
    main()
