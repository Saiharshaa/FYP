"""Pre-registered 2026-12-28 (X3, X4, M3, M4) and 2026-12-29 (X5-X7): a reference against reading for the three open verifiers on both older benchmarks.

    python -m verifier.analysis.open_models --out reports/open-models

X3 (primary): DeepSeek, 276 unused MBPP+ problems, MCC(reference) - MCC(reading, INCORRECT first) > 0.
X4: the same against reading with CORRECT first, the better of DeepSeek's two prompts on the held-out problems.
M3 (primary): 14B, 123 held-out HumanEval+ problems, MCC(reference) - MCC(reading, INCORRECT first) > 0.
M4: the same pair, false-accept rate < 0.
X5, X6, X7: MCC(reference) - MCC(reading, CORRECT first) > 0 for the 7B on MBPP+, the 14B on MBPP+ and the 14B on HumanEval+. Registered after X4 had failed,
so that all six pairs are tested against both reading prompts.
Seed 0, benchmark labels, no verdict = reject, 95% bootstrap over problems, with the code that decided the earlier tests: `mbpp_confirm`
for MBPP+ (C1, M1) and `compare` for HumanEval+ (H1, X1). The other pairs are repeated from the logs, so that the table of all six is complete.
Descriptive: everything else, and the mean MCC difference over the six pairs, each weighted equally (problems resampled within a benchmark,
the same ones for all three verifiers). Fixed on 2026-12-30, before X5-X7 were run: the same mean with CORRECT first, and with the better of
the two prompts for each pair. The better one is the one with the higher MCC on these same problems, which favours reading.
Pairs whose run does not exist yet, or is not finished, are left out, and the mean is given only for all six.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from verifier.analysis import mbpp_confirm
from verifier.analysis.compare import load_items, paired
from verifier.analysis.multiplicity import both, confusion, mcc

SWAPPED, PLAIN, REF = "direct-swapped", "direct", "diffref-v2"
HE, MB = "HumanEval+ held-out", "MBPP+ unused"
RUNS = {(v, b): runs for v, x in (("7B", "x7b"), ("14B", "x14b"), ("DeepSeek", "xds"))
        for b, runs in ((HE, [f"verify-heldout-mac-{x}"]), (MB, [f"verify-mbpp150-unseen-{x}", f"verify-mbpp126-rest-{x}"]))}
LABELS = ("reports/mbpp150-unseen/labels.json", "reports/mbpp126-rest/labels.json")
SIDES = ("reference", "reading", "diff", "ci")


def cell(results: str, benchmark: str, runs: list[str], read: str, drop_contested: dict | None = None) -> dict:
    """One verifier on one benchmark: reference against one reading prompt, seed 0."""
    if benchmark == MB:
        v = mbpp_confirm.seed0(results, runs, read)
        drop = mbpp_confirm.contested(results, runs, drop_contested) if drop_contested else frozenset()
        c = mbpp_confirm.compare(v, drop, read)
        return {"problems": c["problems"], "candidates": c["candidates"], **{m: {k: c["difference"][m][k] for k in SIDES} for m in ("mcc", "far", "frr")}}
    c = paired(load_items(results, runs, REF, 0), load_items(results, runs, read, 0))
    return {"problems": c["n_problems"], "candidates": c["n_items"],
            **{m: dict(zip(SIDES, (c[m]["a"], c[m]["b"], c[m]["diff"], list(c[m]["diff_ci95"])))) for m in ("mcc", "far", "frr")}}


def mean_gain(tables: dict[tuple[str, str], np.ndarray], n: int = 100_000, seed: int = 2026) -> dict:
    """tables: (verifier, benchmark) -> per problem [tp, fn, fp, tn] of the reference, then of reading. Rows of one benchmark must be the same problems."""
    rng, total = np.random.default_rng(seed), 0.0
    gain = lambda s: mcc(s[..., :4]) - mcc(s[..., 4:])
    for b in sorted({k[1] for k in tables}):
        xs = [x for k, x in tables.items() if k[1] == b]
        if len({len(x) for x in xs}) != 1:
            raise ValueError(f"{b}: the verifiers judged different problems")
        w = rng.multinomial(len(xs[0]), np.full(len(xs[0]), 1 / len(xs[0])), size=n)
        total = total + sum(gain(w @ x) for x in xs)
    return {"pairs": len(tables), "mean": float(np.mean([gain(x.sum(axis=0)) for x in tables.values()])),
            "ci": [float(q) for q in np.percentile(total / len(tables), [2.5, 97.5])]}


def better_prompt(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Of two tables for mean_gain, which share the reference and differ in the reading prompt, the one whose reading has the higher MCC."""
    if not np.array_equal(a[:, :4], b[:, :4]):
        raise ValueError("the two tables do not hold the same reference verdicts")
    return a if mcc(a[:, 4:].sum(axis=0)) >= mcc(b[:, 4:].sum(axis=0)) else b


