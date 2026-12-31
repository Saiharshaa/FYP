"""Does a more reliable verifier lead to more solved problems when the coder is weak? (registered on 2026-12-29: L5 to L7)

Coder: the 1.5B. Problems: 123 held-out HumanEval+ and 276 unused MBPP+, three starts each. A rejected answer goes back at most twice, and the last
answer counts. All pipelines except the last one share the coder's answers (verifier.harness.repair_chain) and differ only in where they stop.

L5 (primary): the 7B's reference solves more problems than its reading.
L6: the 7B's reference solves more than a control that sends every answer back twice.
L7: telling the coder a call on which its program and the reference differ solves more than the plain sentence.
Decided by the 95% bootstrap interval over the 399 problems (each start counts a third). Everything else is descriptive.

Added on 2026-12-30 (own plan in the notebook, exploratory): what the examples printed in the problem do as the check when a rejected answer is thrown away
(`EXAMPLES`), alone and with the 7B's reference behind them, which counts only if it passes them itself.

    python -m verifier.analysis.repair_pipeline --out reports/repair-pipeline
"""
from __future__ import annotations

import argparse
import ast
import json
from collections import defaultdict
from itertools import permutations
from pathlib import Path

import numpy as np

from verifier.harness.repair_chain import KEYS, REFERENCE, STARTS, executed, jsonl, run_name
from verifier.strategies.judge import parse_verdict

BENCHMARK = {"he": "HumanEval+ held-out", "mb": "MBPP+ unused"}
OWN = {"he": "own-heldout-x7b", "mb": "own-mbpp276-x7b"}
AGAIN, TOLD = ("first", "again1", "again2"), ("first", "told1", "told2")
PIPES = {  # name: (which answers follow, whether the answer of a step is accepted)
    "no verifier": (AGAIN, lambda c, s: True),
    "every answer rejected": (AGAIN, lambda c, s: False),
    "7B, reading": (AGAIN, lambda c, s: c["reading"][s] is True),
    "7B, reference": (AGAIN, lambda c, s: c["reference"][s] is True),
    "7B, reference or else reading": (AGAIN, lambda c, s: (c["reading"] if c["reference"][s] is None else c["reference"])[s] is True),
    "7B, reference, failing call told": (TOLD, lambda c, s: c["reference"][s] is True),
    "perfect verifier": (AGAIN, lambda c, s: c["ok"][s]),
}
REGISTERED = {"L5": ("7B, reference", "7B, reading"), "L6": ("7B, reference", "every answer rejected"), "L7": ("7B, reference, failing call told", "7B, reference")}
AFRESH = {"7B, reading, asked afresh": "reading", "7B, reference, asked afresh": "reference"}  # no repair: see ask_afresh
EXAMPLES = {"examples, asked afresh": "examples", "examples and 7B's checked reference, asked afresh": "checked", "perfect verifier, asked afresh": "ok"}
PLANNED = [("examples and 7B's checked reference, asked afresh", "examples, asked afresh"), ("examples, asked afresh", "7B, reference, asked afresh"), ("examples, asked afresh", "7B, reading, asked afresh"),
           ("examples, asked afresh", "no verifier"), ("examples and 7B's checked reference, asked afresh", "7B, reference, asked afresh"), ("perfect verifier, asked afresh", "examples and 7B's checked reference, asked afresh")]
OTHERS = [("7B, reading", "no verifier"), ("7B, reference", "no verifier"), ("every answer rejected", "no verifier"), ("7B, reading", "every answer rejected"), ("perfect verifier", "7B, reference"),
          ("7B, reference or else reading", "7B, reference"), ("7B, reference", "7B, reference, asked afresh"), ("7B, reference, failing call told", "7B, reference, asked afresh"), ("7B, reading", "7B, reading, asked afresh"),
          ("7B, reference, asked afresh", "7B, reading, asked afresh"), ("7B, reading, asked afresh", "no verifier"), ("7B, reference, asked afresh", "no verifier")]


