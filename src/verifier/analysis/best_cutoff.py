"""Is reading only held back by where it draws the line? (plan of 2026-12-29 in the notebook, fixed before the run; exploratory)

`verifier.harness.verdict_odds` saves, for every candidate, how strongly a verifier leans towards CORRECT. A cut-off on this score is one strictness, and
moving it gives them all. Three readers are scored: each order of the two answers, and the mean of both.

1. Main: MCC of the reference (every seed that exists, pooled) minus MCC of the reader and cut-off that are best on these same problems. The best is
   chosen again in every resample. Nobody could choose it in advance, so this favours reading.
2. The same with each reader's cut-off set on other problems: the pilot for HumanEval+, the first 100 problems for MBPP+. "chosen elsewhere" also takes the
   reader that was best on those other problems, which is what a user could have done (added after the run).
3. The same at even odds, which is reading without chance (temperature 0).
4. The area under the ROC curve of the two orders: does the order change what a model can tell apart, or only where it draws the line?
5. Picking the candidate with the highest score against picking one that the reference accepts (share of the possible gain).
6. A check of the method: the share of candidates that the probabilities say is accepted at temperature 0.7, against the share in the saved verdicts.
   Added after the run, because the two differed: within a run every candidate was asked with the same seed, so the server used the same random number at
   the verdict for all of them. `replay` works out that number and gives the verdict that must follow, to be compared one by one with the saved ones.

Benchmark labels, no verdict = reject, 95% bootstrap over problems. Sets without a finished run are left out.

    python -m verifier.analysis.best_cutoff --out reports/best-cutoff
"""
from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np

from verifier.analysis.threshold_free import auc
from verifier.harness.runlog import RunLog
from verifier.harness.verdict_odds import WORDS, begins, chances, load, log_odds
from verifier.harness.verify import load_corpus
from verifier.strategies import PARSERS

SWAPPED, PLAIN, REF = "direct-swapped", "direct", "diffref-v2"
READERS = {"INCORRECT first": (SWAPPED,), "CORRECT first": (PLAIN,), "mean of both": (SWAPPED, PLAIN)}
PARTS = {"HumanEval+ pilot": ("pilot-mac",), "HumanEval+ held-out": ("heldout-mac",), "MBPP+ first 100": ("mbpp100-mac",), "MBPP+ unused": ("mbpp150-unseen", "mbpp126-rest")}
TUNED_ON = {"HumanEval+ held-out": "HumanEval+ pilot", "MBPP+ unused": "MBPP+ first 100"}
VERIFIERS = {"7B": "x7b", "14B": "x14b", "DeepSeek": "xds"}
BOOT, CHUNK = 10_000, 500


def scores(results: str, benchmark: str, x: str) -> dict:
    """label and score of every candidate: {"correct": {key: bool}, "score": {order: {key: log-odds}}, "p": {order: {key: (p, q)}}, "at": {order: {key: (tokens, place)}}, "lost": n}."""
    out = {"correct": {}, **{k: {SWAPPED: {}, PLAIN: {}} for k in ("score", "p", "at")}, "lost": 0}
    for part in PARTS[benchmark]:
        rows, saved = load_corpus(results, f"{part}-q15b")[0], load(results, f"odds-{part}-{x}")
        for r in rows:
            key = r["problem_id"], r["candidate_id"]
            out["correct"][key] = bool(r["correct"])
            for s in (SWAPPED, PLAIN):
                if (*key, s) not in saved:
                    raise FileNotFoundError(f"odds-{part}-{x}: {key} {s} is missing")
                top = saved[*key, s]["top"]
                out["lost"] += not top
                out["score"][s][key] = log_odds(top) if top else -math.inf  # no verdict = reject
                out["p"][s][key] = chances(top) if top else (0.0, 1.0)
                out["at"][s][key] = top, saved[*key, s]["at"]
    return out


