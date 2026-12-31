"""The registered comparisons between two verification methods, worked out a second time without the project's own analysis code. After them comes the main
exploratory rule: the printed examples first, then a reference that passes them itself, against the examples alone.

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
    "V6": ("makers", ("gen-examples-refs-makers-he",), {m: (f"own-heldout-{v}", (f"gen-heldout-mac-{v}",)) for m, v in (("Gemma", "xgemma"), ("Ministral", "xministral"), ("Phi-4", "xphi"))}),
}
SEEDS = {"V6": {0, 1}}  # the other tests of who writes and who checks have three
SKILL, ASKED = "diffref-openclaw-skill", ("verify-heldout-mac-x7b-openclaw", "direct-openclaw", (0,))
VERSIONS = {  # the 7B in OpenClaw with a skill, against the same model there without one: test -> run with the references, and its seeds
    "O4": ("gen-heldout-mac-x7b-openclaw-skill", (0, 1, 2)), "O6": ("gen-heldout-mac-x7b-openclaw-skill2", (3, 4, 5)), "O8": ("gen-heldout-mac-x7b-openclaw-steps", (6, 7, 8)),
    "O12": ("gen-heldout-mac-x7b-openclaw-agent-renamed", (9, 10, 11)),
}
AGENTS = {"7B": "x7b", "DeepSeek": "xds"}  # O9 and O10: who writes and who checks
HELD, UNUSED = "HumanEval+ held-out", "MBPP+ unused"
SEVEN = {HELD: lambda seeds: [("verify-heldout-mac-x7b", REF, k, "refs-heldout", f"gen-heldout-mac-x7b-s{k}") for k in seeds],
         UNUSED: lambda seeds: [(f"verify-{n}-x7b{e}", REF, k, where, f"gen-{n}-x7b{e}-s{k}") for n, where in (("mbpp150-unseen", "refs-mbpp150"), ("mbpp126-rest", "refs-mbpp126")) for k in seeds for e in ["-s12" if k else ""]]}
RULE = {  # one line per seed: run with the verdicts, method, seed, set of references that the examples were run on, name of the reference there; then where the project saved its numbers
    **{f"7B, {b}, seed {k}": (SEVEN[b]([k]), "checked-reference/three_seeds.json", (b, "by seed", str(k))) for b in SEVEN for k in (0, 1, 2)},
    **{f"7B, {b}, three seeds": (SEVEN[b]([0, 1, 2]), "checked-reference/three_seeds.json", (b,)) for b in SEVEN},
    **{f"7B in OpenClaw, {name}": ([(run, method, k, where, f"x7b-s{k}") for k in seeds], "openclaw-skill/checked.json", (name,)) for name, run, method, seeds, where in (
        ("the skill, first version", "verify-heldout-mac-x7b-openclaw", SKILL, (0, 1, 2), "refs-oc1-he"), ("the skill, second version", "verify-heldout-mac-x7b-openclaw2", SKILL, (3, 4, 5), "refs-oc2-he"),
        ("the skill, third version", "verify-heldout-mac-x7b-openclaw3", SKILL, (6, 7, 8), "refs-team-he"), ("the agent of its own", "verify-heldout-mac-x7b-openclaw4", "diffref-openclaw-agent", (9, 10, 11), "refs-agent-he"))},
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
    """W1, W2 and V6. Of the wrong programs that pass the printed examples, the share that a reference of another seed stops: the mean of the pairs in which one model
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
                for other in SEEDS.get(test, {0, 1, 2}) - {seed}:
                    own = [honest[p, f"{run}-s{other}"] for run in makers[checker][1] if (p, f"{run}-s{other}") in honest]
                    assert len(own) == (p in with_examples), "every reference is run on the examples once"
                    box[0] += all(own) and (p, f"{writer}-s{seed}", other) in rejects
                    box[1] += 1

    return same_minus_other(found, n)


def same_minus_other(found: dict[str, dict], n: int = 2000) -> tuple[float, float, float]:
    """problem -> pair -> [stopped, met]: the mean share stopped in the pairs of one model with itself minus that of the other pairs, with its interval."""
    pairs = list(next(iter(found.values())))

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


def with_skill(refs: str, seeds: tuple) -> dict[str, list[int]]:
    """As `counts`, for a skill: its verdicts come from the sandbox's records of the programs run against its references. No verdict means reject."""
    rows = lambda name, file: [json.loads(x) for x in open(R / name / file)]
    says = {(d["problem_id"], d["candidate_id"], d["seed"]): d["verdict"] is True for d in rows(refs, "exec_records.jsonl") if d["strategy"] in (SKILL, "diffref-openclaw-agent")}
    out = defaultdict(lambda: [0, 0, 0, 0])
    for c in rows("heldout-mac-q15b", "corpus.jsonl"):
        for s in seeds:
            out["heldout" + c["problem_id"]][(0 if c["correct"] else 2) + (0 if says[c["problem_id"], c["candidate_id"], s] else 1)] += 1  # the names of `counts`
    return dict(out)