def program(source: str) -> str:
    """The program without its comments, layout and docstrings, so that two answers can be compared."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return "".join(source.split())
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
            node.body = body[1:]
    return ast.dump(tree)


def follow(case: dict, pipe: str) -> dict:
    """One start through one pipeline: whether the last answer is right, the coder's calls, and what the repairs changed."""
    steps, accepts = PIPES[pipe]
    path = [steps[0]]
    for nxt in steps[1:]:
        if accepts(case, path[-1]):
            break
        path.append(nxt)
    ok = [case["ok"][s] for s in path]
    return {"solved": ok[-1], "calls": len(path), "fixed": sum(b and not a for a, b in zip(ok, ok[1:])), "broken": sum(a and not b for a, b in zip(ok, ok[1:]))}


def load(results: str = "results") -> dict[tuple[str, str], list[dict]]:
    """(key, problem) -> its three starts, each with labels and verdicts by step."""
    root, out = Path(results), defaultdict(list)
    for key, k in KEYS.items():
        rows = {s: {(r["problem_id"], r["candidate_id"]): r for r in jsonl(root / run_name(s, key) / "corpus.jsonl")} for s in {*AGAIN, *TOLD}}
        ok = {s: {c: bool(r["correct"]) for c, r in v.items()} for s, v in rows.items()}
        same = {s: {c: program(r.get("solution", "")) == program(rows["first"][c].get("solution", "")) for c, r in rows[s].items()} for s in ("again1", "told1")}
        ref = {s: {c: v for c, (v, _) in executed(root, s, key).items()} for s in ("first", "again1", "told1")}
        read = {"first": {}, "again1": {}}
        for run in k["reading"]:
            for r in jsonl(root / run / "log.jsonl"):
                if r["strategy"] == "direct-swapped" and r["seed"] == 0 and r["candidate_id"].startswith("T0.8-") and int(r["candidate_id"][5:]) < STARTS:
                    read["first"][r["problem_id"], "s" + r["candidate_id"][5:]] = parse_verdict(r["response"])
        for r in jsonl(root / f"verify-{run_name('again1', key)}-x7b" / "log.jsonl"):
            read["again1"][r["problem_id"], r["candidate_id"]] = parse_verdict(r["response"])
        for c in ok["first"]:
            missing = [s for s in AGAIN if c not in ok[s]] + [s for s in ref if s != "told1" and c not in ref[s]] + [s for s in read if c not in read[s]]
            if ref["first"].get(c) is not True:  # rejected, so the pipeline with a failing call goes on
                missing += [s for s in ("told1",) if c not in ok[s] or c not in ref[s]] + (["told2"] if ref["told1"].get(c) is not True and c not in ok["told2"] else [])
            if missing:
                raise ValueError(f"{key} {c}: not finished: {missing}")
            out[key, c[0]].append({"start": c[1], "ok": {s: v[c] for s, v in ok.items() if c in v}, "reference": {s: v[c] for s, v in ref.items() if c in v}, "reading": {s: v[c] for s, v in read.items()}, "same": {s: v[c] for s, v in same.items() if c in v}})
    return dict(out)


def shares(x: np.ndarray, n: int = 2000, seed: int = 2026) -> tuple[float, list[float]]:
    """Mean over problems of the first column divided by that of the second, with its bootstrap interval."""
    rng = np.random.default_rng(seed)
    s = rng.multinomial(len(x), np.full(len(x), 1 / len(x)), size=n) @ x
    keep = s[:, 1] > 0
    return float(x[:, 0].sum() / x[:, 1].sum()), [float(v) for v in np.percentile(s[keep, 0] / s[keep, 1], [2.5, 97.5])]