def verdicts(results: str, benchmark: str, x: str, strategy: str) -> dict[int, dict]:
    """seed -> {key: accepted} for every seed that covers all candidates."""
    got, n = defaultdict(dict), 0
    for part in PARTS[benchmark]:
        n += len(load_corpus(results, f"{part}-q15b")[0])
        for run in (f"verify-{part}-{x}", f"verify-{part}-{x}-s12"):
            if (Path(results) / run / "log.jsonl").exists():
                for r in RunLog(run, results).records():
                    if r.strategy == strategy:
                        got[r.seed][r.problem_id, r.candidate_id] = PARSERS["v1"](r.response) is True
    return {s: v for s, v in sorted(got.items()) if len(v) == n}


def reader(data: dict, orders: tuple[str, ...]) -> dict:
    return {k: sum(data["score"][s][k] for s in orders) / len(orders) for k in data["correct"]}


def levels(score: dict, correct: dict, problems: list[str]) -> tuple[np.ndarray, np.ndarray]:
    """problem x (incorrect, correct) x level, and the score of each level, rising. Equal scores share a level."""
    values, at = np.unique([score[k] for k in correct], return_inverse=True)
    row, out = {p: i for i, p in enumerate(problems)}, np.zeros((len(problems), 2, len(values)))
    np.add.at(out, ([row[k[0]] for k in correct], [int(v) for v in correct.values()], at), 1)
    return out, values


def mcc(tp, fp, good, bad):
    den = np.sqrt((tp + fp) * good * bad * (good + bad - tp - fp))
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(den > 0, (tp * (bad - fp) - fp * (good - tp)) / den, 0.0)


def curve(h: np.ndarray) -> np.ndarray:
    """MCC when every candidate at a level or above it is accepted, for each level."""
    fp, tp = (np.cumsum(h[..., i, ::-1], -1)[..., ::-1] for i in (0, 1))
    return mcc(tp, fp, tp[..., :1], fp[..., :1])


def roc(h: np.ndarray, step: float = 0.01) -> list[list[float]]:
    """(incorrect, correct) x level -> the share of incorrect and of correct code accepted, from the strictest cut-off to the loosest. Points closer than a step are left out."""
    out = [[0.0, 0.0]]
    for x, y in zip(*(np.cumsum(h[i, ::-1]) / h[i].sum() for i in (0, 1))):
        if max(x - out[-1][0], y - out[-1][1]) >= step or min(x, y) >= 1:
            out.append([round(float(x), 4), round(float(y), 4)])
        if min(x, y) >= 1:
            break
    return out


def fixed(score: dict, correct: dict, problems: list[str], cutoff: float) -> np.ndarray:
    """problem x (tp, fp, correct, incorrect) for one cut-off."""
    return tally([{k: v >= cutoff for k, v in score.items()}], correct, problems)


def tally(runs: list[dict], correct: dict, problems: list[str]) -> np.ndarray:
    """problem x (tp, fp, correct, incorrect), summed over the runs."""
    row, out = {p: i for i, p in enumerate(problems)}, np.zeros((len(problems), 4))
    for v in runs:
        for k, ok in correct.items():
            out[row[k[0]], (0 if ok else 1)] += v[k]
            out[row[k[0]], (2 if ok else 3)] += 1
    return out


def picks(score_or_verdicts: list[dict], correct: dict, problems: list[str]) -> np.ndarray:
    """problem x (random, chosen, best possible): the chance that a pick is correct. The pick is one of the candidates with the highest value."""
    of = defaultdict(list)
    for k in correct:
        of[k[0]].append(k)
    out = np.zeros((len(problems), 3))
    for i, p in enumerate(problems):
        ok = np.array([correct[k] for k in of[p]], float)
        chosen = []
        for v in score_or_verdicts:
            x = np.array([v[k] for k in of[p]], float)
            chosen.append(ok[x == x.max()].mean())  # verdicts: the accepted ones, or all if none was accepted
        out[i] = ok.mean(), np.mean(chosen), ok.max()
    return out


