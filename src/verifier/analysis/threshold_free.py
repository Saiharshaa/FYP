"""Is the reference better than reading at every strictness, or only stricter? (exploratory, added on 2026-12-29 after an outside reading)

FAR and FRR trade against each other: a stricter prompt lowers one and raises the other. Several verdicts on one candidate give a score, the
number that accept, and with it every strictness at once. The area under the ROC curve (AUC) is the chance that a random correct candidate
scores higher than a random incorrect one (ties count half): 1 is perfect, 0.5 a coin. Both sides get the same number of verdicts.

Also reported: the smallest FAR that reading can reach, when every one of its verdicts must accept, and the total error when a majority or any
one of the references may accept. 95% bootstrap over problems.

The area for reading is too low here: two of its three seeds give almost the same verdicts (`seed_draws`), so its score has hardly more than two levels.
`best_cutoff` replaces it with the model's own probabilities.

    python -m verifier.analysis.threshold_free --out reports/late-checks
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from verifier.harness.runlog import RunLog
from verifier.harness.verify import load_corpus
from verifier.strategies import PARSERS

PLAIN, READ, REF, S3 = "direct", "direct-swapped", "diffref-v2", (0, 1, 2)
UNUSED = lambda v: [f"verify-{p}-{v}{s}" for p in ("mbpp150-unseen", "mbpp126-rest") for s in ("", "-s12")]
SETS = {  # name: (runs, verdicts of the reference, verdicts of reading), a verdict being (strategy, seed)
    "Qwen 7B, held-out": (["verify-heldout-mac-x7b"], [(REF, s) for s in S3], [(READ, s) for s in S3]),
    "Qwen 7B, MBPP+": (["verify-mbpp100-mac-x7b"], [(REF, s) for s in S3], [(READ, s) for s in S3]),
    "Qwen 7B, MBPP+ unused": (UNUSED("x7b"), [(REF, s) for s in S3], [(READ, s) for s in S3]),
    "DeepSeek, held-out": (["verify-heldout-mac-xds"], [(REF, 0), (REF, 1)], [(PLAIN, 0), (READ, 0)]),  # one seed of each reading prompt exists
}


def histogram(results: str, runs: list[str], verdicts: list[tuple[str, int]]) -> tuple[list[str], np.ndarray]:
    """problem x (incorrect, correct) x number of accepting verdicts."""
    label, got = {}, defaultdict(dict)
    for run in runs:
        corpus = json.loads((Path(results) / run / "verify_meta.json").read_text())["corpus_run"]
        label.update({(r["problem_id"], r["candidate_id"]): bool(r["correct"]) for r in load_corpus(results, corpus)[0]})
        for r in RunLog(run, results).records():
            if (r.strategy, r.seed) in verdicts:
                got[r.problem_id, r.candidate_id][r.strategy, r.seed] = PARSERS["v1"](r.response) is True
    if any(len(got[k]) != len(verdicts) for k in label):
        raise ValueError(f"{runs}: a candidate lacks one of {verdicts}")
    problems = sorted({p for p, _ in label})
    at, out = {p: i for i, p in enumerate(problems)}, np.zeros((len(problems), 2, len(verdicts) + 1))
    for k, ok in label.items():
        out[at[k[0]], int(ok), sum(got[k].values())] += 1
    return problems, out


def auc(h: np.ndarray) -> np.ndarray:
    bad, good = h[..., 0, :], h[..., 1, :]
    below = np.cumsum(bad, -1) - bad
    return (good * (below + bad / 2)).sum(-1) / (good.sum(-1) * bad.sum(-1))


def total(h: np.ndarray, need: int) -> np.ndarray:
    """FAR + FRR when at least `need` verdicts must accept."""
    bad, good = h[..., 0, :], h[..., 1, :]
    return bad[..., need:].sum(-1) / bad.sum(-1) + good[..., :need].sum(-1) / good.sum(-1)


def single(h: np.ndarray) -> np.ndarray:
    """FAR + FRR of one verdict, averaged over the verdicts."""
    w = np.arange(h.shape[-1]) / (h.shape[-1] - 1)
    bad, good = h[..., 0, :], h[..., 1, :]
    return (bad * w).sum(-1) / bad.sum(-1) + (good * (1 - w)).sum(-1) / good.sum(-1)


def interval(f, *hs: np.ndarray, n: int = 10_000) -> dict:
    w = np.random.default_rng(0).multinomial(len(hs[0]), np.full(len(hs[0]), 1 / len(hs[0])), size=n)
    with np.errstate(invalid="ignore", divide="ignore"):
        v = f(*(np.tensordot(w, h, axes=(1, 0)) for h in hs))
    return {"value": float(f(*(h.sum(0) for h in hs))), "ci": [float(q) for q in np.percentile(v[np.isfinite(v)], [2.5, 97.5])]}


def compare(ref: np.ndarray, read: np.ndarray) -> dict:
    bad, k = read.sum(0)[0], read.shape[-1] - 1
    out = {"verdicts": k, "auc_reference": float(auc(ref.sum(0))), "auc_reading": float(auc(read.sum(0))), "auc_difference": interval(lambda a, b: auc(a) - auc(b), ref, read),
           "far_if_every_reading_accepts": float(bad[-1] / bad.sum())}
    if k == 3:
        out["majority_minus_single_reference"] = interval(lambda a: total(a, 2) - single(a), ref)
        out["any_minus_single_reference"] = interval(lambda a: total(a, 1) - single(a), ref)
    return out


def analyse(results: str, sets: dict = SETS) -> dict:
    out = {}
    for name, (runs, ref, read) in sets.items():
        (p, a), (q, b) = (histogram(results, runs, v) for v in (ref, read))
        if p != q or a.shape != b.shape:
            raise ValueError(f"{name}: the two strategies need the same problems and number of verdicts")
        out[name] = {"problems": len(p), **compare(a, b)}
    return out


def to_markdown(rep: dict) -> str:
    iv = lambda d: f"{d['value']:+.3f} [{d['ci'][0]:+.3f}, {d['ci'][1]:+.3f}]"
    return "\n".join(["# Reference against reading over all strictness settings (exploratory)", "", "| Verifier, problems | verdicts per side | AUC reading | AUC reference | difference | incorrect code accepted if every reading must accept | total error, majority of references minus one | any reference minus one |",
                      "|---|---|---|---|---|---|---|---|",
                      *(f"| {n} | {d['verdicts']} | {d['auc_reading']:.2f} | {d['auc_reference']:.2f} | {iv(d['auc_difference'])} | {d['far_if_every_reading_accepts']:.0%} | "
                        + " | ".join(iv(d[k]) if k in d else "-" for k in ("majority_minus_single_reference", "any_minus_single_reference")) + " |" for n, d in rep.items()), "",
                      "The area for reading is too low here, because two of its three seeds give almost the same verdicts. `reports/best-cutoff/best_cutoff.md` works it out from the model's own probabilities."]) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.threshold_free")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/late-checks")
    a = ap.parse_args(argv)
    rep = analyse(a.results)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "threshold_free.json").write_text(json.dumps(rep, indent=2))
    (out / "threshold_free.md").write_text(to_markdown(rep))
    print(to_markdown(rep))


if __name__ == "__main__":
    main()
