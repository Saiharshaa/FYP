"""How often did Claude judge without any hidden reasoning, and how good were those verdicts? (exploratory, 2026-12-30, from the saved logs)

Thinking could not be switched off for the Claude models, only set to its lowest level. The API counts hidden reasoning as output, and the visible answers "VERDICT: CORRECT" and
"VERDICT: INCORRECT" are 13 and 14 tokens long. A verdict with exactly that many output tokens was therefore given without any reasoning: a *silent* verdict.

A model reasons where it is unsure, so its silent verdicts are on easier programs. Two controls: the 7B's verdict on the same program with the same seed, and a mixture that keeps the silent
verdicts and puts the 7B's in place of all the others. If the mixture is still far better than the 7B, reasoning cannot be what the gap rests on.

    python -m verifier.analysis.silent_verdicts --out reports/silent-verdicts
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from verifier.harness.verify import load_corpus

VISIBLE = {"VERDICT: CORRECT": 13, "VERDICT: INCORRECT": 14}
READ = "direct-swapped"
RUNS = {"Claude Haiku, HumanEval+ held-out": ("verify-heldout-claude-haiku", "verify-heldout-mac-x7b", "heldout-mac-q15b"),
        "Claude Sonnet, HumanEval+ held-out": ("verify-heldout-claude-sonnet", "verify-heldout-mac-x7b", "heldout-mac-q15b"),
        "Claude Opus, HumanEval+ held-out": ("verify-heldout-claude", "verify-heldout-mac-x7b", "heldout-mac-q15b"),
        "Claude Opus, first MBPP+ sample": ("verify-mbpp100-claude", "verify-mbpp100-mac-x7b", "mbpp100-mac-q15b")}
BOOT = 10_000


def silent(call: dict) -> bool:
    return VISIBLE.get(call["response"].strip()) == call["output_tokens"]


def calls(results: str, run: str) -> dict[tuple, dict]:
    log = map(json.loads, (Path(results) / run / "log.jsonl").open())
    return {(r["problem_id"], r["candidate_id"], r["seed"]): r for r in log if r["strategy"] == READ}


def table(keys, verdict, ok, probs) -> np.ndarray:
    """One row for each problem: right accepts, wrong rejects, wrong accepts, right rejects."""
    ix, m = {p: i for i, p in enumerate(probs)}, np.zeros((len(probs), 4))
    for k in keys:
        acc = verdict(k)
        m[ix[k[0]], (0 if acc else 1) if ok[k[:2]] else (2 if acc else 3)] += 1
    return m


def stats(m: np.ndarray) -> dict:
    tp, fn, fp, tn = (m[..., i] for i in range(4))
    den, one = np.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn)), lambda x: np.where(x == 0, 1, x)
    return {"far": fp / one(fp + tn), "frr": fn / one(tp + fn), "mcc": (tp * tn - fp * fn) / one(den)}


def compare(a: np.ndarray, b: np.ndarray) -> dict:
    """MCC of a minus MCC of b, resampling whole problems."""
    w = np.random.default_rng(0).multinomial(len(a), [1 / len(a)] * len(a), BOOT)
    d = stats(w @ a)["mcc"] - stats(w @ b)["mcc"]
    return {"diff": float(stats(a.sum(0))["mcc"] - stats(b.sum(0))["mcc"]), "ci": [float(q) for q in np.quantile(d, [.025, .975])]}


def analyse(results: str = "results", runs: dict = RUNS) -> dict:
    out = {}
    for name, (run, small, corpus) in runs.items():
        ok = {(r["problem_id"], r["candidate_id"]): r["correct"] for r in load_corpus(results, corpus)[0]}
        A, B = calls(results, run), calls(results, small)
        keys = sorted(k for k in A if k[:2] in ok and k in B)
        if len(keys) != len(A):
            raise ValueError(f"{name}: {len(A) - len(keys)} verdicts have no partner")
        S, T = [k for k in keys if silent(A[k])], [k for k in keys if not silent(A[k])]
        probs = sorted({k[0] for k in keys})
        big, low = (lambda k: A[k]["verdict"] is True), (lambda k: B[k]["verdict"] is True)
        mixed = lambda k: big(k) if silent(A[k]) else low(k)
        tab = {"all": (keys, big), "silent": (S, big), "with reasoning": (T, big), "7B on the silent ones": (S, low), "7B on the others": (T, low), "7B, all": (keys, low), "silent verdicts, 7B elsewhere": (keys, mixed)}
        M = {n: table(ks, v, ok, probs) for n, (ks, v) in tab.items()}
        kinds: dict[tuple, tuple[list, list]] = {}
        for k in keys:
            kinds.setdefault(k[:2], ([], []))[not silent(A[k])].append(big(k) == ok[k[:2]])
        both = [v for v in kinds.values() if v[0] and v[1]]
        out[name] = {"verdicts": len(keys), "silent": len(S), "problems with a silent verdict": len({k[0] for k in S}), "problems": len(probs),
                     "rates": {n: {q: float(x) for q, x in stats(m.sum(0)).items()} | {"n": int(m.sum())} for n, m in M.items()},
                     "silent minus 7B on the same": compare(M["silent"], M["7B on the silent ones"]), "mixture minus 7B": compare(M["silent verdicts, 7B elsewhere"], M["7B, all"]),
                     "programs judged both ways": {"programs": len(both), "right when silent": float(np.mean([np.mean(v[0]) for v in both])) if both else None,
                                                   "right with reasoning": float(np.mean([np.mean(v[1]) for v in both])) if both else None}}
    return out


def to_markdown(r: dict) -> str:
    c = lambda x: f"{x['diff']:+.2f} [{x['ci'][0]:+.2f}, {x['ci'][1]:+.2f}]"
    md = ["# Verdicts that Claude gave without any hidden reasoning (exploratory; reading, INCORRECT first, three calls for each program)", "",
          "| verifier | verdicts | silent | MCC, all | MCC, silent | MCC, with reasoning | 7B on the silent ones | silent - 7B there | silent verdicts, 7B elsewhere | - 7B |", "|---|---|---|---|---|---|---|---|---|---|"]
    for n, x in r.items():
        q = x["rates"]
        md.append(f"| {n} | {x['verdicts']} | {x['silent'] / x['verdicts']:.0%} | {q['all']['mcc']:.2f} | {q['silent']['mcc']:.2f} | {q['with reasoning']['mcc']:.2f} | {q['7B on the silent ones']['mcc']:.2f} | "
                  f"{c(x['silent minus 7B on the same'])} | {q['silent verdicts, 7B elsewhere']['mcc']:.2f} | {c(x['mixture minus 7B'])} |")
    md += ["", "| verifier | silent: incorrect accepted / correct rejected | with reasoning | programs judged both ways | right when silent | right with reasoning |", "|---|---|---|---|---|---|"]
    for n, x in r.items():
        q, b = x["rates"], x["programs judged both ways"]
        md.append(f"| {n} | {q['silent']['far']:.1%} / {q['silent']['frr']:.1%} | {q['with reasoning']['far']:.1%} / {q['with reasoning']['frr']:.1%} | {b['programs']} | {b['right when silent']:.1%} | {b['right with reasoning']:.1%} |")
    return "\n".join(md) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.silent_verdicts")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/silent-verdicts")
    a = ap.parse_args(argv)
    r = analyse(a.results)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "silent_verdicts.json").write_text(json.dumps(r, indent=1) + "\n")
    (out / "silent_verdicts.md").write_text(to_markdown(r))
    print(to_markdown(r))


if __name__ == "__main__":
    main()
