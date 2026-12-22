"""Post-hoc analyses promised in the project plan, from logged results only (no model calls).

    python -m verifier.analysis.plan_checks --out reports/plan-checks

1. subtle vs obvious bugs (plan H3): an incorrect candidate is "subtle" if it passes the
   benchmark's original tests and fails only the strengthened ones, else "obvious".
2. difficulty: problems split by the generator's own pass rate (10 candidates each).
3. selection threshold (plan H4): gain captured against Youden's J = 1 - FRR - FAR, and the
   gain a verifier with the same FAR/FRR but independent errors would capture (exact expectation).
4. repair threshold: repairs that fixed / broke code in the logged repair loop, and the
   break-even false-reject rate.
5. generator strength vs subtlety: false accepts on code by the 1.5B model and by Claude Haiku
   (same 173 problems, seed 0), within the subtle and obvious groups.
Exploratory: designed after all results were known. 95% CIs: bootstrap over problems.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from math import comb
from pathlib import Path

from verifier.analysis.by_category import _ci
from verifier.harness.runlog import RunLog
from verifier.harness.verify import load_corpus
from verifier.strategies import PARSERS

SETS = {
    "Qwen 1.5B, pilot": ["verify-pilot-mac-q15b"],
    "Qwen 14B, pilot": ["verify-pilot-mac-x14b"],
    "DeepSeek, held-out": ["verify-heldout-mac-xds"],
    "Qwen 7B, HumanEval+": ["verify-pilot-mac-x7b", "verify-heldout-mac-x7b"],
    "Qwen 7B, MBPP+": ["verify-mbpp100-mac-x7b"],
    "Claude Haiku, held-out": ["verify-heldout-claude-haiku"],
    "Claude Sonnet, held-out": ["verify-heldout-claude-sonnet"],
    "Claude Opus, held-out": ["verify-heldout-claude"],
    "Claude Opus, MBPP+": ["verify-mbpp100-claude"],
}
GENERATORS = {
    "Qwen 7B": {"1.5B": ["verify-heldout-mac-x7b", "verify-lcb50-mac-x7b"],
                "Haiku": ["verify-heldout-haiku-gen-x7b", "verify-lcb50-haiku-gen-x7b"]},
    "Claude Opus": {"1.5B": ["verify-heldout-claude", "verify-lcb50-claude"],
                    "Haiku": ["verify-heldout-haiku-gen-xopus", "verify-lcb50-haiku-gen-xopus"]},
}
KEEP = ("direct", "direct-swapped", "reason", "selftest-v2", "diffref-v2")


def items(results: str, runs: list[str]) -> dict[str, list[dict]]:
    parse, out = PARSERS["v1"], defaultdict(list)
    for run in runs:
        corpus = json.loads((Path(results) / run / "verify_meta.json").read_text())["corpus_run"]
        rows, _ = load_corpus(results, corpus)
        row = {(r["problem_id"], r["candidate_id"]): r for r in rows}
        n_ok, n = defaultdict(int), defaultdict(int)
        for r in rows:
            n[r["problem_id"]] += 1
            n_ok[r["problem_id"]] += bool(r["correct"])
        seen = defaultdict(dict)
        for rec in RunLog(run, results).records():
            k = (rec.problem_id, rec.candidate_id)
            if k in row and rec.strategy in KEEP:
                seen[(rec.strategy, rec.seed)][k] = parse(rec.response) is True
        for (strat, seed), d in seen.items():
            if len(d) != len(row):
                continue
            for k, acc in d.items():
                r = row[k]
                out[strat].append({"problem": f"{corpus}:{k[0]}", "seed": seed, "ok": bool(r["correct"]), "acc": acc,
                                   "subtle": r["base_status"] == "pass", "timeout": r["failure_category"] == "timeout",
                                   "pass_rate": n_ok[k[0]] / n[k[0]]})
    return out


def rate(xs):
    return sum(x["acc"] for x in xs) / len(xs) if xs else None


def by_problem(xs):
    g = defaultdict(list)
    for x in xs:
        g[x["problem"]].append(x)
    return g


def subtle(xs):
    bad = [x for x in xs if not x["ok"]]
    diff = lambda ys: None if not (a := [y for y in ys if y["subtle"]]) or not (b := [y for y in ys if not y["subtle"]]) else rate(a) - rate(b)
    s, o = [x for x in bad if x["subtle"]], [x for x in bad if not x["subtle"]]
    nt = [x for x in bad if not x["timeout"]]
    seeds = len({x["seed"] for x in xs})
    return {"n_subtle": len(s) // seeds, "n_subtle_problems": len(by_problem(s)), "n_obvious": len(o) // seeds,
            "far_subtle": rate(s), "far_subtle_ci": _ci(by_problem(s), rate), "far_obvious": rate(o),
            "far_obvious_ci": _ci(by_problem(o), rate), "diff": diff(bad), "diff_ci": _ci(by_problem(bad), diff),
            "diff_without_timeouts": diff(nt), "diff_without_timeouts_ci": _ci(by_problem(nt), diff)}


def difficulty(xs):
    out = {}
    for name, lo, hi in (("hard (0-3 of 10 correct)", 0, .35), ("medium (4-7)", .35, .75), ("easy (8-10)", .75, 1.01)):
        ys = [x for x in xs if lo <= x["pass_rate"] < hi]
        bad, good = [y for y in ys if not y["ok"]], [y for y in ys if y["ok"]]
        out[name] = {"problems": len(by_problem(ys)), "far": rate(bad), "far_ci": _ci(by_problem(bad), rate),
                     "frr": None if not good else 1 - rate(good),
                     "frr_ci": None if not good else _ci(by_problem(good), lambda z: 1 - rate(z) if z else None)}
    return out


def pick(n_ok_acc, n_bad_acc, c, k):
    return n_ok_acc / (n_ok_acc + n_bad_acc) if n_ok_acc + n_bad_acc else c / k


def independent(c, k, tpr, far):
    b = lambda n, i, p: comb(n, i) * p**i * (1 - p) ** (n - i)
    return sum(b(c, i, tpr) * b(k - c, j, far) * pick(i, j, c, k) for i in range(c + 1) for j in range(k - c + 1))


def selection(xs):
    good, bad = [x for x in xs if x["ok"]], [x for x in xs if not x["ok"]]
    tpr, far = rate(good), rate(bad)
    seeds = sorted({x["seed"] for x in xs})
    g = by_problem(xs)

    def stats(probs):
        obs = ind = rnd = orc = 0.0
        for p in probs:
            for s in seeds:
                ys = [y for y in g[p] if y["seed"] == s]
                k, c = len(ys), sum(y["ok"] for y in ys)
                obs += pick(sum(y["ok"] and y["acc"] for y in ys), sum(not y["ok"] and y["acc"] for y in ys), c, k)
                ind += independent(c, k, tpr, far)
                rnd += c / k
                orc += c > 0
        return (obs - rnd) / (orc - rnd), (ind - rnd) / (orc - rnd)
    o, i = stats(g)
    return {"tpr": tpr, "far": far, "youden_j": tpr - far, "gain_observed": o, "gain_if_independent": i}


def confusion_counts(xs):
    tp = sum(x["ok"] and x["acc"] for x in xs); fn = sum(x["ok"] and not x["acc"] for x in xs)
    fp = sum(not x["ok"] and x["acc"] for x in xs); tn = sum(not x["ok"] and not x["acc"] for x in xs)
    den = ((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn)) ** 0.5
    return {"seeds": len({x["seed"] for x in xs}), "tp": tp, "fp": fp, "tn": tn, "fn": fn, "accuracy": (tp + tn) / len(xs),
            "precision": tp / (tp + fp) if tp + fp else None, "recall": tp / (tp + fn),
            "mcc": (tp * tn - fp * fn) / den if den else 0.0}


def binom_upper(x, n, alpha=0.025):
    """Clopper-Pearson upper limit by bisection."""
    lo, hi = x / n, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        cdf = sum(comb(n, i) * mid**i * (1 - mid) ** (n - i) for i in range(x + 1))
        lo, hi = (mid, hi) if cdf > alpha else (lo, mid)
    return hi


def grid(results):
    """Gain captured by an independent-error verifier on the held-out pools, by FAR and FRR."""
    rows, _ = load_corpus(results, "heldout-mac-q15b")
    g = defaultdict(list)
    for r in rows:
        g[r["problem_id"]].append(bool(r["correct"]))
    pools = [(sum(v), len(v)) for v in g.values()]
    rnd, orc = sum(c / k for c, k in pools), sum(c > 0 for c, _ in pools)
    f = lambda far, frr: (sum(independent(c, k, 1 - frr, far) for c, k in pools) - rnd) / (orc - rnd)
    return {f"far={a:.2f},frr={r:.2f}": f(a, r) for a in (0, .05, .1, .2, .3, .5, .7, .9) for r in (0, .1, .3, .5, .7, .9)}


def repair(results):
    st = json.loads((Path(results) / "loop" / "state.json").read_text())
    out, tot = {}, defaultdict(int)
    for cond, probs in st.items():
        t = defaultdict(int)
        for h in probs.values():
            t["wrong0"] += not h[0]["correct"]
            t["n"] += 1
            for a, b in zip(h, h[1:]):
                t["wrong_sent"] += not a["correct"]; t["fixed"] += (not a["correct"]) and b["correct"]
                t["right_sent"] += a["correct"]; t["broken"] += a["correct"] and not b["correct"]
        out[cond] = dict(t)
        for k, v in t.items():
            tot[k] += v
    phi, beta = tot["fixed"] / tot["wrong_sent"], tot["broken"] / tot["right_sent"]
    pi = 1 - out["none"]["wrong0"] / out["none"]["n"]
    up = binom_upper(tot["broken"], tot["right_sent"])
    even = {f"far={far}": {"at_estimate": (1 - far) * (1 - pi) * phi / (pi * beta),
                           "at_upper_break_rate": (1 - far) * (1 - pi) * phi / (pi * up)} for far in (0.0, 0.5, 0.75, 0.9)}
    return {"by_condition": out, "pooled": dict(tot), "p_fix": phi, "p_break": beta, "p_break_upper95": up, "coder_accuracy": pi,
            "break_even_frr": even}


def generators(results):
    out = {}
    for ver, gens in GENERATORS.items():
        per = {g: items(results, runs) for g, runs in gens.items()}
        for s in ("direct-swapped", "diffref-v2"):
            for g in gens:
                bad = [x for x in per[g][s] if x["seed"] == 0 and not x["ok"]]
                for grp, flag in (("subtle", True), ("obvious", False)):
                    ys = [x for x in bad if x["subtle"] is flag]
                    out[f"{ver} | {s} | {g} | {grp}"] = {"n": len(ys), "problems": len(by_problem(ys)), "far": rate(ys),
                                                         "ci": _ci(by_problem(ys), rate)}
                out[f"{ver} | {s} | {g} | all"] = {"n": len(bad), "problems": len(by_problem(bad)), "far": rate(bad), "ci": _ci(by_problem(bad), rate)}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.plan_checks")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/plan-checks")
    a = ap.parse_args(argv)
    rep = {"status": "exploratory, post hoc", "sets": {}}
    for name, runs in SETS.items():
        per = items(a.results, runs)
        rep["sets"][name] = {s: {"subtle": subtle(xs), "difficulty": difficulty(xs), "selection": selection(xs), "confusion": confusion_counts(xs)}
                             for s, xs in sorted(per.items())}
    rep["independent_grid_heldout"] = grid(a.results)
    rep["repair"] = repair(a.results)
    rep["generators"] = generators(a.results)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "plan_checks.json").write_text(json.dumps(rep, indent=2))
    P = lambda x: "-" if x is None else f"{100 * x:.1f}"
    C = lambda c: "" if not c else f" [{P(c[0])}, {P(c[1])}]"
    L = ["# Plan checks (exploratory, post hoc)", "", "## Subtle vs obvious bugs: incorrect code accepted (%)", "",
         "| Verifier | Strategy | n subtle (problems) | n obvious | subtle | obvious | difference | without timeouts |", "|---|---|---|---|---|---|---|---|"]
    for n, d in rep["sets"].items():
        for s, r in d.items():
            x = r["subtle"]
            L.append(f"| {n} | {s} | {x['n_subtle']} ({x['n_subtle_problems']}) | {x['n_obvious']} | {P(x['far_subtle'])}{C(x['far_subtle_ci'])} | {P(x['far_obvious'])}{C(x['far_obvious_ci'])} | {P(x['diff'])}{C(x['diff_ci'])} | {P(x['diff_without_timeouts'])}{C(x['diff_without_timeouts_ci'])} |")
    L += ["", "## By problem difficulty (%)", "", "| Verifier | Strategy | Difficulty | problems | FAR | FRR |", "|---|---|---|---|---|---|"]
    for n, d in rep["sets"].items():
        for s, r in d.items():
            for k, x in r["difficulty"].items():
                L.append(f"| {n} | {s} | {k} | {x['problems']} | {P(x['far'])}{C(x['far_ci'])} | {P(x['frr'])}{C(x['frr_ci'])} |")
    L += ["", "## Selection gain vs independent-error verifier", "", "| Verifier | Strategy | FAR | FRR | J | gain observed | gain if errors independent |", "|---|---|---|---|---|---|---|"]
    for n, d in rep["sets"].items():
        for s, r in d.items():
            x = r["selection"]
            L.append(f"| {n} | {s} | {P(x['far'])} | {P(1 - x['tpr'])} | {x['youden_j']:.2f} | {x['gain_observed']:.2f} | {x['gain_if_independent']:.2f} |")
    L += ["", "## Confusion matrices (all complete seeds)", "", "| Verifier | Strategy | seeds | TP | FP | TN | FN | accuracy | precision | recall | MCC |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for n, d in rep["sets"].items():
        for s, r in d.items():
            x = r["confusion"]
            L.append(f"| {n} | {s} | {x['seeds']} | {x['tp']} | {x['fp']} | {x['tn']} | {x['fn']} | {P(x['accuracy'])} | {P(x['precision'])} | {P(x['recall'])} | {x['mcc']:.2f} |")
    L += ["", "## Who wrote the bug, within subtle and obvious groups (seed 0, held-out + LCB)", "", "| Verifier | Strategy | Generator | Group | n (problems) | accepted % |", "|---|---|---|---|---|---|"]
    for k, x in rep["generators"].items():
        L.append("| " + k + f" | {x['n']} ({x['problems']}) | {P(x['far'])}{C(x['ci'])} |")
    L += ["", "## Repair loop", "", "```", json.dumps(rep["repair"], indent=1), "```"]
    (out / "plan_checks.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
