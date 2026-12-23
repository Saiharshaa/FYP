"""Where do diffref's errors come from? (exploratory; logged runs only, no new calls)

Every diffref artefact (one reference + inputs per problem and seed) was also run against the
problem's canonical solution in the CI sandbox (`artefact_checks.jsonl`, `canonical_accepted`).
If the canonical solution disagrees with the reference on the reference's own inputs, the
reference is demonstrably wrong on at least one of those inputs ("reference wrong"). Otherwise it
matches the truth on every input it tried ("reference consistent"), though it may still be wrong
elsewhere. A reference that did not run (no code, a crash, no usable input) is "unusable": it gives no verdict, so it counts
as a reject in every metric, but it is neither right nor wrong. Until 2026-12-23 this report counted unusable ones as wrong.

That splits diffref's errors:
  false accept, reference wrong       the wrong candidate agreed with a wrong reference on every input,
                                      including one where the reference is wrong: a SHARED error
  false accept, reference consistent  the inputs never exposed the candidate's bug: a COVERAGE gap
  false reject, reference wrong       a correct candidate rejected by a wrong reference
  false reject, reference consistent  the reference agrees with canonical, but the candidate failed
                                      (errors or timeouts on generated inputs, inputs outside the spec)
  correct, no verdict                 a correct candidate rejected because the reference was unusable

It also reports P(accept | wrong candidate) given reference wrong vs consistent: if wrong references
made wrong candidates *more* likely to pass, generator and verifier share errors.

    python -m verifier.analysis.oracle_errors --verify verify-heldout-mac-x7b --gen gen-heldout-mac-x7b \
        --corpus heldout-mac-q15b --out reports/heldout-mac-x7b/oracle_errors
"""
from __future__ import annotations

import argparse
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from verifier.strategies import parse_verdict


def _jl(path: Path):
    return [json.loads(line) for line in path.open() if line.strip()]


def decompose(results: Path, verify: str, gen: str, corpus: str, strategy: str = "diffref-v2", checks: str = "artefact_checks.jsonl",
              n_boot: int = 2000, seed: int = 2026) -> dict:
    label = {(r["problem_id"], r["candidate_id"]): bool(r["correct"]) for r in _jl(results / corpus / "corpus.jsonl")}
    ref_ok, unusable = {}, set()
    for r in _jl(results / gen / checks):
        if r["strategy"] == strategy:
            ref_ok[(r["problem_id"], r["seed"])] = bool(r["canonical_accepted"])
            if r["canonical_accepted"] is None:
                unusable.add((r["problem_id"], r["seed"]))
    rows, correct_no_verdict = [], 0  # rows: (problem, correct, accepted, ref_consistent)
    for r in _jl(results / verify / "log.jsonl"):
        if r["strategy"] != strategy:
            continue
        k = (r["problem_id"], r["seed"])
        v = parse_verdict(r["response"])
        if v is None:
            correct_no_verdict += label[(r["problem_id"], r["candidate_id"])]
        if k not in ref_ok or v is None:
            continue
        rows.append((r["problem_id"], label[(r["problem_id"], r["candidate_id"])], v, ref_ok[k]))

    def tally(rs):
        c = Counter()
        for _, correct, acc, ok in rs:
            ref = "ref_consistent" if ok else "ref_wrong"
            if not correct and acc:
                c[f"false_accept|{ref}"] += 1
            elif correct and not acc:
                c[f"false_reject|{ref}"] += 1
            c[f"{'correct' if correct else 'wrong'}|{ref}"] += 1
            if not correct and acc:
                c[f"wrong_accepted|{ref}"] += 1
        return c

    def accept_gap(c):  # P(accept | wrong, ref wrong) - P(accept | wrong, ref consistent)
        a = c["wrong_accepted|ref_wrong"] / c["wrong|ref_wrong"] if c["wrong|ref_wrong"] else float("nan")
        b = c["wrong_accepted|ref_consistent"] / c["wrong|ref_consistent"] if c["wrong|ref_consistent"] else float("nan")
        return a, b, a - b

    c = tally(rows)
    by_problem = defaultdict(list)
    for row in rows:
        by_problem[row[0]].append(row)
    pids = sorted(by_problem)
    rng = random.Random(seed)
    diffs = []
    for _ in range(n_boot):
        sample = [row for p in (rng.choice(pids) for _ in pids) for row in by_problem[p]]
        d = accept_gap(tally(sample))[2]
        if d == d:  # not NaN
            diffs.append(d)
    diffs.sort()
    a, b, d = accept_gap(c)
    fa = c["false_accept|ref_wrong"] + c["false_accept|ref_consistent"]
    fr = c["false_reject|ref_wrong"] + c["false_reject|ref_consistent"]
    refs = Counter(ref_ok.values())
    return {
        "verify_run": verify, "gen_run": gen, "strategy": strategy, "judgements": len(rows),
        "references": len(ref_ok), "references_wrong": refs[False] - len(unusable), "references_unusable": len(unusable),
        "false_accepts": fa, "false_accept_shared_error": c["false_accept|ref_wrong"],
        "false_accept_coverage_gap": c["false_accept|ref_consistent"],
        "false_rejects": fr, "false_reject_wrong_reference": c["false_reject|ref_wrong"],
        "false_reject_other": c["false_reject|ref_consistent"], "correct_no_verdict": correct_no_verdict,
        "p_accept_wrong_given_ref_wrong": a, "p_accept_wrong_given_ref_consistent": b,
        "accept_gap": d,
        "accept_gap_ci95": [diffs[int(0.025 * len(diffs))], diffs[int(0.975 * len(diffs)) - 1]] if diffs else None,
        "counts": dict(c),
    }