def repairs(cases: dict, fresh: dict) -> dict:
    """What happens to an answer that is sent back once, and whether a repair is better than one more fresh answer to the same problem."""
    rows = {k: [] for k in ("wrong answers that the repair fixes", "the coder's other answers to these problems that are right", "repair minus fresh answer", "right answers that stay right",
                            "fixed with a failing call told", "fixed with the plain sentence, same answers", "told minus plain", "wrong answers that come back as the same program", "changed programs that are right",
                            "with a failing call told, the same program")}
    for p, xs in cases.items():
        s = defaultdict(float)
        for c in xs:
            if c["ok"]["first"]:
                s["right"] += 1; s["kept"] += c["ok"]["again1"]
            else:
                same = c.get("same", {})
                s["back"] += same.get("again1", False); s["changed"] += not same.get("again1", False); s["told back"] += same.get("told1", False)
                s["wrong"] += 1; s["fixed"] += c["ok"]["again1"]; s["fresh"] += np.mean([x["ok"] for a, x in fresh[p].items() if a != c["start"]])
                if "told1" in c["ok"]:
                    s["sent"] += 1; s["told"] += c["ok"]["told1"]; s["plain"] += c["ok"]["again1"]
        for name, a, b in zip(rows, (s["fixed"], s["fresh"], s["fixed"] - s["fresh"], s["kept"], s["told"], s["plain"], s["told"] - s["plain"], s["back"], s["fixed"], s["told back"]),
                              (s["wrong"],) * 3 + (s["right"],) + (s["sent"],) * 3 + (s["wrong"], s["changed"], s["sent"])):
            rows[name].append([a, b])
    return {k: dict(zip(("share", "ci"), shares(np.array(v))), of=int(np.array(v)[:, 1].sum())) for k, v in rows.items() if any(n for _, n in v)}  # a row without a single case is left out


def fresh_answers(results: str) -> dict[tuple[str, str], dict[str, dict]]:
    """(key, problem) -> answer -> its label and the 7B's two verdicts, for all of the coder's answers at temperature 0.8. They exist since the corpora were made."""
    out = defaultdict(dict)
    for key, k in KEYS.items():
        for c, run in zip(k["corpora"], k["reading"]):
            for r in jsonl(Path(results) / c / "corpus.jsonl"):
                if r["candidate_id"].startswith("T0.8-"):
                    out[key, r["problem_id"]]["s" + r["candidate_id"][5:]] = {"ok": bool(r["correct"])}
            for r in jsonl(Path(results) / run / "log.jsonl"):
                if r["candidate_id"].startswith("T0.8-") and r["seed"] == 0 and r["strategy"] in ("direct-swapped", REFERENCE):
                    out[key, r["problem_id"]]["s" + r["candidate_id"][5:]]["reading" if r["strategy"] == "direct-swapped" else "reference"] = parse_verdict(r["response"])
    return dict(out)


def add_examples(fresh: dict, passes: dict[str, dict[str, bool]], good: dict[str, bool]) -> None:
    """Two more verdicts for every answer. passes: problem -> candidate -> does it pass every printed example (absent: the statement prints none)?
    good: problem -> does the 7B's reference pass them (absent: none)? An answer that was not run on its examples is an error, not a pass."""
    for (_, p), pool in fresh.items():
        for a, x in pool.items():
            x["examples"] = passes[p]["T0.8-" + a[1:]] if p in passes else True
            x["checked"] = x["examples"] and (x["reference"] is True or x["reference"] is None or not good.get(p, True))


def printed_examples(results: str) -> tuple[dict, dict]:
    """The inputs of `add_examples`, from the runs of statement_examples and checked_reference."""
    from verifier.analysis.checked_reference import SETS, WHERE
    from verifier.analysis.statement_examples import passed
    passes = passed(results, [c for k in KEYS.values() for c in k["corpora"]])
    refs = passed(results, [n for b in ("HumanEval+ held-out", "MBPP+ unused") for n in WHERE[b]])
    tags = {f"{r}-s0" for n in SETS for r in SETS[n][1] if r in ("gen-heldout-mac-x7b", "gen-mbpp150-unseen-x7b", "gen-mbpp126-rest-x7b")}
    good = {p: next(v for c, v in m.items() if c in tags) for p, m in refs.items()}
    if missing := set(passes) ^ set(good):
        raise ValueError(f"examples for the answers or for the reference only: {sorted(missing)[:5]}")
    return passes, good


