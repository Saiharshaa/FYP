"""Checks added after an outside reading of the report (exploratory, 2026-12-23; logged runs only, no new calls).

1. all_problems: the 7B's reference against its reading on every problem used, three seeds (539 problems; the report had pooled 263).
2. livecodebench: the 1.5B wrote almost no correct code there, so its false-reject rate rests on 38 candidates. Claude Haiku's code for the
   same problems, judged by the same references, adds 470 correct candidates. A reference that rejects every correct candidate of a problem
   counts as wrong here, because LiveCodeBench publishes no official solutions.
3. break_even: a wrong reference has a total error s + d of its own, about 1 for the open models, which is no better than a coin. The
   reference therefore beats reading only if enough references are right: more than 1 - (reading - (g + e)) / ((s + d) - (g + e)).
   The rows for the 276 unused MBPP+ problems were added on 2026-12-24, after M1 and M2 (7B: three seeds; 14B: its only seed).
   shared_mistakes is the share of false accepts whose reference was wrong too, with the number of problems behind each part.
   accept_gap, for the unused problems, is s - g: how much more incorrect code a wrong reference accepts than a right one. For the other
   runs it is in reports/*/oracle_errors.json. The intervals of the needed share, and both intervals on LiveCodeBench, were added on
   2026-12-29: the needed share is an estimate too, and a wide one.
4. reject_everything: what the repair loop would have solved with no verifier at all, sending every answer back twice, estimated from the
   repairs that were made. It was not run.
5. deepseek: the comparison of X1 with all three reference runs.
6. special_tasks: the MBPP+ problems on which the benchmark compares outputs more leniently than the harness.
7. size: the 14B against the 7B on the 276 unused MBPP+ problems, by reading and with a reference, seed 0 (added on 2026-12-24), and on the
   123 held-out HumanEval+ problems (added on 2026-12-28 with the registered runs X3, X4, M3 and M4). gain is what a reference adds to
   the 14B's MCC minus what it adds to the 7B's (added on 2026-12-30, after the result of M3).
8. selection_unused: the share of the selection gain captured on the same 276 problems, and a majority vote over the 7B's three seeds
   (added on 2026-12-24; the report had given the held-out problems only). selection_heldout: the same for the 123 held-out problems
   (added on 2026-12-30, after the result of M3).
9. crashes: whether a verifier catches crashes more often than wrong outputs, on each set of problems, split by whether the
   benchmark's original tests already catch the bug (added on 2026-12-24).

10. open_three_seeds: seeds 0-2 of both strategies for the 7B and DeepSeek on both older benchmarks (planned on 2026-12-28).

Runs that do not exist yet, or are not finished, are left out.

    python -m verifier.analysis.late_checks --out reports/late-checks
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from verifier.analysis import review_tables, strict_compare
from verifier.analysis.by_category import _ci
from verifier.analysis.compare import load_items, paired
from verifier.analysis.error_model import RUNS, add, count, load, model, recurring
from verifier.analysis.metrics import Item, majority_vote, score
from verifier.analysis.selection import evaluate, problem_outcome, summarise
from verifier.harness.runlog import RunLog
from verifier.harness.verify import load_corpus
from verifier.strategies import parse_verdict

READ, REF, PLAIN, S3 = "direct-swapped", "diffref-v2", "direct", [0, 1, 2]
FIRST = ["verify-pilot-mac-x7b", "verify-heldout-mac-x7b", "verify-mbpp100-mac-x7b"]
UNSEEN = ["verify-mbpp150-unseen-x7b", "verify-mbpp126-rest-x7b"]
UNUSED = {f"{n}, MBPP+ unused": [(f"verify-{p}-{v}", f"gen-{p}-{v}", f"{p}-q15b") for v in vs for p in ("mbpp150-unseen", "mbpp126-rest")]
          for n, vs in (("Qwen 7B", ("x7b", "x7b-s12")), ("Qwen 14B", ("x14b",)), ("DeepSeek", ("xds",)))}
LATER = {"Qwen 14B, held-out": [("verify-heldout-mac-x14b", "gen-heldout-mac-x14b", "heldout-mac-q15b")]}  # run on 2026-12-28; no official solutions
LCB = {"1.5B": "verify-lcb50-mac-x7b", "Haiku": "verify-lcb50-haiku-gen-x7b"}


def finished(results: str, parts: list[tuple[str, str, str]]) -> bool:
    """Whether the references of every (verify, gen, corpus) have been executed and merged."""
    done = lambda verify, gen: (Path(results) / gen / "artefact_checks.jsonl").exists() and (Path(results) / verify / "log.jsonl").exists() and any(x.strategy == REF for x in RunLog(verify, results).records())
    return all(done(verify, gen) for verify, gen, _ in parts)


def available(results: str, runs: dict) -> dict:
    return {name: parts for name, parts in runs.items() if finished(results, parts)}


def slim(r: dict) -> dict:
    return {"problems": r["n_problems"], "judgements": r["n_items"],
            **{m: {"reference": r[m]["a"], "reading": r[m]["b"], "diff": r[m]["diff"], "ci": list(r[m]["diff_ci95"])} for m in ("mcc", "far", "frr")}}


def all_problems(results: str) -> dict:
    get = lambda s: load_items(results, FIRST, s, S3) + load_items(results, UNSEEN, s, [0]) + load_items(results, [u + "-s12" for u in UNSEEN], s, [1, 2])
    a, b = get(REF), get(READ)
    part = lambda xs, t: [x for x in xs if t in x.problem_id]
    return {"all": slim(paired(a, b)), "HumanEval+": slim(paired(part(a, "HumanEval/"), part(b, "HumanEval/"))), "MBPP+": slim(paired(part(a, "Mbpp/"), part(b, "Mbpp/")))}


def special_tasks(results: str) -> dict:
    """EvalPlus accepts any order of items on seven MBPP+ problems and any result that is not None on three. The harness asks for equal outputs,
    so it rejects some correct code there."""
    from evalplus.data import get_mbpp_plus
    from evalplus.eval._special_oracle import MBPP_OUTPUT_NOT_NONE_TASKS, MBPP_OUTPUT_SET_EQ_TASKS
    names = {*MBPP_OUTPUT_NOT_NONE_TASKS, *MBPP_OUTPUT_SET_EQ_TASKS}
    special = {k for k, v in get_mbpp_plus().items() if v["entry_point"] in names}
    pid = lambda i: i.problem_id.split(":")[-1]
    out = {"special_problems": len(special)}
    for name, get in (("first 100", lambda s: load_items(results, FIRST[2], s, S3)),
                      ("276 unused", lambda s: load_items(results, UNSEEN, s, [0]) + load_items(results, [r + "-s12" for r in UNSEEN], s, [1, 2]))):
        a, b = get(REF), get(READ)
        rejected = [i for i in a if i.correct and i.verdict is not True]
        rest = lambda xs: [i for i in xs if pid(i) not in special]
        out[name] = {"special_problems": len({pid(i) for i in a} & special), "false_rejects": len(rejected), "on_special": sum(pid(i) in special for i in rejected),
                     "mcc_gain": slim(paired(a, b))["mcc"], "mcc_gain_without_them": slim(paired(rest(a), rest(b)))["mcc"]}
    return out


def gain_difference(a_large, b_large, a_small, b_small) -> dict:
    """What a reference (a) adds to the MCC of reading (b) for the larger model, minus the same for the smaller one. All four judged the same candidates."""
    per = defaultdict(lambda: ([], [], [], []))
    for k, items in enumerate((a_large, b_large, a_small, b_small)):
        for i in items:
            per[i.problem_id][k].append(i)
    mcc = lambda ps, k: score([i for p in ps for i in per[p][k]])["mcc"]
    f = lambda ps: mcc(ps, 0) - mcc(ps, 1) - mcc(ps, 2) + mcc(ps, 3)
    return {"diff": f(list(per)), "ci": list(_ci({p: [p] for p in per}, f))}


def size(results: str, runs: dict | None = None) -> dict:
    runs = runs or {v: [part[0] for part in UNUSED[f"Qwen {v}, MBPP+ unused"]][:2] for v in ("14B", "7B")}
    out = {}
    for name, s in (("reading", READ), ("reference", REF), ("reading, CORRECT first", PLAIN)):
        sides = [load_items(results, runs[v], s, [0]) for v in ("14B", "7B")]
        if s == PLAIN and not all(sides):  # the other order of the answers was run later (X5 to X7)
            continue
        r = paired(*sides)
        out[name] = {m: {"14B": r[m]["a"], "7B": r[m]["b"], "diff": r[m]["diff"], "ci": list(r[m]["diff_ci95"])} for m in ("mcc", "far", "frr")}
    for name, s in (("gain", READ), ("gain, CORRECT first", PLAIN)):
        if name == "gain" or "reading, CORRECT first" in out:
            out[name] = gain_difference(*(load_items(results, runs[v], x, [0]) for v in ("14B", "7B") for x in (REF, s)))
    return out


def size_heldout(results: str) -> dict | None:
    if not available(results, LATER):
        return None
    return size(results, {"14B": ["verify-heldout-mac-x14b"], "7B": ["verify-heldout-mac-x7b"]})


def selection_unused(results: str) -> dict:
    return captured_gain(results, ("mbpp150-unseen-q15b", "mbpp126-rest-q15b"), {n: UNUSED[f"{full}, MBPP+ unused"] for n, full in (("7B", "Qwen 7B"), ("14B", "Qwen 14B"), ("DeepSeek", "DeepSeek"))})


def selection_heldout(results: str) -> dict:
    return captured_gain(results, ("heldout-mac-q15b",), {"7B": [RUNS["Qwen 7B, held-out"]], "14B": LATER["Qwen 14B, held-out"], "DeepSeek": [RUNS["DeepSeek, held-out"]]})


def captured_gain(results: str, corpora: tuple[str, ...], verifiers: dict[str, list[tuple[str, str, str]]]) -> dict:
    rows = [r for corpus in corpora for r in load_corpus(results, corpus)[0]]
    by, key = defaultdict(list), lambda r: (r["problem_id"], r["candidate_id"])
    for r in rows:
        by[r["problem_id"]].append(r)
    outcomes = lambda sets: {p: [problem_outcome([bool(c["correct"]) for c in cs], [s[key(c)] is True for c in cs]) for s in sets] for p, cs in by.items()}
    captured = lambda o, ps: summarise([x for p in ps for x in o[p]])["gain_captured"]
    out = {}
    for name, parts in verifiers.items():
        if not finished(results, parts):
            continue
        sets = {s: defaultdict(dict) for s in (READ, REF, PLAIN)}
        for verify, _, _ in parts:
            for x in RunLog(verify, results).records():
                if x.strategy in sets:
                    sets[x.strategy][x.seed][x.problem_id, x.candidate_id] = parse_verdict(x.response)
        sets[PLAIN] = {k: x for k, x in sets[PLAIN].items() if len(x) == len(rows)}  # the other reading prompt: later runs, and one may still be under way
        d = {}
        for label, s in (("reading", READ), ("reference", REF), *([("reading_correct_first", PLAIN)] if sets[PLAIN] else [])):
            v = [sets[s][k] for k in sorted(sets[s])]
            if any(len(x) != len(rows) for x in v):
                raise ValueError(f"{name}, {label}: a seed does not cover every candidate")
            e = evaluate(rows, v, 2000)
            m = score([Item(r["problem_id"], r["candidate_id"], bool(r["correct"]), x[key(r)]) for x in v for r in rows])
            d[label] = {"seeds": len(v), "youden_j": 1 - m["far"] - m["frr"], "gain_captured": e["gain_captured"], "ci": list(e["ci95"]["gain_captured"])}
            if len(v) == 3:
                vote = {k: majority_vote([x[k] for x in v]) for k in v[0]}
                items = lambda x: [Item(r["problem_id"], r["candidate_id"], bool(r["correct"]), x[key(r)]) for r in rows]
                part = lambda i: {m: score(i)[m] for m in ("mcc", "far", "frr")}
                d[label]["votes"] = {"single": part([i for x in v for i in items(x)]), "vote": part(items(vote))}
        a, b = (outcomes([sets[s][k] for k in sorted(sets[s])]) for s in (REF, READ))
        d["difference"] = {"diff": captured(a, by) - captured(b, by), "ci": list(_ci({p: [p] for p in by}, lambda ps: captured(a, ps) - captured(b, ps)))}
        out[name] = d
    return out


CRASH_SETS = {
    "Qwen 7B, HumanEval+": ["verify-pilot-mac-x7b", "verify-heldout-mac-x7b"],
    "Qwen 7B, MBPP+ first 100": ["verify-mbpp100-mac-x7b"],
}  # and the runs on the unused problems, see crashes()


def crash_rates(xs) -> dict:
    """Accepted share of crashes and of wrong outputs. xs: (category, passes the original tests, accepted)."""
    out = {}
    for name, keep in (("all", (True, False)), ("obvious", (False,)), ("subtle", (True,))):
        out[name] = {}
        for label, category in (("crash", "error"), ("wrong_output", "wrong_output")):
            ys = [accepted for c, passes, accepted in xs if c == category and passes in keep]
            out[name][label] = {"n": len(ys), "far": sum(ys) / len(ys) if ys else None}
    return out


def crashes(results: str) -> dict:
    out = {}
    for name, runs in {**CRASH_SETS, **{name: [verify for verify, _, _ in parts] for name, parts in available(results, UNUSED).items()}}.items():
        bad, by = {}, {READ: defaultdict(list), REF: defaultdict(list)}
        for verify in runs:
            corpus = json.loads((Path(results) / verify / "verify_meta.json").read_text())["corpus_run"]
            bad.update({(r["problem_id"], r["candidate_id"]): (r["failure_category"], r["base_status"] == "pass")
                        for r in load_corpus(results, corpus)[0] if not r["correct"]})
            for x in RunLog(verify, results).records():
                if x.strategy in by and (x.problem_id, x.candidate_id) in bad:
                    by[x.strategy][x.problem_id].append((*bad[x.problem_id, x.candidate_id], parse_verdict(x.response) is True))
        kinds = list(bad.values())
        d = {"crashes": sum(c == "error" for c, _ in kinds), "crashes_subtle": sum(c == "error" and s for c, s in kinds), "strategies": {}}
        for label, s in (("reading", READ), ("reference", REF)):
            pooled = lambda ps: [x for p in ps for x in by[s][p]]

            def gap(ps):
                a, b = (crash_rates(pooled(ps))["all"][k]["far"] for k in ("crash", "wrong_output"))
                return None if a is None or b is None else a - b
            d["strategies"][label] = {**crash_rates(pooled(by[s])), "gap": gap(by[s]), "gap_ci": list(_ci({p: [p] for p in by[s]}, gap))}
        out[name] = d
    return out


def total(items) -> tuple[float, float]:
    bad, good = [i for i in items if not i.correct], [i for i in items if i.correct]
    return sum(i.verdict is True for i in bad) / len(bad), sum(i.verdict is not True for i in good) / len(good)


def livecodebench(results: str) -> dict:
    """Both generators' code together: the candidates of one problem share its three references, so problems are resampled."""
    strip = lambda i, g: type(i)(i.problem_id.split(":", 1)[1], f"{g}/{i.candidate_id}", i.correct, i.verdict)
    get = lambda s, seeds: [strip(i, g) for g, run in LCB.items() for i in load_items(results, run, s, seeds)]
    out = {"seed 0": slim(paired(get(REF, [0]), get(READ, [0])))}
    haiku = [strip(i, "Haiku") for i in load_items(results, LCB["Haiku"], REF, S3)]
    state = defaultdict(list)
    for i in haiku:
        if i.correct:
            state[i.problem_id, i.candidate_id.rsplit("#s", 1)[1]].append(i.verdict)
    kind = {k: "right" if any(v is True for v in vs) else "unusable" if all(v is None for v in vs) else "wrong" for k, vs in state.items()}
    counts = {k: sum(v == k for v in kind.values()) for k in ("right", "wrong", "unusable")}
    items = [i for i in get(REF, S3) if (i.problem_id, i.candidate_id.rsplit("#s", 1)[1]) in kind]
    by = defaultdict(list)
    for i in items:
        by[kind[i.problem_id, i.candidate_id.rsplit("#s", 1)[1]]].append(i)
    out["references"] = counts
    out["three seeds"] = dict(zip(("far", "frr"), total(items)))
    out["three seeds"]["reading, seed 0"] = dict(zip(("far", "frr"), total(get(READ, [0]))))
    out["by reference"] = {k: dict(zip(("far", "frr"), total(v))) for k, v in by.items() if any(i.correct for i in v) and any(not i.correct for i in v)}
    per = defaultdict(list)
    for i in items:
        per[i.problem_id].append(i)
    stat = lambda xs: sum(total(xs)) if any(i.correct for i in xs) and any(not i.correct for i in xs) else None
    out["total error, reference"] = {"value": sum(total(items)), "ci": _ci(per, stat)}
    return out


