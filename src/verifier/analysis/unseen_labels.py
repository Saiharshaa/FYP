"""Alternative labels for the 276 unused MBPP+ problems, from the blind second raters (plan of 2026-12-22).

    python -m verifier.analysis.unseen_labels --out reports/mbpp276-unseen

Writes labels_majority.json (majority of three) and labels_strict.json (contested only where the cautious rater, B, is confident), in the format
that screened_confirm and mbpp_confirm read, and agreement.json for the second corpus. The registered tests use the first rater's labels.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from verifier.analysis.second_rater import kappa

SETS = {"mbpp150-unseen-q15b": "reports/label-agreement", "mbpp126-rest-q15b": "reports/label-agreement/mbpp126-rest"}


def load(corpus: str, folder: str) -> tuple[list[dict], list[dict]]:
    d = Path(folder)
    a, b = ({x["case"]: x for x in json.loads((d / f"rater_{n}.json").read_text())} for n in "ab")
    cases = json.loads((d / "cases.json").read_text())
    join = lambda c: {"key": f"{c['problem']}#{c['index']}", "n": c["candidates"], "r1": c["rater1"], "a": a[c["case"]]["label"],
                      "b": b[c["case"]]["label"], "b_clear": b[c["case"]]["confidence"] == "clear", "a_clear": a[c["case"]]["confidence"] == "clear"}
    return [join(c) for c in cases if c["group"] == corpus], [join(c) for c in cases if c["group"] == "control"]


def majority(c: dict) -> str:
    lab, n = Counter([c["r1"], c["a"], c["b"]]).most_common(1)[0]
    return lab if n >= 2 else "contested"


def strict(c: dict) -> str:
    if c["b"] == "contested":
        return "contested" if c["b_clear"] else "genuine"
    return c["b"]


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.unseen_labels")
    ap.add_argument("--out", default="reports/mbpp276-unseen")
    o = Path(ap.parse_args(argv).out); o.mkdir(parents=True, exist_ok=True)
    rows = {c: load(c, f) for c, f in SETS.items()}
    for name, rule in (("majority", majority), ("strict", strict)):
        lab = {c["key"]: {"label": rule(c)} for cs, _ in rows.values() for c in cs}
        (o / f"labels_{name}.json").write_text(json.dumps({"rule": name, "labels": lab}, indent=1))
    cs, con = rows["mbpp126-rest-q15b"]
    two = lambda k: ["contested" if c[k] == "contested" else "other" for c in cs]
    rep = {"groups": len(cs), "candidates": sum(c["n"] for c in cs), "controls_genuine": {k: sum(c[k] == "genuine" for c in con) for k in "ab"}, "controls": len(con),
           "contested_or_not": {f"{x} / {y}": {"agreement": sum(p == q for p, q in zip(two(x), two(y))) / len(cs), "kappa": kappa(two(x), two(y))}
                                for x, y in (("r1", "a"), ("r1", "b"), ("a", "b"))},
           "contested_candidates": {"r1": sum(c["n"] for c in cs if c["r1"] == "contested"), "majority": sum(c["n"] for c in cs if majority(c) == "contested"),
                                    "strict": sum(c["n"] for c in cs if strict(c) == "contested")},
           "disagreements": [c for c in cs if len({c["r1"], c["a"], c["b"]}) > 1]}
    (o / "agreement.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
