"""Checks added after an outside reading of the report (exploratory, 2026-12-23; logged runs only, no new calls).

1. all_problems: the 7B's reference against its reading on every problem used, three seeds (539 problems; the report had pooled 263).
2. livecodebench: the 1.5B wrote almost no correct code there, so its false-reject rate rests on 38 candidates. Claude Haiku's code for the
   same problems, judged by the same references, adds 470 correct candidates. A reference that rejects every correct candidate of a problem
   counts as wrong here, because LiveCodeBench publishes no official solutions.
3. break_even: a wrong reference has a total error s + d of its own, about 1 for the open models, which is no better than a coin. The
   reference therefore beats reading only if enough references are right: more than 1 - (reading - (g + e)) / ((s + d) - (g + e)).
   The rows for the 276 unused MBPP+ problems were added on 2026-12-24, after M1 and M2 (7B: three seeds; 14B: its only seed).
   shared_mistakes is the share of false accepts whose reference was wrong too, with the number of problems behind each part.
4. reject_everything: what the repair loop would have solved with no verifier at all, sending every answer back twice, estimated from the
   repairs that were made. It was not run.
5. deepseek: the comparison of X1 with all three reference runs.
6. special_tasks: the MBPP+ problems on which the benchmark compares outputs more leniently than the harness.
7. size: the 14B against the 7B on the 276 unused MBPP+ problems, by reading and with a reference, seed 0 (added on 2026-12-24).

    python -m verifier.analysis.late_checks --out reports/late-checks
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from verifier.analysis import strict_compare
from verifier.analysis.by_category import _ci
from verifier.analysis.compare import load_items, paired
from verifier.analysis.error_model import RUNS, add, count, load, model, recurring

READ, REF, S3 = "direct-swapped", "diffref-v2", [0, 1, 2]
FIRST = ["verify-pilot-mac-x7b", "verify-heldout-mac-x7b", "verify-mbpp100-mac-x7b"]
UNSEEN = ["verify-mbpp150-unseen-x7b", "verify-mbpp126-rest-x7b"]
UNUSED = {f"Qwen {n}, MBPP+ unused": [(f"verify-{p}-{v}", f"gen-{p}-{v}", f"{p}-q15b") for v in vs for p in ("mbpp150-unseen", "mbpp126-rest")]
          for n, vs in (("7B", ("x7b", "x7b-s12")), ("14B", ("x14b",)))}
LCB = {"1.5B": "verify-lcb50-mac-x7b", "Haiku": "verify-lcb50-haiku-gen-x7b"}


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


def size(results: str) -> dict:
    get = lambda v, s: load_items(results, [part[0] for part in UNUSED[f"Qwen {v}, MBPP+ unused"]][:2], s, [0])
    out = {}
    for name, s in (("reading", READ), ("reference", REF)):
        r = paired(get("14B", s), get("7B", s))
        out[name] = {m: {"14B": r[m]["a"], "7B": r[m]["b"], "diff": r[m]["diff"], "ci": list(r[m]["diff_ci95"])} for m in ("mcc", "far", "frr")}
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


def needed(reading: float, right: float, wrong: float) -> float:
    """Share of right references at which the reference's total error equals that of reading (an unusable reference counts as wrong)."""
    return 1 - (reading - right) / (wrong - right)