def total_error(t: np.ndarray) -> np.ndarray:
    """FAR + FRR of [tp, fn, fp, tn]. Unlike MCC it does not change with the share of correct candidates."""
    return t[..., 2] / (t[..., 2] + t[..., 3]) + t[..., 1] / (t[..., 0] + t[..., 1])


def error_gain(x: np.ndarray, n: int = 20_000, seed: int = 2026) -> dict:
    """x: a table for mean_gain. Total error of the reference minus that of reading; below zero, the reference errs less."""
    diff = lambda s: total_error(s[..., :4]) - total_error(s[..., 4:])
    w, t = np.random.default_rng(seed).multinomial(len(x), np.full(len(x), 1 / len(x)), size=n), x.sum(axis=0)
    return {"reference": float(total_error(t[:4])), "reading": float(total_error(t[4:])), "diff": float(diff(t)), "ci": [float(q) for q in np.percentile(diff(w @ x), [2.5, 97.5])]}


def decide(cells: dict) -> dict:
    """The registered decisions for which the runs exist. cells: (verifier, benchmark, prompt) -> cell."""
    more = lambda c: c["mcc"]["ci"][0] > 0
    rules = {"X3": (("DeepSeek", MB, SWAPPED), more), "X4": (("DeepSeek", MB, PLAIN), more), "M3": (("14B", HE, SWAPPED), more), "M4": (("14B", HE, SWAPPED), lambda c: c["far"]["ci"][1] < 0),
             "X5": (("7B", MB, PLAIN), more), "X6": (("14B", MB, PLAIN), more), "X7": (("14B", HE, PLAIN), more)}
    return {k: f(cells[c]) for k, (c, f) in rules.items() if c in cells}


def analyse(results: str = "results") -> dict:
    labels = {}
    for f in LABELS:
        labels.update(json.loads(Path(f).read_text())["labels"])
    cells = {}
    for v, b, s in [(*k, s) for s in (SWAPPED, PLAIN) for k in RUNS]:
        try:
            cells[v, b, s] = cell(results, b, RUNS[v, b], s)
        except (FileNotFoundError, ValueError) as e:  # not run yet, or not finished
            print(f"left out: {v}, {b}, {s}: {type(e).__name__}: {str(e)[:100]}")
    runs = {k: r for k, r in RUNS.items() if (*k, SWAPPED) in cells}
    unusable = {}
    for (v, b), r in runs.items():
        items = load_items(results, r, REF, 0)
        unusable[f"{v}, {b}"] = sum(i.verdict is None for i in items) / len(items)
    first = lambda s: "INCORRECT" if s == SWAPPED else "CORRECT"
    out = {"decisions": decide(cells), "pairs": {f"{v}, {b}, {first(s)} first": d for (v, b, s), d in cells.items()},
           "without_contested": {f"{v}, {first(s)} first": cell(results, MB, RUNS[v, MB], s, labels) for v, b, s in cells if b == MB}, "no_verdict_with_reference": unusable}
    if len(runs) == len(RUNS):
        table = lambda s: {k: both(*(confusion(load_items(results, r, x, [0])) for x in (REF, s))) for k, r in runs.items()}
        swapped = table(SWAPPED)
        out["mean_of_six"] = mean_gain(swapped)
        if all((*k, PLAIN) in cells for k in RUNS):
            plain = table(PLAIN)
            out["mean_of_six_correct_first"] = mean_gain(plain)
            best = {k: better_prompt(swapped[k], plain[k]) for k in RUNS}
            out["mean_of_six_better_prompt"] = mean_gain(best)
            # exploratory: added after X4 and X6 had failed, decides nothing
            out["better_prompt_by_verifier"] = {name: mean_gain({k: x for k, x in best.items() if k[0] in vs})
                                                for name, vs in (("7B", ("7B",)), ("14B", ("14B",)), ("DeepSeek", ("DeepSeek",)), ("14B and DeepSeek", ("14B", "DeepSeek")))}
            out["total_error"] = {f"{v}, {b}, {first(s)} first": error_gain(t[v, b]) for s, t in ((SWAPPED, swapped), (PLAIN, plain)) for v, b in RUNS}
    return out