def captured(t: np.ndarray) -> np.ndarray:
    return (t[..., 1] - t[..., 0]) / (t[..., 2] - t[..., 0])


def drawn(p: float, q: float, temperature: float = 0.7, top_p: float = 0.95, min_p: float = 0.05) -> float:
    """The chance of CORRECT when llama-server draws one of the two words with its default filters."""
    a, b = p / (p + q), q / (p + q)
    if max(a, b) >= top_p or min(a, b) < min_p * max(a, b):
        return float(a > b)
    a, b = a ** (1 / temperature), b ** (1 / temperature)
    return a / (a + b)


@lru_cache(None)
def server_number(seed: int, place: int) -> float:
    """The number between 0 and 1 with which llama.cpp picks the token at this place (0 = first): std::mt19937(seed), one double, which is two outputs, per token."""
    low, high = np.random.RandomState(seed).randint(0, 2**32, size=2 * (place + 1), dtype=np.uint32)[-2:].astype(float)
    return float((low + high * 2.0**32) / 2.0**64)


def replay(top: list, seed: int, place: int | None, temperature: float = 0.7, top_p: float = 0.95, min_p: float = 0.05) -> bool:
    """Whether the server's reply for these tokens and this seed is CORRECT. Its filters come before the temperature, and the most likely token is first in line."""
    left, total = [], 0.0
    for t, lp in sorted(top, key=lambda x: -x[1]):
        if total >= top_p or left and math.exp(lp) < min_p * left[0][0]:
            break
        left.append((math.exp(lp), t))
        total += math.exp(lp)
    if not left:
        return False
    weights = np.array([q for q, _ in left]) ** (1 / temperature)
    drawn_token = left[min(int(np.searchsorted(np.cumsum(weights) / weights.sum(), server_number(seed, place), side="right")), len(left) - 1)][1]
    return begins(drawn_token, WORDS[0])


