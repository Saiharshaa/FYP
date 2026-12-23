"""False accepts of code by the 1.5B, by what is wrong and by labelling rule, with the problems that supply them (exploratory; logged results only).

    python -m verifier.analysis.accept_breakdown --out reports/review-tables

For each verifier and strategy (seed 0): accepted candidates per label, how many problems they come from, the problem that supplies most, and the
false-accept rate with and without contested candidates. Written after a review pointed out that a contested share can rest on one problem.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from verifier.analysis.auto_labels import candidate_labels, support
from verifier.analysis.review_tables import READ, REF, verdicts
from verifier.harness.verify import load_corpus

RUNS = {"Qwen 7B, HumanEval+": ("verify-heldout-mac-x7b", "heldout-mac-q15b"), "Claude Haiku, HumanEval+": ("verify-heldout-claude-haiku", "heldout-mac-q15b"),
        "Claude Sonnet, HumanEval+": ("verify-heldout-claude-sonnet", "heldout-mac-q15b"), "Claude Opus, HumanEval+": ("verify-heldout-claude", "heldout-mac-q15b"),
        "Qwen 7B, MBPP+": ("verify-mbpp100-mac-x7b", "mbpp100-mac-q15b"), "Claude Opus, MBPP+": ("verify-mbpp100-claude", "mbpp100-mac-q15b"),
        "Qwen 7B, HumanEval+, code by Haiku": ("verify-heldout-haiku-gen-x7b", "heldout-haiku-gen"),
        "Claude Opus, HumanEval+, code by Haiku": ("verify-heldout-haiku-gen-xopus", "heldout-haiku-gen")}


def rater_rules(folder: Path) -> dict[str, dict[tuple, str]]:
    """rule -> (corpus, problem, suite, index) -> genuine / slow / contested."""
    cases = [c for c in json.loads((folder / "cases.json").read_text()) if c["rater1"]]
    A, B = ({x["case"]: x for x in json.loads((folder / f"rater_{n}.json").read_text())} for n in "ab")
    strict = lambda x: "genuine" if x["label"] == "contested" and x["confidence"] != "clear" else x["label"]
    out: dict = {r: {} for r in ("first rater", "majority", "unanimous", "strict (Sonnet)", "strict (Opus)")}
    for c in cases:
        k, a, b = (c["group"], c["problem"], c["suite"], c["index"]), A[c["case"]], B[c["case"]]
        votes = [c["rater1"], a["label"], b["label"]]
        top, n = Counter(votes).most_common(1)[0]
        other = next((v for v in votes if v != "contested"), "genuine")
        out["first rater"][k] = c["rater1"]
        out["majority"][k] = top if n >= 2 else "contested"
        out["unanimous"][k] = "contested" if votes.count("contested") == 3 else other
        out["strict (Sonnet)"][k], out["strict (Opus)"][k] = strict(b), strict(a)
    return out


def tally(v: dict, kind: dict) -> dict:
    """v: (problem, candidate, seed) -> (correct, accepted); kind: label of every incorrect candidate."""
    acc = [k[:2] for k, (ok, a) in v.items() if not ok and a]
    out = {"accepted": len(acc), "incorrect": len(kind), "far": len(acc) / len(kind), "by_label": {}}
    for g in sorted(set(kind.values())):
        ks = [k for k in acc if kind[k] == g]
        top = Counter(p for p, _ in ks).most_common(1)
        out["by_label"][g] = {"accepted": len(ks), "of": sum(x == g for x in kind.values()), "problems": len({p for p, _ in ks}), "top": list(top[0]) if top else None}
    clean = [k for k, g in kind.items() if g != "contested"]
    out["without_contested"] = {"accepted": sum(kind[k] != "contested" for k in acc), "incorrect": len(clean)}
    out["without_contested"]["far"] = out["without_contested"]["accepted"] / len(clean)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.accept_breakdown")
    ap.add_argument("--out", default="reports/review-tables"); ap.add_argument("--results", default="results")
    a = ap.parse_args(argv)
    raters = rater_rules(Path("reports/label-agreement"))
    dirs = [f"{a.results}/refprobe", f"{a.results}/refprobe2"]
    sup = support(dirs)
    auto = {r: candidate_labels(dirs[0], sup, r) for r in ("frontier", "either")}
    word = {"supported": "genuine", "unsupported": "contested", "slow": "slow"}
    rep = {}
    for name, (run, corpus) in RUNS.items():
        bad = [r for r in load_corpus(a.results, corpus)[0] if not r["correct"]]
        V = verdicts(a.results, run)
        key = lambda r: (r["problem_id"], r["candidate_id"])
        kinds = {rule: {key(r): lab.get((corpus, r["problem_id"], r["failing_suite"], r["failing_index"]), "obvious") for r in bad} for rule, lab in raters.items()}
        kinds |= {f"references ({r})": {key(x): word.get(lab.get((corpus, *key(x))), "obvious") for x in bad} for r, lab in auto.items()}
        rep[name] = {rule: {s: tally({k: v for k, v in V[c].items() if k[2] == 0}, kind) for c, s in ((READ, "reading"), (REF, "reference"))} for rule, kind in kinds.items()}
    (Path(a.out) / "accept_breakdown.json").write_text(json.dumps(rep, indent=1))
    for n, d in rep.items():
        for rule, x in d.items():
            r = x["reading"]
            print(f"{n:40} {rule:22} accepts {r['accepted']}/{r['incorrect']} ({100*r['far']:.1f}%) without contested {100*r['without_contested']['far']:.1f}% "
                  + " ".join(f"{g}:{v['accepted']}/{v['of']} in {v['problems']} top {v['top']}" for g, v in r["by_label"].items()))


if __name__ == "__main__":
    main()
