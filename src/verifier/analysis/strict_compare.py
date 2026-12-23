"""What if a list and a tuple with the same items counted as different outputs? (exploratory, planned 2026-12-23)

The reference strategy has treated them as equal since 2026-11-29. The benchmarks do not. `diffref-v2-strict` runs the
same references on the same inputs and changes only that rule. For each run this reports both versions next to
reading, which accepted bugs the strict rule catches, and which correct candidates it now rejects.

    python -m verifier.analysis.strict_compare --out reports/error-model
"""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

from verifier.analysis.by_category import _ci
from verifier.analysis.error_model import READING, REFERENCE, RUNS, _jl, add
from verifier.strategies import parse_verdict

STRICT = "diffref-v2-strict"


def load(results, verify: str, gen: str, corpus: str) -> dict[str, dict]:
    """Per problem: verdicts by (candidate, seed) for reading, the reference and the strict reference."""
    results = Path(results)
    label = {(r["problem_id"], r["candidate_id"]): bool(r["correct"]) for r in _jl(results / corpus / "corpus.jsonl")}
    out = defaultdict(lambda: defaultdict(dict))
    rows = [r for r in _jl(results / verify / "log.jsonl") if r["strategy"] in (READING, REFERENCE)]
    for r in rows + _jl(results / gen / "exec_records.strict.jsonl"):
        key = (label[(r["problem_id"], r["candidate_id"])], r["candidate_id"], r["seed"])
        out[r["problem_id"]][r["strategy"]][key] = parse_verdict(r["response"]) is True
    for p, d in out.items():
        assert d[REFERENCE].keys() == d[STRICT].keys(), f"{gen} {p}: the two versions judged different candidates"
    return out


def count(d: dict) -> Counter:
    return Counter((s, k[0], acc) for s, vs in d.items() for k, acc in vs.items())


def rates(c: Counter, s: str) -> dict:
    tp, fn, fp, tn = c[s, True, True], c[s, True, False], c[s, False, True], c[s, False, False]
    den = math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    return {"far": fp / (fp + tn) if fp + tn else None, "frr": fn / (fn + tp) if fn + tp else None,
            "mcc": (tp * tn - fp * fn) / den if den else None, "false_accepts": fp, "false_rejects": fn}


def _diff(a: str, b: str, m: str):
    def f(sample):
        c = add(sample)
        x, y = rates(c, a)[m], rates(c, b)[m]
        return None if x is None or y is None else x - y
    return f


def _paired(per: dict, a: str, b: str) -> dict:
    """{metric: [a minus b, lower, upper]}, all None where the metric is undefined (a strategy that always says the same)."""
    out = {}
    for m in ("mcc", "far", "frr"):
        f = _diff(a, b, m)
        out[m] = [f([x[0] for x in per.values()]), *(_ci(per, f) or (None, None))]
    return out


def analyse(results, runs=RUNS) -> dict:
    out = {}
    for name, (verify, gen, corpus) in runs.items():
        data = load(results, verify, gen, corpus)
        per = {p: [count(d)] for p, d in data.items()}
        c = add(x[0] for x in per.values())
        moved = {(ok, acc): Counter(p for p, d in data.items() for k, v in d[REFERENCE].items() if k[0] == ok and v == acc and d[STRICT][k] != v)
                 for ok in (True, False) for acc in (True, False)}
        out[name] = {
            "rates": {s: rates(c, s) for s in (READING, REFERENCE, STRICT)},
            "strict_minus_reference": _paired(per, STRICT, REFERENCE), "strict_minus_reading": _paired(per, STRICT, READING),
            "bugs_caught": dict(moved[False, True].most_common()), "correct_now_rejected": dict(moved[True, True].most_common()),
            "other_changes": {"bugs_now_accepted": dict(moved[False, False]), "correct_now_accepted": dict(moved[True, False])}}
    return out


def to_markdown(rep: dict) -> str:
    f = lambda v, k=1, d=2: f"{v[0] * k:+.{d}f} [{v[1] * k:+.{d}f}, {v[2] * k:+.{d}f}]"
    L = ["# The reference strategy with a strict comparison (exploratory)", "",
         "Same references and inputs. Strict: a list is not equal to a tuple. All seeds pooled.", "",
         "| Verifier | false accepts, usual / strict | bugs caught | correct code newly rejected | MCC reading / usual / strict | strict minus reading, MCC |",
         "|---|---|---|---|---|---|"]
    for n, d in rep.items():
        r = d["rates"]
        L.append(f"| {n} | {r[REFERENCE]['false_accepts']} / {r[STRICT]['false_accepts']} | {sum(d['bugs_caught'].values())} in {len(d['bugs_caught'])} problems | "
                 f"{sum(d['correct_now_rejected'].values())} in {len(d['correct_now_rejected'])} problems | "
                 f"{r[READING]['mcc']:.3f} / {r[REFERENCE]['mcc']:.3f} / {r[STRICT]['mcc']:.3f} | {f(d['strict_minus_reading']['mcc'])} |")
    # A stricter rule can only reject more. A verdict that moved the other way comes from running the code again.
    other = [f"{n}: {k.replace('_', ' ')}, {p} ({c})" for n, d in rep.items() for k, v in d["other_changes"].items() for p, c in v.items()]
    L += ["", "Verdicts that became more lenient, which the rule cannot cause (a time limit hit in only one of the two runs): " + ("; ".join(other) or "none") + "."]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.strict_compare")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/error-model")
    a = ap.parse_args(argv)
    rep = analyse(a.results, {n: r for n, r in RUNS.items() if (Path(a.results) / r[1] / "exec_records.strict.jsonl").exists()})
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "strict_compare.json").write_text(json.dumps(rep, indent=2))
    (out / "strict_compare.md").write_text(to_markdown(rep))
    print(to_markdown(rep))


if __name__ == "__main__":
    main()
