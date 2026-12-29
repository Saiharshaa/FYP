"""Why a reference helps some verifiers and not others (exploratory; logged runs only, no new calls).

One reference and one set of inputs judge every candidate of a problem. Each reference was also run against the
problem's official solution, so it is known to be right on all its own inputs, wrong on at least one, or unusable.
Splitting on that state gives, for one verifier,

  FAR = w_i * s + r_i * g                      (incorrect candidates; an unusable reference rejects)
  FRR = u_c + w_c * d + r_c * e                (correct candidates)

  w, r, u  share of candidates judged by a wrong / right / unusable reference (i: incorrect, c: correct)
  s  P(accept | incorrect, reference wrong)    shared error
  g  P(accept | incorrect, reference right)    coverage gap: no input exposes the bug
  d  P(reject | correct, reference wrong);  e  P(reject | correct, reference right)

These are identities, not assumptions. The question they answer is what better references alone could buy: with the
same inputs but no wrong or unusable reference the total error FAR + FRR would be g + e. That figure is a
counterfactual: it takes g and e from the problems whose reference was right, and those may be the easier ones.

The second check asks whether the misses are random. If all three seeds' references must accept, a candidate faces
three independent sets of inputs. "recurring" is the share of false accepts that survive this.

    python -m verifier.analysis.error_model --out reports/error-model
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from verifier.analysis.by_category import _ci
from verifier.strategies import parse_verdict

RUNS = {  # name: (verification run, reference run, corpus)
    "Qwen 7B, held-out": ("verify-heldout-mac-x7b", "gen-heldout-mac-x7b", "heldout-mac-q15b"),
    "Qwen 7B, MBPP+": ("verify-mbpp100-mac-x7b", "gen-mbpp100-mac-x7b", "mbpp100-mac-q15b"),
    "Qwen 14B, pilot": ("verify-pilot-mac-x14b", "gen-pilot-mac-x14b", "pilot-mac-q15b"),
    "DeepSeek, held-out": ("verify-heldout-mac-xds", "gen-heldout-mac-xds", "heldout-mac-q15b"),
    "Claude Haiku, held-out": ("verify-heldout-claude-haiku", "gen-heldout-claude-haiku", "heldout-mac-q15b"),
    "Claude Sonnet, held-out": ("verify-heldout-claude-sonnet", "gen-heldout-claude-sonnet", "heldout-mac-q15b"),
    "Claude Opus, held-out": ("verify-heldout-claude", "gen-heldout-claude", "heldout-mac-q15b"),
    "Claude Opus, MBPP+": ("verify-mbpp100-claude", "gen-mbpp100-claude", "mbpp100-mac-q15b"),
}
READING, REFERENCE = "direct-swapped", "diffref-v2"


def _jl(path: Path):
    return [json.loads(line) for line in path.open() if line.strip()]


def load(results, verify: str, gen: str, corpus: str, strict: bool = False, reading: str = READING) -> dict[str, list[dict]]:
    """Per problem, one row per candidate, strategy and seed. state: right / wrong / unusable (reference only).

    strict: the reference's verdicts and states when a list is not equal to a tuple (verifier.analysis.strict_compare).
    reading: the reading prompt to use; its rows are called READING whichever it is."""
    results = Path(results)
    name, suffix = (REFERENCE + "-strict", ".strict") if strict else (REFERENCE, "")
    label = {(r["problem_id"], r["candidate_id"]): bool(r["correct"]) for r in _jl(results / corpus / "corpus.jsonl")}
    right = {(r["problem_id"], r["seed"]): bool(r["canonical_accepted"])
             for r in _jl(results / gen / f"artefact_checks{suffix}.jsonl") if r["strategy"] == name}
    rows = defaultdict(list)
    for r in _jl(results / verify / "log.jsonl") + (_jl(results / gen / "exec_records.strict.jsonl") if strict else []):
        if r["strategy"] not in (reading, name):
            continue
        v, state = parse_verdict(r["response"]), None
        if r["strategy"] == name:
            state = "unusable" if v is None else ("right" if right[(r["problem_id"], r["seed"])] else "wrong")
        rows[r["problem_id"]].append({"id": (r["problem_id"], r["candidate_id"]), "seed": r["seed"], "strategy": REFERENCE if state else READING,
                                      "ok": label[(r["problem_id"], r["candidate_id"])], "acc": v is True, "state": state})
    return rows


def count(rows: list[dict]) -> Counter:
    """Everything the two statistics need, as sums over candidates, so that a bootstrap only adds up problems."""
    c, votes = Counter(), defaultdict(list)
    for r in rows:
        if r["strategy"] == READING:
            c["read", r["ok"], r["acc"]] += 1
        else:
            c["ref", r["ok"], r["state"], r["acc"]] += 1
            votes[r["ok"], r["id"]].append(r["acc"])
    for (ok, _), v in votes.items():
        c["candidates", ok] += 1
        c["one accepts", ok] += sum(v) / len(v)
        c["all accept", ok] += all(v)
    return c


def add(counts) -> Counter:
    total = Counter()
    for c in counts:
        for k, v in c.items():
            total[k] += v
    return total


def _share(num, den):
    return num / den if den else None


def model(c: Counter) -> dict:
    states = ("right", "wrong", "unusable")
    n = lambda ok, st: c["ref", ok, st, True] + c["ref", ok, st, False]
    inc, cor = (sum(n(ok, st) for st in states) for ok in (False, True))
    far = _share(sum(c["ref", False, st, True] for st in states), inc)
    frr = _share(sum(c["ref", True, st, False] for st in states), cor)
    g, e = _share(c["ref", False, "right", True], n(False, "right")), _share(c["ref", True, "right", False], n(True, "right"))
    rf = _share(c["read", False, True], c["read", False, True] + c["read", False, False])
    rr = _share(c["read", True, False], c["read", True, False] + c["read", True, True])
    out = {"wrong_incorrect": _share(n(False, "wrong"), inc), "unusable_incorrect": _share(n(False, "unusable"), inc),
           "wrong_correct": _share(n(True, "wrong"), cor), "unusable_correct": _share(n(True, "unusable"), cor),
           "s": _share(c["ref", False, "wrong", True], n(False, "wrong")), "g": g,
           "d": _share(c["ref", True, "wrong", False], n(True, "wrong")), "e": e, "far": far, "frr": frr}
    if None not in (far, frr, g, e, rf, rr):
        out |= {"error_reading": rf + rr, "error_reference": far + frr, "error_perfect_references": g + e,
                "perfect_minus_reading": g + e - rf - rr}
    return out


def recurring(c: Counter) -> dict | None:
    """False accepts and false rejects of single references, and when every seed's reference must accept."""
    bad, good, single = c["candidates", False], c["candidates", True], c["one accepts", False]
    if not bad or not good or not single:
        return None
    return {"far_single": single / bad, "far_all": c["all accept", False] / bad, "share": c["all accept", False] / single,
            "frr_single": 1 - c["one accepts", True] / good, "frr_all": 1 - c["all accept", True] / good}


