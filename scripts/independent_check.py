"""The registered comparisons between two verification methods, worked out a second time without the project's own analysis code.

It uses only Python's standard library and imports nothing from `verifier`, so a fault in the shared loading, scoring or bootstrap code would show up
as a difference. It reads the saved replies and labels, takes the verdict from the reply itself, and resamples whole problems with its own random numbers.
Estimates must be equal; the ends of the intervals may differ by a little.

    python scripts/independent_check.py            # needs results/, which is not public; a comparison whose run does not exist is skipped
"""
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

R = Path("results")
REF, READ, PLAIN = "diffref-v2", "direct-swapped", "direct"
UNSEEN = lambda v: (f"verify-mbpp150-unseen-{v}", f"verify-mbpp126-rest-{v}")
TESTS = {  # id: (measure, runs and method of the first side, runs and method of the second side, seeds)
    "H1": ("mcc", ("verify-heldout-mac-x7b",), REF, None, READ, (0,)), "H2": ("far", ("verify-heldout-mac-x7b",), REF, None, READ, (0,)),
    "C1": ("mcc", UNSEEN("x7b"), REF, None, READ, (0,)), "C2": ("far", UNSEEN("x7b"), REF, None, READ, (0,)),
    "M1": ("mcc", UNSEEN("x14b"), REF, None, READ, (0,)), "M2": ("far", UNSEEN("x14b"), REF, None, READ, (0,)),
    "M3": ("mcc", ("verify-heldout-mac-x14b",), REF, None, READ, (0,)), "M4": ("far", ("verify-heldout-mac-x14b",), REF, None, READ, (0,)),
    "X1": ("mcc", ("verify-heldout-mac-xds",), REF, None, READ, (0,)), "X2": ("far", ("verify-heldout-mac-xds",), REF, None, READ, (0,)),
    "X3": ("mcc", UNSEEN("xds"), REF, None, READ, (0,)), "X4": ("mcc", UNSEEN("xds"), REF, None, PLAIN, (0,)),
    "X5": ("mcc", UNSEEN("x7b"), REF, None, PLAIN, (0,)), "X6": ("mcc", UNSEEN("x14b"), REF, None, PLAIN, (0,)), "X7": ("mcc", ("verify-heldout-mac-x14b",), REF, None, PLAIN, (0,)),
    "F1": ("mcc", ("verify-heldout-claude",), REF, None, READ, (0,)), "S1": ("mcc", ("verify-heldout-claude-haiku",), REF, None, READ, (0,)),
    "S2": ("mcc", ("verify-heldout-claude-sonnet",), REF, None, READ, (0,)),
    "G1": ("mcc", ("verify-heldout-haiku-gen-x7b", "verify-lcb50-haiku-gen-x7b"), REF, None, READ, (0,)),
    "F2": ("far", ("verify-heldout-claude",), REF, ("verify-heldout-mac-x7b",), REF, (0, 1, 2)), "R1": ("far", ("verify-mbpp100-claude",), REF, ("verify-mbpp100-mac-x7b",), REF, (0, 1, 2)),
    "R2": ("far", ("verify-lcb50-claude",), REF, ("verify-lcb50-mac-x7b",), REF, (0, 1, 2)),
}
MAKERS = {  # who writes, who checks: test -> (runs with the examples on the programs and on the references, model -> (its graded programs, the runs with its references))
    "W1": ("he", ("gen-examples-refs-heldout",), {"7B": ("own-heldout-x7b", ("gen-heldout-mac-x7b",)), "DeepSeek": ("own-heldout-xds", ("gen-heldout-mac-xds",)), "Haiku": ("own-heldout-haiku", ("gen-heldout-claude-haiku",)),
                                                  "Sonnet": ("own-heldout-sonnet", ("gen-heldout-claude-sonnet",)), "Opus": ("own-heldout-opus", ("gen-heldout-claude",))}),
    "W2": ("mbpp", ("gen-examples-refs-mbpp150", "gen-examples-refs-mbpp126"), {m: (f"own-mbpp276-{v}", tuple(f"gen-{r}-{v}{e}" for r in ("mbpp150-unseen", "mbpp126-rest") for e in ("", "-s12"))) for m, v in (("7B", "x7b"), ("DeepSeek", "xds"))}),
}


