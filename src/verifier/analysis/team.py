"""Is the second agent worth having? A coder and a verifier in OpenClaw, against the coder with nothing but the printed examples.

The runs and the two steps of the check are described in verifier.harness.team. Every start ends with an answer that was accepted, or with none after three
answers (the last one then counts). An answer that is accepted although it is wrong is what the user would be handed as good.

O9  team a (coder 1.5B, verifier 7B): such answers are fewer with both steps than with the examples alone.
O10 team b (the 7B in both roles): the same. Its reference may repeat the mistakes of its own programs, so this is the harder case.
Decided by the 95% bootstrap interval over the 123 held-out problems, each with three starts. Everything else is descriptive.

    python -m verifier.analysis.team he --out reports/team
    python -m verifier.analysis.team pilot              # the rehearsal on the 40 pilot problems, not a test
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from verifier.analysis.metrics import Item
from verifier.analysis.statement_examples import rates, versus
from verifier.harness.team import CODERS, ROUNDS, WAYS, follow, history, run_name
from verifier.strategies.judge import parse_verdict

REGISTERED = {"a": "O9", "b": "O10"}
WHO = {"a": "coder 1.5B, verifier 7B", "b": "the 7B in both roles"}
FIRST = {"examples": lambda c: c["examples"], "reference": lambda c: c["plain"] is True, "examples, then checked reference": WAYS["team"],
         "reading": lambda c: c["read"]["direct-swapped"] is True, "examples, then reading": lambda c: c["examples"] and c["read"]["direct-swapped"] is True,
         "reading, CORRECT first": lambda c: c["read"]["direct"] is True, "examples, then reading, CORRECT first": lambda c: c["examples"] and c["read"]["direct"] is True}
PAIRS = [("team", "examples"), ("team", "coder alone"), ("examples", "coder alone"), ("perfect check", "team")]
BOOT = 10_000


def share(top: np.ndarray, of: np.ndarray | None = None, seed: int = 0) -> dict:
    """The mean of a number per problem, or the share of one number in another, with its 95% bootstrap interval over problems."""
    n = len(top)
    of = np.ones(n) if of is None else of
    w = np.random.default_rng(seed).integers(0, n, (BOOT, n))
    a, b = top[w].sum(axis=1), of[w].sum(axis=1)
    return {"share": float(top.sum() / of.sum()), "ci": [float(x) for x in np.percentile(a[b > 0] / b[b > 0], [2.5, 97.5])]}


def add_reading(starts: dict[tuple[str, int], list[dict]], log: Path) -> None:
    """The 7B's verdicts by reading on the first answers, in both orders of the two words."""
    said = {(r["problem_id"], int(r["candidate_id"][1:]), r["strategy"]): parse_verdict(r["response"]) for r in map(json.loads, log.read_text().splitlines())}
    for (p, s), a in starts.items():
        a[0]["read"] = {k: said[p, s, k] for k in ("direct-swapped", "direct")}


def one_team(starts: dict[tuple[str, int], list[dict]]) -> dict:
    problems = sorted({p for p, _ in starts})
    mean = lambda value: np.array([np.mean([value(a) for (q, _), a in starts.items() if q == p]) for p in problems])
    total = lambda value: np.array([sum(value(a) for (q, _), a in starts.items() if q == p) for p in problems], float)
    path = {way: {k: follow(a, way) for k, a in starts.items()} for way in WAYS}
    per = {way: {name: np.array([np.mean([value(x) for (q, _), x in path[way].items() if q == p]) for p in problems])
                 for name, value in (("solved", lambda x: x["right"]), ("wrong but accepted", lambda x: x["accepted"] and not x["right"]), ("none accepted", lambda x: not x["accepted"]), ("answers", lambda x: x["answers"]))} for way in WAYS}
    ways = {name: accepts for name, accepts in FIRST.items() if "reading" not in name or all("read" in a[0] for a in starts.values())}
    items = {name: [Item(p, f"s{s}", a[0]["ok"], bool(accepts(a[0]))) for (p, s), a in starts.items()] for name, accepts in ways.items()}
    slipped = lambda a: not a[0]["ok"] and a[0]["examples"]  # a wrong first answer that passes the examples
    return {
        "problems": len(problems), "starts": len(starts), "answers asked for": [sum(len(a) > r for a in starts.values()) for r in range(ROUNDS)],
        "first answers right": share(mean(lambda a: a[0]["ok"])), "first answers": {name: rates(x) for name, x in items.items()},
        "first answers, minus examples, MCC": {name: versus(x, items["examples"]) for name, x in items.items() if name.startswith("examples, then")},
        "wrong first answers that pass the examples": int(total(slipped).sum()), "of these, stopped by the checked reference": share(total(lambda a: slipped(a) and a[0]["reference"] is False), total(slipped)) if total(slipped).sum() else None,
        "references left out": share(mean(lambda a: a[0]["reference"] is None)),
        "ways": {way: {name: share(x) for name, x in v.items()} for way, v in per.items()},
        "differences": {f"{a} minus {b}": {name: share(per[a][name] - per[b][name]) for name in ("solved", "wrong but accepted")} for a, b in PAIRS},
    }


