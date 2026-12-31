"""Do the main results hold for models from three other makers? (V1-V6 and E3-E5, registered on 2026-12-31 before any of the models had seen a held-out problem)

Gemma 4 12B (Google), Ministral 3 14B (Mistral) and Phi-4 (Microsoft), each in its maker's own 4-bit file, judge the 1.5B's programs on the 123 held-out
HumanEval+ problems. Prompts, settings and scoring are those of the three earlier open verifiers. Reading with seed 0 in both orders, references with seeds 0 and 1.

Every test is about the mean over the three models, each with the same weight. 95% bootstrap over problems, the same drawn problems for all models. No verdict = reject.

V1 (primary)  MCC, the reference minus reading with INCORRECT first > 0
V2            the same against reading with CORRECT first > 0
V3            share of incorrect programs accepted by reading, CORRECT first minus INCORRECT first > 0
V4            MCC, the printed examples alone minus reading in the order that is better for each model on these same problems (which favours reading) > 0
V5            MCC, the examples and then the reference, if it passes them itself, minus the examples alone > 0
V6            who writes, who checks, as W1 but with these three models and two seeds (`shared_mistakes`, set "makers"): same model minus other model < 0
E3, E4, E5    the total error of each model's reference is within 0.05 of 1 - 0.93 r, where r is its share of right references (`share_rule`)

The references of both seeds count, reading has one seed. The values of the single models, of each seed alone and the same calculation for the three earlier models (seed 0) are descriptive.
A model with a file LEFT_OUT in its run (more_makers_chain.sh writes it by the stop rules) is reported and left out of the mean.

    python -m verifier.analysis.more_makers --out reports/more-makers
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from verifier.analysis import share_rule, shared_mistakes
from verifier.analysis.checked_reference import checked, split
from verifier.analysis.compare import load_items
from verifier.analysis.multiplicity import bootstrap, confusion, far, mcc
from verifier.analysis.statement_examples import alone, passed

SWAPPED, PLAIN, REF, SEEDS = "direct-swapped", "direct", "diffref-v2", [0, 1]
CORPUS, REFS = "heldout-mac-q15b", "refs-makers-he"
MODELS = {"Gemma": "xgemma", "Ministral": "xministral", "Phi-4": "xphi"}
EARLIER = {"7B": "x7b", "14B": "x14b", "DeepSeek": "xds"}  # the same calculation on known data, for comparison only
FORECASTS = {"Gemma": "E3", "Ministral": "E4", "Phi-4": "E5"}
FIRST, SECOND, BETTER = "reading, INCORRECT first", "reading, CORRECT first", "reading, better order"
TESTS = {"V1": (1, "mcc", "reference", FIRST), "V2": (1, "mcc", "reference", SECOND), "V3": (1, "far", SECOND, FIRST),
         "V4": (1, "mcc", "examples", BETTER), "V5": (1, "mcc", "checked", "examples")}
ONE = {"mcc": lambda s: mcc(s[..., :4]) - mcc(s[..., 4:]), "far": lambda s: far(s[..., :4]) - far(s[..., 4:])}
MEAN = {k: (lambda s, f=f: np.mean([f(s[..., i:i + 8]) for i in range(0, s.shape[-1], 8)], axis=0)) for k, f in ONE.items()}


def left_out(results: str, models: dict[str, str] = MODELS) -> dict[str, str]:
    return {m: f.read_text().strip() for m, x in models.items() if (f := Path(results) / f"gen-heldout-mac-{x}" / "LEFT_OUT").exists()}


def rules(results: str, x: str, seeds: list[int], ok: dict, refs: dict) -> dict[str, list]:
    """Verdicts of every rule for one model. The reference and the checked reference pool the seeds, the others are the same for each of them."""
    run, out = [f"verify-heldout-mac-{x}"], {"reference": [], "checked": []}
    for s in seeds:
        items = load_items(results, run, REF, s)
        good = {p: c[f"gen-heldout-mac-{x}-s{s}"] for p, c in refs.items() if f"gen-heldout-mac-{x}-s{s}" in c}
        if missing := {split(i)[0] for i in items} & set(ok) - set(good):
            raise ValueError(f"{x}, seed {s}: the examples were not run on the references of {sorted(missing)[:3]}")
        out["reference"] += items
        out["checked"] += checked(items, ok, good)
    first, second = (load_items(results, run, s, 0) for s in (SWAPPED, PLAIN))
    return {**out, FIRST: first, SECOND: second, "examples": alone(first, ok)}


def tables(results: str, models: dict[str, str], seeds: list[int], where: str) -> dict[str, dict[str, np.ndarray]]:
    """model -> rule -> problems x [tp, fn, fp, tn], with the same problems in the same order everywhere."""
    ok, refs, out, names = passed(results, [CORPUS]), passed(results, [where]), {}, None
    for m, x in models.items():
        per = {k: {p.split(":", 1)[-1]: v for p, v in confusion(items).items()} for k, items in rules(results, x, seeds, ok, refs).items()}
        for k, d in per.items():
            names = names or sorted(d)
            if sorted(d) != names:
                raise ValueError(f"{m}, {k}: other problems than the first model")
        out[m] = {k: np.array([d[p] for p in names], float) for k, d in per.items()}
        if len(seeds) > 1:  # the rules without a reference count once for each seed, so that all rules have the same number of judgements
            out[m] = {k: t if k in ("reference", "checked") else t * len(seeds) for k, t in out[m].items()}
        out[m][BETTER] = max((out[m][FIRST], out[m][SECOND]), key=lambda t: float(mcc(t.sum(axis=0))))
    return out


def row(t: dict[str, dict[str, np.ndarray]], a: str, b: str) -> np.ndarray:
    """problems x (8 counts for each model): rule a, then rule b. For MEAN."""
    return np.concatenate([np.concatenate([r[a], r[b]], axis=1) for r in t.values()], axis=1)


def registered(results: str, key: str) -> tuple[int, str, np.ndarray]:
    """For the register (`multiplicity`): predicted sign, statistic, per-problem sums."""
    sign, stat, a, b = TESTS[key]
    return sign, f"mean {stat}", row(tables(results, {m: x for m, x in MODELS.items() if m not in left_out(results)}, SEEDS, REFS), a, b)


def measure(x: np.ndarray, stat) -> dict:
    return {"diff": float(stat(x.sum(axis=0))), "ci": [float(v) for v in np.percentile(bootstrap(x, stat), [2.5, 97.5])]}


def compare(t: dict, sign: int, stat: str, a: str, b: str) -> dict:
    d = measure(row(t, a, b), MEAN[stat])
    return {**d, "holds": bool(sign * (d["ci"][0] if sign > 0 else d["ci"][1]) > 0), "by model": {m: measure(np.concatenate([r[a], r[b]], axis=1), ONE[stat]) for m, r in t.items()}}


def levels(t: dict) -> dict:
    def one(c):
        tp, fn, fp, tn = c.sum(axis=0)
        return {"far": float(fp / (fp + tn)), "frr": float(fn / (tp + fn)), "mcc": float(mcc(c.sum(axis=0)))}
    return {m: {k: one(c) for k, c in r.items()} for m, r in t.items()}


def forecasts(results: str, models: dict[str, str]) -> dict:
    out = {}
    for m, x in models.items():
        name = f"{m}, held-out"
        d = share_rule.describe(share_rule.cells(results, {name: [(f"verify-heldout-mac-{x}", f"gen-heldout-mac-{x}", CORPUS)]})[name], share_rule.K)
        out[m] = {"id": FORECASTS.get(m), **{k: d[k] for k in ("share_right", "reading", "observed", "predicted", "minus_predicted", "minus_predicted_ci", "better")}, "outcome": share_rule.outcome(d["minus_predicted"], d["minus_predicted_ci"])}
    return out


def analyse(results: str = "results", reports: str = "reports") -> dict:
    gone = left_out(results)
    use = {m: x for m, x in MODELS.items() if m not in gone}
    t, old = tables(results, use, SEEDS, REFS), tables(results, EARLIER, [0], "refs-heldout")
    say = lambda ok: "confirmed" if ok else "not confirmed"
    out = {"models": list(use), "left out": gone, "problems": len(next(iter(t.values()))["examples"]), "tests": {k: compare(t, *v) for k, v in TESTS.items()}, "levels": levels(t),
           "by seed": {str(s): {k: compare(one, *TESTS[k]) for k in ("V1", "V2", "V5")} for s in SEEDS if (one := tables(results, use, [s], REFS))}, "earlier models": {"tests": {k: compare(old, *v) for k, v in TESTS.items()}, "levels": levels(old)}, "forecasts": forecasts(results, use)}
    for k, d in out["tests"].items():
        out[k] = say(d["holds"])
    if not gone:  # the set of writers is fixed, so with a model left out V6 stays open
        w = shared_mistakes.score(Path(results), "makers", Path(reports))
        out["V6"], out["writers"] = w["V6"], {k: w["contrasts"]["stopped"][k] for k in ("same model", "other model", "same minus other")}
    return out


WORDS = {"V1": "MCC, reference minus reading with INCORRECT first", "V2": "MCC, reference minus reading with CORRECT first", "V3": "incorrect programs accepted by reading, CORRECT first minus INCORRECT first",
         "V4": "MCC, examples alone minus reading in the better order", "V5": "MCC, examples and checked reference minus examples alone"}


def markdown(r: dict) -> str:
    c = lambda d: f"{d['diff']:+.2f} [{d['ci'][0]:+.2f}, {d['ci'][1]:+.2f}]"
    q = lambda x: f"{x['far']:.0%} / {x['frr']:.0%} / {x['mcc']:.2f}"
    names, old = r["models"], list(r["earlier models"]["levels"])
    L = ["# Models from three other makers on the held-out problems", "", f"{r['problems']} problems, the 1.5B's programs, reading with seed 0, references with seeds 0 and 1. " + ", ".join(f"{k} {r[k]}" for k in ("V1", "V2", "V3", "V4", "V5", "V6") if k in r) + "."]
    L += [f"Left out by the stop rules: {m} ({why})." for m, why in r["left out"].items()]
    L += ["", "| | mean of the three [95% CI] | " + " | ".join(names) + " | the three earlier models, mean, seed 0 (known before) |", "|" + "---|" * (len(names) + 3)]
    L += [f"| {k}: {WORDS[k]} | **{c(d)}** | " + " | ".join(c(d["by model"][m]) for m in names) + f" | {c(r['earlier models']['tests'][k])} |" for k, d in r["tests"].items()]
    if "writers" in r:
        w = lambda d: f"{100 * d['value']:.1f} [{100 * d['ci'][0]:.1f}, {100 * d['ci'][1]:.1f}]"
        L += ["", f"V6, wrong programs that pass the examples and are stopped by the checked reference: same model {w(r['writers']['same model'])}%, other model {w(r['writers']['other model'])}%, difference {w(r['writers']['same minus other'])} points. Details: `reports/shared-mistakes/makers.md`."]
    L += ["", "## Incorrect accepted / correct rejected / MCC", "", "| rule | " + " | ".join([*names, *old]) + " |", "|" + "---|" * (len(names) + len(old) + 1)]
    for k in (FIRST, SECOND, "examples", "reference", "checked"):
        L += [f"| {k} | " + " | ".join(q(x[m][k]) for x, ms in ((r["levels"], names), (r["earlier models"]["levels"], old)) for m in ms) + " |"]
    L += ["", "## The references of each seed alone (descriptive)", ""] + [f"- {k}, seed {s}: {c(d)}; " + ", ".join(f"{m} {c(d['by model'][m])}" for m in names) for s, x in r["by seed"].items() for k, d in x.items()]
    L += ["", "## Forecasts from the share of right references", "", "| | right references | total error, reading | reference, observed | forecast 1 - 0.93 r | observed minus forecast | |", "|---|---|---|---|---|---|---|"]
    L += [f"| {m} ({d['id']}) | {d['share_right']:.0%} | {d['reading']:.2f} | {d['observed']:.2f} | {d['predicted']:.2f} | {d['minus_predicted']:+.3f} [{d['minus_predicted_ci'][0]:+.3f}, {d['minus_predicted_ci'][1]:+.3f}] | {d['outcome']} |" for m, d in r["forecasts"].items()]
    return "\n".join(L) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.more_makers")
    ap.add_argument("--results", default="results")
    ap.add_argument("--labels", default="reports", help="where the label reviews are")
    ap.add_argument("--out", default="reports/more-makers")
    a = ap.parse_args(argv)
    r, out = analyse(a.results, a.labels), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "more_makers.json").write_text(json.dumps(r, indent=1))
    (out / "more_makers.md").write_text(text := markdown(r))
    print(text)


if __name__ == "__main__":
    main()