def deepseek(results: str) -> dict:
    """All three of DeepSeek's reference runs against its one run of reading (the registered X1 used seed 0 on both sides)."""
    verify, gen, corpus = RUNS["DeepSeek, held-out"]
    per = {p: [strict_compare.count(d)] for p, d in strict_compare.load(results, verify, gen, corpus).items()}
    d = strict_compare._paired(per, REF, READ)
    return {m: {"diff": v[0], "ci": v[1:]} for m, v in d.items()}


def three_seed_runs(v: str) -> dict:
    """The runs that together hold seeds 0-2 of both strategies. DeepSeek's first held-out run read the code with seed 0 only."""
    held = f"verify-heldout-mac-{v}"
    return {"HumanEval+ held-out": [held] + ([held + "-s12"] if v == "xds" else []),
            "MBPP+ unused": [f"verify-{p}-{v}{s}" for p in ("mbpp150-unseen", "mbpp126-rest") for s in ("", "-s12")]}


def open_three_seeds(results: str, verifiers=(("7B", "x7b"), ("DeepSeek", "xds"))) -> dict | None:
    """Reference against reading over seeds 0-2 on both sides, on both older benchmarks (planned on 2026-12-28 for DeepSeek, descriptive)."""
    if not finished(results, [(f"verify-{p}-xds-s12", f"gen-{p}-xds-s12", "") for p in ("mbpp150-unseen", "mbpp126-rest")]):
        return None
    out = {}
    for name, v in verifiers:
        for b, runs in three_seed_runs(v).items():
            d = {READ: {}, REF: {}}
            for run in runs:
                got = review_tables.verdicts(results, run)
                for s in d:
                    if d[s].keys() & got.get(s, {}).keys():
                        raise ValueError(f"{run}: verdicts counted twice")
                    d[s].update(got.get(s, {}))
            if d[READ].keys() != d[REF].keys() or {k[2] for k in d[REF]} != {0, 1, 2}:
                raise ValueError(f"{name}, {b}: the two strategies do not cover the same candidates over three seeds")
            out[f"{name}, {b}"] = {"problems": len({k[0] for k in d[REF]}), "judgements": len(d[REF]), **review_tables.paired(d[REF], d[READ])}
    return out