def to_markdown(rep: dict) -> str:
    f = lambda d, k=1, s="+.2f": f"{d['reading'] * k:{s[1:]}} | {d['reference'] * k:{s[1:]}} | {d['diff'] * k:{s}} [{d['ci'][0] * k:{s}}, {d['ci'][1] * k:{s}}]"
    means = [(rep[k], text) for k, text in (("mean_of_six", "INCORRECT first"), ("mean_of_six_correct_first", "CORRECT first"), ("mean_of_six_better_prompt", "the better prompt for each pair, chosen on the same problems")) if k in rep]
    rows = lambda ds: [f"| {n} | {d['problems']} | {f(d['mcc'])} | {f(d['far'], 100, '+.1f')} | {f(d['frr'], 100, '+.1f')} |" for n, d in ds.items()]
    head = ["| Verifier, benchmark, order in the reading prompt | problems | MCC reading | reference | difference | FAR reading | reference | difference | FRR reading | reference | difference |", "|" + "---|" * 11]
    by = ["## The mean against the better prompt, by verifier (exploratory: added after X4 and X6 had failed, decides nothing)", "", "| Verifier | pairs | mean MCC difference |", "|---|---|---|",
          *[f"| {n} | {m['pairs']} | {m['mean']:+.3f} [{m['ci'][0]:+.3f}, {m['ci'][1]:+.3f}] |" for n, m in rep["better_prompt_by_verifier"].items()], ""] if "better_prompt_by_verifier" in rep else []
    errors = ["## Total error, false accepts plus false rejects (exploratory: added after X4 and X6 had failed, decides nothing)", "", "| Verifier, benchmark, order in the reading prompt | reading | reference | difference |", "|---|---|---|---|",
              *[f"| {n} | {f(d)} |" for n, d in rep["total_error"].items()], ""] if "total_error" in rep else []
    return "\n".join(["# A reference against reading: three open verifiers, two older benchmarks (seed 0)", "", "Registered 2026-12-28 and 29: "
                      + ", ".join(f"{k} {'confirmed' if v else 'not confirmed'}" for k, v in rep["decisions"].items()) + ".", "", *head, *rows(rep["pairs"]), "",
                      *[x for m, text in means for x in (f"Mean MCC difference over the {m['pairs']} pairs with {text}: {m['mean']:+.3f} [{m['ci'][0]:+.3f}, {m['ci'][1]:+.3f}] (descriptive).", "")],
                      *by, *errors, "## MBPP+ without contested candidates (first rater)", "", *head, *rows(rep["without_contested"]), "",
                      "No verdict with a reference: " + ", ".join(f"{k} {v:.1%}" for k, v in rep["no_verdict_with_reference"].items()) + "."]) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.open_models")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/open-models")
    a = ap.parse_args(argv)
    rep = analyse(a.results)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "open_models.json").write_text(json.dumps(rep, indent=1))
    (out / "open_models.md").write_text(to_markdown(rep))
    print(to_markdown(rep))


if __name__ == "__main__":
    main()