def accepted(reply: str) -> bool:
    """The last line that names a verdict decides; no verdict means reject."""
    said = [w for line in reply.splitlines() if "VERDICT:" in line.upper() for w in [line.upper().split("VERDICT:")[-1].strip(" *`.")]]
    word = said[-1] if said else reply.strip().upper()
    return word.startswith("CORRECT")


def counts(runs: tuple, method: str, seeds: tuple) -> dict[str, list[int]]:
    """problem -> [correct accepted, correct rejected, incorrect accepted, incorrect rejected]"""
    out, seen = defaultdict(lambda: [0, 0, 0, 0]), set()
    for run in runs:
        corpus = json.loads((R / run / "verify_meta.json").read_text())["corpus_run"]
        good = {}
        with open(R / corpus / "corpus.jsonl") as f:
            for line in f:
                c = json.loads(line)
                good[c["problem_id"], c["candidate_id"]] = c["correct"]
        with open(R / run / "log.jsonl") as f:
            for line in f:
                d = json.loads(line)
                if d["strategy"] == method and d["seed"] in seeds:
                    key = (d["problem_id"], d["candidate_id"])
                    assert (run, *key, d["seed"]) not in seen, "a verdict counted twice"
                    seen.add((run, *key, d["seed"]))
                    out[run.split("-")[1] + d["problem_id"]][(0 if good[key] else 2) + (0 if accepted(d["response"]) else 1)] += 1
        if len({k for k in seen if k[0] == run}) != len(good) * len(seeds):
            raise FileNotFoundError(f"{run} is not finished for {method}")
    return dict(out)


def pipelines() -> dict[str, dict[str, list[float]]]:
    """L5 to L7: problem -> [solved by the first pipeline, by the second], each start a third. The rule of every pipeline is written out here once more."""
    rows = lambda path: [json.loads(x) for x in open(R / path)]
    out = {"L5": {}, "L6": {}, "L7": {}}
    for key, readings in (("he", ("verify-heldout-mac-x7b",)), ("mb", UNSEEN("x7b"))):
        try:
            right = {s: {(c["problem_id"], c["candidate_id"]): c["correct"] for c in rows(f"pipe-{s}-{key}/corpus.jsonl")} for s in ("first", "again1", "again2", "told1", "told2")}
            by_ref = {s: {(d["problem_id"], d["candidate_id"]): accepted(d["response"]) for d in rows(f"gen-pipe-{s}-{key}-x7b/exec_records.jsonl")} for s in ("first", "again1", "told1")}
            read = {(d["problem_id"], "s" + d["candidate_id"][5:]): accepted(d["response"]) for r in readings for d in rows(f"{r}/log.jsonl") if d["strategy"] == READ and d["seed"] == 0 and d["candidate_id"] in ("T0.8-0", "T0.8-1", "T0.8-2")}
            read2 = {(d["problem_id"], d["candidate_id"]): accepted(d["response"]) for d in rows(f"verify-pipe-again1-{key}-x7b/log.jsonl")}
        except FileNotFoundError:
            return {}
        for c in right["first"]:
            blind = right["again2"][c]
            reference = right["first"][c] if by_ref["first"][c] else right["again1"][c] if by_ref["again1"][c] else blind
            reading = right["first"][c] if read[c] else right["again1"][c] if read2[c] else blind
            told = right["first"][c] if by_ref["first"][c] else right["told1"][c] if by_ref["told1"][c] else right["told2"][c]
            for k, a, b in (("L5", reference, reading), ("L6", reference, blind), ("L7", told, reference)):
                x = out[k].setdefault(key + c[0], [0.0, 0.0])
                x[0] += a / 3
                x[1] += b / 3
    return out