def needed(reading: float, right: float, wrong: float) -> float:
    """Share of right references at which the reference's total error equals that of reading (an unusable reference counts as wrong)."""
    return 1 - (reading - right) / (wrong - right)


def shared_mistakes(counts: list) -> dict:
    """False accepts whose reference was wrong (the verifier's own mistake) or right (no input exposed the bug)."""
    n = {st: sum(c["ref", False, st, True] for c in counts) for st in ("wrong", "right")}
    total = sum(n.values())
    return {"share": n["wrong"] / total if total else None, "false_accepts": total,
            "problems": {st: sum(1 for c in counts if c["ref", False, st, True]) for st in n}}


def lcb_counts(results: str) -> dict[str, Counter]:
    """The break-even counts per LiveCodeBench problem, with the states of the references as in livecodebench()."""
    where = lambda i: (i.problem_id.split(":", 1)[1], i.candidate_id.rsplit("#s", 1)[1])
    get = lambda s, seeds: [i for run in LCB.values() for i in load_items(results, run, s, seeds)]
    seen = defaultdict(list)
    for i in load_items(results, LCB["Haiku"], REF, S3):
        if i.correct:
            seen[where(i)].append(i.verdict)
    kind = {k: "right" if any(v is True for v in vs) else "unusable" if all(v is None for v in vs) else "wrong" for k, vs in seen.items()}
    per = defaultdict(Counter)
    for (p, _), k in kind.items():
        per[p]["n", k] += 1
    for i in get(REF, S3):
        if where(i) in kind:
            per[where(i)[0]]["ref", kind[where(i)], i.correct, i.verdict is True] += 1
    for i in get(READ, [0]):
        per[i.problem_id.split(":", 1)[1]]["read", i.correct, i.verdict is True] += 1
    return dict(per)


