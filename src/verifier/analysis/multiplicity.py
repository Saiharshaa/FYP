"""How many of the confirmed predictions survive a correction for the number of tests? (exploratory; logged runs only)

The register holds 61 predictions with a direction. Each was decided by its own 95% interval, without a correction. This script gives every
one a two-sided bootstrap p-value over problems (100,000 resamples, twice the smaller tail) and applies Holm's method to all of them at 5%.
P2 was a limit on a point estimate and not a test, so it counts as p = 1. O1, O3 and O5 ask for a share of at least 90%, 80% and 80%, and the share
itself decides. A limit that only the estimate keeps, while the interval includes a miss, counts as met and not as confirmed (P2, O5). Estimates must match the registered ones. The thirty-three predictions of 28 to 31 December are left out, and named, until their runs exist.

    python -m verifier.analysis.multiplicity --out reports/multiplicity
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from verifier.analysis import openclaw_skill, reference_style, repair_pipeline, shared_mistakes, team, team_as_it_stands
from verifier.analysis.agreement import load as load_agreement
from verifier.analysis.compare import load_items
from verifier.analysis.fallback import NEW as FALLBACK_SET, SETS as FALLBACK_RUNS, load as load_fallback, rules as fallback_rules
from verifier.analysis.plan_checks import items as plan_items
from verifier.analysis.screened_confirm import rows_for
from verifier.analysis.selection import problem_outcome
from verifier.analysis.solved_split import ALL as SPLIT_RUNS, READING, REFERENCE, SOLVED, rows_of, table as split_table

B, CHUNK, SEED = 100_000, 5_000, 2026
READ, REF = "direct-swapped", "diffref-v2"
S3 = [0, 1, 2]
V7, VDS, VH, VS, VO = "verify-heldout-mac-x7b", "verify-heldout-mac-xds", "verify-heldout-claude-haiku", "verify-heldout-claude-sonnet", "verify-heldout-claude"
Q7 = ["verify-pilot-mac-x7b", "verify-heldout-mac-x7b", "verify-mbpp100-mac-x7b"]
UNSEEN = {n: [f"verify-mbpp150-unseen-{n}", f"verify-mbpp126-rest-{n}"] for n in ("x7b", "x14b", "xds")}
V14 = "verify-heldout-mac-x14b"
LABELS = ("reports/mbpp150-unseen/labels.json", "reports/mbpp126-rest/labels.json")
DIRECTIONAL, MAY_BE_OPEN = 61, {"X3", "X4", "X5", "X6", "X7", "M3", "M4", "K1", "K2", "N1", "N2", "N3", "O3", "O4", "O5", "O6", "O7", "O8", "L5", "L6", "L7", "O9", "O10", "O11", "O12", "W1", "W2", "V1", "V2", "V3", "V4", "V5", "V6"}
AT_LEAST = {"share": 0.9, "share 80": 0.8}  # O1; O3 and O5


def table(pairs: dict, width: int) -> tuple[list, np.ndarray]:
    keys = sorted(pairs)
    return keys, np.array([pairs[k] for k in keys], dtype=float).reshape(len(keys), width)


def confusion(items) -> dict:
    out = defaultdict(lambda: [0, 0, 0, 0])  # tp, fn, fp, tn; no verdict = reject
    for i in items:
        out[i.problem_id][(0 if i.correct else 2) + (0 if (i.verdict is True) else 1)] += 1
    return out


def both(a: dict, b: dict) -> np.ndarray:
    if a.keys() != b.keys():
        raise ValueError("the two sides cover different problems")
    return table({k: [*a[k], *b[k]] for k in a}, 8)[1]


def ratio(x, y):
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(y > 0, x / y, np.nan)


def mcc(t):
    tp, fn, fp, tn = t[..., 0], t[..., 1], t[..., 2], t[..., 3]
    den = np.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(den > 0, (tp * tn - fp * fn) / den, 0.0)


far = lambda t: ratio(t[..., 2], t[..., 2] + t[..., 3])
STATS = {
    "mcc": lambda s: mcc(s[..., :4]) - mcc(s[..., 4:]),
    "far": lambda s: far(s[..., :4]) - far(s[..., 4:]),
    "groups": lambda s: ratio(s[..., 0], s[..., 1]) - ratio(s[..., 2], s[..., 3]),        # accepted / all, first group minus second
    "gain": lambda s: ratio(s[..., 1] - s[..., 0], s[..., 2] - s[..., 0]),                # random, verifier, oracle
    "gain pair": lambda s: ratio(s[..., 1] - s[..., 2], s[..., 3] - s[..., 0]),           # random, a, b, oracle
    "mean pair": lambda s: ratio(s[..., 0] - s[..., 1], s[..., 2]),                       # solved by a, by b, problems
    "share": lambda s: ratio(s[..., 0], s[..., 1]) - AT_LEAST["share"],
    "share 80": lambda s: ratio(s[..., 0], s[..., 1]) - AT_LEAST["share 80"],
    "same minus other": shared_mistakes.statistic,                                         # (wrong programs that pass the examples, stopped) for every writer and checker
    "mean mcc": lambda s: np.mean([mcc(s[..., i:i + 4]) - mcc(s[..., i + 4:i + 8]) for i in range(0, s.shape[-1], 8)], axis=0),  # V1, V2, V4, V5: the mean over the models
    "mean far": lambda s: np.mean([far(s[..., i:i + 4]) - far(s[..., i + 4:i + 8]) for i in range(0, s.shape[-1], 8)], axis=0),  # V3
    "total error": lambda s: sum(k * ratio(s[..., i + 1], s[..., i]) for i, k in ((0, 1), (2, 1), (4, -1), (6, -1))),  # (judged, wrong) for incorrect and correct code: reference, then reading
}


def bootstrap(x: np.ndarray, stat, n: int = B) -> np.ndarray:
    rng, k, out = np.random.default_rng(SEED), len(x), []
    for start in range(0, n, CHUNK):
        w = rng.multinomial(k, np.full(k, 1 / k), size=min(CHUNK, n - start))
        out.append(stat(w @ x))
    v = np.concatenate(out)
    return v[~np.isnan(v)]


def p_value(draws: np.ndarray) -> float:
    n = len(draws)
    return min(1.0, 2 * (min((draws <= 0).sum(), (draws >= 0).sum()) + 1) / (n + 1))


def holm(p: dict[str, float]) -> dict[str, float]:
    out, worst, m = {}, 0.0, len(p)
    for i, (k, v) in enumerate(sorted(p.items(), key=lambda kv: kv[1])):
        worst = max(worst, min(1.0, (m - i) * v))
        out[k] = worst
    return out


def tests(results: str) -> dict[str, tuple[int, str, np.ndarray]]:
    """id -> (predicted sign, statistic, per-problem sums)."""
    L = lambda runs, s, seeds, **k: confusion(load_items(results, runs, s, seeds, **k))
    T = {}
    pair = lambda runs, seeds: both(L(runs, REF, seeds), L(runs, READ, seeds))
    T["H1"], T["H2"] = (1, "mcc", pair(V7, [0])), (-1, "far", pair(V7, [0]))
    per = defaultdict(list)
    for s in S3:
        one = defaultdict(list)
        for i in load_items(results, V7, REF, s):
            one[i.problem_id].append(i)
        for p, xs in one.items():
            o = problem_outcome([x.correct for x in xs], [x.verdict is True for x in xs])
            per[p].append([o["random"], o["verifier"], o["oracle"]])
    T["H3"] = (1, "gain", table({p: np.sum(v, axis=0) for p, v in per.items()}, 3)[1])
    a, b = (defaultdict(lambda: [0, 0, 0, 0], L(Q7, s, S3, category="timeout")) for s in ("diffref-perf", REF))
    T["P1"] = (-1, "far", both(a, b))
    T["X1"], T["X2"] = (1, "mcc", pair(VDS, [0])), (-1, "far", pair(VDS, [0]))
    T["F1"], T["S1"] = (1, "mcc", pair(VO, [0])), (1, "mcc", pair(VH, [0]))
    for k, a, b in (("F2", VO, V7), ("R1", "verify-mbpp100-claude", "verify-mbpp100-mac-x7b"), ("R2", "verify-lcb50-claude", "verify-lcb50-mac-x7b")):
        T[k] = (-1, "far", both(L(a, REF, S3), L(b, REF, S3)))
    T["G1"] = (1, "mcc", pair(["verify-heldout-haiku-gen-x7b", "verify-lcb50-haiku-gen-x7b"], [0]))
    usable = defaultdict(lambda: [0, 0])
    seen = set()
    for i in load_items(results, VH, "diffref-openclaw-skill", S3):  # one reply per problem and seed
        key = (i.problem_id, i.candidate_id.rsplit("#s", 1)[1])
        if key not in seen:
            seen.add(key)
            usable[i.problem_id][0] += i.verdict is not None
            usable[i.problem_id][1] += 1
    T["O1"] = (1, "share", table(usable, 2)[1])
    state = json.loads((Path(results) / "loop" / "state.json").read_text())
    solved = {c: {p: int(h[-1]["correct"]) for p, h in state[c].items()} for c in state}
    for k, a, b in (("L1", "7b-ref", "7b-read"), ("L2", "opus-ref", "none")):
        T[k] = (1, "mean pair", table({p: [solved[a][p], solved[b][p], 1] for p in solved[a]}, 3)[1])
    ag = {}
    for g, v in (("gen-heldout-mac-x7b", V7), ("gen-mbpp100-mac-x7b", "verify-mbpp100-mac-x7b")):
        ag.update(load_agreement(results, g, v))
    T["A1"] = (1, "gain pair", table({p: [d["random"], d["diffref"], d["agree"], d["oracle"]] for p, d in ag.items()}, 4)[1])

    def groups(rows, first, second):
        out = defaultdict(lambda: [0, 0, 0, 0])
        for r in rows:
            for j, f in enumerate((first, second)):
                if f(r):
                    out[r["problem"]][2 * j] += r["acc"]
                    out[r["problem"]][2 * j + 1] += 1
        return table(out, 4)[1]
    q7, q14 = plan_items(results, [UNSEEN["x7b"][0]]), plan_items(results, [UNSEEN["x14b"][0]])
    bad = lambda q, s: [r for r in q[s] if r["seed"] == 0 and not r["ok"]]
    sub, obv = (lambda r: r["subtle"]), (lambda r: not r["subtle"])
    T["B1"], T["B2"], T["B4"] = ((1, "groups", groups(bad(q, s), sub, obv)) for q, s in ((q7, READ), (q7, REF), (q14, READ)))
    arms = [dict(r, arm=s) for s in (REF, READ) for r in bad(q7, s) if r["subtle"]]
    T["B3"] = (-1, "groups", groups(arms, lambda r: r["arm"] == REF, lambda r: r["arm"] == READ))
    labels = {}
    for f in LABELS:
        labels.update(json.loads(Path(f).read_text())["labels"])
    for k, n, s in (("B1g", "x7b", READ), ("B2g", "x7b", REF), ("B4g", "x14b", READ)):
        rows = [r for run in UNSEEN[n] for r in rows_for(results, run, s, labels)]
        T[k] = (1, "groups", groups(rows, lambda r: r["group"] == "genuine", lambda r: r["group"] == "obvious"))
    for k, n in (("C", "x7b"), ("M", "x14b")):
        T[k + "1"], T[k + "2"] = (1, "mcc", pair(UNSEEN[n], [0])), (-1, "far", pair(UNSEEN[n], [0]))

    def solved(name):  # only the problems that the verifier solved
        x = split_table(rows_of(results, SPLIT_RUNS[name]))[:, :, SOLVED]
        return -1, "total error", np.concatenate([x[:, REFERENCE].reshape(len(x), 4), x[:, READING].reshape(len(x), 4)], axis=1)

    def fallback(a, b):
        x = {k: confusion(v) for k, v in fallback_rules(*load_fallback(results, FALLBACK_RUNS[FALLBACK_SET])).items()}
        return 1, "mcc", both(x[a], x[b])

    def skill_turns(*version):
        per = defaultdict(lambda: [0, 0])
        for p, ok in openclaw_skill.turn_states(results, *version):
            per[p][0] += ok
            per[p][1] += 1
        return 1, "share 80", table(per, 2)[1]

    def right_references(*packages):  # right references per turn of two packages of the strategy for OpenClaw, each a run and its strategy
        a, b = (reference_style.right_share(reference_style.rows(results, g, s, every=True)) for g, s in packages)
        if a.keys() != b.keys():
            raise ValueError("the two packages cover different problems")
        return 1, "mean pair", table({p: [a[p], b[p], 1] for p in a}, 3)[1]

    def agents():  # the first answers of the agents, as W1, with the first step as amended before the run
        x = team.first_answers({w: team_as_it_stands.judged(Path(results), w, "he", 0) for w in team.MODELS})
        return -1, "same minus other", x[..., :2].reshape(len(x), -1)

    def handed_over():  # starts that end with a wrong accepted answer: the other model checks as well, then the examples alone
        e = [team.ends(team_as_it_stands.history(Path(results), w, "he")) for w in team.MODELS]
        a, b = (np.mean([x[way]["wrong but accepted"] for x in e], axis=0) for way in ("other model checks", "examples"))
        return -1, "mean pair", table({i: [a[i], b[i], 1] for i in range(len(a))}, 3)[1]

    def pipeline(name):
        a, b = repair_pipeline.REGISTERED[name]
        return 1, "mean pair", table({p: [*(np.mean([repair_pipeline.follow(c, x)["solved"] for c in starts]) for x in (a, b)), 1] for p, starts in repair_pipeline.load(results).items()}, 3)[1]

    def writers(key):
        x = shared_mistakes.counts(Path(results), key)[2]
        return -1, "same minus other", x[..., :2].reshape(len(x), -1)

    def makers(key):
        from verifier.analysis import more_makers  # here, because it imports this module
        return more_makers.registered(results, key)
    other_prompt = lambda runs: (1, "mcc", both(L(runs, REF, [0]), L(runs, "direct", [0])))  # reading with CORRECT listed first
    late = {"X3": lambda: (1, "mcc", pair(UNSEEN["xds"], [0])), "X4": lambda: other_prompt(UNSEEN["xds"]), "X5": lambda: other_prompt(UNSEEN["x7b"]), "X6": lambda: other_prompt(UNSEEN["x14b"]), "X7": lambda: other_prompt(V14),
            "M3": lambda: (1, "mcc", pair(V14, [0])), "M4": lambda: (-1, "far", pair(V14, [0])), "K1": lambda: solved("DeepSeek, MBPP+ unused"), "K2": lambda: solved("Qwen 14B, held-out"),
            "N1": lambda: fallback("one", "reference"), "N2": lambda: fallback("three", "vote"), "N3": lambda: fallback("three", "reading"),
            "O3": skill_turns, "O4": lambda: (1, "mcc", both(L(openclaw_skill.RUN, openclaw_skill.SKILL, S3), L(openclaw_skill.RUN, openclaw_skill.ASKED, [0]))),
            "O5": lambda: skill_turns(openclaw_skill.GEN2, True), "O6": lambda: (1, "mcc", both(L(openclaw_skill.RUN2, openclaw_skill.SKILL, openclaw_skill.NEW3), L(openclaw_skill.RUN, openclaw_skill.ASKED, [0]))),
            "O7": lambda: right_references((openclaw_skill.GEN3, openclaw_skill.SKILL), (openclaw_skill.GEN2, openclaw_skill.SKILL)), "O8": lambda: (1, "mcc", both(L(openclaw_skill.RUN3, openclaw_skill.SKILL, openclaw_skill.LAST3), L(openclaw_skill.RUN, openclaw_skill.ASKED, [0]))),
            "O11": lambda: right_references((openclaw_skill.GEN4, openclaw_skill.AGENT), (openclaw_skill.GEN3, openclaw_skill.SKILL)),
            "O12": lambda: (1, "mcc", both(L(openclaw_skill.RUN4, openclaw_skill.AGENT, openclaw_skill.OWN3), L(openclaw_skill.RUN, openclaw_skill.ASKED, [0]))),
            "L5": lambda: pipeline("L5"), "L6": lambda: pipeline("L6"), "L7": lambda: pipeline("L7"),
            "O9": agents, "O10": handed_over, "W1": lambda: writers("he"), "W2": lambda: writers("mbpp"),
            **{k: (lambda k=k: makers(k)) for k in ("V1", "V2", "V3", "V4", "V5")}, "V6": lambda: writers("makers")}
    for k, make in late.items():
        try:
            T[k] = make()
        except (FileNotFoundError, KeyError, ValueError) as e:  # the run does not exist, or is not finished
            print(f"{k} is open: {type(e).__name__}: {str(e)[:110]}")
    return T


def analyse(results: str = "results", n: int = B) -> dict:
    out = {}
    for k, (sign, stat, x) in tests(results).items():
        f = STATS[stat]
        d = bootstrap(x, f, n)
        est, ci = float(f(x.sum(axis=0))), [float(v) for v in np.percentile(d, [2.5, 97.5])]
        at_least = AT_LEAST.get(stat, 0)
        out[k] = {"estimate": est + at_least, "ci": [c + at_least for c in ci], "problems": len(x), "p": p_value(d),
                  "confirmed": bool(ci[0] >= 0 if at_least else sign * (ci[0] if sign > 0 else ci[1]) > 0), "met": bool(at_least and ci[0] < 0 <= est)}
    out["P2"] = {"estimate": None, "ci": None, "problems": None, "p": 1.0, "confirmed": False, "met": True}
    if len(out) + len(MAY_BE_OPEN - out.keys()) != DIRECTIONAL:
        raise ValueError(f"{len(out)} tests, expected {DIRECTIONAL}")
    for k, v in holm({k: d["p"] for k, d in out.items()}).items():
        out[k]["p_holm"] = v
        out[k]["survives"] = bool(out[k]["confirmed"] and v < 0.05)
    return out


def to_markdown(rep: dict) -> str:
    L = [f"# The {len(rep)} predictions with a direction, corrected for their number (exploratory)", "",
         f"Two-sided bootstrap p-values over problems; Holm's method over all {len(rep)} at 5%. P2 was a limit on a point estimate and counts as p = 1."
         + (f" Still open and left out: {', '.join(sorted(MAY_BE_OPEN - rep.keys()))}." if MAY_BE_OPEN - rep.keys() else ""), "",
         "| ID | estimate [95% CI] | p | p, Holm | confirmed as registered | survives |", "|---|---|---|---|---|---|"]
    for k, d in sorted(rep.items(), key=lambda kv: kv[1]["p"]):
        e = "-" if d["ci"] is None else f"{d['estimate']:+.3f} [{d['ci'][0]:+.3f}, {d['ci'][1]:+.3f}]"
        L.append(f"| {k} | {e} | {d['p']:.5f} | {d['p_holm']:.4f} | {'yes' if d['confirmed'] else 'on the estimate only' if d['met'] else 'no'} | {'yes' if d['survives'] else 'no'} |")
    n, s, m = (sum(d[k] for d in rep.values()) for k in ("confirmed", "survives", "met"))
    return "\n".join([*L, "", f"{n} confirmed, {s} of them survive. {m} met on the estimate only, {len(rep) - n - m} not confirmed."]) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.multiplicity")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/multiplicity")
    a = ap.parse_args(argv)
    rep = analyse(a.results)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "multiplicity.json").write_text(json.dumps(rep, indent=2))
    (out / "multiplicity.md").write_text(to_markdown(rep))
    print(to_markdown(rep))


if __name__ == "__main__":
    main()
