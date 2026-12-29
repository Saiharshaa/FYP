"""One number for the reference strategy: how often is the verifier's reference right?

The error model (verifier.analysis.error_model) has four parameters per verifier. In the ten finished runs s + d is close to 1: a wrong
reference tells right code from wrong code about as well as a coin, and an unusable one, which rejects everything, exactly as well (total error 1).
Only right references then carry information, and with one constant for all verifiers

  J = 1 - (FAR + FRR) = k * r        r: share of right references, one per problem and seed; k: fitted through the origin

r needs no labelled candidates, only problems with a known solution. The rule was seen in the finished runs, so it is tested on runs that did not
exist when k was fixed (registered on 2026-12-28, E1 and E2): observed minus predicted total error, 95% bootstrap over problems.

    python -m verifier.analysis.share_rule --out reports/error-model
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from verifier.analysis.by_category import _ci
from verifier.analysis.error_model import RUNS, add, count, load, model
from verifier.analysis.late_checks import LATER, UNUSED

NEW = {"DeepSeek, MBPP+ unused": "E1", "Qwen 14B, held-out": "E2"}
K = 0.93  # fixed on 2026-12-28 from the ten runs in finished(), before any reference of the two new runs existed
MARGIN = 0.05
SAMPLES = (25, 50)
EARLIER = {"DeepSeek, MBPP+ unused": "DeepSeek, held-out", "Qwen 14B, held-out": "Qwen 14B, MBPP+ unused"}  # the simpler forecast: the same verifier's error elsewhere


def cells(results: str, names: dict[str, list]) -> dict[str, dict[str, list[Counter]]]:
    """name -> problem -> [counts]. c["n", state] counts references (one per problem and seed)."""
    out = {}
    for name, parts in names.items():
        per = defaultdict(Counter)
        for part in parts:
            for p, rows in load(results, *part).items():
                per[p] += count(rows)
                for s in {r["seed"]: r["state"] for r in rows if r["state"]}.values():
                    per[p]["n", s] += 1
        out[name] = {p: [c] for p, c in per.items()}
    return out


def finished() -> dict[str, list]:
    return {**{k: [v] for k, v in RUNS.items()}, **{k: v for k, v in UNUSED.items() if k not in NEW}}


def share(c: Counter) -> float:
    n = {s: c["n", s] for s in ("right", "wrong", "unusable")}
    return n["right"] / sum(n.values())


def total_error(c: Counter) -> float | None:
    m = model(c)
    return None if None in (m["far"], m["frr"]) else m["far"] + m["frr"]


def fit(points: list[tuple[float, float]]) -> float:
    """k of J = k r by least squares. points: (r, J)."""
    return sum(r * j for r, j in points) / sum(r * r for r, _ in points)


def off_by(k: float):
    """Observed minus predicted total error."""
    def f(counts):
        c = add(counts)
        t = total_error(c)
        return None if t is None else t - (1 - k * share(c))
    return f


def coin(counts) -> float | None:
    m = model(add(counts))
    return None if None in (m["s"], m["d"]) else m["s"] + m["d"]


def from_a_sample(per: dict, k: float, m: int, draws: int = 4000, seed: int = 2026) -> dict | None:
    """How well do m random problems predict the total error on all the others? Root mean square difference for two ways to use the m problems:
    rule: count the right references (needs their solutions only); direct: measure the total error itself (needs labelled candidates)."""
    st, both = ("right", "wrong", "unusable"), (True, False)
    x = np.array([[c["n", "right"], sum(c["n", s] for s in st)] + [n for ok, bad in ((False, True), (True, False))
                  for n in (sum(c["ref", ok, s, bad] for s in st), sum(c["ref", ok, s, a] for s in st for a in both))] for (c,) in per.values()], float)
    if m > len(x) / 2:
        return None
    rng, diffs = np.random.default_rng(seed), []
    error = lambda v: v[2] / v[3] + v[4] / v[5]
    for _ in range(draws):
        i = rng.permutation(len(x))
        a, b = x[i[:m]].sum(0), x[i[m:]].sum(0)
        if a[3] and a[5] and b[3] and b[5]:  # both kinds of candidate on both sides
            diffs.append((error(b) - (1 - k * a[0] / a[1]), error(b) - error(a)))
    rule, direct = np.sqrt((np.array(diffs) ** 2).mean(0))
    return {"rule": float(rule), "direct": float(direct)}


def outcome(diff: float, ci) -> str:
    """held: within the margin. failed: outside it and the interval excludes zero. inconclusive: outside it, but zero is still possible."""
    if abs(diff) <= MARGIN:
        return "held"
    return "failed" if ci[0] > 0 or ci[1] < 0 else "inconclusive"


def better(d: dict) -> dict:
    """Which strategy has the lower total error, by the rule and as observed."""
    name = lambda t: "reference" if t < d["reading"] else "reading"
    return {"by_rule": name(d["predicted"]), "observed": name(d["observed"])}


def describe(per: dict, k: float) -> dict:
    counts = [x[0] for x in per.values()]
    c = add(counts)
    m = model(c)
    d = {"share_right": share(c), "reading": m.get("error_reading"), "observed": total_error(c), "predicted": 1 - k * share(c), "k_used": k,
         "minus_predicted": off_by(k)(counts), "minus_predicted_ci": _ci(per, off_by(k)), "s_plus_d": coin(counts), "s_plus_d_ci": _ci(per, coin)}
    return {**d, "better": better(d), "from_a_sample": {str(m): s for m in SAMPLES if (s := from_a_sample(per, k, m))}}


def analyse(results: str) -> dict:
    data = cells(results, finished())
    total = {n: add(x[0] for x in per.values()) for n, per in data.items()}
    points = {n: (share(c), 1 - total_error(c)) for n, c in total.items()}
    out = {"k_all": fit(list(points.values())), "k_fixed": K, "margin": MARGIN,
           "finished": {n: describe(per, fit([p for m, p in points.items() if m != n])) for n, per in data.items()}}
    ready = {n: parts for n, parts in {**UNUSED, **LATER}.items() if n in NEW and all((Path(results) / g / "artefact_checks.jsonl").exists() for _, g, _ in parts)}
    out["new"] = {n: {"id": NEW[n], **describe(per, K)} for n, per in cells(results, ready).items()}
    for n, d in out["new"].items():
        d["outcome"] = outcome(d["minus_predicted"], d["minus_predicted_ci"])
        d["simpler_forecast"] = out["finished"][EARLIER[n]]["observed"]
    return out


def sample_mean(ds, m) -> tuple[int, float, float]:
    xs = [d["from_a_sample"][str(m)] for d in ds if str(m) in d["from_a_sample"]]
    return len(xs), *((sum(x[k] ** 2 for x in xs) / len(xs)) ** .5 for k in ("rule", "direct"))


def to_markdown(rep: dict) -> str:
    iv = lambda d, k, f="+.3f": f"{d[k]:{f}} [{d[k + '_ci'][0]:{f}}, {d[k + '_ci'][1]:{f}}]"
    row = lambda n, d: f"| {n} | {100 * d['share_right']:.0f}% | {iv(d, 's_plus_d', '.2f')} | {d['reading']:.3f} | {d['observed']:.3f} | {d['predicted']:.3f} | {iv(d, 'minus_predicted')} |"
    head = ["| Verifier, problems | references right | s + d | total error, reading | total error, reference | predicted | observed - predicted |", "|---|---|---|---|---|---|---|"]
    miss, agree = [d["minus_predicted"] for d in rep["finished"].values()], sum(d["better"]["by_rule"] == d["better"]["observed"] for d in rep["finished"].values())
    return "\n".join(["# How far does the share of right references predict the strategy's error?", "", f"Rule: total error = 1 - k r. All ten finished runs give k = {rep['k_all']:.3f}.", "",
                      "## Finished runs, each predicted with k from the other nine", "", *head, *(row(n, d) for n, d in rep["finished"].items()), "",
                      f"Within {rep['margin']} of the prediction: {sum(abs(x) <= rep['margin'] for x in miss)} of {len(miss)}. Root mean square difference {(sum(x * x for x in miss) / len(miss)) ** .5:.3f}. "
                      f"The rule names the strategy with the lower total error in {agree} of {len(miss)}.", "",
                      "## From a small sample to all other problems", "", "Root mean square difference between the total error on the problems outside the sample and its forecast from m problems inside it. "
                      "Rule: 1 - k r, needs the solutions of the m problems only. Direct: the total error measured on them, needs ten labelled candidates for each.", "",
                      "| Verifier, problems | m = 25: rule | direct | m = 50: rule | direct |", "|---|---|---|---|---|",
                      *(f"| {n} | " + " | ".join(f"{d['from_a_sample'][str(m)][w]:.3f}" if str(m) in d["from_a_sample"] else "-" for m in SAMPLES for w in ("rule", "direct")) + " |"
                        for n, d in {**rep["finished"], **rep["new"]}.items()), "",
                      *(f"m = {m}, over the {(s := sample_mean(rep['finished'].values(), m))[0]} finished runs that are large enough: rule {s[1]:.3f}, direct {s[2]:.3f}." for m in SAMPLES), "",
                      f"## New runs (registered, k = {rep['k_fixed']})", "",
                      *([*head, *(row(f"{n} ({d['id']})", d) for n, d in rep["new"].items()), "",
                         *(f"{d['id']}: {d['outcome']}. Simpler forecast, the same verifier's total error on its earlier problems: {d['simpler_forecast']:.3f}. "
                           f"Lower total error: {d['better']['by_rule']} by the rule, {d['better']['observed']} as observed." for d in rep["new"].values())] if rep["new"] else ["Not run yet."])]) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.share_rule")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/error-model")
    a = ap.parse_args(argv)
    rep = analyse(a.results)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "share_rule.json").write_text(json.dumps(rep, indent=2))
    (out / "share_rule.md").write_text(to_markdown(rep))
    print(to_markdown(rep))


if __name__ == "__main__":
    main()