def lcb_margin(counts: list[Counter]) -> dict | None:
    c = add(counts)
    rate = lambda *k: c[(*k, True)] / (c[(*k, True)] + c[(*k, False)])
    try:
        error = lambda *k: rate(*k, False) + 1 - rate(*k, True)
        share = c["n", "right"] / sum(c["n", k] for k in ("right", "wrong", "unusable"))
        need = needed(error("read"), error("ref", "right"), error("ref", "wrong"))
    except ZeroDivisionError:  # a resample without a wrong reference, or without a correct candidate
        return None
    return {"share": share, "needed": need, "margin": share - need}


def break_even(results: str, lcb: dict) -> dict:
    def stat(kind):
        def f(counts):
            c = add(counts)
            m = model(c)
            if None in (m["s"], m["d"], m["g"], m["e"]) or "error_reading" not in m or m["s"] + m["d"] == m["g"] + m["e"]:
                return None
            n = lambda st: sum(c["ref", ok, st, acc] for ok in (True, False) for acc in (True, False))
            share = n("right") / sum(map(n, ("right", "wrong", "unusable")))
            need = needed(m["error_reading"], m["g"] + m["e"], m["s"] + m["d"])
            return {"share": share, "needed": need, "margin": share - need}[kind]
        return f
    def gap(counts):
        m = model(add(counts))
        return None if None in (m["s"], m["g"]) else m["s"] - m["g"]
    out = {}
    for name, parts in {**{k: [v] for k, v in RUNS.items()}, **available(results, UNUSED), **available(results, LATER)}.items():
        rows = defaultdict(list)  # one problem can be spread over runs with different seeds
        refs = Counter()
        for part in parts:
            for p, rs in load(results, *part).items():
                rows[p] += rs
                refs.update({r["seed"]: r["state"] for r in rs if r["state"]}.values())
        per = {p: [count(rs)] for p, rs in rows.items()}
        counts = [x[0] for x in per.values()]
        m = model(add(counts))
        seeds = {r["seed"] for rs in rows.values() for r in rs if r["state"]}
        out[name] = {"wrong_reference_total_error": m["s"] + m["d"], "right_reference_total_error": m["g"] + m["e"], "reading": m["error_reading"],
                     **{k: stat(k)([x[0] for x in per.values()]) for k in ("share", "needed", "margin")}, "margin_ci": _ci(per, stat("margin")), "needed_ci": _ci(per, stat("needed")),
                     "references": dict(refs), "s": m["s"], "g": m["g"], "d": m["d"], "e": m["e"],
                     "shared_mistakes": {**shared_mistakes(counts), "ci": _ci(per, lambda x: shared_mistakes(x)["share"])},
                     "recurring": {"share": recurring(add(counts))["share"], "ci": _ci(per, lambda x: (recurring(add(x)) or {}).get("share"))} if len(seeds) == 3 else None}
        if name in UNUSED or name in LATER:
            out[name]["accept_gap"] = {"diff": gap(counts), "ci": _ci(per, gap)}
        if name.split(",")[0] in ("DeepSeek", "Qwen 7B", "Qwen 14B"):  # the other order of the answers, which is the better prompt for DeepSeek and for the 14B on MBPP+ (descriptive)
            other = defaultdict(list)
            for part in parts:
                for p, rs in load(results, *part, reading="direct").items():
                    other[p] += rs
            answers = lambda rows: sum(not r["state"] for rs in rows.values() for r in rs)
            if answers(other) >= answers(rows):  # the run is finished
                per2 = {p: [count(rs)] for p, rs in other.items()}
                counts2 = [x[0] for x in per2.values()]
                out[name]["correct_first"] = {"reading": model(add(counts2))["error_reading"], **{k: stat(k)(counts2) for k in ("needed", "margin")}, "margin_ci": _ci(per2, stat("margin")), "needed_ci": _ci(per2, stat("needed"))}
    b, n = lcb["by reference"], lcb["references"]
    wrong, right, reading = sum(b["wrong"].values()), sum(b["right"].values()), sum(lcb["three seeds"]["reading, seed 0"].values())
    share, need = n["right"] / sum(n.values()), needed(reading, right, wrong)
    out["Qwen 7B, LiveCodeBench"] = {"wrong_reference_total_error": wrong, "right_reference_total_error": right, "reading": reading, "share": share, "needed": need, "margin": share - need}
    per = {p: [c] for p, c in lcb_counts(results).items()}
    pooled = lcb_margin([x[0] for x in per.values()])
    if any(abs(pooled[k] - out["Qwen 7B, LiveCodeBench"][k]) > 1e-9 for k in pooled):
        raise ValueError(f"LiveCodeBench: the counts per problem give {pooled}")
    pick = lambda k: lambda xs: (lcb_margin(xs) or {}).get(k)
    out["Qwen 7B, LiveCodeBench"] |= {f"{k}_ci": _ci(per, pick(k)) for k in ("needed", "margin")}
    return out


