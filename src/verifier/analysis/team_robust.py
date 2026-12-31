"""How much do O9 and O10 rest on disputed labels, or on a single problem? Planned before a writer had answered (notebook, 2026-12-31, 04:51), no prediction.

Both numbers are worked out again with the amended first step (team_as_it_stands),

    1. without the problems on which at least one of the three raters disputes a label, as for W1
    2. with each problem left out once: the lowest and the highest value, and the problems without which the interval would reach zero

    python -m verifier.analysis.team_robust he --out reports/team        -> he_robust.json, he_robust.md
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from verifier.analysis.shared_mistakes import COUNTS, balance, cells, disputed, resample
from verifier.analysis.team import ends, first_answers, mean
from verifier.analysis.team_as_it_stands import history, judged
from verifier.harness.team import MODELS

HELD = {"O9": "stopped, same minus other model", "O10": "wrong but accepted, other model as well minus examples alone"}


def o9(x: np.ndarray) -> dict:
    return balance(cells(x.sum(axis=0))["stopped"], cells(resample(x))["stopped"])["same minus other"]


def one_out(rows: np.ndarray, problems: list[str], moves: np.ndarray, value) -> dict:
    """Only problems that move the number are left out. The others change nothing but the width of the interval."""
    got = {p: v for n, p in enumerate(problems) if moves[n] and not np.isnan((v := value(np.delete(rows, n, axis=0)))["value"])}
    end = lambda pick: {"without": (p := pick(got, key=lambda q: got[q]["value"])), **got[p]} if got else None  # none if a single problem holds all of the wrong programs
    return {"problems left out": len(got), "lowest": end(min), "highest": end(max), "the interval reaches zero without": [p for p, v in got.items() if v["ci"][1] >= 0]}


def build(key: str, results: str = "results", reports: str = "reports") -> dict:
    root = Path(results)
    first = first_answers({w: judged(root, w, key, 0) for w in MODELS})
    runs = {w: history(root, w, key) for w in MODELS}
    problems = sorted({p for h in runs.values() for p, _ in h})
    per = {w: ends(h) for w, h in runs.items()}
    gap = np.mean([per[w]["other model checks"]["wrong but accepted"] - per[w]["examples"]["wrong but accepted"] for w in runs], axis=0)
    doubt = disputed(Path(reports), key)
    keep = np.array([p not in doubt for p in problems])
    met = first[:, :, :, COUNTS.index("wrong, pass the examples")].sum(axis=(1, 2)) > 0
    return {"problems": len(problems), "all": {"O9": o9(first), "O10": mean(gap)},
            "without disputed labels": {"problems": int(keep.sum()), "O9": o9(first[keep]), "O10": mean(gap[keep])},
            "one problem left out": {"O9": one_out(first, problems, met, o9), "O10": one_out(gap, problems, gap != 0, mean)}}


def markdown(d: dict) -> str:
    pts = lambda s: f"{100 * s['value']:+.1f} [{100 * s['ci'][0]:.1f}, {100 * s['ci'][1]:.1f}]"
    a, w, one = d["all"], d["without disputed labels"], d["one problem left out"]
    L = ["# The two agents: how much O9 and O10 rest on", "", "Planned before a writer had answered, no prediction. Points, with the amended first step. 95% bootstrap over problems.", "",
         f"| | all {d['problems']} problems | the {w['problems']} problems without a disputed label | one problem left out, lowest | highest |", "|---|---|---|---|---|"]
    cell = lambda v: f"{pts(v)}, without {v['without']}" if v else "none"
    L += [f"| {k}: {name} | {pts(a[k])} | {pts(w[k])} | {cell(one[k]['lowest'])} | {cell(one[k]['highest'])} |" for k, name in HELD.items()]
    for k in HELD:
        hit = one[k]["the interval reaches zero without"]
        L += ["", f"{k}: {one[k]['problems left out']} problems move the number. " + (f"The interval reaches zero without {', '.join(hit)}." if hit else "Its interval stays below zero without any one of them.")]
    return "\n".join(L) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.team_robust")
    ap.add_argument("key", choices=["he"])
    ap.add_argument("--results", default="results"); ap.add_argument("--reports", default="reports"); ap.add_argument("--out", default="reports/team")
    a = ap.parse_args(argv)
    d, out = build(a.key, a.results, a.reports), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{a.key}_robust.json").write_text(json.dumps(d, indent=1))
    (out / f"{a.key}_robust.md").write_text(text := markdown(d))
    print(text)


if __name__ == "__main__":
    main()
