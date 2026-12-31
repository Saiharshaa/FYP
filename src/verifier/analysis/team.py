"""Agents that write and agents that check in OpenClaw: is another model the better checker? (rounds and checks: verifier.harness.team)

Two models write, and both check both. Main number, as for W1 and W2 (shared_mistakes), on the first answers: of the wrong programs that pass the printed
examples, the share that the checked reference stops, same model minus other model. How well a model writes or checks cancels out. Every first answer meets
all saved references of each checker, not only that of its own start. This costs no model call and makes the number more exact.

O9 (held-out problems): same minus other < 0, by the 95% bootstrap interval over the problems.

What is the user handed at the end? A start ends with an answer that was accepted, or with none after three answers.
O10 (held-out problems): the share of starts that end with a wrong answer that was accepted is lower when the other model checks as well than with the
printed examples alone, averaged over the two writers. Everything else is descriptive.

Both were amended before a writer had answered: a program must pass the examples as it stands (team_as_it_stands). This module keeps them as first registered.

    python -m verifier.analysis.team he --out reports/team
    python -m verifier.analysis.team pilot                      # the rehearsal on the 40 pilot problems, not a test
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from verifier.analysis.metrics import Item
from verifier.analysis.shared_mistakes import COUNTS, balance, resample, span, summary, tally
from verifier.harness.team import CUT, MODELS, REFERENCE, ROUNDS, SETS, WAYS, follow, history, jsonl, judged, run_name, whole

NAMES = {"x7b": "7B", "xds": "DeepSeek"}
PAIRS = [("other model checks", "same model checks"), ("same model checks", "examples"), ("other model checks", "examples"), ("perfect check", "other model checks")]
# The first three add up to 100%. "right and accepted" was added after the run: "solved" asks only whether the last answer is right, as in the repair pipelines, and so
# leaves out that a second check throws right answers away.
ENDS = {"right and accepted": lambda e: e["accepted"] and e["right"], "wrong but accepted": lambda e: e["accepted"] and not e["right"], "none accepted": lambda e: not e["accepted"], "solved": lambda e: e["right"], "answers": lambda e: e["answers"]}


def first_answers(answers: dict[str, dict]) -> np.ndarray:
    """problems x writers x checkers x COUNTS: the first answer of every start with every saved reference of each checker (harness.team.judged)."""
    row = {p: n for n, p in enumerate(sorted({p for h in answers.values() for p, _ in h}))}
    x = np.zeros((len(row), len(answers), len(answers), len(COUNTS)))
    for i, h in enumerate(answers.values()):
        for (p, _), c in h.items():
            for j in range(len(answers)):
                for verdict in c["same" if i == j else "other"].values():
                    x[row[p], i, j] += tally(c["examples"], c["ok"], verdict is False)
    return x


WHY = ("the checker's reference is right", "stopped by a right reference", "stopped by a wrong one")


def why(root: Path, key: str, answers: dict[str, dict]) -> dict:
    """Exploratory: of the wrong first answers that pass the examples, how often is the checker's reference right, and which references stop them?
    A reference is right if it agrees with the official solution on its own inputs (the sandbox's `canonical_accepted`)."""
    right = {(m, x["problem_id"], x["seed"]): x["canonical_accepted"] is True for w in MODELS for m in MODELS for x in jsonl(root / f"gen-{run_name(w, key, 0)}-{m}" / "artefact_checks.jsonl") if x["strategy"] == REFERENCE}
    row = {p: n for n, p in enumerate(sorted({p for h in answers.values() for p, _ in h}))}
    x = np.zeros((len(row), len(MODELS), len(MODELS), 1 + len(WHY)))
    for i, w in enumerate(MODELS):
        for (p, _), c in answers[w].items():
            for j, m in enumerate(MODELS if c["examples"] and not c["ok"] else ()):
                for seed, verdict in c["same" if i == j else "other"].items():
                    ok = right[m, p, seed]
                    x[row[p], i, j] += (1, ok, ok and verdict is False, not ok and verdict is False)
    s, draws = x.sum(axis=0), resample(x)
    with np.errstate(divide="ignore", invalid="ignore"):
        return {what: balance(s[..., n] / s[..., 0], draws[..., n] / draws[..., 0]) for n, what in enumerate(WHY, 1)}


def mean(v: np.ndarray) -> dict:
    return {"value": float(v.mean()), "ci": span(resample(v) / len(v))}


def ends(h: dict[tuple[str, int], list[dict]]) -> dict[str, dict[str, np.ndarray]]:
    """way of checking -> outcome -> its share of the starts, per problem."""
    problems = sorted({p for p, _ in h})
    paths = {way: {k: follow(a, way) for k, a in h.items()} for way in WAYS}
    return {way: {name: np.array([np.mean([value(e) for (q, _), e in path.items() if q == p]) for p in problems], float) for name, value in ENDS.items()} for way, path in paths.items()}


def price(more: np.ndarray, fewer: np.ndarray) -> dict:
    """How many more runs end without an accepted answer for every wrong answer that is no longer accepted. A further check pays off only if a wrong answer costs
    more than that many runs without one. more, fewer: the two differences per problem (added after the run, exploratory)."""
    draws = resample(np.stack([more, -fewer], axis=1))
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = np.where(draws[:, 1] > 0, draws[:, 0] / draws[:, 1], np.inf)
    return {"value": float(more.sum() / -fewer.sum()) if fewer.sum() < 0 else None, "ci": [float(x) if np.isfinite(x) else None for x in np.quantile(ratio, [0.025, 0.975], method="nearest")]}


def build(key: str, results: str = "results", judged=judged, history=history) -> dict:
    """judged, history: how the saved checks are read. team_as_it_stands hands over its own, with the amended first step."""
    from verifier.analysis.statement_examples import rates, versus  # here, because it imports the register's module, which imports this one
    root = Path(results)
    runs = {w: history(root, w, key) for w in MODELS}
    if len({frozenset(h) for h in runs.values()}) != 1:
        raise ValueError("the writers have different starts")
    first = {w: judged(root, w, key, 0) for w in MODELS}
    d = {"first answers": summary([NAMES[w] for w in runs], first_answers(first)), "why": why(root, key, first), "references of each checker": len(SETS[key]["seeds"]), "writers": {}, "references": {}}
    per = {w: ends(h) for w, h in runs.items()}
    for w, h in runs.items():
        items = {way: [Item(p, f"s{s}", a[0]["ok"], bool(WAYS[way](a[0]))) for (p, s), a in h.items()] for way in ("examples", "same model checks", "other model checks")}
        d["writers"][NAMES[w]] = {"starts": len(h), "answers asked for": [sum(len(a) > r for a in h.values()) for r in range(ROUNDS)], "first answers right": mean(np.array([np.mean([a[0]["ok"] for (q, _), a in h.items() if q == p]) for p in sorted({p for p, _ in h})])),
                                  "ways": {way: {name: mean(v) for name, v in e.items()} for way, e in per[w].items()}, "first answers": {way: rates(x) for way, x in items.items()},
                                  "first answers, minus the examples": {way: versus(items[way], items["examples"]) for way in ("same model checks", "other model checks")}}
    for m in MODELS:  # how good the references are, from the first round, where every one is used
        refs = [x for x in jsonl(root / f"gen-{run_name(m, key, 0)}-{m}" / "artefact_checks.jsonl") if x["strategy"] == REFERENCE]
        cut = [x["response"] for x in jsonl(root / SETS[key]["references"].format(m) / "log.jsonl") if CUT in x["response"]]
        d["references"][NAMES[m]] = {"references": len(refs), "right": float(np.mean([x["canonical_accepted"] is True for x in refs])), "usable": float(np.mean([x["canonical_accepted"] is not None for x in refs])),
                                     "cut off": len(cut), "closed": sum(whole(x) != x for x in cut)}
    both = lambda way, name: np.mean([per[w][way][name] for w in runs], axis=0)
    d["both writers"] = {"ways": {way: {name: mean(both(way, name)) for name in ENDS} for way in WAYS}, "differences": {f"{a} minus {b}": {name: mean(both(a, name) - both(b, name)) for name in ("right and accepted", "wrong but accepted", "none accepted", "solved")} for a, b in PAIRS},
                         "runs without an answer per wrong answer avoided": {way: price(both(way, "none accepted") - both("examples", "none accepted"), both(way, "wrong but accepted") - both("examples", "wrong but accepted")) for way in ("same model checks", "other model checks")}}
    if key == "he":
        below = lambda x: "confirmed" if x["ci"][1] < 0 else "not confirmed"
        d["O9"], d["O10"] = below(d["first answers"]["contrasts"]["stopped"]["same minus other"]), below(d["both writers"]["differences"]["other model checks minus examples"]["wrong but accepted"])
    return d


def markdown(d: dict, key: str) -> str:
    p = lambda s: f"{100 * s['value']:.1f}% [{100 * s['ci'][0]:.1f}, {100 * s['ci'][1]:.1f}]"
    pts = lambda s: f"{100 * s['value']:+.1f} [{100 * s['ci'][0]:.1f}, {100 * s['ci'][1]:.1f}]"
    f, names = d["first answers"], d["first answers"]["models"]
    L = ["# Agents that write and agents that check in OpenClaw" + (f" (O9: {d['O9']}, O10: {d['O10']})" if "O9" in d else ""), "",
         f"{'Held-out HumanEval+' if key == 'he' else 'Pilot problems (a rehearsal, not a test)'}: {f['problems']} problems, at most {ROUNDS} answers per start. 95% bootstrap over problems.", "",
         "References: " + "; ".join(f"{m} {100 * v['right']:.0f}% of {v['references']} right, {100 * v['usable']:.0f}% usable, {v['cut off']} cut off by the limit and {v['closed']} of these closed" for m, v in d["references"].items()) + ".", "",
         "## First answers: wrong programs that pass the printed examples, share stopped by the checked reference", "", f"Every first answer meets all saved references of each checker ({d['references of each checker']} per problem).", "", "| writer | such programs, on problems | " + " | ".join(f"checked by {m}" for m in names) + " |", "|" + "---|" * (len(names) + 2)]
    L += [f"| {m} | {f['counts'][COUNTS[0]][i][0] // d['references of each checker']}, {f['problems with a wrong program that passes the examples'][i]} | " + " | ".join(f"{100 * v:.0f}%" for v in f["shares"]["stopped"][i]) + " |" for i, m in enumerate(names)]
    L += ["", "| | same model | other model | same minus other, points |", "|---|---|---|---|"] + [f"| {what} | {p(c['same model'])} | {p(c['other model'])} | {pts(c['same minus other'])} |" for what, c in f["contrasts"].items()]
    L += ["", "Why (exploratory): of the same wrong first answers,", "", "| | same model | other model | same minus other, points |", "|---|---|---|---|"] + [f"| {what} | {p(c['same model'])} | {p(c['other model'])} | {pts(c['same minus other'])} |" for what, c in d["why"].items()]
    table = lambda ways: ["| what checks the answers | right and accepted | wrong but accepted | none accepted | last answer right, accepted or not | answers per start |", "|---|---|---|---|---|---|"] + [f"| {way} | {p(v['right and accepted'])} | {p(v['wrong but accepted'])} | {p(v['none accepted'])} | {p(v['solved'])} | {v['answers']['value']:.2f} |" for way, v in ways.items()]
    L += ["", "## What the user is handed, both writers together", "", *table(d["both writers"]["ways"]), "", "| difference, points | right and accepted | wrong but accepted | none accepted | last answer right, accepted or not |", "|---|---|---|---|---|"]
    L += [f"| {k} | {pts(v['right and accepted'])} | {pts(v['wrong but accepted'])} | {pts(v['none accepted'])} | {pts(v['solved'])} |" for k, v in d["both writers"]["differences"].items()]
    say = lambda x: "none was avoided" if x["value"] is None else f"{x['value']:.1f} [{x['ci'][0]:.1f}, " + (f"{x['ci'][1]:.1f}]" if x["ci"][1] is not None else "no limit]")
    L += ["", "More runs without an accepted answer for every wrong answer that is no longer accepted, against the examples alone (exploratory): " + ", ".join(f"{way} {say(x)}" for way, x in d["both writers"]["runs without an answer per wrong answer avoided"].items()) + "."]
    for m, w in d["writers"].items():
        L += ["", f"## {m} writes", "", f"{w['starts']} starts. Answers asked for by round: {', '.join(map(str, w['answers asked for']))}. First answers that are right: {p(w['first answers right'])}.", "", *table(w["ways"]), "",
              "| the first answers only | incorrect accepted | correct rejected | MCC |", "|---|---|---|---|", *(f"| {way} | {v['far']:.1%} | {v['frr']:.1%} | {v['mcc']:.2f} |" for way, v in w["first answers"].items()), "",
              "MCC minus the examples alone: " + ", ".join(f"{way} {v['diff']:+.2f} [{v['ci'][0]:.2f}, {v['ci'][1]:.2f}]" for way, v in w["first answers, minus the examples"].items()) + " (exploratory)."]
    return "\n".join(L) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.team")
    ap.add_argument("key", choices=["pilot", "he"])
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/team")
    a = ap.parse_args(argv)
    d, out = build(a.key, a.results), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{a.key}.json").write_text(json.dumps(d, indent=1))
    (out / f"{a.key}.md").write_text(text := markdown(d, a.key))
    print(text)


if __name__ == "__main__":
    main()