def who_checks(test: str, n: int = 2000) -> tuple[float, float, float]:
    """W1 and W2. Of the wrong programs that pass the printed examples, the share that a reference of another seed stops: the mean of the pairs in which one model
    wrote both, minus the mean of the other pairs. A reference that fails an example itself, or does not run, stops nothing."""
    key, on_refs, makers = MAKERS[test]
    rows = lambda run, name="exec_records.jsonl": [json.loads(x) for x in open(R / run / name)]
    names, pairs = list(makers), [(a, b) for a in makers for b in makers]
    shown = {(r["problem_id"], r["candidate_id"]): r["verdict"] is True for r in rows(f"gen-examples-writers-{key}")}
    honest = {(r["problem_id"], r["candidate_id"]): r["verdict"] is True for run in on_refs for r in rows(run)}
    with_examples = {p for p, _ in honest}
    found = {}  # problem -> for every pair (writer, checker): stopped, wrong programs met
    for checker in names:
        rejects = {(r["problem_id"], r["candidate_id"], r["seed"]) for r in rows(f"gen-writers-{key}-{checker}") if r["verdict"] is False}
        for writer in names:
            for c in rows(makers[writer][0], "corpus.jsonl"):
                p, seed = c["problem_id"], int(c["candidate_id"].split("-s")[1])
                box = found.setdefault(p, {q: [0, 0] for q in pairs})[writer, checker]
                if c["correct"] or p in with_examples and not shown[p, f"{writer}-s{seed}"]:
                    continue
                for other in {0, 1, 2} - {seed}:
                    own = [honest[p, f"{run}-s{other}"] for run in makers[checker][1] if (p, f"{run}-s{other}") in honest]
                    assert len(own) == (p in with_examples), "every reference is run on the examples once"
                    box[0] += all(own) and (p, f"{writer}-s{seed}", other) in rejects
                    box[1] += 1

    def contrast(problems):
        share = {q: (sum(found[p][q][0] for p in problems), sum(found[p][q][1] for p in problems)) for q in pairs}
        if not all(met for _, met in share.values()):
            return None  # a draw in which some pair met no wrong program
        mean = lambda same: (lambda v: sum(v) / len(v))([stop / met for (a, b), (stop, met) in share.items() if (a == b) == same])
        return mean(True) - mean(False)

    rng, all_problems, draws = random.Random(7), sorted(found), []
    matter = {p for p in found if any(met for _, met in found[p].values())}
    while len(draws) < n:
        d = contrast([p for p in rng.choices(all_problems, k=len(all_problems)) if p in matter])
        draws += [d] if d is not None else []
    draws.sort()
    return contrast(all_problems), draws[int(0.025 * n)], draws[int(0.975 * n) - 1]


def measure(name: str, t: list[int]) -> float:
    if name == "solved":  # for L5 to L7: [solved by the pipeline, problems]
        return t[0] / t[1]
    tp, fn, fp, tn = t
    if name == "far":
        return fp / (fp + tn)
    return (tp * tn - fp * fn) / math.sqrt((tp + fn) * (fp + tn) * (tp + fp) * (fn + tn)) if (tp + fp) * (fn + tn) else 0.0


def compare(name: str, a: dict, b: dict, n: int = 2000) -> tuple[float, float, float]:
    assert a.keys() == b.keys(), "the two sides cover different problems"
    rng, keys = random.Random(7), sorted(a)
    total = lambda d, ks: [sum(d[k][i] for k in ks) for i in range(len(d[ks[0]]))]
    diff = lambda ks: measure(name, total(a, ks)) - measure(name, total(b, ks))
    draws = sorted(diff(rng.choices(keys, k=len(keys))) for _ in range(n))
    return diff(keys), draws[int(0.025 * n)], draws[int(0.975 * n) - 1]


def main() -> int:
    saved = Path("reports/multiplicity/multiplicity.json")
    saved = json.loads(saved.read_text()) if saved.exists() else {}
    bad = 0
    print("| test | second calculation | the project's analysis | largest difference |\n|---|---|---|---|")
    pipes = pipelines()
    for k in [*TESTS, *pipes, *MAKERS]:
        try:
            if k in pipes:
                d, lo, hi = compare("solved", *({p: [x[side], 1] for p, x in pipes[k].items()} for side in (0, 1)))
            elif k in MAKERS:
                d, lo, hi = who_checks(k)
            else:
                name, runs, method, other_runs, other, seeds = TESTS[k]
                d, lo, hi = compare(name, counts(runs, method, seeds), counts(other_runs or runs, other, seeds))
        except FileNotFoundError:
            continue
        s = saved.get(k)
        gap = max(abs(d - s["estimate"]) * 1e6, abs(lo - s["ci"][0]), abs(hi - s["ci"][1])) if s else 0  # the estimate has to be the same to the sixth digit
        bad += gap > 0.02
        print(f"| {k} | {d:+.3f} [{lo:+.3f}, {hi:+.3f}] | " + (f"{s['estimate']:+.3f} [{s['ci'][0]:+.3f}, {s['ci'][1]:+.3f}] | {gap:.3f} |" if s else "not in the correction (no direction predicted) | - |"))
    print("\nAll agree." if not bad else f"\n{bad} differ.")
    return bad


if __name__ == "__main__":
    sys.exit(main())
