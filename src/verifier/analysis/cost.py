"""Cost of each verification strategy, per candidate judged (from logged runs; no new calls).

Judgement strategies (direct, direct-swapped, reason) make one model call per candidate.
Execution strategies write one artefact per (problem, seed) from the problem alone, shared by
every candidate of that problem, so their model cost is amortised over the problem's candidates;
each candidate then costs one sandbox execution (reported separately, in CI seconds).

Tokens are the robust measure. Wall-clock latency depends on the Mac's power state, which varied
between runs (about 20 s per 7B call on AC power, about 70 s on battery), so compare latency only within a run.

    python -m verifier.analysis.cost --verify verify-heldout-mac-x7b \
        --gen gen-heldout-mac-x7b gen-heldout-mac-x7b-perf --out reports/heldout-mac-x7b/cost
"""
from __future__ import annotations

import argparse
import json
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

# artefact source per execution strategy (selftest-v2 re-executes the selftest artefacts)
ARTEFACT_OF = {"selftest-v2": "selftest", "selftest": "selftest", "diffref": "diffref", "diffref-v2": "diffref-v2",
               "diffref-perf": "diffref-perf", "diffref-v2-long": "diffref-v2-long", "diffref-nemoir": "diffref-nemoir"}


def _jl(path: Path):
    return [json.loads(line) for line in path.open() if line.strip()]


def _sandbox_s(response: str) -> float | None:
    body = response.split("\n", 1)[1] if "\n" in response else ""
    try:
        return float(json.loads(body).get("duration_s"))
    except (ValueError, TypeError, AttributeError):
        return None


def cost_table(results: Path, verify: str, gens: list[str]) -> dict:
    vlog = _jl(results / verify / "log.jsonl")
    cands_per_problem = Counter()
    seen = set()
    for r in vlog:
        k = (r["problem_id"], r["candidate_id"])
        if k not in seen:
            seen.add(k)
            cands_per_problem[r["problem_id"]] += 1
    artefacts = defaultdict(list)
    for g in gens:
        for r in _jl(results / g / "log.jsonl"):
            artefacts[r["strategy"]].append(r)
    by_strat = defaultdict(list)
    for r in vlog:
        by_strat[r["strategy"]].append(r)
    rows = {}
    for s, recs in sorted(by_strat.items()):
        src = ARTEFACT_OF.get(s)
        if src is None:  # judgement: one model call per candidate
            rows[s] = {
                "kind": "judgement", "n": len(recs),
                "model_calls_per_candidate": 1.0,
                "out_tokens_per_candidate": st.mean(r["output_tokens"] for r in recs),
                "in_tokens_per_candidate": st.mean(r["input_tokens"] for r in recs),
                "median_call_latency_s": st.median(r["latency_s"] for r in recs),
                "sandbox_s_per_candidate": 0.0,
            }
            continue
        arts = artefacts.get(src, [])
        if not arts:
            continue
        # amortise: each artefact (problem, seed) serves cands_per_problem[problem] candidates
        n_cands = sum(cands_per_problem[a["problem_id"]] for a in arts)
        sb = [x for x in (_sandbox_s(r["response"]) for r in recs) if x is not None]
        rows[s] = {
            "kind": "execution", "n": len(recs), "artefacts": len(arts), "artefact_source": src,
            "model_calls_per_candidate": len(arts) / n_cands,
            "out_tokens_per_candidate": sum(a["output_tokens"] for a in arts) / n_cands,
            "in_tokens_per_candidate": sum(a["input_tokens"] for a in arts) / n_cands,
            "median_call_latency_s": st.median(a["latency_s"] for a in arts),
            "out_tokens_per_artefact": st.mean(a["output_tokens"] for a in arts),
            "truncated_artefacts": sum(a.get("finish_reason") == "length" for a in arts),
            "sandbox_s_per_candidate": st.mean(sb) if sb else None,
        }
    return {"verify_run": verify, "gen_runs": gens, "candidates": len(seen),
            "mean_candidates_per_problem": st.mean(cands_per_problem.values()), "strategies": rows}


def to_markdown(t: dict) -> str:
    out = [f"# Cost per candidate judged: {t['verify_run']}", "",
           f"{t['candidates']} candidates, {t['mean_candidates_per_problem']:.1f} per problem. "
           "Execution strategies' model cost is amortised over a problem's candidates.", "",
           "| strategy | kind | model calls / cand | output tokens / cand | input tokens / cand | "
           "median call s | sandbox s / cand |",
           "|---|---|---|---|---|---|---|"]
    for s, r in t["strategies"].items():
        sb = "–" if r["sandbox_s_per_candidate"] in (None, 0.0) else f"{r['sandbox_s_per_candidate']:.3f}"
        out.append(f"| {s} | {r['kind']} | {r['model_calls_per_candidate']:.2f} | {r['out_tokens_per_candidate']:.1f} | "
                   f"{r['in_tokens_per_candidate']:.0f} | {r['median_call_latency_s']:.1f} | {sb} |")
    out += ["", "Latency depends on the power state, which varied between runs; tokens are comparable across runs."]
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", required=True)
    ap.add_argument("--gen", nargs="+", required=True)
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", help="path prefix; writes .json and .md")
    a = ap.parse_args()
    t = cost_table(Path(a.results), a.verify, a.gen)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out + ".json").write_text(json.dumps(t, indent=2))
        Path(a.out + ".md").write_text(to_markdown(t))
    print(to_markdown(t))


if __name__ == "__main__":
    main()