def to_markdown(t: dict) -> str:
    pct = lambda x, n: f"{x} ({100 * x / n:.0f}%)" if n else str(x)
    ci = t["accept_gap_ci95"]
    return "\n".join([
        f"# Sources of {t['strategy']} errors: {t['verify_run']} (exploratory)", "",
        f"{t['judgements']} judgements; {t['references_wrong']}/{t['references']} references disagree with the "
        f"canonical solution on their own inputs, and {t['references_unusable']} did not run.", "",
        "| error | source | count |", "|---|---|---|",
        f"| false accept | shared error (reference wrong too) | {pct(t['false_accept_shared_error'], t['false_accepts'])} |",
        f"| false accept | coverage gap (reference consistent) | {pct(t['false_accept_coverage_gap'], t['false_accepts'])} |",
        f"| false reject | wrong reference | {pct(t['false_reject_wrong_reference'], t['false_rejects'])} |",
        f"| false reject | other (candidate errors/timeouts on generated inputs) | {pct(t['false_reject_other'], t['false_rejects'])} |",
        f"| correct code, no verdict | unusable reference (not in the shares above) | {t['correct_no_verdict']} |",
        "",
        f"P(wrong candidate accepted | reference wrong) = {t['p_accept_wrong_given_ref_wrong']:.3f}; "
        f"| reference consistent = {t['p_accept_wrong_given_ref_consistent']:.3f}; "
        f"difference {t['accept_gap']:+.3f}" + (f" [95% CI {ci[0]:+.3f}, {ci[1]:+.3f}], problem bootstrap" if ci else ""),
        "",
        "Caveats: 'reference wrong' means the canonical solution behaved differently on at least one generated input; "
        "that input may lie outside the specification (the canonical then raises). Harder problems produce both wrong "
        "references and subtler wrong candidates, so the accept gap is an association, not a causal effect. "
        "Post-hoc, exploratory analysis.",
        "",
    ])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", required=True)
    ap.add_argument("--gen", required=True)
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--strategy", default="diffref-v2")
    ap.add_argument("--checks", default="artefact_checks.jsonl", help="file in the gen run dir")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out")
    a = ap.parse_args()
    t = decompose(Path(a.results), a.verify, a.gen, a.corpus, a.strategy, checks=a.checks)
    if a.out:
        Path(a.out + ".json").write_text(json.dumps(t, indent=2))
        Path(a.out + ".md").write_text(to_markdown(t))
    print(to_markdown(t))


if __name__ == "__main__":
    main()
