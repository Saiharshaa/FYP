"""Checks that a fresh reader of the report asked for (2026-12-31, after all results; descriptive, nothing here was predicted).

    1. self-tests with a lower bar: accept from a share of passed tests on. The share is chosen on the 40 pilot problems, then used on other problems
    2. the errors of Claude Haiku's code: on how many problems they sit, and how sure the missed shares are
    3. what a strong verifier's reference still accepts, by problem
    4. whether any check helps to choose one of Claude Haiku's ten programs

    python -m verifier.analysis.reader_checks --out reports/reader-checks
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

from verifier.analysis.checked_reference import checked
from verifier.analysis.compare import load_items
from verifier.analysis.metrics import Item
from verifier.analysis.statement_examples import BOOT, alone, passed, rates, versus

TESTS, REF, READ = "selftest-v2", "diffref-v2", "direct-swapped"
BARS = (0.5, 0.6, 0.7, 0.8, 0.9, 1.0)
PILOT, OTHER = "verify-pilot-mac-x7b", {"HumanEval+ held-out": "verify-heldout-mac-x7b", "MBPP+ first 100": "verify-mbpp100-mac-x7b"}
CLAUDE = {"Claude Haiku": "verify-heldout-claude-haiku", "Claude Sonnet": "verify-heldout-claude-sonnet", "Claude Opus": "verify-heldout-claude"}
HAIKU, HAIKU_LCB = "heldout-haiku-gen", "lcb50-haiku-gen"


def jl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def shares(results: str, run: str, seeds: tuple[int, ...]) -> list[tuple[Item, float]]:
    """Every candidate with the share of the verifier's own tests that it passes. Tests that cannot be used count as none passed."""
    items = {(i.problem_id.split(":", 1)[1], i.candidate_id): i for i in load_items(results, run, TESTS, list(seeds))}
    out = []
    for r in jl(Path(results) / run / "log.jsonl"):
        if r["strategy"] == TESTS and r["seed"] in seeds:
            got = (json.loads(r["response"].split("\n", 1)[1]).get("result") or {}) if "\n{" in r["response"] else {}
            out.append((items[r["problem_id"], f"{r['candidate_id']}#s{r['seed']}"], got["passed"] / got["n"] if got.get("n") else 0.0))
    if len(out) != len(items):
        raise ValueError(f"{run}: {len(out)} records for {len(items)} candidates")
    return out


def at_bar(rows: list[tuple[Item, float]], bar: float) -> list[Item]:
    return [Item(i.problem_id, i.candidate_id, i.correct, s >= bar - 1e-9) for i, s in rows]


def self_tests(results: str) -> dict:
    pilot = shares(results, PILOT, (0, 1, 2))
    tried = {str(b): rates(at_bar(pilot, b)) for b in BARS}
    best = max(BARS, key=lambda b: tried[str(b)]["mcc"])
    out = {"pilot, by bar": tried, "best on the pilot": best}
    for name, run in OTHER.items():
        for label, seeds in (("seed 0", (0,)), ("three seeds", (0, 1, 2))):
            rows, get = shares(results, run, seeds), lambda s: load_items(results, run, s, list(seeds))
            low, strict = at_bar(rows, best), at_bar(rows, 1.0)
            out[f"{name}, {label}"] = {"all have to pass": rates(strict), "best bar of the pilot": rates(low), "reference": rates(get(REF)), "reading": rates(get(READ)),
                                       "reference minus best bar": versus(get(REF), low), "reading minus best bar": versus(get(READ), low), "reading minus all have to pass": versus(get(READ), strict)}
    return out


def missed(items: list[Item]) -> dict:
    """The share of the wrong programs that is accepted, with its 95% interval over problems, and on how many problems they are."""
    per: dict[str, list[int]] = {}
    for i in items:
        if not i.correct:
            x = per.setdefault(i.problem_id, [0, 0])
            x[0] += i.verdict is True
            x[1] += 1
    x = np.array(list(per.values()), float)
    w = np.random.default_rng(2026).multinomial(len(x), np.full(len(x), 1 / len(x)), size=BOOT) @ x
    return {"missed": int(x[:, 0].sum()), "wrong": int(x[:, 1].sum()), "share": float(x[:, 0].sum() / x[:, 1].sum()), "ci": [float(v) for v in np.percentile(w[:, 0] / w[:, 1], [2.5, 97.5])],
            "problems": len(x), "problems where some are caught": int((x[:, 0] < x[:, 1]).sum())}


