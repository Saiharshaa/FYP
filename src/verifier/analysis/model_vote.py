"""A vote across different models (exploratory, planned on 2026-12-31 before any number; logged verdicts only)

The project plan names "majority vote across independent verifiers". The registered runs let one model vote with itself over three seeds. Here three models
vote, and a candidate is accepted if at least two of them accept it. No verdict counts as a reject.

    python -m verifier.analysis.model_vote --out reports/model-vote

Main question: do the references of the three open models together have a higher MCC than those of the 7B alone (seed 0, 95% bootstrap over problems)?
The best member is the one with the highest MCC on the same problems, which favours the member.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from verifier.analysis.checked_reference import CANDIDATES, WHERE, checked, seeds_of
from verifier.analysis.compare import load_items
from verifier.analysis.metrics import Item
from verifier.analysis.open_models import HE, MB, PLAIN, REF, RUNS, SWAPPED
from verifier.analysis.statement_examples import PAIRS, alone, passed, rates, versus

OPEN, CLAUDE = ("7B", "14B", "DeepSeek"), ("Claude Haiku", "Claude Sonnet", "Claude Opus")
GROUPS = {("open models", HE): OPEN, ("open models", MB): OPEN, ("Claude models", HE): CLAUDE}
WAYS = {"reading, INCORRECT first": SWAPPED, "reading, CORRECT first": PLAIN, "reference": REF}


def vote(members: list[list[Item]]) -> list[Item]:
    """The strict majority of several verifiers on the same candidates."""
    keyed = [{(i.problem_id, i.candidate_id.split("#s")[0]): i for i in m} for m in members]
    if any(k.keys() != keyed[0].keys() for k in keyed):
        raise ValueError("the verifiers judged different candidates")
    return [Item(p, c, i.correct, 2 * sum(k[p, c].verdict is True for k in keyed) > len(keyed)) for (p, c), i in keyed[0].items()]


def runs_of(model: str, benchmark: str) -> list[str]:
    return PAIRS[model, benchmark]


def good_references(results: str, runs: list[str], benchmark: str) -> dict[str, bool]:
    """problem -> does the reference of seed 0 pass the examples in the statement (absent: there is no example)?"""
    tags = {f"{r.replace('verify-', 'gen-')}-s0" for r in runs}
    return {p: next(x for c, x in m.items() if c in tags) for p, m in passed(results, WHERE[benchmark]).items() if any(c in tags for c in m)}


def build(results: str = "results") -> dict:
    out = {}
    for (group, b), models in GROUPS.items():
        ok, runs = passed(results, CANDIDATES[b]), {m: runs_of(m, b) for m in models}
        get = lambda m, s, k=0: load_items(results, runs[m], s, k)
        ways = {}
        for way, s in WAYS.items():
            if way == "reading, CORRECT first" and group == "Claude models":
                continue  # Claude was asked in one order only
            ways[way] = {m: get(m, s) for m in models}
        ways["checked reference"] = {m: checked(ways["reference"][m], ok, good_references(results, runs[m], b)) for m in models}
        E = alone(ways["reference"][models[0]], ok)
        d = {"models": list(models), "examples": rates(E), "ways": {}}
        for way, members in ways.items():
            v, r = vote(list(members.values())), {m: rates(x) for m, x in members.items()}
            best = max(models, key=lambda m: r[m]["mcc"])
            d["ways"][way] = {"members": r, "vote": rates(v), "best member": best, "vote minus best member": versus(v, members[best]), "vote minus examples": versus(v, E),
                              **{f"vote minus {m}": versus(v, members[m]) for m in models}}
        if group == "open models":  # the same model three times
            mine = vote([load_items(results, r, REF, k) for k, r in enumerate(seeds_of(results, "7B", b, runs["7B"]))])
            d["7B, vote over three seeds"] = {"reference": rates(mine), "three models minus three seeds": versus(vote(list(ways["reference"].values())), mine)}
        out[f"{group}, {b}"] = d
    return out


def markdown(d: dict) -> str:
    q = lambda x: f"{x['far']:.0%} / {x['frr']:.0%} / {x['mcc']:.2f}"
    c = lambda x: f"{x['diff']:+.2f} [{x['ci'][0]:+.2f}, {x['ci'][1]:+.2f}]"
    L = ["# A vote across different models (exploratory)", "", "Cells: incorrect code accepted / correct code rejected / MCC. Seed 0. Differences in MCC with 95% intervals over problems. The best member is picked on the same problems, which favours it."]
    for name, g in d.items():
        L += ["", f"## {name}", "", f"The examples alone: {q(g['examples'])}.", "", "| way of checking | " + " | ".join(g["models"]) + f" | vote | minus {g['models'][0]} | minus the best member | minus the examples |", "|---" * (len(g["models"]) + 5) + "|"]
        for way, x in g["ways"].items():
            L.append(f"| {way} | " + " | ".join(q(x["members"][m]) for m in g["models"]) + f" | {q(x['vote'])} | {c(x['vote minus ' + g['models'][0]])} | {c(x['vote minus best member'])} ({x['best member']}) | {c(x['vote minus examples'])} |")
        if s := g.get("7B, vote over three seeds"):
            L += ["", f"The 7B's own references, voting over three seeds: {q(s['reference'])}. Three models minus three seeds: {c(s['three models minus three seeds'])}."]
    return "\n".join(L) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.model_vote")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/model-vote")
    a = ap.parse_args(argv)
    d = build(a.results)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "model_vote.json").write_text(json.dumps(d, indent=1))
    (out / "model_vote.md").write_text(markdown(d))
    print(markdown(d))


if __name__ == "__main__":
    main()
