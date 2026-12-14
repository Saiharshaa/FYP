"""Does the benefit of execution shrink as the verifier gets stronger? (pre-registered S3, descriptive)

For each verification run on the same corpus: the reading baseline's MCC (direct-swapped) and the
paired gain of diffref-v2 over it (MCC difference, problem bootstrap CI), on one seed.
Spearman's rho between baseline MCC and gain is reported without a test (n is the number of verifiers).

    python -m verifier.analysis.strength --runs verify-heldout-mac-x7b verify-heldout-mac-xds \
        verify-heldout-claude-haiku verify-heldout-claude-sonnet verify-heldout-claude \
        --out reports/verifier_strength
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from verifier.analysis.compare import load_items, paired


def _ranks(xs: list[float]) -> list[float]:
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):  # average ranks for ties
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(x: list[float], y: list[float]) -> float:
    rx, ry = _ranks(x), _ranks(y)
    n = len(x)
    mx, my = sum(rx) / n, sum(ry) / n
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    vx = sum((a - mx) ** 2 for a in rx) ** 0.5
    vy = sum((b - my) ** 2 for b in ry) ** 0.5
    return cov / (vx * vy) if vx and vy else float("nan")


def build(results: str, runs: list[str], seed: int = 0, n_boot: int = 2000) -> dict:
    rows = []
    for run in runs:
        meta = json.loads((Path(results) / run / "verify_meta.json").read_text())
        res = paired(load_items(results, run, "diffref-v2", [seed], "v1", None),
                     load_items(results, run, "direct-swapped", [seed], "v1", None), n_boot)
        rows.append({"run": run, "verifier": meta["verifier_model"],
                     "reading_mcc": res["mcc"]["b"], "diffref_mcc": res["mcc"]["a"],
                     "gain": res["mcc"]["diff"], "gain_ci95": res["mcc"]["diff_ci95"],
                     "reading_far": res["far"]["b"], "diffref_far": res["far"]["a"]})
    rows.sort(key=lambda r: r["reading_mcc"])
    rho = spearman([r["reading_mcc"] for r in rows], [r["gain"] for r in rows])
    return {"seed": seed, "rows": rows, "spearman_rho_reading_mcc_vs_gain": rho,
            "note": "pre-registered S3: descriptive, no test"}


def to_markdown(t: dict) -> str:
    out = ["# Verifier strength vs the gain from execution (held-out, seed 0)", "",
           "| verifier | reading MCC (direct-swapped) | diffref-v2 MCC | gain [95% CI] | reading FAR | diffref FAR |",
           "|---|---|---|---|---|---|"]
    for r in t["rows"]:
        lo, hi = r["gain_ci95"]
        out.append(f"| {r['verifier']} | {r['reading_mcc']:.3f} | {r['diffref_mcc']:.3f} | "
                   f"{r['gain']:+.3f} [{lo:+.3f}, {hi:+.3f}] | {100 * r['reading_far']:.1f}% | "
                   f"{100 * r['diffref_far']:.1f}% |")
    out += ["", f"Spearman's rho (reading MCC vs gain) = {t['spearman_rho_reading_mcc_vs_gain']:+.2f} "
            f"(n = {len(t['rows'])}, descriptive)", ""]
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--results", default="results")
    ap.add_argument("--n-boot", type=int, default=2000)
    ap.add_argument("--out")
    a = ap.parse_args()
    t = build(a.results, a.runs, a.seed, a.n_boot)
    if a.out:
        Path(a.out).mkdir(parents=True, exist_ok=True)
        (Path(a.out) / "strength.json").write_text(json.dumps(t, indent=2))
        (Path(a.out) / "strength.md").write_text(to_markdown(t))
    print(to_markdown(t))


if __name__ == "__main__":
    main()