def strong_writer(results: str) -> dict:
    ok, refs = passed(results, [HAIKU]), passed(results, ["refs-heldout"])
    get = lambda who, s, corpus=HAIKU: load_items(results, f"verify-{corpus}-{who}", s, 0)
    good = {p: m["gen-heldout-mac-x7b-s0"] for p, m in refs.items() if "gen-heldout-mac-x7b-s0" in m}
    out = {"the examples": missed(alone(get("x7b", REF), ok)), "7B, checked reference": missed(checked(get("x7b", REF), ok, good))}
    for who, name in (("x7b", "7B"), ("xopus", "Claude Opus")):
        out |= {f"{name}, reading": missed(get(who, READ)), f"{name}, reference": missed(get(who, REF))}
        out |= {f"{name}, reading, LiveCodeBench": missed(get(who, READ, HAIKU_LCB)), f"{name}, reference, LiveCodeBench": missed(get(who, REF, HAIKU_LCB))}
    return out


def chosen(items: list[Item]) -> dict:
    """One program per problem, drawn at random from the accepted ones, or from all if none is accepted: how often is it right? With a random and with the best choice."""
    per: dict[str, list[Item]] = {}
    for i in items:
        per.setdefault(i.problem_id, []).append(i)
    share = lambda x: sum(i.correct for i in x) / len(x)
    pick = np.array([[share([i for i in x if i.verdict is True] or x), share(x), any(i.correct for i in x)] for x in per.values()], float)
    w = np.random.default_rng(2026).multinomial(len(pick), np.full(len(pick), 1 / len(pick)), size=BOOT) / len(pick) @ pick
    return {"right": float(pick[:, 0].mean()), "random": float(pick[:, 1].mean()), "best": float(pick[:, 2].mean()), "minus random": float((pick[:, 0] - pick[:, 1]).mean()),
            "ci": [float(v) for v in np.percentile(w[:, 0] - w[:, 1], [2.5, 97.5])], "problems": len(pick), "problems with right and wrong programs": int(((pick[:, 1] > 0) & (pick[:, 1] < 1)).sum())}


def choosing(results: str) -> dict:
    ok, refs = passed(results, [HAIKU]), passed(results, ["refs-heldout"])
    get = lambda who, s: load_items(results, f"verify-{HAIKU}-{who}", s, 0)
    good = {p: m["gen-heldout-mac-x7b-s0"] for p, m in refs.items() if "gen-heldout-mac-x7b-s0" in m}
    return {"the examples": chosen(alone(get("x7b", REF), ok)), "7B, reading": chosen(get("x7b", READ)), "7B, reference": chosen(get("x7b", REF)), "7B, checked reference": chosen(checked(get("x7b", REF), ok, good)),
            "Claude Opus, reading": chosen(get("xopus", READ)), "Claude Opus, reference": chosen(get("xopus", REF))}


def by_problem(results: str) -> dict:
    out = {}
    for name, run in CLAUDE.items():
        c = Counter(i.problem_id.split(":", 1)[1] for i in load_items(results, run, REF, [0, 1, 2]) if not i.correct and i.verdict is True)
        out[name] = {"false accepts": sum(c.values()), "problems": len(c), "most": c.most_common(6), "share of the first three problems": sum(n for _, n in c.most_common(3)) / sum(c.values())}
    return out


def obvious(results: str) -> dict:
    """Of the bugs that fail the benchmark's original tests: how many Claude's references accept, and how many of these are HumanEval/148.
    There the wrong programs return a list instead of a tuple, and the comparison rule of the harness treats the two as equal."""
    easy = {(r["problem_id"], r["candidate_id"]) for r in jl(Path(results) / "heldout-mac-q15b" / "corpus.jsonl") if not r["correct"] and r["base_status"] != "pass"}
    out = {}
    for name, run in CLAUDE.items():
        got = [i.problem_id.split(":", 1)[1] for i in load_items(results, run, REF, [0, 1, 2]) if i.verdict is True and (i.problem_id.split(":", 1)[1], i.candidate_id.split("#")[0]) in easy]
        out[name] = {"obvious bugs": 3 * len(easy), "all": len(got), "HumanEval/148": got.count("HumanEval/148")}
    return out