def ask_afresh(pool: dict, start: str, judge: str) -> dict:
    """The same pipeline without a repair: a rejected answer is thrown away and the task is asked again. Average over every order of the coder's other answers."""
    out = []
    for a, b in permutations([s for s in pool if s != start], 2):
        path = [start]
        for nxt in (a, b):
            if pool[path[-1]][judge] is True:
                break
            path.append(nxt)
        out.append((pool[path[-1]]["ok"], len(path)))
    return {"solved": sum(o for o, _ in out) / len(out), "calls": sum(n for _, n in out) / len(out), "fixed": 0, "broken": 0}


def slip(pool: dict, start: str, judge: str) -> float:
    """How often such a run ends with a wrong answer that the check had accepted (the last of three answers may also be a rejected one)."""
    ends = []
    for a, b in permutations([s for s in pool if s != start], 2):
        last = next((x for x in (start, a, b) if pool[x][judge] is True), None)
        ends.append(last is not None and not pool[last]["ok"])
    return sum(ends) / len(ends)


def analyse(cases: dict, fresh: dict, own: dict) -> dict:
    done = {pipe: {p: [follow(c, pipe) for c in xs] for p, xs in cases.items()} for pipe in PIPES}
    extra = EXAMPLES if all("examples" in x for pool in fresh.values() for x in pool.values()) else {}
    done |= {name: {p: [ask_afresh(fresh[p], c["start"], judge) for c in xs] for p, xs in cases.items()} for name, judge in {**AFRESH, **extra}.items()}
    total = lambda pipe, what, keys: np.array([sum(o[what] for o in done[pipe][p]) / len(done[pipe][p]) for p in keys])
    out = {"problems": len(cases), "starts": STARTS, "pipelines": {}, "registered": {}, "differences": {}, "repairs": repairs(cases, fresh)}
    groups = {"all": sorted(cases), **{BENCHMARK[k]: sorted(p for p in cases if p[0] == k) for k in KEYS if any(p[0] == k for p in cases)}}
    for pipe in done:
        out["pipelines"][pipe] = {"calls": float(total(pipe, "calls", groups["all"]).mean()), "fixed": int(sum(o["fixed"] for xs in done[pipe].values() for o in xs)), "broken": int(sum(o["broken"] for xs in done[pipe].values() for o in xs)),
                                  "solved": {g: dict(zip(("share", "ci"), shares(np.stack([total(pipe, "solved", ps), np.ones(len(ps))], axis=1)))) for g, ps in groups.items()}}
    def difference(a, b):
        return {g: dict(zip(("diff", "ci"), shares(np.stack([total(a, "solved", ps) - total(b, "solved", ps), np.ones(len(ps))], axis=1)))) for g, ps in groups.items()}
    for k, (a, b) in REGISTERED.items():
        d = difference(a, b)
        out["registered"][k] = {"first": a, "second": b, **d["all"], "outcome": "confirmed" if d["all"]["ci"][0] > 0 else "not confirmed", "by_benchmark": {g: v for g, v in d.items() if g != "all"}}
    out["differences"] = {f"{a} minus {b}": difference(a, b) for a, b in OTHERS}
    if extra:
        out["examples"] = {f"{a} minus {b}": difference(a, b) for a, b in PLANNED}
        judges = {**AFRESH, **extra}
        slips = {n: np.array([np.mean([slip(fresh[p], c["start"], j) for c in cases[p]]) for p in groups["all"]]) for n, j in judges.items()}
        one = np.ones(len(groups["all"]))
        out["accepted although wrong"] = {n: dict(zip(("share", "ci"), shares(np.stack([v, one], axis=1)))) for n, v in slips.items()}
        a, b = PLANNED[0]
        out["accepted although wrong"][f"{a} minus {b}"] = dict(zip(("diff", "ci"), shares(np.stack([slips[a] - slips[b], one], axis=1))))
    out["own_program"] = {g: float(np.mean([own[p] for p in ps])) for g, ps in groups.items()}
    return out


