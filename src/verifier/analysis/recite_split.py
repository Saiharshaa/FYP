"""Is the reference's advantage confined to problems that the model knows by heart? (plan A of 2026-12-30 in the notebook, fixed before any number; exploratory)

`verifier.harness.recite` cut every statement after a quarter, a half and three quarters of its words and let the model go on. A problem is "recited" if after at
least one cut the next ten words were exactly those of the statement. A problem without a usable cut (fewer than ten words left each time) is in neither group.

Main number: MCC of the 7B's reference minus MCC of its reading (INCORRECT first), seed 0, on the held-out problems that it cannot recite; 95% bootstrap over problems.
Also: CORRECT first, MBPP+, the problems that are neither recited nor have a near-copy of the official solution as reference (`recall_similarity`), and whether
near-copies are more common among the recited problems. LiveCodeBench (published after the training of these models) shows how often ten words are right by chance.

    python -m verifier.analysis.recite_split --out reports/recite
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from verifier.analysis.open_models import HE, MB, PLAIN, RUNS, SWAPPED
from verifier.analysis.recall_similarity import BOOT, LIMIT, gain, official, references, similarity, tokens, verdict_tables
from verifier.harness.recite import NEED, load

MODELS = {"7B": "recite-x7b", "14B": "recite-x14b", "DeepSeek": "recite-xds"}
SET = {HE: "HumanEval+ held-out", MB: "MBPP+ unused"}
CONTROL = "LiveCodeBench"


def groups(path: Path) -> dict[str, dict[str, bool]]:
    """benchmark -> problem -> recited? Problems without a usable cut are left out."""
    out: dict[str, dict[str, bool]] = {}
    for (b, p), r in load(path).items():
        if r["cuts"]:
            out.setdefault(b, {})[p] = any(c["right_words"] >= NEED for c in r["cuts"])
    return out


def share_difference(a: list[bool], b: list[bool]) -> dict:
    """Share in a minus share in b, 95% interval from resampling the problems within each group."""
    x, y, rng = np.array(a, float), np.array(b, float), np.random.default_rng(2026)
    draw = lambda v: v[rng.integers(0, len(v), (BOOT, len(v)))].mean(1)
    if not len(x) or not len(y):
        return {"recited": None, "not": None}
    return {"recited": float(x.mean()), "not": float(y.mean()), "diff": float(x.mean() - y.mean()), "ci": [float(q) for q in np.percentile(draw(x) - draw(y), [2.5, 97.5])]}


def analyse(results: str = "results") -> dict:
    solution = official()
    norm = {k: tokens(*v) for k, v in solution.items()}
    out = {"need": NEED, "limit": LIMIT, "models": {}}
    for v, run in MODELS.items():
        f = Path(results) / run / "recite.jsonl"
        if not f.exists():
            continue
        g, asked = groups(f), load(f)
        d = {"recited": {b: {"problems": sum(k[0] == b for k in asked), "with a usable cut": len(x), "recited": sum(x.values())} for b, x in g.items()}}
        for b in (HE, MB):
            runs, known = RUNS[v, b], g[SET[b]]
            refs = {p: r for (p, s), r in references(results, [r.replace("verify-", "gen-") for r in runs]).items() if s == 0}
            copy = {p: (similarity(tokens(r["code"], "reference"), norm[p]) or 0) >= LIMIT for p, r in refs.items()}
            if missing := set(refs) - {p for k, p in asked if k == SET[b]}:
                raise ValueError(f"{v}, {b}: not asked yet: {sorted(missing)[:3]} (of {len(missing)})")
            e = {"near-copies": share_difference([copy[p] for p in refs if known.get(p) is True], [copy[p] for p in refs if known.get(p) is False]),
                 "right references": share_difference([refs[p]["right"] for p in refs if known.get(p) is True], [refs[p]["right"] for p in refs if known.get(p) is False])}
            for read, label in ((SWAPPED, "INCORRECT first"), (PLAIN, "CORRECT first")):
                t = verdict_tables(results, {0: runs}, read)[0]
                part = lambda keep: gain({p: row for p, row in t.items() if keep(p)})
                e[label] = {"all": part(lambda p: True), "not recited": part(lambda p: known.get(p) is False), "recited only": part(lambda p: known.get(p) is True),
                            "neither recited nor a near-copy": part(lambda p: known.get(p) is False and not copy[p])}
            d[b] = e
        out["models"][v] = d
    return out


def to_markdown(r: dict) -> str:
    cell = lambda x: "-" if x is None else f"{x['reading']:.2f} | {x['reference']:.2f} | {x['diff']:+.2f} [{x['ci'][0]:+.2f}, {x['ci'][1]:+.2f}]"
    md = ["# Can the verifier recite the problems, and does its reference win only there? (exploratory, planned before any number)", "",
          f"Recited: at least {r['need']} words in a row exactly right after at least one of three cuts, at temperature 0.", "",
          "| model | " + " | ".join((*SET.values(), CONTROL)) + " |", "|---|---|---|---|"]
    for v, d in r["models"].items():
        md.append(f"| {v} | " + " | ".join(f"{x['recited']} of {x['with a usable cut']} ({x['recited'] / x['with a usable cut']:.0%})" for x in (d["recited"][b] for b in (*SET.values(), CONTROL))) + " |")
    md += ["", "MCC of reading and of the reference, seed 0. Main number in bold.", "", "| model, problems | reading prompt | problems | number | MCC reading | MCC reference | difference [95% CI] |", "|---|---|---|---|---|---|---|"]
    for v, d in r["models"].items():
        for b in (HE, MB):
            for label in ("INCORRECT first", "CORRECT first"):
                for part, x in d[b][label].items():
                    bold = "**" if (v, b, label, part) == ("7B", HE, "INCORRECT first", "not recited") else ""
                    md.append(f"| {v}, {b} | {label} | {bold}{part}{bold} | {x['problems'] if x else 0} | {cell(x) if x else '- | - | -'} |")
    md += ["", "| model, problems | share of | recited problems | others | difference [95% CI] |", "|---|---|---|---|---|"]
    for v, d in r["models"].items():
        for b in (HE, MB):
            for name in ("near-copies", "right references"):
                x = d[b][name]
                md.append(f"| {v}, {b} | {name} | " + ("- | - | - |" if x["recited"] is None else f"{x['recited']:.0%} | {x['not']:.0%} | {100 * x['diff']:+.0f} points [{100 * x['ci'][0]:+.0f}, {100 * x['ci'][1]:+.0f}] |"))
    return "\n".join(md) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.recite_split")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/recite")
    a = ap.parse_args(argv)
    rep = analyse(a.results)
    if not rep["models"]:
        print("no recite run yet")
        return
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "recite_split.json").write_text(json.dumps(rep, indent=2))
    (out / "recite_split.md").write_text(to_markdown(rep))
    print(to_markdown(rep))


if __name__ == "__main__":
    main()
