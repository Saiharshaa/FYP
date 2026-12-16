"""Experiment 3 (pre-registered be48b38, L1-L4): generate-verify-repair loop with binary verifier feedback.

    python scripts/loop/loop.py init
    python scripts/loop/loop.py make-repairs --round 1        -> results/loop/tasks-r1-<corpus>.json
    python scripts/loop/loop.py update --round 1              (after labelling + verdicts for round 1)
    python scripts/loop/loop.py report                        -> reports/repair-loop/

State: results/loop/state.json  {cond: {pid: [{"cid", "corpus_run", "correct", "accepted"}, ...]}}
A missing verdict counts as a reject (as everywhere in this project).
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

ROOT = Path("results")
STATE = ROOT / "loop" / "state.json"
OUT = Path("reports/repair-loop")
CORPORA = {"heldout": "heldout-haiku-gen", "lcb": "lcb50-haiku-gen"}
CONDS = ["none", "oracle", "7b-read", "7b-ref", "opus-read", "opus-ref"]
VERIFIER = {"7b-read": ("x7b", "direct-swapped"), "7b-ref": ("x7b", "diffref-v2"),
            "opus-read": ("xopus", "direct-swapped"), "opus-ref": ("xopus", "diffref-v2")}
MAX_REPAIRS = 2
REPAIR_SENTENCE = ("A reviewer checked this solution and judged it incorrect. "
                   "Write a corrected, complete solution in a markdown code block.")


def jl(path):
    return [json.loads(l) for l in open(path) if l.strip()]


def corpus_rows(run):
    return {(r["problem_id"], r["candidate_id"]): r for r in jl(ROOT / run / "corpus.jsonl")}


def verdicts(verify_run):
    """(pid, cid, strategy) -> True/False/None from a merged verification log, seed 0."""
    from verifier.strategies import parse_verdict
    out = {}
    for r in jl(ROOT / verify_run / "log.jsonl"):
        if r["seed"] == 0:
            out[(r["problem_id"], r["candidate_id"], r["strategy"])] = parse_verdict(r["response"])
    return out


def judge(cond, row, vds):
    if cond == "none":
        return True
    if cond == "oracle":
        return bool(row["correct"])
    tag, strat = VERIFIER[cond]
    return vds[tag].get((row["problem_id"], row["candidate_id"], strat)) is True


def init(_a):
    state = {c: {} for c in CONDS}
    for key, run in CORPORA.items():
        rows = corpus_rows(run)
        vds = {"x7b": verdicts(f"verify-{run}-x7b"), "xopus": verdicts(f"verify-{run}-xopus")}
        for (pid, cid), row in rows.items():
            if cid != "T1-0":
                continue
            for c in CONDS:
                state[c][pid] = [{"cid": cid, "corpus_run": run, "corpus": key, "correct": bool(row["correct"]),
                                  "accepted": judge(c, row, vds)}]
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, indent=1))
    print({c: sum(not v[-1]["accepted"] for v in state[c].values()) for c in CONDS}, "rejected at round 0")


def make_repairs(a):
    from verifier.corpus.build import build_prompt
    from verifier.corpus.labelling import load_problems
    import os
    state = json.loads(STATE.read_text())
    for key, run in CORPORA.items():
        os.environ["VERIFIER_CONFIG"] = "configs/heldout_local.toml" if key == "heldout" else "configs/lcb_local.toml"
        problems = load_problems()
        tasks = []
        for c in CONDS:
            for pid, hist in state[c].items():
                last = hist[-1]
                if last["corpus"] != key or last["accepted"] or len(hist) > a.round:
                    continue
                prev = corpus_rows(last["corpus_run"])[(pid, last["cid"])]["solution"]
                prompt = (build_prompt(problems[pid]) + "\nYour previous solution:\n```python\n" + prev.strip()
                          + "\n```\n\n" + REPAIR_SENTENCE + "\n")
                tasks.append({"problem_id": pid, "candidate_id": f"{c}-r{a.round}", "prompt": prompt})
        path = ROOT / "loop" / f"tasks-r{a.round}-{key}.json"
        path.write_text(json.dumps(tasks, indent=1))
        print(key, len(tasks), "repair prompts ->", path)


def update(a):
    state = json.loads(STATE.read_text())
    for key in CORPORA:
        run = f"loop-r{a.round}-{key}"
        if not (ROOT / run / "corpus.jsonl").exists():
            continue
        rows = corpus_rows(run)
        vds = {"x7b": verdicts(f"verify-{run}-x7b"), "xopus": verdicts(f"verify-{run}-xopus")}
        for (pid, cid), row in rows.items():
            c = cid.rsplit("-r", 1)[0]
            hist = state[c][pid]
            if len(hist) == a.round:  # not yet updated for this round
                hist.append({"cid": cid, "corpus_run": run, "corpus": key, "correct": bool(row["correct"]),
                             "accepted": judge(c, row, vds)})
    STATE.write_text(json.dumps(state, indent=1))
    print({c: sum(not v[-1]["accepted"] for v in state[c].values()) for c in CONDS}, f"still rejected after round {a.round}")


def boot_diff(a_vals, b_vals, n=2000, seed=2026):
    pids = sorted(a_vals)
    rng = random.Random(seed)
    diffs = []
    for _ in range(n):
        s = [rng.choice(pids) for _ in pids]
        diffs.append(sum(a_vals[p] for p in s) / len(s) - sum(b_vals[p] for p in s) / len(s))
    diffs.sort()
    d = sum(a_vals.values()) / len(pids) - sum(b_vals.values()) / len(pids)
    return d, [diffs[int(0.025 * n)], diffs[int(0.975 * n) - 1]]


def report(_a):
    from verifier.analysis.strength import spearman
    state = json.loads(STATE.read_text())
    solved = {c: {p: int(h[-1]["correct"]) for p, h in state[c].items()} for c in CONDS}
    calls = {c: sum(len(h) for h in state[c].values()) / len(state[c]) for c in CONDS}
    broke = {c: sum(1 for h in state[c].values() for x, y in zip(h, h[1:]) if x["correct"] and not y["correct"]) for c in CONDS}
    fixed = {c: sum(1 for h in state[c].values() for x, y in zip(h, h[1:]) if not x["correct"] and y["correct"]) for c in CONDS}
    rate = {c: sum(solved[c].values()) / len(solved[c]) for c in CONDS}
    by_corpus = {c: {k: (lambda v: sum(v) / len(v))([int(h[-1]["correct"]) for h in state[c].values() if h[0]["corpus"] == k])
                     for k in CORPORA} for c in CONDS}
    # verifier MCC on round-0 candidates (for L3)
    def mcc(c):
        tp = fp = tn = fn = 0
        for h in state[c].values():
            ok, acc = h[0]["correct"], h[0]["accepted"]
            tp += ok and acc; fn += ok and not acc; fp += (not ok) and acc; tn += (not ok) and not acc
        den = ((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn)) ** 0.5
        return (tp * tn - fp * fn) / den if den else 0.0
    vconds = [c for c in CONDS if c not in ("none",)]
    gains = {c: rate[c] - rate["none"] for c in vconds}
    mccs = {c: mcc(c) for c in vconds}
    res = {
        "n_problems": len(solved["none"]), "solve_rate": rate, "solve_rate_by_corpus": by_corpus,
        "coder_calls_per_problem": calls, "repairs_fixed": fixed, "repairs_broke_correct": broke,
        "round0_verifier_mcc": mccs,
        "L1_7bref_minus_7bread": boot_diff(solved["7b-ref"], solved["7b-read"]),
        "L2_opusref_minus_none": boot_diff(solved["opus-ref"], solved["none"]),
        "L3_spearman_gain_vs_mcc": spearman([mccs[c] for c in vconds if c != "oracle"], [gains[c] for c in vconds if c != "oracle"]),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "loop_results.json").write_text(json.dumps(res, indent=2))
    lines = ["# Generate-verify-repair loop (pre-registered be48b38)", "",
             f"{res['n_problems']} problems; coder Claude Haiku 5.5; up to {MAX_REPAIRS} repairs; binary feedback.", "",
             "| condition | solve rate | held-out | LCB | coder calls / problem | repairs fixed | correct code broken | round-0 MCC |",
             "|---|---|---|---|---|---|---|---|"]
    for c in CONDS:
        lines.append(f"| {c} | {100 * rate[c]:.1f}% | {100 * by_corpus[c]['heldout']:.1f}% | {100 * by_corpus[c]['lcb']:.1f}% | "
                     f"{calls[c]:.2f} | {fixed[c]} | {broke[c]} | {mccs.get(c, float('nan')):.2f} |")
    d, ci = res["L1_7bref_minus_7bread"]
    lines += ["", f"L1 7b-ref − 7b-read: {100 * d:+.1f} pts [{100 * ci[0]:+.1f}, {100 * ci[1]:+.1f}]"]
    d, ci = res["L2_opusref_minus_none"]
    lines += [f"L2 opus-ref − none: {100 * d:+.1f} pts [{100 * ci[0]:+.1f}, {100 * ci[1]:+.1f}]",
              f"L3 Spearman(gain over none, round-0 MCC), 4 verifiers: {res['L3_spearman_gain_vs_mcc']:+.2f}"]
    (OUT / "loop_results.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    for name in ("make-repairs", "update"):
        sp = sub.add_parser(name)
        sp.add_argument("--round", type=int, required=True)
    sub.add_parser("report")
    a = ap.parse_args()
    {"init": init, "make-repairs": make_repairs, "update": update, "report": report}[a.cmd](a)