def markdown(d: dict) -> str:
    pc = lambda x: f"{100 * x['share']:.1f}% [{100 * x['ci'][0]:.1f}, {100 * x['ci'][1]:.1f}]"
    pt = lambda x: f"{100 * x['diff']:+.1f} [{100 * x['ci'][0]:+.1f}, {100 * x['ci'][1]:+.1f}]"
    groups = list(d["pipelines"]["no verifier"]["solved"])
    L = ["# Generate, verify, repair with a small coder", "", f"Coder: Qwen2.5-Coder 1.5B. {d['problems']} problems, {d['starts']} starts each, at most two repairs, the last answer counts.", "",
         "| Pipeline | solved, " + " | solved, ".join(groups) + " | coder calls per problem | repairs that fixed | that broke |", "|" + "---|" * (len(groups) + 4)]
    L += [f"| {n} | " + " | ".join(pc(x["solved"][g]) for g in groups) + f" | {x['calls']:.2f} | " + ("- | - |" if n in AFRESH or n in EXAMPLES else f"{x['fixed']} | {x['broken']} |") for n, x in d["pipelines"].items()]
    L += ["", "For comparison, the 7B's own program (its seed-0 reference) solves " + ", ".join(f"{100 * v:.1f}% ({g})" for g, v in d["own_program"].items()) + ".", "", "## Registered", ""]
    L += [f"- {k} ({x['outcome']}): {x['first']} minus {x['second']}: {pt(x)} points; " + "; ".join(f"{g} {pt(v)}" for g, v in x["by_benchmark"].items()) + "." for k, x in d["registered"].items()]
    L += ["", "## Other differences (descriptive)", "", "| | " + " | ".join(groups) + " |", "|" + "---|" * (len(groups) + 1)] + [f"| {k} | " + " | ".join(pt(v[g]) for g in groups) + " |" for k, v in d["differences"].items()]
    if "examples" in d:
        L += ["", "## The printed examples as the check (exploratory, own plan of 2026-12-30; main number in the first row)", "", "| points | " + " | ".join(groups) + " |", "|" + "---|" * (len(groups) + 1)]
        L += [f"| {k} | " + " | ".join(pt(v[g]) for g in groups) + " |" for k, v in d["examples"].items()]
        L += ["", "Runs that end with a wrong answer that the check had accepted (added after the numbers above):", "", "| | share of all runs |", "|---|---|"]
        L += [f"| {k} | {pc(v) if 'share' in v else pt(v) + ' points'} |" for k, v in d["accepted although wrong"].items()]
    L += ["", "## What one repair does (descriptive)", "", "| | share [95% CI] | of |", "|---|---|---|"] + [f"| {k} | {pc(v)} | {v['of']} |" for k, v in d["repairs"].items()]
    return "\n".join(L) + "\n"


def own_programs(results: str) -> dict[tuple[str, str], bool]:
    return {(key, r["problem_id"]): bool(r["correct"]) for key, run in OWN.items() for r in jsonl(Path(results) / run / "corpus.jsonl") if r["candidate_id"] == "own-s0"}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.repair_pipeline")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/repair-pipeline")
    a = ap.parse_args(argv)
    fresh = fresh_answers(a.results)
    add_examples(fresh, *printed_examples(a.results))
    d, o = analyse(load(a.results), fresh, own_programs(a.results)), Path(a.out)
    o.mkdir(parents=True, exist_ok=True)
    (o / "repair_pipeline.json").write_text(json.dumps(d, indent=1))
    (o / "repair_pipeline.md").write_text(markdown(d))
    print(markdown(d))


if __name__ == "__main__":
    main()