def right_per_turn(gen: str) -> dict[str, list[int]]:
    """O7 and O11: problem -> [right references, turns]"""
    out = defaultdict(lambda: [0, 0])
    for x in open(R / gen / "artefact_checks.jsonl"):
        d = json.loads(x)
        out[d["problem_id"]][0] += d["canonical_accepted"] is True
        out[d["problem_id"]][1] += 1
    return dict(out)


def agents(key: str = "he", seeds: tuple = (6, 7, 8), corpus: str = "heldout-mac-q15b", rounds: int = 3) -> tuple[dict, dict]:
    """O9: problem -> for every pair (writer, checker): stopped, wrong first answers met. O10: problem -> [starts, a half per writer, that end with a wrong
    accepted answer if the other model checks as well, the same with the examples alone]. A start gets the reference with its own number, O9 uses all of them.
    With rounds=1 only the first answers are read (the rehearsal), and the second part stays empty.
    An answer passes the examples only if it also does so without the problem's import lines (amended before the run)."""
    rows = lambda name, file="exec_records.jsonl": [json.loads(x) for x in open(R / name / file)] if (R / name / file).exists() else []
    if not (R / f"team-xds-{key}-r{rounds - 1}" / "corpus.jsonl").exists() or not (R / f"team-x7b-{key}-r{rounds - 1}" / "corpus.jsonl").exists():
        raise FileNotFoundError("the agents have not finished")
    with_examples = {d["problem_id"] for d in rows(f"gen-examples-{corpus}")}
    honest = {(d["problem_id"], d["candidate_id"]) for d in rows(f"gen-examples-refs-team-{key}") if d["verdict"] is True}
    first, ends, pairs = {}, {}, [(a, b) for a in AGENTS for b in AGENTS]
    for writer, w in AGENTS.items():
        path = defaultdict(list)  # (problem, start) -> for every answer: right, passes the examples, rejected by the other model's reference
        for r in range(rounds):
            run = f"team-{w}-{key}-r{r}"
            if rows(f"gen-examples-{run}") and not rows(f"gen-examples-asis-{run}"):
                raise FileNotFoundError("the examples have not been run again without the problem's import lines")
            passed = set.intersection(*({(d["problem_id"], d["candidate_id"]) for d in rows(name) if d["verdict"] is True} for name in (f"gen-examples-{run}", f"gen-examples-asis-{run}")))
            no = {(m, d["problem_id"], d["candidate_id"], d["seed"]) for m, v in AGENTS.items() for d in rows(f"gen-{run}-{v}") if d["verdict"] is False}
            stops = lambda m, p, c, s: (m, p, c, s) in no and (p not in with_examples or (p, f"{AGENTS[m]}-s{s}") in honest)
            for c in rows(run, "corpus.jsonl"):
                p, name, start = c["problem_id"], c["candidate_id"], int(c["candidate_id"][1:])
                ok, shown = c["correct"], p not in with_examples or (p, name) in passed
                other = next(m for m in AGENTS if m != writer)
                assert len(path[p, start]) == r, "an answer without the one before"
                path[p, start].append((ok, shown, stops(other, p, name, seeds[start])))
                if r == 0:
                    box = first.setdefault(p, {q: [0, 0] for q in pairs})
                    for m in AGENTS:
                        for s in seeds:
                            if not ok and shown:
                                box[writer, m][0] += stops(m, p, name, s)
                                box[writer, m][1] += 1
        for (p, start), answers in path.items() if rounds == 3 else ():
            x = ends.setdefault(p, [0, 0])
            for side, accepts in enumerate((lambda a: a[1] and not a[2], lambda a: a[1])):
                taken = next((a for a in answers if accepts(a)), None)
                assert taken or len(answers) == 3, "a start that ended too early"
                x[side] += (taken is not None and not taken[0]) / (len(AGENTS) * len(seeds))
    return first, ends


def examples_first(lines: list) -> tuple[dict, dict]:
    """Counts as in `counts`, once for the rule and once for the examples alone. A reference that cannot be used, or that fails an example, is ignored."""
    rule, alone = defaultdict(lambda: [0, 0, 0, 0]), defaultdict(lambda: [0, 0, 0, 0])
    read = lambda path: [json.loads(x) for x in path.read_text().splitlines() if x.strip()]
    passes = lambda name: {(x["problem_id"], x["candidate_id"]): x["verdict"] is True for x in read(R / f"gen-examples-{name}" / "exec_records.jsonl")}
    for run, method, seed, where, reference in lines:
        corpus = json.loads((R / run / "verify_meta.json").read_text())["corpus_run"]
        good = {(c["problem_id"], c["candidate_id"]): c["correct"] for c in read(R / corpus / "corpus.jsonl")}
        first, refs, n = passes(corpus), passes(where), 0
        shown = {p for p, _ in first}  # the statements of the other problems print no example
        for d in read(R / run / "log.jsonl"):
            if d["strategy"] == method and d["seed"] == seed:
                p, c = d["problem_id"], d["candidate_id"]
                said, ok = "VERDICT:" in d["response"].upper(), first[p, c] if p in shown else True
                follow = said and (refs[p, reference] if p in shown else True)
                yes, side, n = ok and (accepted(d["response"]) if follow else True), 0 if good[p, c] else 2, n + 1
                rule[run.split("-")[1] + p][side + (not yes)] += 1
                alone[run.split("-")[1] + p][side + (not ok)] += 1
        assert n == len(good), "each program has one verdict"
    return dict(rule), dict(alone)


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