def reject_everything(results: str) -> dict:
    state = json.loads((Path(results) / "loop" / "state.json").read_text())
    first = {p: h[0]["correct"] for p, h in state["none"].items()}
    sent = broken = 0
    for c, hs in state.items():
        if c != "none":
            for h in hs.values():
                for x, y in zip(h, h[1:]):
                    sent += x["correct"]
                    broken += x["correct"] and not y["correct"]
    wrong = [p for p in first if not first[p]]
    fixed = [sum(state["oracle"][p][-1]["correct"] and len(state["oracle"][p]) == k for p in wrong) for k in (2, 3)]  # by the first, by the second repair
    # Wilson upper limit, one-sided 97.5%
    z, n, p = 1.96, sent, broken / sent
    upper = (p + z * z / (2 * n) + z * ((p * (1 - p) + z * z / (4 * n)) / n) ** 0.5) / (1 + z * z / n)
    solve = lambda b: sum(first.values()) * (1 - b) ** 2 + fixed[0] * (1 - b) + fixed[1]
    return {"right_first": sum(first.values()), "wrong_first": len(wrong), "fixed_by_round": fixed, "right_sent": sent, "broken": broken, "break_rate": p, "break_rate_upper": upper,
            "solved_estimate": solve(p), "solved_if_never_broken": solve(0), "solved_at_upper_break_rate": solve(upper), "calls_per_problem": 3,
            "solved": {c: sum(h[-1]["correct"] for h in hs.values()) for c, hs in state.items()},
            "calls": {c: sum(len(h) for h in hs.values()) / len(hs) for c, hs in state.items()}}


