"""Why does the other model's check stop more, with the two agents and with the saved programs (W1)? Exploratory, written on 2026-12-31 after O9 was known.

The report's section on who writes and who checks calls a checker's own program right if it passes the hidden tests. The agents' references were never run on those. They were only compared with the
official solution on their own inputs, which is a milder test. Here both experiments are counted by the milder one, for the same two models:

    right             the checker's reference agrees with the official solution on its own inputs
    stopped, right    it rejects the wrong program and is right
    stopped, wrong    it rejects the wrong program but is wrong itself, in another way

Every wrong program that passes the printed examples meets all references of a checker, in W1 only those of another seed.

    python -m verifier.analysis.team_why he --out reports/team        -> he_why.json, he_why.md
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from verifier.analysis import shared_mistakes as saved
from verifier.analysis.shared_mistakes import balance, resample
from verifier.analysis.team import NAMES
from verifier.analysis.team_as_it_stands import judged
from verifier.harness.team import MODELS, REFERENCE, jsonl, run_name

PARTS = ("right", "stopped, right", "stopped, wrong")


def table(rows: list[tuple]) -> dict:
    """rows: (problem, writer, checker, the reference is right, it rejects the program), one for every meeting with a wrong program that passes the examples."""
    n, k = {p: i for i, p in enumerate(sorted({r[0] for r in rows}))}, {m: i for i, m in enumerate(MODELS)}
    x = np.zeros((len(n), len(MODELS), len(MODELS), 1 + len(PARTS)))
    for p, writer, checker, right, no in rows:
        x[n[p], k[writer], k[checker]] += (1, right, no and right, no and not right)
    s, draws = x.sum(axis=0), resample(x)
    with np.errstate(divide="ignore", invalid="ignore"):
        shares = {part: s[..., i] / s[..., 0] for i, part in enumerate(PARTS, 1)}
        return {"meetings": s[..., 0].astype(int).tolist(), "shares": {part: v.tolist() for part, v in shares.items()},
                "contrasts": {part: balance(v, draws[..., i] / draws[..., 0]) for i, (part, v) in enumerate(shares.items(), 1)}}


def agents(root: Path, key: str) -> list[tuple]:
    right = {(m, x["problem_id"], x["seed"]): x["canonical_accepted"] is True for w in MODELS for m in MODELS for x in jsonl(root / f"gen-{run_name(w, key, 0)}-{m}" / "artefact_checks.jsonl") if x["strategy"] == REFERENCE}
    return [(p, w, m, right[m, p, seed], verdict is False) for w in MODELS for (p, _), c in judged(root, w, key, 0).items() if c["examples"] and not c["ok"]
            for m in MODELS for seed, verdict in c["same" if m == w else "other"].items()]


def programs(root: Path, key: str) -> list[tuple]:
    """The same for W1: the harness's references of these two models, used as programs and as checks."""
    models, short = saved.SETS[key]["models"], {v: k for k, v in NAMES.items()}
    right = {(m, x["problem_id"], x["seed"]): x["canonical_accepted"] is True for m in short for run in models[m][1] for x in jsonl(root / run / "artefact_checks.jsonl") if x["strategy"] == saved.REF}
    own, (names, met) = saved.programs(root, key), saved.meetings(root, key)
    seeds = iter([(s, t) for _ in names for _, _, s in own for t in saved.SEEDS if t != s])  # the order in which `meetings` goes through them
    out = []
    for (p, writer, checker, passes, good, no, _), (_, t) in zip(met, seeds, strict=True):
        if writer in short and checker in short and passes and not good:
            out.append((p, short[writer], short[checker], right[checker, p, t], bool(no)))
    return out


def build(key: str, results: str = "results") -> dict:
    root = Path(results)
    return {"models": [NAMES[m] for m in MODELS], "two agents": table(agents(root, key)), "saved programs of the same two models": table(programs(root, key))}


def markdown(d: dict) -> str:
    L = ["# Why the other model's check stops more", "", "Exploratory, written after O9 was known. A reference counts as right if it agrees with the official solution on its own inputs, a milder test than the hidden tests in `reports/shared-mistakes/he.md`.",
         "Wrong programs that pass the printed examples. 95% bootstrap over problems.", ""]
    pc, pts = (lambda x: f"{100 * x['value']:.1f}% [{100 * x['ci'][0]:.1f}, {100 * x['ci'][1]:.1f}]"), (lambda x: f"{100 * x['value']:+.1f} [{100 * x['ci'][0]:.1f}, {100 * x['ci'][1]:.1f}]")
    for name in ("two agents", "saved programs of the same two models"):
        t = d[name]
        L += [f"## {name[0].upper()}{name[1:]}", "", "| of the meetings | same model checks | other model checks | same minus other, points |", "|---|---|---|---|"]
        L += [f"| the reference is {'right' if part == 'right' else part.split(', ')[1] + ' and stops the program'} | {pc(c['same model'])} | {pc(c['other model'])} | {pts(c['same minus other'])} |" for part, c in t["contrasts"].items()]
        L += ["", "| writer | checker | meetings | reference right | stopped by a right one | stopped by a wrong one |", "|---|---|---|---|---|---|"]
        L += [f"| {w} | {m} | {t['meetings'][i][j]} | " + " | ".join(f"{100 * t['shares'][part][i][j]:.0f}%" for part in PARTS) + " |" for i, w in enumerate(d["models"]) for j, m in enumerate(d["models"])] + [""]
    return "\n".join(L)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.team_why")
    ap.add_argument("key", choices=["he"])
    ap.add_argument("--results", default="results"); ap.add_argument("--out", default="reports/team")
    a = ap.parse_args(argv)
    d, out = build(a.key, a.results), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{a.key}_why.json").write_text(json.dumps(d, indent=1))
    (out / f"{a.key}_why.md").write_text(text := markdown(d))
    print(text)


if __name__ == "__main__":
    main()