def one_set(data: dict, reference: dict[int, dict], tuning: dict | None, saved: dict[str, dict[int, dict]], n: int = BOOT) -> dict:
    correct, problems = data["correct"], sorted({k[0] for k in data["correct"]})
    ref, ref0 = (tally(v, correct, problems) for v in (list(reference.values()), [reference[min(reference)]]))
    hist, value = {}, {}
    for r, orders in READERS.items():
        hist[r], value[r] = levels(reader(data, orders), correct, problems)
    even = {r: fixed(reader(data, o), correct, problems, 0.0) for r, o in READERS.items()}
    cut, tuned, there = {}, {}, {}
    if tuning:
        for r, o in READERS.items():
            h, v = levels(reader(tuning, o), tuning["correct"], sorted({k[0] for k in tuning["correct"]}))
            c = curve(h.sum(0))
            cut[r], there[r] = float(v[int(np.argmax(c))]), float(c.max())
            tuned[r] = fixed(reader(data, o), correct, problems, cut[r])
    votes = np.zeros((len(problems), 2, len(reference) + 1))
    row = {p: i for i, p in enumerate(problems)}
    for k, ok in correct.items():
        votes[row[k[0]], int(ok), sum(v[k] for v in reference.values())] += 1
    pick = {r: picks([reader(data, o)], correct, problems) for r, o in READERS.items()}
    pick_ref = picks(list(reference.values()), correct, problems)

    def numbers(w: np.ndarray) -> dict:
        """Every quantity for each row of problem weights."""
        m = lambda t: mcc(*np.moveaxis(w @ t, -1, 0))
        h = {r: np.tensordot(w, x, axes=(1, 0)) for r, x in hist.items()}
        out = {"reference": m(ref), "reference, first seed": m(ref0), "area, reference": auc(np.tensordot(w, votes, axes=(1, 0)))}
        for r in READERS:
            out |= {f"best, {r}": curve(h[r]).max(-1), f"area, {r}": auc(h[r]), f"even odds, {r}": m(even[r]), f"gain, {r}": captured(w @ pick[r])}
            if tuned:
                out[f"set elsewhere, {r}"] = m(tuned[r])
        if tuned:
            out["chosen elsewhere"] = out[f"set elsewhere, {max(there, key=there.get)}"]
        out |= {"best": np.max([out[f"best, {r}"] for r in READERS], axis=0), "gain, reference": captured(w @ pick_ref)}
        diff = {f"reference - {k}": out["reference"] - out[k] for k in list(out) if k.startswith(("best", "even odds", "set elsewhere", "chosen elsewhere"))}
        diff |= {"first seed - best": out["reference, first seed"] - out["best"], "area, CORRECT first - INCORRECT first": out["area, CORRECT first"] - out["area, INCORRECT first"]}
        diff |= {f"area, reference - {r}": out["area, reference"] - out[f"area, {r}"] for r in READERS} | {f"gain, reference - {r}": out["gain, reference"] - out[f"gain, {r}"] for r in READERS}
        return out | diff

    rng, draws = np.random.default_rng(2026), defaultdict(list)
    for start in range(0, n, CHUNK):
        with np.errstate(invalid="ignore", divide="ignore"):
            for k, v in numbers(rng.multinomial(len(problems), np.full(len(problems), 1 / len(problems)), size=min(CHUNK, n - start)).astype(float)).items():
                draws[k].append(v)
    point = numbers(np.ones((1, len(problems))))
    out = {"problems": len(problems), "candidates": len(correct), "reference_seeds": sorted(reference), "without_a_verdict": data["lost"],
           "numbers": {k: {"value": float(v[0]), "ci": [float(q) for q in np.nanpercentile(np.concatenate(draws[k]), [2.5, 97.5])]} for k, v in point.items()}, "at_best": {}, "check": {}}
    rates = lambda t: {"mcc": float(mcc(*t)), "far": float(t[1] / t[3]), "frr": float(1 - t[0] / t[2])}
    out["reference_rates"] = rates(ref.sum(0))
    out["roc"] = {k: roc(hist[k].sum(0)) for k in READERS}
    out["chosen_elsewhere"] = max(there, key=there.get) if there else None
    for r, o in READERS.items():
        c = float(value[r][int(np.argmax(curve(hist[r].sum(0))))])
        out["at_best"][r] = {"cutoff": c, **rates(fixed(reader(data, o), correct, problems, c).sum(0)), "even_odds": rates(even[r].sum(0))}
        if tuning:
            out["at_best"][r]["set_elsewhere"] = {"cutoff": cut[r], "mcc_there": there[r], **rates(tuned[r].sum(0))}
    shift = [data["score"][PLAIN][k] - data["score"][SWAPPED][k] for k in correct if math.isfinite(data["score"][PLAIN][k]) and math.isfinite(data["score"][SWAPPED][k])]
    out["shift"] = {"mean": float(np.mean(shift)), "sd": float(np.std(shift))}
    for s, runs in saved.items():
        if runs:
            out["check"][s] = {"implied": float(np.mean([drawn(*data["p"][s][k]) for k in correct])), "saved": float(np.mean([v[k] for v in runs.values() for k in correct])), "seeds": sorted(runs),
                               "replayed": sum(replay(data["at"][s][k][0], seed, data["at"][s][k][1]) == v[k] for seed, v in runs.items() for k in correct), "verdicts": len(runs) * len(correct)}
    return out


def analyse(results: str = "results", n: int = BOOT) -> dict:
    out = {}
    for v, x in VERIFIERS.items():
        for b, other in TUNED_ON.items():
            try:
                data = scores(results, b, x)
            except FileNotFoundError as e:
                print(f"left out: {v}, {b}: {str(e)[:120]}")
                continue
            reference = verdicts(results, b, x, REF)
            if not reference:
                print(f"left out: {v}, {b}: no finished references")
                continue
            try:
                tuning = scores(results, other, x)
            except FileNotFoundError:
                tuning = None
            out[f"{v}, {b}"] = one_set(data, reference, tuning, {s: verdicts(results, b, x, s) for s in (SWAPPED, PLAIN)}, n)
    return out