def shared_mistakes(counts: list) -> dict:
    """False accepts whose reference was wrong (the verifier's own mistake) or right (no input exposed the bug)."""
    n = {st: sum(c["ref", False, st, True] for c in counts) for st in ("wrong", "right")}
    total = sum(n.values())
    return {"share": n["wrong"] / total if total else None, "false_accepts": total,
            "problems": {st: sum(1 for c in counts if c["ref", False, st, True]) for st in n}}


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
    out = {}
    for name, parts in {**{k: [v] for k, v in RUNS.items()}, **UNUSED}.items():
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
                     **{k: stat(k)([x[0] for x in per.values()]) for k in ("share", "needed", "margin")}, "margin_ci": _ci(per, stat("margin")),
                     "references": dict(refs), "s": m["s"], "g": m["g"], "d": m["d"], "e": m["e"],
                     "shared_mistakes": {**shared_mistakes(counts), "ci": _ci(per, lambda x: shared_mistakes(x)["share"])},
                     "recurring": {"share": recurring(add(counts))["share"], "ci": _ci(per, lambda x: (recurring(add(x)) or {}).get("share"))} if len(seeds) == 3 else None}
    b, n = lcb["by reference"], lcb["references"]
    wrong, right, reading = sum(b["wrong"].values()), sum(b["right"].values()), sum(lcb["three seeds"]["reading, seed 0"].values())
    share, need = n["right"] / sum(n.values()), needed(reading, right, wrong)
    out["Qwen 7B, LiveCodeBench"] = {"wrong_reference_total_error": wrong, "right_reference_total_error": right, "reading": reading, "share": share, "needed": need, "margin": share - need}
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
         "## How often a reference must be right to match reading", "", "| Verifier | needed | right | margin [95% CI] |", "|---|---|---|---|",
         *[f"| {k} | {pc(d['needed'])} | {pc(d['share'])} | {iv(d, 'margin', 'margin_ci') if 'margin_ci' in d else format(d['margin'], '+.2f')} |" for k, d in r["break_even"].items()], "",
         "## Whose mistake is a false accept?", "", "Share of the reference's false accepts whose reference was wrong too. The others had a right reference and inputs that missed the bug.", "",
         "| Verifier | references right / wrong / unusable | false accepts | with a wrong reference [95% CI] | from problems (wrong / right reference) |", "|---|---|---|---|---|",
         *[f"| {k} | {' / '.join(str(d['references'].get(s, 0)) for s in ('right', 'wrong', 'unusable'))} | {x['false_accepts']} | {pc(x['share'])} [{pc(x['ci'][0])}, {pc(x['ci'][1])}] | {x['problems']['wrong']} / {x['problems']['right']} |"
           for k, d in r["break_even"].items() if (x := d.get("shared_mistakes"))], "",
         "## Repair loop without a verifier (estimate, not run)", "",
         f"Sending every answer back twice would solve about {j['solved_estimate']:.0f} of 173 problems ({j['solved_at_upper_break_rate']:.0f} to {j['solved_if_never_broken']}), with {j['calls_per_problem']} calls per problem. "
         f"{j['broken']} of {j['right_sent']} repairs of correct code broke it. The pipelines with a verifier solved " + ", ".join(f"{v} ({k})" for k, v in j["solved"].items()) + ".", "",
         "## DeepSeek, three reference runs against one run of reading", "", f"MCC {iv(r['deepseek_three_reference_seeds']['mcc'])}.", "",
         "## MBPP+ problems that the benchmark compares more leniently", "",
         f"EvalPlus accepts any order of items, or any result other than None, on {sp['special_problems']} problems. The harness asks for equal outputs.", "",
         "| Problems | special | false rejects of the 7B's reference | on special problems | MCC gain | MCC gain without them |", "|---|---|---|---|---|---|",
         *[f"| {k} | {d['special_problems']} | {d['false_rejects']} | {d['on_special']} | {iv(d['mcc_gain'])} | {iv(d['mcc_gain_without_them'])} |" for k, d in sp.items() if k != "special_problems"], "",
         "## The 14B against the 7B on the 276 unused MBPP+ problems (seed 0)", "", "| | MCC, 14B | MCC, 7B | MCC difference | false accepts | false rejects |", "|---|---|---|---|---|---|",
         *[f"| {k} | {d['mcc']['14B']:.2f} | {d['mcc']['7B']:.2f} | {iv(d['mcc'])} | {iv(d['far'])} | {iv(d['frr'])} |" for k, d in r["size"].items()]]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.late_checks")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/late-checks")
    a = ap.parse_args(argv)
    lcb = livecodebench(a.results)
    rep = {"all_problems": all_problems(a.results), "livecodebench": lcb, "break_even": break_even(a.results, lcb), "reject_everything": reject_everything(a.results), "deepseek_three_reference_seeds": deepseek(a.results), "special_tasks": special_tasks(a.results), "size": size(a.results)}
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "late_checks.json").write_text(json.dumps(rep, indent=2))
    (out / "late_checks.md").write_text(to_markdown(rep))
    print(to_markdown(rep))


if __name__ == "__main__":
    main()