def to_markdown(r: dict) -> str:
    iv = lambda d, k="diff", c="ci", f="+.2f": f"{d[k]:{f}} [{d[c][0]:{f}}, {d[c][1]:{f}}]"
    pc = lambda x: f"{100 * x:.0f}%"
    row = lambda n, d: f"| {n} | {d['problems']} | {iv(d['mcc'])} | {iv(d['far'])} | {iv(d['frr'])} |"
    a, l, j, sp = r["all_problems"], r["livecodebench"], r["reject_everything"], r["special_tasks"]
    n = l["references"]
    L = ["# Later checks (exploratory, 2026-12-23)", "", "Added after an outside reading of the report. They use logged runs only.", "",
         "## The 7B's reference against its reading on every problem", "", "| Problems | n | MCC | false accepts | false rejects |", "|---|---|---|---|---|",
         *[row(k, a[k]) for k in ("all", "HumanEval+", "MBPP+")], row("LiveCodeBench, code of both generators, seed 0", l["seed 0"]), "",
         f"On LiveCodeBench {n['right']} of {sum(n.values())} references were right ({pc(n['right'] / sum(n.values()))}), {n['wrong']} wrong and {n['unusable']} unusable. Right means that it accepts at least one of Haiku's correct candidates.", "",
         "## How often a reference must be right to match reading", "", "| Verifier | needed [95% CI] | right | margin [95% CI] |", "|---|---|---|---|",
         *[f"| {k} | {pc(d['needed'])} [{pc(d['needed_ci'][0])}, {pc(d['needed_ci'][1])}] | {pc(d['share'])} | {iv(d, 'margin', 'margin_ci')} |" for k, d in r["break_even"].items()], "",
         *[f"{k}, with CORRECT first in the reading prompt (descriptive): total error of reading {x['reading']:.2f}, needed {pc(x['needed'])} [{pc(x['needed_ci'][0])}, {pc(x['needed_ci'][1])}], margin {iv(x, 'margin', 'margin_ci')}."
           for k, d in r["break_even"].items() if (x := d.get("correct_first"))], "",
         "## Whose mistake is a false accept?", "", "Share of the reference's false accepts whose reference was wrong too. The others had a right reference and inputs that missed the bug.", "",
         "| Verifier | references right / wrong / unusable | false accepts | with a wrong reference [95% CI] | from problems (wrong / right reference) |", "|---|---|---|---|---|",
         *[f"| {k} | {' / '.join(str(d['references'].get(s, 0)) for s in ('right', 'wrong', 'unusable'))} | {x['false_accepts']} | {pc(x['share'])} [{pc(x['ci'][0])}, {pc(x['ci'][1])}] | {x['problems']['wrong']} / {x['problems']['right']} |"
           for k, d in r["break_even"].items() if (x := d.get("shared_mistakes"))], "",
         "Incorrect code accepted by wrong references minus right ones, in points: " + "; ".join(f"{k} {100 * x['diff']:+.0f} [{100 * x['ci'][0]:.0f}, {100 * x['ci'][1]:.0f}]" for k, d in r["break_even"].items() if (x := d.get("accept_gap"))) + ".", "",
         "## Repair loop without a verifier (estimate, not run)", "",
         f"Sending every answer back twice would solve about {j['solved_estimate']:.0f} of 173 problems ({j['solved_at_upper_break_rate']:.0f} to {j['solved_if_never_broken']}), with {j['calls_per_problem']} calls per problem. "
         f"{j['broken']} of {j['right_sent']} repairs of correct code broke it. The pipelines with a verifier solved " + ", ".join(f"{v} ({k})" for k, v in j["solved"].items()) + ".", "",
         "## DeepSeek, three reference runs against one run of reading", "", f"MCC {iv(r['deepseek_three_reference_seeds']['mcc'])}.", "",
         "## MBPP+ problems that the benchmark compares more leniently", "",
         f"EvalPlus accepts any order of items, or any result other than None, on {sp['special_problems']} problems. The harness asks for equal outputs.", "",
         "| Problems | special | false rejects of the 7B's reference | on special problems | MCC gain | MCC gain without them |", "|---|---|---|---|---|---|",
         *[f"| {k} | {d['special_problems']} | {d['false_rejects']} | {d['on_special']} | {iv(d['mcc_gain'])} | {iv(d['mcc_gain_without_them'])} |" for k, d in sp.items() if k != "special_problems"], "",
         "## The 14B against the 7B on the 276 unused MBPP+ problems (seed 0)", "", "| | MCC, 14B | MCC, 7B | MCC difference | false accepts | false rejects |", "|---|---|---|---|---|---|",
         *[f"| {k} | {d['mcc']['14B']:.2f} | {d['mcc']['7B']:.2f} | {iv(d['mcc'])} | {iv(d['far'])} | {iv(d['frr'])} |" for k, d in r["size"].items() if "mcc" in d], "",
         f"What the reference adds to the MCC, 14B minus 7B: {iv(r['size']['gain'])}" + (f", or {iv(d)} over reading with CORRECT listed first" if (d := r['size'].get('gain, CORRECT first')) else "") + ".", "",
         *(["## The 14B against the 7B on the 123 held-out HumanEval+ problems (seed 0)", "", "| | MCC, 14B | MCC, 7B | MCC difference | false accepts | false rejects |", "|---|---|---|---|---|---|",
            *[f"| {k} | {d['mcc']['14B']:.2f} | {d['mcc']['7B']:.2f} | {iv(d['mcc'])} | {iv(d['far'])} | {iv(d['frr'])} |" for k, d in r["size_heldout"].items() if "mcc" in d], "",
            f"What the reference adds to the MCC, 14B minus 7B: {iv(r['size_heldout']['gain'])}" + (f", or {iv(d)} over reading with CORRECT listed first" if (d := r['size_heldout'].get('gain, CORRECT first')) else "") + ".", ""] if r["size_heldout"] else []),
         *(["## Seeds 0-2 of both strategies", "", "| Verifier, problems | n | MCC | false accepts | false rejects |", "|---|---|---|---|---|",
            *[row(k, {**d, **{m: {"diff": d[m]["diff"], "ci": d[m]["ci"]} for m in ("mcc", "far", "frr")}}) for k, d in r["open_three_seeds"].items()], ""] if r["open_three_seeds"] else []),
         "## Choosing one of ten candidates, 276 unused MBPP+ problems", "", "Share of the possible gain captured (0 is random choice, 1 a perfect oracle).", "",
         "| Verifier | seeds | reading | reference | reference minus reading |", "|---|---|---|---|---|",
         *[f"| {k} | {d['reference']['seeds']} | {iv(d['reading'], 'gain_captured', f='.2f')} | {iv(d['reference'], 'gain_captured', f='.2f')} | {iv(d['difference'])} |" for k, d in r["selection_unused"].items()], "",
         *(["Reading with CORRECT listed first (seed 0): " + "; ".join(f"{k} {iv(d['reading_correct_first'], 'gain_captured', f='.2f')}" for k, d in r["selection_unused"].items() if "reading_correct_first" in d) + ".", ""]
           if any("reading_correct_first" in d for d in r["selection_unused"].values()) else []),
         "A majority vote over the 7B's three seeds: " + "; ".join(f"{k}, MCC {v['single']['mcc']:.2f} single and {v['vote']['mcc']:.2f} by vote" for k in ("reading", "reference") for v in [r["selection_unused"]["7B"][k]["votes"]]) + ".",
         "", "The same on the 123 held-out HumanEval+ problems:", "", "| Verifier | seeds, reading / reference | reading | reference | reference minus reading |", "|---|---|---|---|---|",
         *[f"| {k} | {d['reading']['seeds']} / {d['reference']['seeds']} | {iv(d['reading'], 'gain_captured', f='.2f')} | {iv(d['reference'], 'gain_captured', f='.2f')} | {iv(d['difference'])} |" for k, d in r["selection_heldout"].items()],
         "", "## Crashes against wrong outputs", "", "Share of incorrect code accepted. Obvious bugs fail the benchmark's original tests, subtle ones only the stricter tests.", "",
         "| Verifier, problems | Strategy | crashes | wrong outputs | crashes minus wrong outputs, points | obvious: crash / wrong | subtle: crash / wrong | crashes that are subtle |", "|---|---|---|---|---|---|---|---|",
         *[f"| {n} | {s} | {q['all']['crash']['far']:.0%} | {q['all']['wrong_output']['far']:.0%} | {100 * q['gap']:+.0f} [{100 * q['gap_ci'][0]:+.0f}, {100 * q['gap_ci'][1]:+.0f}] | "
           + " | ".join(f"{q[k]['crash']['far']:.0%} / {q[k]['wrong_output']['far']:.0%}" for k in ("obvious", "subtle")) + f" | {d['crashes_subtle']} of {d['crashes']} |"
           for n, d in r["crashes"].items() for s, q in d["strategies"].items()]]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.late_checks")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/late-checks")
    a = ap.parse_args(argv)
    parts = {"all_problems": all_problems, "livecodebench": livecodebench, "break_even": break_even, "reject_everything": reject_everything,
             "deepseek_three_reference_seeds": deepseek, "special_tasks": special_tasks, "size": size, "size_heldout": size_heldout, "selection_unused": selection_unused, "selection_heldout": selection_heldout,
             "crashes": crashes, "open_three_seeds": open_three_seeds}
    with ProcessPoolExecutor(max_workers=4) as pool:  # the parts do not depend on each other, except that break_even needs livecodebench
        jobs = {k: pool.submit(f, a.results) for k, f in parts.items() if k != "break_even"}
        jobs["break_even"] = pool.submit(break_even, a.results, jobs["livecodebench"].result())
        rep = {k: jobs[k].result() for k in parts}
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "late_checks.json").write_text(json.dumps(rep, indent=2))
    (out / "late_checks.md").write_text(to_markdown(rep))
    print(to_markdown(rep))


if __name__ == "__main__":
    main()
