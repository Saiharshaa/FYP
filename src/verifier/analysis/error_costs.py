"""When is a verifier's word worth having, and which check is the cheapest? (exploratory: made on 2026-12-30, after X4 and X6 had failed; it decides nothing)

MCC and FAR + FRR weigh the two kinds of error in a fixed way, and for the 14B and for DeepSeek the answer depended on which of the two was used.
Here a false accept costs k times as much as a false reject, and k takes every value from 1/4 to 32. The cost of a check on a set of candidates is
k * false accepts + false rejects. It is given as a share of what the better of two fixed answers costs (accept everything, reject everything):
0 is a perfect check, and 1 is no better than not looking at the code. This is the decision curve analysis of Vickers and Elkin (2006) with the two
costs written as a ratio. FAR + FRR is the special case in which k is the number of correct candidates for each incorrect one (about 1.5 here).

A check beats both fixed answers for k between FN / TN and TP / FP. The upper end is the odds that an accepted program is correct, so it follows from
the share of accepted programs that are wrong, which is reported with its interval. There is no such k exactly when TPR - FPR is not above zero.

At every k the reference (seed 0) is compared with four rivals on the same candidates: reading with either prompt (seed 0) and the two fixed answers.
"Cheapest" is by the estimate. "Clearly cheapest" means that the 95% interval of the difference (bootstrap over problems) lies below zero against every
one of them. A stricter version adds reading at the order and cut-off that are cheapest at this very k on these same problems, chosen again in every
resample, which favours reading. It needs the saved probabilities (`verifier.harness.verdict_odds`) and is left out where they do not exist.
The share of correct code matters for the cost, and it is that of each set (about 60%).

    python -m verifier.analysis.error_costs --out reports/error-costs
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from verifier.analysis.best_cutoff import READERS, VERIFIERS, levels, reader, scores
from verifier.analysis.compare import load_items
from verifier.analysis.multiplicity import confusion
from verifier.analysis.open_models import HE, PLAIN, REF, RUNS, SWAPPED

K = 2.0 ** (np.arange(-24, 61) / 12)  # 1/4 to 32, twelve steps for each doubling
SHOWN = (1, 2, 3, 4)
N, CHUNK, SEED = 20_000, 500, 2026
CLAUDE = {("Haiku", HE): ["verify-heldout-claude-haiku"], ("Sonnet", HE): ["verify-heldout-claude-sonnet"],  # one reading prompt only
          ("Opus", HE): ["verify-heldout-claude"], ("Opus", "MBPP+"): ["verify-mbpp100-claude"]}


def errors(t: np.ndarray) -> np.ndarray:
    """[tp, fn, fp, tn] -> [false accepts, false rejects]"""
    return np.stack([t[..., 2], t[..., 1]], -1)


def worth(t: np.ndarray, w: np.ndarray) -> dict:
    """The share of accepted programs that are wrong, and the values of k for which the check beats both fixed answers."""
    share = lambda x: x[..., 2] / (x[..., 0] + x[..., 2])
    s, (low, high) = float(share(t.sum(0))), np.percentile(share(w @ t), [2.5, 97.5])
    odds = lambda q: float(1 / q - 1) if q > 0 else None
    return {"wrong_among_accepted": s, "ci": [float(low), float(high)], "from": float(t[:, 1].sum() / t[:, 3].sum()), "up_to": odds(s), "up_to_ci": [odds(high), odds(low)]}


def cheapest_reading(h: np.ndarray, ks: np.ndarray) -> np.ndarray:
    """draws x (incorrect, correct) x level -> draws x k: the lowest cost of any cut-off, accepting nothing included."""
    fp = np.cumsum(h[:, 0, ::-1], -1)  # accepting the highest level only, the two highest, and so on
    fn = h[:, 1].sum(-1, keepdims=True) - np.cumsum(h[:, 1, ::-1], -1)
    out = np.empty((len(h), len(ks)))
    for j, k in enumerate(ks):
        out[:, j] = np.minimum((k * fp + fn).min(-1), h[:, 1].sum(-1))
    return out


def spans(ks: np.ndarray, yes: np.ndarray) -> list[list[float]]:
    """The stretches of k in which something holds."""
    out, start = [], None
    for i, y in enumerate([*yes, False]):
        if y and start is None:
            start = i
        if not y and start is not None:
            out.append([float(ks[start]), float(ks[i - 1])])
            start = None
    return out


def one_set(ref: np.ndarray, readings: dict[str, np.ndarray], histograms: dict[str, np.ndarray] | None = None, ks: np.ndarray = K, n: int = N, seed: int = SEED) -> dict:
    """ref and readings: problem x [tp, fn, fp, tn]. histograms: reader -> problem x (incorrect, correct) x level, for the stricter version."""
    good, bad = ref[:, 0] + ref[:, 1], ref[:, 2] + ref[:, 3]
    if any(not np.array_equal(r[:, 0] + r[:, 1], good) or not np.array_equal(r[:, 2] + r[:, 3], bad) for r in readings.values()):
        raise ValueError("the checks did not judge the same candidates")
    zero = np.zeros_like(good)
    e = {"reference": errors(ref), **{k: errors(r) for k, r in readings.items()}, "accept all": np.stack([bad, zero], -1), "reject all": np.stack([zero, good], -1)}
    price = np.stack([ks, np.ones_like(ks)])  # false accepts, false rejects
    w = np.random.default_rng(seed).multinomial(len(ref), np.full(len(ref), 1 / len(ref)), size=n)
    high = {r: np.percentile((w @ (e["reference"] - e[r])) @ price, 97.5, axis=0) for r in e if r != "reference"}
    cost = {c: x.sum(0) @ price for c, x in e.items()}
    fixed = np.minimum(cost["accept all"], cost["reject all"])
    rivals = [r for r in e if r != "reference"]
    lead = cost["reference"] < np.min([cost[r] for r in rivals], 0)
    clear = np.max([high[r] for r in rivals], 0) < 0
    out = {"problems": len(ref), "candidates": int((good + bad).sum()), "share_correct": float(good.sum() / (good + bad).sum()),
           "worth": {c: worth(t, w) for c, t in {**readings, "reference": ref}.items()},
           "cheapest": spans(ks, lead), "clearly_cheapest": spans(ks, clear), "k": [float(k) for k in ks], "cost": {c: [float(v) for v in cost[c] / fixed] for c in e}}
    if histograms:
        best = np.min([cheapest_reading(h.sum(0)[None], ks)[0] for h in histograms.values()], 0)
        diff = []
        for i in range(0, n, CHUNK):
            c = w[i:i + CHUNK]
            diff.append((c @ e["reference"]) @ price - np.min([cheapest_reading(np.tensordot(c, h, axes=(1, 0)), ks) for h in histograms.values()], 0))
        top = np.percentile(np.concatenate(diff), 97.5, axis=0)
        out["cost"]["best cut-off"] = [float(v) for v in best / fixed]
        out["cheapest_with_cutoff"] = spans(ks, lead & (cost["reference"] < best))
        out["clearly_cheapest_with_cutoff"] = spans(ks, clear & (top < 0))
    return out


def by_problem(table: dict) -> dict:
    """The loader names a problem "corpus:problem". The saved probabilities use the problem alone, which is unique within a set."""
    out = {k.split(":", 1)[1]: v for k, v in table.items()}
    if len(out) != len(table):
        raise ValueError("a problem occurs in two corpora")
    return out


def analyse(results: str = "results") -> dict:
    out = {}
    for (v, b), runs in {**RUNS, **CLAUDE}.items():
        asked = {"INCORRECT first": SWAPPED} | ({} if (v, b) in CLAUDE else {"CORRECT first": PLAIN})
        c = {s: by_problem(confusion(load_items(results, runs, s, [0]))) for s in (REF, *asked.values())}
        problems = sorted(c[REF])
        if any(sorted(x) != problems for x in c.values()):
            raise ValueError(f"{v}, {b}: the checks cover different problems")
        t = {s: np.array([x[p] for p in problems], float) for s, x in c.items()}
        hist = None
        if v in VERIFIERS:
            try:
                data = scores(results, b, VERIFIERS[v])
                hist = {r: levels(reader(data, orders), data["correct"], problems)[0] for r, orders in READERS.items()}
            except FileNotFoundError as e:
                print(f"without the best cut-off: {v}, {b}: {str(e)[:90]}")
        out[f"{v}, {b}"] = one_set(t[REF], {r: t[s] for r, s in asked.items()}, hist)
    return out


def to_markdown(rep: dict) -> str:
    span = lambda s: "never" if not s else ", ".join(f"{a:.2g} to {b:.2g}" for a, b in s)
    at = lambda d, c, k: f"{d['cost'][c][int(np.argmin(np.abs(np.array(d['k']) - k)))]:.2f}" if c in d["cost"] else "-"
    wrong = lambda d, c: "-" if c not in d["worth"] else f"{d['worth'][c]['wrong_among_accepted']:.1%} [{d['worth'][c]['ci'][0]:.1%}, {d['worth'][c]['ci'][1]:.1%}]"
    pays = lambda d, c: "-" if c not in d["worth"] else f"{d['worth'][c]['from']:.2f} to {d['worth'][c]['up_to']:.1f}"
    checks = ("INCORRECT first", "CORRECT first", "reference")
    L = ["# When is a verifier's word worth having, and which check is the cheapest? (exploratory)", "",
         "Made after X4 and X6 had failed; it decides nothing. Seed 0, benchmark labels, 95% bootstrap over problems.", "",
         "## Of the programs that a check accepts, how many are wrong?", "",
         "| Verifier, problems | correct code | reading, INCORRECT first | reading, CORRECT first | reference |", "|---|---|---|---|---|"]
    L += [f"| {n} | {d['share_correct']:.0%} | " + " | ".join(wrong(d, c) for c in checks) + " |" for n, d in rep.items()]
    L += ["", "## For which costs is the check better than accepting everything and than rejecting everything?", "",
          "A false accept costs k times as much as a false reject. The ranges of k:", "",
          "| Verifier, problems | reading, INCORRECT first | reading, CORRECT first | reference |", "|---|---|---|---|"]
    L += [f"| {n} | " + " | ".join(pays(d, c) for c in checks) + " |" for n, d in rep.items()]
    L += ["", "## For which costs is the reference the cheapest of all?", "",
          "Rivals: reading with each prompt, accepting everything, rejecting everything. Clearly: the interval lies below zero against each of them. k runs from 0.25 to 32.", "",
          "| Verifier, problems | cheapest | clearly cheapest | cheapest, also against the best cut-off for each k | clearly |", "|---|---|---|---|---|"]
    L += [f"| {n} | {span(d['cheapest'])} | {span(d['clearly_cheapest'])} | "
          + (f"{span(d['cheapest_with_cutoff'])} | {span(d['clearly_cheapest_with_cutoff'])} |" if "cheapest_with_cutoff" in d else "- | - |") for n, d in rep.items()]
    L += ["", "## Cost as a share of the better fixed answer (0 is perfect, 1 is no better than not looking)", "",
          "| Verifier, problems | k | reading, INCORRECT first | reading, CORRECT first | reading at its best cut-off for this k | reference |", "|---|---|---|---|---|---|"]
    L += [f"| {n} | {k} | " + " | ".join(at(d, c, k) for c in ("INCORRECT first", "CORRECT first", "best cut-off", "reference")) + " |" for n, d in rep.items() for k in SHOWN]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.error_costs")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/error-costs")
    a = ap.parse_args(argv)
    rep = analyse(a.results)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "error_costs.json").write_text(json.dumps(rep, indent=1))
    (out / "error_costs.md").write_text(to_markdown(rep))
    print(to_markdown(rep))


if __name__ == "__main__":
    main()
