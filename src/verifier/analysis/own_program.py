"""Keep the verifier's own program, or pick one of the ten candidates with it? (exploratory, planned on 2026-12-29 before the labels existed)

A reference is the verifier's own solution. `verifier.corpus.own_programs` turned the saved references into answers and CI labelled them with the
benchmark's tests. For every problem and seed this module compares the chance to end with a correct program under these rules:

  own          the verifier's own program
  reference    a random one of the candidates its reference accepts, or of all ten if it accepts none
  fallback     the same, but its own program if it accepts none
  reading      a random one of the candidates it accepts by reading, or of all ten
  random, best a random candidate; a correct one if there is any

Seeds are averaged first, differences are paired over problems, 95% bootstrap over problems.
`labels` compares two meanings of a good reference: right on its own inputs (it agrees with the official solution there) and correct by all tests.

    python -m verifier.analysis.own_program --out reports/own-program
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from verifier.analysis.selection import problem_outcome
from verifier.harness.runlog import RunLog
from verifier.harness.verify import load_corpus
from verifier.strategies import parse_verdict

READ, REF = "direct-swapped", "diffref-v2"
UNUSED = lambda v, *suffixes: [f"{p}-{v}{s}" for p in ("mbpp150-unseen", "mbpp126-rest") for s in suffixes]
SETS = {  # name: (labelled own programs, runs without their prefix verify- or gen-)
    "Qwen 7B, held-out": ("own-heldout-x7b", ["heldout-mac-x7b"]), "Qwen 7B, MBPP+": ("own-mbpp100-x7b", ["mbpp100-mac-x7b"]),
    "Qwen 7B, MBPP+ unused": ("own-mbpp276-x7b", UNUSED("x7b", "", "-s12")),
    "Qwen 14B, pilot": ("own-pilot-x14b", ["pilot-mac-x14b"]), "Qwen 14B, held-out": ("own-heldout-x14b", ["heldout-mac-x14b"]),
    "Qwen 14B, MBPP+ unused": ("own-mbpp276-x14b", UNUSED("x14b", "")),
    "DeepSeek, held-out": ("own-heldout-xds", ["heldout-mac-xds"]), "DeepSeek, MBPP+ unused": ("own-mbpp276-xds", UNUSED("xds", "")),
    "Claude Haiku, held-out": ("own-heldout-haiku", ["heldout-claude-haiku"]), "Claude Sonnet, held-out": ("own-heldout-sonnet", ["heldout-claude-sonnet"]),
    "Claude Opus, held-out": ("own-heldout-opus", ["heldout-claude"]), "Claude Opus, MBPP+": ("own-mbpp100-opus", ["mbpp100-claude"]),
}
RULES = ("own", "reference", "fallback", "reading", "random", "best")


def _jl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.open() if line.strip()]


def outcomes(correct: dict, accepted: dict, own: dict) -> dict[str, np.ndarray]:
    """correct[p][c]; accepted[strategy][p, seed] = set of accepted candidates; own[p, seed]. One mean per problem and rule."""
    out = {r: [] for r in RULES}
    for p, cands in sorted(correct.items()):
        ids = sorted(cands)
        pick = lambda strategy, s: problem_outcome([cands[c] for c in ids], [c in accepted[strategy][p, s] for c in ids])
        seeds = {s: sorted(t for q, t in accepted[s] if q == p) for s in (REF, READ)}
        ref = {s: pick(REF, s) for s in seeds[REF]}
        out["own"].append(np.mean([own[p, s] for s in ref]))
        out["reference"].append(np.mean([r["verifier"] for r in ref.values()]))
        out["fallback"].append(np.mean([own[p, s] if r["fallback"] else r["verifier"] for s, r in ref.items()]))
        out["reading"].append(np.mean([pick(READ, s)["verifier"] for s in seeds[READ]]))
        first = next(iter(ref.values()))
        out["random"].append(first["random"]); out["best"].append(first["oracle"])
    return {k: np.array(v, float) for k, v in out.items()}


def interval(x: np.ndarray, n: int = 10_000) -> dict:
    w = np.random.default_rng(0).multinomial(len(x), np.full(len(x), 1 / len(x)), size=n) / len(x)
    return {"value": float(x.mean()), "ci": [float(q) for q in np.percentile(w @ x, [2.5, 97.5])]}


def load(results: str, own_run: str, runs: list[str]):
    root = Path(results)
    correct, accepted, usable = defaultdict(dict), {READ: defaultdict(set), REF: defaultdict(set)}, set()
    for run in runs:
        corpus = json.loads((root / f"verify-{run}" / "verify_meta.json").read_text())["corpus_run"]
        for r in load_corpus(results, corpus)[0]:
            correct[r["problem_id"]][r["candidate_id"]] = bool(r["correct"])
        for r in RunLog(f"verify-{run}", results).records():
            if r.strategy in accepted:
                v = parse_verdict(r.response)
                accepted[r.strategy][r.problem_id, r.seed].update([r.candidate_id] if v is True else [])
                if r.strategy == REF and v is not None:
                    usable.add((r.problem_id, r.seed))
    own = {(r["problem_id"], r["seed"]): bool(r["correct"]) for r in _jl(root / own_run / "corpus.jsonl")}
    right = {(r["problem_id"], r["seed"]): bool(r["canonical_accepted"]) for run in runs for r in _jl(root / f"gen-{run}" / "artefact_checks.jsonl") if r["strategy"] == REF}
    if own.keys() != accepted[REF].keys():
        raise ValueError(f"{own_run}: labels for {len(own)} programs, verdicts for {len(accepted[REF])}")
    state = {k: "unusable" if k not in usable else "right" if right[k] else "wrong" for k in own}
    return correct, accepted, own, state


def compare(correct: dict, accepted: dict, own: dict, state: dict) -> dict:
    x = outcomes(correct, accepted, own)
    n = Counter((state[k], ok) for k, ok in own.items())
    share = lambda st: {"programs": n[st, True] + n[st, False], "correct": n[st, True], "share": n[st, True] / (n[st, True] + n[st, False]) if n[st, True] + n[st, False] else None}
    return {"problems": len(correct), "seeds": len({s for _, s in own}), **{k: interval(v) for k, v in x.items()},
            "own_minus_reference": interval(x["own"] - x["reference"]), "own_minus_best": interval(x["own"] - x["best"]), "fallback_minus_reference": interval(x["fallback"] - x["reference"]),
            "fallback_minus_own": interval(x["fallback"] - x["own"]), "own_minus_reading": interval(x["own"] - x["reading"]),
            "none_accepted": sum(not v for v in accepted[REF].values()) / len(accepted[REF]), "labels": {st: share(st) for st in ("right", "wrong", "unusable")}}


def to_markdown(rep: dict) -> str:
    pc, iv = lambda d: f"{100 * d['value']:.1f}", lambda d: f"{100 * d['value']:+.1f} [{100 * d['ci'][0]:+.1f}, {100 * d['ci'][1]:+.1f}]"
    of = lambda d: f"{d['correct']} of {d['programs']}" + (f" ({d['share']:.0%})" if d["share"] is not None else "")
    return "\n".join(["# The verifier's own program against picking one of ten candidates (exploratory)", "", "Share of problems that end with a correct program, in percent. Differences in points with 95% intervals over problems.", "",
                      "| Verifier, problems | own program | picked with its reference | the same, own program if none is accepted | picked by reading | random | best possible | own minus picked with reference | fallback minus own | own minus best possible |",
                      "|---|---|---|---|---|---|---|---|---|---|",
                      *(f"| {k} | " + " | ".join(pc(d[r]) for r in ("own", "reference", "fallback", "reading", "random", "best")) + f" | {iv(d['own_minus_reference'])} | {iv(d['fallback_minus_own'])} | {iv(d['own_minus_best'])} |" for k, d in rep.items()), "",
                      "## Does right on its own inputs mean correct?", "", "References that pass all of the benchmark's tests, by their state in the verdicts.", "", "| Verifier, problems | right on its inputs | wrong on its inputs | unusable |", "|---|---|---|---|",
                      *(f"| {k} | " + " | ".join(of(d["labels"][s]) for s in ("right", "wrong", "unusable")) + " |" for k, d in rep.items())]) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.own_program")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/own-program")
    a = ap.parse_args(argv)
    rep = {k: compare(*load(a.results, own, runs)) for k, (own, runs) in SETS.items() if (Path(a.results) / own / "corpus.jsonl").exists()}
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "own_program.json").write_text(json.dumps(rep, indent=2))
    (out / "own_program.md").write_text(to_markdown(rep))
    print(to_markdown(rep))


if __name__ == "__main__":
    main()
