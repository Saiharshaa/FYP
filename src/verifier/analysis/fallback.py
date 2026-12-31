"""Read the code when the references do not settle it.

A wrong or unusable reference means that the verifier could not solve the problem, and there its reference is worse than its reading
(solved_split). A verifier cannot know that its reference is wrong, but it can see that a reference does not run, or that several of its
references disagree. Two rules follow, with the swapped reading prompt (seed 0) as the way out:

  one    the reference's verdict; reading if the reference is unusable (so far an unusable reference rejected all ten candidates)
  three  the majority of the references that run; reading if they are split or none runs

Compared with the reference alone, with the plain vote of three references (an unusable one counts as a reject) and with reading. `unanimous`,
which reads unless every usable reference agrees, was tried as well and is reported.

Designed on 2026-12-29 on the finished runs. Registered on the same day, before any of DeepSeek's references for the 276 unused MBPP+ problems was
executed: N1 `one` beats the reference alone (seed 0), N2 `three` beats the plain vote, N3 `three` beats reading, all in MCC (interval above zero).

    python -m verifier.analysis.fallback --out reports/fallback
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from verifier.analysis.compare import paired
from verifier.analysis.metrics import Item, confusion, majority_vote, rates
from verifier.harness.runlog import RunLog
from verifier.harness.verify import load_corpus
from verifier.strategies import parse_verdict

READ, REF, S3 = "direct-swapped", "diffref-v2", (0, 1, 2)
UNUSED = lambda v: [f"verify-{p}-{v}{s}" for p in ("mbpp150-unseen", "mbpp126-rest") for s in ("", "-s12")]
SETS = {
    "Qwen 7B, pilot": ["verify-pilot-mac-x7b"], "Qwen 7B, held-out": ["verify-heldout-mac-x7b"], "Qwen 7B, MBPP+": ["verify-mbpp100-mac-x7b"], "Qwen 7B, MBPP+ unused": UNUSED("x7b"),
    "Qwen 14B, pilot": ["verify-pilot-mac-x14b"], "Qwen 14B, held-out": ["verify-heldout-mac-x14b"], "Qwen 14B, MBPP+ unused": UNUSED("x14b"),
    "DeepSeek, held-out": ["verify-heldout-mac-xds"], "DeepSeek, MBPP+ unused": UNUSED("xds"),
    "Qwen 7B, LiveCodeBench": ["verify-lcb50-mac-x7b"], "Qwen 7B, Haiku's HumanEval+ code": ["verify-heldout-haiku-gen-x7b"], "Qwen 7B, Haiku's LiveCodeBench code": ["verify-lcb50-haiku-gen-x7b"],
    "Claude Haiku, held-out": ["verify-heldout-claude-haiku"], "Claude Sonnet, held-out": ["verify-heldout-claude-sonnet"], "Claude Opus, held-out": ["verify-heldout-claude"],
    "Claude Opus, MBPP+": ["verify-mbpp100-claude"],
}
NEW = "DeepSeek, MBPP+ unused"
REGISTERED = {"N1": "one minus reference", "N2": "three minus vote", "N3": "three minus reading"}


def one(ref: bool | None, read: bool) -> bool:
    return read if ref is None else ref


def three(refs: list[bool | None], read: bool) -> bool:
    ran = [v for v in refs if v is not None]
    yes = 2 * sum(ran)
    return read if yes == len(ran) else yes > len(ran)


def unanimous(refs: list[bool | None], read: bool) -> bool:
    ran = {v for v in refs if v is not None}
    return ran.pop() if len(ran) == 1 else read


def load(results: str, runs: list[str]) -> tuple[dict, dict]:
    """label[candidate] and verdict[candidate][strategy, seed]; runs that do not exist yet are left out."""
    label, verdict = {}, defaultdict(dict)
    for run in runs:
        if not (Path(results) / run / "verify_meta.json").exists():
            continue
        corpus = json.loads((Path(results) / run / "verify_meta.json").read_text())["corpus_run"]
        label.update({(r["problem_id"], r["candidate_id"]): bool(r["correct"]) for r in load_corpus(results, corpus)[0]})
        for r in RunLog(run, results).records():
            if r.strategy in (READ, REF):
                if (r.strategy, r.seed) in verdict[r.problem_id, r.candidate_id]:
                    raise ValueError(f"{run}: a verdict is there twice")
                verdict[r.problem_id, r.candidate_id][r.strategy, r.seed] = parse_verdict(r.response)
    return label, verdict


def rules(label: dict, verdict: dict) -> dict[str, list[Item]]:
    """One list of items per rule. The rules over three references need all three seeds."""
    seeds = [s for s in S3 if all((REF, s) in verdict[k] for k in label)]
    if 0 not in seeds or not all((READ, 0) in verdict[k] for k in label):
        return {}
    make = lambda f: [Item(*k, ok, f(verdict[k])) for k, ok in label.items()]
    refs = lambda v: [v[REF, s] for s in S3]
    out = {"reading": make(lambda v: v[READ, 0] is True), "reference": make(lambda v: v[REF, 0] is True), "one": make(lambda v: one(v[REF, 0], v[READ, 0] is True))}
    if len(seeds) == 3:
        out |= {"vote": make(lambda v: majority_vote(refs(v))), "three": make(lambda v: three(refs(v), v[READ, 0] is True)), "unanimous": make(lambda v: unanimous(refs(v), v[READ, 0] is True))}
    return out


def summary(label: dict, verdict: dict) -> dict | None:
    x = rules(label, verdict)
    if not x:
        return None
    slim = lambda a, b: {m: {"diff": r[m]["diff"], "ci": list(r[m]["diff_ci95"])} for r in [paired(x[a], x[b])] for m in ("mcc", "far", "frr")}
    split = lambda v: 2 * sum(r for s in S3 if (r := v[REF, s]) is not None) == sum(v[REF, s] is not None for s in S3)
    out = {"problems": len({p for p, _ in label}), "rates": {k: {m: rates(confusion(v))[m] for m in ("mcc", "far", "frr")} for k, v in x.items()},
           "read instead, one": sum(verdict[k][REF, 0] is None for k in label) / len(label), "one minus reference": slim("one", "reference"), "one minus reading": slim("one", "reading")}
    if "three" in x:
        out |= {"read instead, three": sum(split(verdict[k]) for k in label) / len(label), **{f"three minus {b}": slim("three", b) for b in ("vote", "reading", "one")}, "unanimous minus vote": slim("unanimous", "vote")}
    return out


def to_markdown(rep: dict) -> str:
    iv = lambda d: f"{d['diff']:+.3f} [{d['ci'][0]:+.3f}, {d['ci'][1]:+.3f}]"
    m = lambda d, k: f"{d['rates'][k]['mcc']:.2f}" if k in d["rates"] else "-"
    g = lambda d, k: iv(d[k]["mcc"]) if k in d else "-"
    L = ["# Read the code when the references do not settle it", "", "MCC. `one`: reading if the reference is unusable. `three`: majority of the references that run, reading if they are split or none runs. The plain vote counts an unusable reference as a reject.", "",
         "| Verifier, problems | reading | reference | one | vote | three | unanimous | read instead: one / three | one minus reference | three minus vote | three minus reading | three minus one | unanimous minus vote |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
         *(f"| {k} | " + " | ".join(m(d, r) for r in ("reading", "reference", "one", "vote", "three", "unanimous")) + f" | {d['read instead, one']:.0%} / " + (f"{d['read instead, three']:.0%}" if "read instead, three" in d else "-") + " | "
           + " | ".join(g(d, c) for c in ("one minus reference", "three minus vote", "three minus reading", "three minus one", "unanimous minus vote")) + " |" for k, d in rep["sets"].items()), "",
         "| Verifier, problems | false accepts: vote | three | false rejects: vote | three | three minus vote: false accepts | false rejects |", "|---|---|---|---|---|---|---|",
         *(f"| {k} | {d['rates']['vote']['far']:.1%} | {d['rates']['three']['far']:.1%} | {d['rates']['vote']['frr']:.1%} | {d['rates']['three']['frr']:.1%} | {iv(d['three minus vote']['far'])} | {iv(d['three minus vote']['frr'])} |" for k, d in rep["sets"].items() if "three minus vote" in d), "",
         "Registered: " + ("; ".join(f"{h} {v['outcome']}, {iv(v)}" for h, v in rep["registered"].items()) or "N1, N2 and N3 not run yet") + "."]
    return "\n".join(L) + "\n"


def _part(a: tuple[str, str, list[str]]) -> tuple[str, dict | None]:
    results, name, runs = a
    label, verdict = load(results, runs)
    return name, summary(label, verdict) if label else None


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.fallback")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/fallback")
    a = ap.parse_args(argv)
    with ProcessPoolExecutor(max_workers=4) as pool:
        sets = {k: d for k, d in pool.map(_part, [(a.results, n, r) for n, r in SETS.items()]) if d}
    reg = {h: {**sets[NEW][c]["mcc"], "outcome": "confirmed" if sets[NEW][c]["mcc"]["ci"][0] > 0 else "not confirmed"} for h, c in REGISTERED.items() if c in sets.get(NEW, {})}
    rep = {"sets": sets, "registered": reg}
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "fallback.json").write_text(json.dumps(rep, indent=2))
    (out / "fallback.md").write_text(to_markdown(rep))
    print(to_markdown(rep))


if __name__ == "__main__":
    main()