def analyse(results, runs, strict: bool = False) -> dict:
    out = {}
    for name, (verify, gen, corpus) in runs.items():
        rows = load(results, verify, gen, corpus, strict)
        per = {p: [count(rs)] for p, rs in rows.items()}
        c = add(x[0] for x in per.values())
        m, rec = model(c), recurring(c)
        m["perfect_minus_reading_ci"] = _ci(per, lambda x: model(add(x)).get("perfect_minus_reading"))
        rec["share_ci"] = _ci(per, lambda x: (recurring(add(x)) or {}).get("share"))
        states = {(r["id"][0], r["seed"]): r["state"] for rs in rows.values() for r in rs if r["strategy"] == REFERENCE}
        missed = Counter(p for p, rs in rows.items() for r in rs if r["strategy"] == REFERENCE and r["state"] == "right" and r["acc"] and not r["ok"])
        out[name] = {"references": dict(Counter(states.values())), "model": m, "recurring": rec, "missed_by_right_references": dict(missed.most_common())}
    return out


def to_markdown(rep: dict, note: str = "") -> str:
    L = ["# Error model of the reference strategy (exploratory, post hoc)" + note, "",
         "Total error is FAR + FRR. 'Perfect references' keeps the inputs and assumes no reference is wrong or unusable.", "",
         "| Verifier | references right / wrong / unusable | s | g | reading | reference | perfect references | perfect minus reading | false accepts recurring in all 3 seeds | bugs missed by right references |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for n, d in rep.items():
        m, r, k = d["model"], d["recurring"], d["references"]
        ci, rc = m["perfect_minus_reading_ci"], r["share_ci"]
        L.append(f"| {n} | {k.get('right', 0)} / {k.get('wrong', 0)} / {k.get('unusable', 0)} | {m['s']:.2f} | {m['g']:.3f} | {m['error_reading']:.3f} | "
                 f"{m['error_reference']:.3f} | {m['error_perfect_references']:.3f} | {m['perfect_minus_reading']:+.3f} [{ci[0]:+.3f}, {ci[1]:+.3f}] | "
                 f"{100 * r['share']:.0f}% [{100 * rc[0]:.0f}, {100 * rc[1]:.0f}] (FAR {100 * r['far_single']:.1f} to {100 * r['far_all']:.1f}%) | "
                 f"{sum(d['missed_by_right_references'].values())} in {len(d['missed_by_right_references'])} problems |")
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.error_model")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/error-model")
    a = ap.parse_args(argv)
    rep = analyse(a.results, RUNS)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "error_model.json").write_text(json.dumps(rep, indent=2))
    (out / "error_model.md").write_text(to_markdown(rep))
    print(to_markdown(rep))
    ready = {n: r for n, r in RUNS.items() if (Path(a.results) / r[1] / "exec_records.strict.jsonl").exists()}
    strict = analyse(a.results, ready, strict=True)
    (out / "error_model_strict.json").write_text(json.dumps(strict, indent=2))
    (out / "error_model_strict.md").write_text(to_markdown(strict, ", with a strict comparison: a list is not a tuple"))
    print(to_markdown(strict, " (strict)"))


if __name__ == "__main__":
    main()