def build(key: str, results: str = "results") -> dict:
    out = {}
    for team in CODERS:
        starts, log = history(Path(results), team, key), Path(results) / f"verify-{run_name(team, key, 0)}-x7b" / "log.jsonl"
        if log.exists():
            add_reading(starts, log)
        out[team] = d = one_team(starts)
        if key == "he":
            d[REGISTERED[team]] = "confirmed" if d["differences"]["team minus examples"]["wrong but accepted"]["ci"][1] < 0 else "not confirmed"
    return out


def markdown(d: dict, key: str) -> str:
    p = lambda s: f"{100 * s['share']:.1f}% [{100 * s['ci'][0]:.1f}, {100 * s['ci'][1]:.1f}]"
    pts = lambda s: f"{100 * s['share']:+.1f} [{100 * s['ci'][0]:.1f}, {100 * s['ci'][1]:.1f}]"
    L = ["# Two agents in OpenClaw: is the second one worth having?", "", f"{'Held-out HumanEval+ problems' if key == 'he' else 'Pilot problems, a rehearsal and not a test'}, three starts each, at most three answers per start. 95% bootstrap over problems.", ""]
    for team, t in d.items():
        name = REGISTERED[team]
        L += [f"## Team {team}: {WHO[team]}" + (f" ({name}: {t[name]})" if name in t else ""), "",
              f"{t['problems']} problems, {t['starts']} starts. Answers asked for by round: {', '.join(map(str, t['answers asked for']))}. First answers that are right: {p(t['first answers right'])}. References left out because they fail an example or do not run: {p(t['references left out'])}.", "",
              "| what checks the answers | solved | wrong but accepted | none accepted | answers per start |", "|---|---|---|---|---|"]
        L += [f"| {way} | {p(v['solved'])} | {p(v['wrong but accepted'])} | {p(v['none accepted'])} | {v['answers']['share']:.2f} |" for way, v in t["ways"].items()]
        L += ["", "| difference, points | solved | wrong but accepted |", "|---|---|---|"] + [f"| {k} | {pts(v['solved'])} | {pts(v['wrong but accepted'])} |" for k, v in t["differences"].items()]
        s, m = t["of these, stopped by the checked reference"], t["first answers, minus examples, MCC"]
        L += ["", "| the first answers only | incorrect accepted | correct rejected | MCC | MCC minus the examples alone |", "|---|---|---|---|---|"]
        gain = lambda x: f"{x['diff']:+.2f} [{x['ci'][0]:.2f}, {x['ci'][1]:.2f}]" if x else ""
        L += [f"| {k} | {v['far']:.1%} | {v['frr']:.1%} | {v['mcc']:.2f} | {gain(m.get(k))} |" for k, v in t["first answers"].items()]
        L += ["", f"Wrong first answers that pass the examples: {t['wrong first answers that pass the examples']}" + (f", of which the checked reference stops {p(s)}." if s else "."), ""]
    return "\n".join(L)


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