def to_markdown(rep: dict) -> str:
    d = lambda x: f"{x['value']:+.3f} [{x['ci'][0]:+.3f}, {x['ci'][1]:+.3f}]"
    L = ["# Reading at its best cut-off against a reference (exploratory; plan fixed before the run)", "",
         "Reading is given the cut-off, and the order of the answers, that turn out best on the same problems. MCC; 95% bootstrap over problems.", "",
         "| Verifier, problems | reference (seeds) | best reading | reader | difference | with the reader and the cut-off chosen on other problems | at even odds, INCORRECT first |", "|---|---|---|---|---|---|---|"]
    for name, r in rep.items():
        q, best = r["numbers"], max(READERS, key=lambda k: r["numbers"][f"best, {k}"]["value"])
        L.append(f"| {name} | {q['reference']['value']:.2f} ({', '.join(map(str, r['reference_seeds']))}) | {q['best']['value']:.2f} | {best} | {d(q['reference - best'])} | "
                 + (f"{d(q['reference - chosen elsewhere'])} ({r['chosen_elsewhere']})" if r["chosen_elsewhere"] else "-") + f" | {d(q['reference - even odds, INCORRECT first'])} |")
    L += ["", "| Verifier, problems | area, INCORRECT first | area, CORRECT first | difference | area, mean of both | area, votes of the reference | mean shift of the log-odds |", "|---|---|---|---|---|---|---|"]
    for name, r in rep.items():
        q = r["numbers"]
        L.append(f"| {name} | {q['area, INCORRECT first']['value']:.3f} | {q['area, CORRECT first']['value']:.3f} | {d(q['area, CORRECT first - INCORRECT first'])} | {q['area, mean of both']['value']:.3f} | "
                 f"{q['area, reference']['value']:.3f} | {r['shift']['mean']:+.2f} |")
    L += ["", "Share of the possible gain when one of ten candidates is picked:", "", "| Verifier, problems | reference | highest score, INCORRECT first | CORRECT first | mean of both | reference minus mean of both |", "|---|---|---|---|---|---|"]
    for name, r in rep.items():
        q = r["numbers"]
        L.append(f"| {name} | {q['gain, reference']['value']:.2f} | " + " | ".join(f"{q[f'gain, {k}']['value']:.2f}" for k in READERS) + f" | {d(q['gain, reference - mean of both'])} |")
    L += ["", "Check of the method: share of candidates accepted at temperature 0.7, as the probabilities imply and as saved:", "", "| Verifier, problems | INCORRECT first | CORRECT first | replies without a verdict | saved verdicts that follow from the probabilities and the server's random numbers |", "|---|---|---|---|---|"]
    for name, r in rep.items():
        c = lambda s: f"{r['check'][s]['implied']:.1%} / {r['check'][s]['saved']:.1%}" if s in r["check"] else "-"
        a, b = (sum(x[k] for x in r["check"].values()) for k in ("replayed", "verdicts"))
        L.append(f"| {name} | {c(SWAPPED)} | {c(PLAIN)} | {r['without_a_verdict']} | " + (f"{a:,} of {b:,} ({a / b:.2%}) |" if b else "- |"))
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.best_cutoff")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/best-cutoff")
    ap.add_argument("--boot", type=int, default=BOOT)
    a = ap.parse_args(argv)
    rep = analyse(a.results, a.boot)
    if not rep:
        print("no finished run yet")
        return
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "best_cutoff.json").write_text(json.dumps(rep, indent=2))
    (out / "best_cutoff.md").write_text(to_markdown(rep))
    print(to_markdown(rep))


if __name__ == "__main__":
    main()