def build(results: str = "results") -> dict:
    return {"self-tests with a lower bar": self_tests(results), "errors of Claude Haiku's code": strong_writer(results), "what Claude's references accept, by problem": by_problem(results),
            "obvious bugs that Claude's references accept": obvious(results), "choosing one of Claude Haiku's programs": choosing(results)}


def markdown(d: dict) -> str:
    q = lambda x: f"{x['far']:.0%} / {x['frr']:.0%} / {x['mcc']:.2f}"
    c = lambda x: f"{x['diff']:+.2f} [{x['ci'][0]:+.2f}, {x['ci'][1]:+.2f}]"
    t = d["self-tests with a lower bar"]
    L = ["# Checks that a reader asked for", "", "Added after all results, descriptive.", "", "## Self-tests with a lower bar (7B)", "", "Cells: incorrect accepted / correct rejected / MCC. On the pilot (three seeds), by the share of tests that has to pass: "
         + "; ".join(f"{b} {q(x)}" for b, x in t["pilot, by bar"].items()) + f". Best: {t['best on the pilot']}.", "",
         "| problems | all have to pass | best bar of the pilot | reference | reading | reference minus best bar, MCC | reading minus best bar | reading minus all have to pass |", "|---|---|---|---|---|---|---|---|"]
    L += [f"| {k} | {q(x['all have to pass'])} | {q(x['best bar of the pilot'])} | {q(x['reference'])} | {q(x['reading'])} | {c(x['reference minus best bar'])} | {c(x['reading minus best bar'])} | {c(x['reading minus all have to pass'])} |"
          for k, x in t.items() if isinstance(x, dict) and "reference" in x]
    L += ["", "## Errors of Claude Haiku's code (held-out problems, unless LiveCodeBench is named)", "", "| check | missed | share [95% CI over problems] | problems with errors | where some are caught |", "|---|---|---|---|---|"]
    L += [f"| {k} | {x['missed']} of {x['wrong']} | {x['share']:.0%} [{x['ci'][0]:.0%}, {x['ci'][1]:.0%}] | {x['problems']} | {x['problems where some are caught']} |" for k, x in d["errors of Claude Haiku's code"].items()]
    L += ["", "## What Claude's references accept (code of the 1.5B, held-out, three seeds)", "", "| verifier | false accepts | on problems | the most | share of the first three |", "|---|---|---|---|---|"]
    L += [f"| {k} | {x['false accepts']} | {x['problems']} | {', '.join(f'{p} {n}' for p, n in x['most'])} | {x['share of the first three problems']:.0%} |" for k, x in d["what Claude's references accept, by problem"].items()]
    L += ["", "Of these, bugs that already fail the original tests: " + "; ".join(f"{k} {x['all']} of {x['obvious bugs']}, {x['HumanEval/148']} of them HumanEval/148" for k, x in d["obvious bugs that Claude's references accept"].items()) + "."]
    z = d["choosing one of Claude Haiku's programs"]
    x = z["the examples"]
    L += ["", "## Choosing one of Claude Haiku's ten programs (held-out problems)", "", f"A program drawn at random is right in {x['random']:.1%} of the {x['problems']} problems, the best choice in {x['best']:.1%}. Only {x['problems with right and wrong programs']} problems have right and wrong programs.", "",
          "| drawn from the programs accepted by | right | more than at random, in points [95% CI] |", "|---|---|---|"]
    L += [f"| {k} | {v['right']:.1%} | {100 * v['minus random']:+.1f} [{100 * v['ci'][0]:+.1f}, {100 * v['ci'][1]:+.1f}] |" for k, v in z.items()]
    return "\n".join(L) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.reader_checks")
    ap.add_argument("--results", default="results"); ap.add_argument("--out", default="reports/reader-checks")
    a = ap.parse_args(argv)
    d, out = build(a.results), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "reader_checks.json").write_text(json.dumps(d, indent=1))
    (out / "reader_checks.md").write_text(text := markdown(d))
    print(text)


if __name__ == "__main__":
    main()