def over_makers(test: str, n: int = 2000) -> tuple[float, float, float]:
    """V1 to V5: the mean over the three new models of the difference between two rules, with the same drawn problems for all of them. The references have the
    seeds 0 and 1, reading has seed 0. V4 takes for each model the order of the answers that is better for it on all the problems."""
    models = []
    for x in ("xgemma", "xministral", "xphi"):
        run = f"verify-heldout-mac-{x}"
        checked, shown = examples_first([(run, REF, k, "refs-makers-he", f"gen-heldout-mac-{x}-s{k}") for k in (0, 1)])
        models.append({"reference": counts((run,), REF, (0, 1)), "first": counts((run,), READ, (0,)), "second": counts((run,), PLAIN, (0,)), "checked": checked, "examples": shown})
    keys = sorted(models[0]["reference"])
    assert all(sorted(d) == keys for m in models for d in m.values()), "the models and rules cover different problems"
    total = lambda d, ks: [sum(d[k][i] for k in ks) for i in range(4)]
    for m in models:
        m["better"] = max((m["first"], m["second"]), key=lambda d: measure("mcc", total(d, keys)))
    name, a, b = {"V1": ("mcc", "reference", "first"), "V2": ("mcc", "reference", "second"), "V3": ("far", "second", "first"), "V4": ("mcc", "examples", "better"), "V5": ("mcc", "checked", "examples")}[test]
    diff = lambda ks: sum(measure(name, total(m[a], ks)) - measure(name, total(m[b], ks)) for m in models) / len(models)
    rng = random.Random(7)
    draws = sorted(diff(rng.choices(keys, k=len(keys))) for _ in range(n))
    return diff(keys), draws[int(0.025 * n)], draws[int(0.975 * n) - 1]


def main() -> int:
    saved = Path("reports/multiplicity/multiplicity.json")
    saved = json.loads(saved.read_text()) if saved.exists() else {}
    bad = 0
    print("| test | second calculation | the project's analysis | largest difference |\n|---|---|---|---|")
    pipes = pipelines()
    for k in [*TESTS, *pipes, *MAKERS, *VERSIONS, "O7", "O9", "O10", "O11", "V1", "V2", "V3", "V4", "V5"]:
        try:
            if k in pipes:
                d, lo, hi = compare("solved", *({p: [x[side], 1] for p, x in pipes[k].items()} for side in (0, 1)))
            elif k in MAKERS:
                d, lo, hi = who_checks(k)
            elif k in VERSIONS:
                d, lo, hi = compare("mcc", with_skill(*VERSIONS[k]), counts(ASKED[:1], *ASKED[1:]))
            elif k in ("O7", "O11"):
                d, lo, hi = compare("solved", *(right_per_turn(f"gen-heldout-mac-x7b-openclaw-{v}") for v in (("steps", "skill2") if k == "O7" else ("agent-renamed", "steps"))))
            elif k in ("V1", "V2", "V3", "V4", "V5"):
                d, lo, hi = over_makers(k)
            elif k == "O9":
                d, lo, hi = same_minus_other(agents()[0])
            elif k == "O10":
                d, lo, hi = compare("solved", *({p: [x[side], 1] for p, x in agents()[1].items()} for side in (0, 1)))
            else:
                name, runs, method, other_runs, other, seeds = TESTS[k]
                d, lo, hi = compare(name, counts(runs, method, seeds), counts(other_runs or runs, other, seeds))
        except FileNotFoundError:
            continue
        s = saved.get(k)
        gap = max(abs(d - s["estimate"]) * 1e6, abs(lo - s["ci"][0]), abs(hi - s["ci"][1])) if s else 0  # the estimate has to be the same to the sixth digit
        bad += gap > 0.02
        print(f"| {k} | {d:+.3f} [{lo:+.3f}, {hi:+.3f}] | " + (f"{s['estimate']:+.3f} [{s['ci'][0]:+.3f}, {s['ci'][1]:+.3f}] | {gap:.3f} |" if s else "not in the correction (no direction predicted) | - |"))
    for k, (rows, file, at) in RULE.items():
        try:
            d, lo, hi = compare("mcc", *examples_first(rows))
            s = json.loads((Path("reports") / file).read_text())
            for name in at:
                s = s[name]
        except (FileNotFoundError, KeyError):
            continue
        s = s["checked minus examples"]
        gap = max(abs(d - s["diff"]) * 1e6, abs(lo - s["ci"][0]), abs(hi - s["ci"][1]))
        bad += gap > 0.02
        print(f"| examples, then checked reference: {k} | {d:+.3f} [{lo:+.3f}, {hi:+.3f}] | {s['diff']:+.3f} [{s['ci'][0]:+.3f}, {s['ci'][1]:+.3f}] | {gap:.3f} |")
    print("\nAll agree." if not bad else f"\n{bad} differ.")
    return bad


if __name__ == "__main__":
    sys.exit(main())
