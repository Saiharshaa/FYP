"""Is the error model right? Official solutions in place of each verifier's own references (plan of 2026-12-23, fixed before the runs).

verifier.analysis.error_model says what references that are never wrong would achieve with the same inputs: a total error of g + e. It takes
g and e from the problems whose reference was right. If the inputs written for the other problems expose fewer bugs, the prediction is too low.
Here the official solution judges every candidate on the verifier's own inputs (strategy diffref-v2-official, sandbox only, no model calls).

  observed   FAR + FRR of the official solution on judgements with usable inputs (a reply without usable gen_inputs is counted, not scored)
  predicted  g + e
  by state   share of incorrect code accepted on the inputs written with a right, a wrong and an unusable reference

Two comparisons are run: the usual one, in which a list equals a tuple with the same items, and (held-out problems only) a strict one, in which
it does not, as in the benchmark. The strict prediction comes from the error model with strict verdicts. All intervals are 95% bootstrap intervals
over problems (2,000 resamples).

A third one was added on 2026-12-30, planned before it was computed: the same official solutions with the benchmark's rule for valid inputs and with EvalPlus's
own comparison (harness 7, exec_records.contract.jsonl). An input that the rule forbids is skipped, so what is left is a ceiling for a perfect reference with valid inputs.

    python -m verifier.analysis.official_check --out reports/error-model
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from verifier.analysis.by_category import _ci
from verifier.analysis.error_model import REFERENCE, RUNS, _jl, _share, add, count, load, model
from verifier.analysis.late_checks import LATER, UNUSED

OFFICIAL = "diffref-v2-official"
VALID = "valid inputs only"  # the third comparison, in place of strict=False or True
ALL = {**{k: [v] for k, v in RUNS.items()}, **UNUSED, **LATER}  # the last two groups were added on 2026-12-28, planned before they were run


def official_counts(results, gen: str, rows: dict[str, list[dict]], strict: bool = False) -> dict[str, Counter]:
    """Per problem: c["off", correct?, state of the verifier's own reference, accepted?] and c["no inputs", correct?]."""
    own = {(r["id"], r["seed"]): r for rs in rows.values() for r in rs if r["strategy"] == REFERENCE}
    out, seen = {p: Counter() for p in rows}, set()
    for r in _jl(Path(results) / gen / records(strict)):
        if r["strategy"] != ("diffref-v2-contract" if strict == VALID else OFFICIAL + ("-strict" if strict else "")):
            continue
        key = ((r["problem_id"], r["candidate_id"]), r["seed"])
        o = own[key]
        seen.add(key)
        if r["verdict"] is None:
            out[r["problem_id"]]["no inputs", o["ok"]] += 1
        else:
            out[r["problem_id"]]["off", o["ok"], o["state"], r["verdict"]] += 1
    if seen != set(own):
        raise ValueError(f"{gen}: official solutions judged {len(seen)} of {len(own)} candidates")
    return out


def observed(c: Counter, states=("right", "wrong", "unusable")) -> tuple[float | None, float | None]:
    n = lambda ok, acc: sum(c["off", ok, s, acc] for s in states)
    return _share(n(False, True), n(False, True) + n(False, False)), _share(n(True, False), n(True, True) + n(True, False))


def _diff(kind: str):
    def f(counts):
        c = add(counts)
        far, frr = observed(c)
        m = model(c)
        if far is None or frr is None or kind not in m:
            return None
        return far + frr - m[kind]
    return f


FAILED = ("wrong", "unusable")


def _on_failed(counts):
    """Total error on the inputs that came with a wrong or unusable reference, minus g + e. Only these judgements can contradict the prediction:
    where the verifier's reference is right, the official solution repeats its verdicts."""
    c = add(counts)
    far, frr = observed(c, FAILED)
    predicted = model(c).get("error_perfect_references")
    return None if None in (far, frr, predicted) else far + frr - predicted


def _by_state(counts):
    c = add(counts)
    a, b = observed(c, ("wrong",))[0], observed(c, ("right",))[0]
    return None if a is None or b is None else a - b


def analyse(results, runs=ALL, strict: bool = False) -> dict:
    """runs: name -> [(verification run, reference run, corpus), ...]. One problem can be spread over runs with different seeds."""
    out = {}
    for name, parts in runs.items():
        merged, odd = {}, set()
        for verify, gen, corpus in parts:
            rows = load(results, verify, gen, corpus, strict is True)
            off = official_counts(results, gen, rows, strict)
            for p, rs in rows.items():
                merged[p] = merged.get(p, Counter()) + count(rs) + off[p]
            odd |= disagrees_with_itself(results, gen, strict)
        per = {p: [c] for p, c in merged.items()}
        c = add(x[0] for x in per.values())
        far, frr = observed(c)
        d = {"far": far, "frr": frr, "observed": far + frr, "predicted": model(c)["error_perfect_references"],
             "reading": model(c)["error_reading"], "own_reference": model(c)["error_reference"],
             "judgements_without_inputs": c["no inputs", True] + c["no inputs", False],
             "judgements": sum(v for k, v in c.items() if k[0] in ("off", "no inputs")),
             "incorrect_accepted_by_state": {s: observed(c, (s,))[0] for s in ("right", "wrong", "unusable")},
             "correct_rejected_by_state": {s: observed(c, (s,))[1] for s in ("right", "wrong", "unusable")},  # added after the results were read
             "wrong_minus_right": _by_state([c]), "wrong_minus_right_ci": _ci(per, _by_state)}
        far, frr = observed(c, FAILED)  # the deciding figure since 2026-12-29
        d["failed_references"] = {"judgements": sum(v for k, v in c.items() if k[0] == "off" and k[2] in FAILED), "far": far, "frr": frr, "observed": None if None in (far, frr) else far + frr,
                                  "minus_predicted": _on_failed([c]), "minus_predicted_ci": _ci(per, _on_failed)}
        for key, kind in (("minus_predicted", "error_perfect_references"), ("minus_reading", "error_reading"), ("minus_own_reference", "error_reference")):
            d[key], d[key + "_ci"] = _diff(kind)([c]), _ci(per, _diff(kind))
        if odd:  # added after the results were read; the numbers above are the planned ones
            rest = {p: x for p, x in per.items() if p not in odd}
            k = add(x[0] for x in rest.values())
            d["without_problems_the_official_solution_fails"] = {
                "problems": sorted(odd), "observed": sum(observed(k)), "predicted": model(k)["error_perfect_references"],
                **{a + s: f for a, kind in (("minus_predicted", "error_perfect_references"), ("minus_reading", "error_reading"))
                   for s, f in (("", _diff(kind)([k])), ("_ci", _ci(rest, _diff(kind))))}}
        out[name] = d
    return out


def disagrees_with_itself(results, gen: str, strict: bool) -> set[str]:
    """Problems whose official solution returns something that is not even equal to its own second answer (Mbpp/737: a match object)."""
    f = Path(results) / gen / records(strict).replace("exec_records", "artefact_checks")
    return {r["problem_id"] for r in _jl(f) if r["canonical_accepted"] is False} if f.exists() else set()


def records(strict: bool) -> str:
    return "exec_records.contract.jsonl" if strict == VALID else f"exec_records.official{'-strict' if strict else ''}.jsonl"


def to_markdown(rep: dict, note: str = "") -> str:
    iv = lambda d, k: f"{d[k]:+.3f} [{d[k + '_ci'][0]:+.3f}, {d[k + '_ci'][1]:+.3f}]"
    pc = lambda x: "-" if x is None else f"{100 * x:.1f}%"
    L = ["# Official solutions in place of the references, on the verifier's own inputs" + note, "",
         "Total error is FAR + FRR. The plan and the predictions were committed before the runs.", "",
         "| Verifier | reading | own reference | predicted (g + e) | observed | observed - predicted | observed - reading | observed - own reference | incorrect accepted: inputs of right / wrong / unusable references | correct rejected: the same | no usable inputs |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for n, d in rep.items():
        s, w = d["incorrect_accepted_by_state"], d["correct_rejected_by_state"]
        L.append(f"| {n} | {d['reading']:.3f} | {d['own_reference']:.3f} | {d['predicted']:.3f} | {d['observed']:.3f} | {iv(d, 'minus_predicted')} | {iv(d, 'minus_reading')} | "
                 f"{iv(d, 'minus_own_reference')} | {pc(s['right'])} / {pc(s['wrong'])} / {pc(s['unusable'])} | "
                 f"{pc(w['right'])} / {pc(w['wrong'])} / {pc(w['unusable'])} | {d['judgements_without_inputs']} of {d['judgements']} |")
    for n, d in rep.items():
        x = d.get("without_problems_the_official_solution_fails")
        if x:
            L += ["", f"{n}: the official solution of {', '.join(x['problems'])} does not equal its own second answer, so it rejects all correct code there. Without it: predicted {x['predicted']:.3f}, observed {x['observed']:.3f}, "
                      f"observed - predicted {iv(x, 'minus_predicted')}, observed - reading {iv(x, 'minus_reading')}."]
    L += ["", "## Only the inputs that came with a wrong or unusable reference", "", "Where the verifier's reference is right, the official solution repeats its verdicts, so only these judgements can contradict the prediction.", "",
          "| Verifier | judgements | incorrect accepted | correct rejected | total error | predicted (g + e) | difference |", "|---|---|---|---|---|---|---|",
          *(f"| {n} | {x['judgements']} of {d['judgements']} | {pc(x['far'])} | {pc(x['frr'])} | {x['observed']:.3f} | {d['predicted']:.3f} | {iv(x, 'minus_predicted')} |" for n, d in rep.items() if (x := d["failed_references"])["observed"] is not None)]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.official_check")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/error-model")
    a = ap.parse_args(argv)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    for strict, name, note in ((False, "official_check", ""), (True, "official_check_strict", ", strict comparison"), (VALID, "official_check_valid", ", valid inputs only")):
        ready = {n: parts for n, parts in ALL.items() if all((Path(a.results) / gen / records(strict)).exists() for _, gen, _ in parts)}
        rep = analyse(a.results, ready, strict)
        (out / f"{name}.json").write_text(json.dumps(rep, indent=2))
        (out / f"{name}.md").write_text(to_markdown(rep, note))
        print(to_markdown(rep, note))
        wanted = [n for n in RUNS if strict is not True or "held-out" in n]
        print("not run yet:", ", ".join(n for n in wanted if n not in ready) or "none", "\n")


if __name__ == "__main__":
    main()
