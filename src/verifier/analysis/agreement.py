"""Reference-free selection baseline (agree-v2) against diffref-v2 (pre-registered A1).

    python -m verifier.analysis.agreement --pairs GEN:VERIFY [GEN:VERIFY ...] --out reports/agreement

agree-v2 runs a problem's ten candidates on the inputs diffref-v2 generated and groups candidates whose
outputs are identical on every input. It picks uniformly from the largest group (ties pooled), as MBR-exec
does with exact agreement. No usable inputs = random pick. diffref-v2 picks uniformly from accepted candidates
(random if none). Gain captured = (policy - random) / (oracle - random); paired bootstrap over problems.
"""
from __future__ import annotations

import argparse
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from verifier.harness.runlog import RunLog
from verifier.harness.verify import load_corpus
from verifier.strategies import PARSERS


def pick_largest(outputs: dict[str, tuple | None], ok: dict[str, bool]) -> float:
    """Expected success of picking uniformly from the largest group(s) of identical outputs.

    A candidate that crashed at definition or was killed has outputs None and is never picked, unless no
    candidate has outputs, in which case the pick is random."""
    groups = Counter(o for o in outputs.values() if o is not None)
    if not groups:
        return sum(ok.values()) / len(ok)
    top = max(groups.values())
    chosen = [c for c, o in outputs.items() if o is not None and groups[o] == top]
    return sum(ok[c] for c in chosen) / len(chosen)


def pick_accepted(acc: dict[str, bool], ok: dict[str, bool]) -> float:
    chosen = [c for c in ok if acc[c]] or list(ok)
    return sum(ok[c] for c in chosen) / len(chosen)


def load(results: str, gen: str, ver: str) -> dict[str, dict]:
    """problem -> {random, oracle, agree, diffref}: expected success, averaged over complete seeds."""
    root = Path(results)
    corpus = json.loads((root / gen / "verify_meta.json").read_text())["corpus_run"]
    rows, _ = load_corpus(results, corpus)
    ok = defaultdict(dict)
    for r in rows:
        ok[r["problem_id"]][r["candidate_id"]] = bool(r["correct"])
    outs, acc = defaultdict(dict), defaultdict(dict)
    for line in (root / gen / "exec_records.agree.jsonl").read_text().splitlines():
        d = json.loads(line)
        res = json.loads(d["response"].split("\n", 1)[1])["result"] or {}
        outs[(d["problem_id"], d["seed"])][d["candidate_id"]] = tuple(res["outputs"]) if res.get("status") == "ok" else None
    for rec in RunLog(ver, results).records():
        if rec.strategy == "diffref-v2":
            acc[(rec.problem_id, rec.seed)][rec.candidate_id] = PARSERS["v1"](rec.response) is True
    seeds = sorted({s for _, s in outs})
    out = {}
    for p, c in ok.items():
        for s in seeds:
            if set(outs[(p, s)]) != set(c) or set(acc[(p, s)]) != set(c):
                raise ValueError(f"incomplete: {gen} {p} seed {s}")
        m = lambda f: sum(f(s) for s in seeds) / len(seeds)
        out[f"{corpus}:{p}"] = {"random": sum(c.values()) / len(c), "oracle": float(any(c.values())),
                                "agree": m(lambda s: pick_largest(outs[(p, s)], c)),
                                "diffref": m(lambda s: pick_accepted(acc[(p, s)], c))}
    return out


def gains(rows: list[dict]) -> dict:
    s = {k: sum(r[k] for r in rows) for k in ("random", "oracle", "agree", "diffref")}
    den = s["oracle"] - s["random"]
    g = {k: (s[k] - s["random"]) / den if den else 0.0 for k in ("agree", "diffref")}
    return {**{f"success_{k}": v / len(rows) for k, v in s.items()}, "gain_agree": g["agree"],
            "gain_diffref": g["diffref"], "diff": g["diffref"] - g["agree"]}


def summarise(per: dict[str, dict], n_boot: int = 2000, seed: int = 0) -> dict:
    keys, rng = sorted(per), random.Random(seed)
    boot = [gains([per[rng.choice(keys)] for _ in keys]) for _ in range(n_boot)]
    ci = lambda k: (lambda v: [v[int(.025 * (len(v) - 1))], v[int(.975 * (len(v) - 1))]])(sorted(b[k] for b in boot))
    return {"n_problems": len(keys), **gains(list(per.values())), "ci95": {k: ci(k) for k in ("gain_agree", "gain_diffref", "diff")}}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.agreement")
    ap.add_argument("--pairs", nargs="+", required=True)
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/agreement")
    a = ap.parse_args(argv)
    rep, pooled = {}, {}
    for pair in a.pairs:
        g, v = pair.split(":")
        per = load(a.results, g, v)
        rep[g] = summarise(per)
        pooled.update(per)
    rep["pooled"] = summarise(pooled)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "agreement.json").write_text(json.dumps(rep, indent=2))
    print(json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
