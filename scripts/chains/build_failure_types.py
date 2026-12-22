"""Sample 40 incorrect 1.5B candidates for hand classification (project plan: wrong algorithm, implementation bug,
unhandled edge case, timeout). 20 subtle and 20 obvious bugs, one per problem, seed 2026, shuffled. The group is not
shown to the rater. Expected outputs come from the benchmark's own canonical solution; candidate code is never run here."""
import copy, json, random
from pathlib import Path
from verifier.corpus.labelling import load_problems

SRC = {"pilot-mac-q15b": "humaneval", "heldout-mac-q15b": "humaneval", "mbpp100-mac-q15b": "mbpp"}
probs = {d: load_problems([], d) for d in ("humaneval", "mbpp")}
rows = [dict(json.loads(l), corpus=c, ds=d) for c, d in SRC.items() for l in open(f"results/{c}/corpus.jsonl")]
bad = [r for r in rows if not r["correct"]]
rng, picked, seen = random.Random(2026), [], set()
for want in (True, False):  # subtle first: they come from fewer problems
    pool = [r for r in bad if (r["base_status"] == "pass") is want]
    rng.shuffle(pool)
    take = []
    for r in pool:
        if r["problem_id"] not in seen and len(take) < 20:
            seen.add(r["problem_id"]); take.append(r)
    assert len(take) == 20
    picked += take
rng.shuffle(picked)


def short(x, n=400):
    s = repr(x)
    return s if len(s) <= n else s[:n] + f" … ({len(s)} characters)"


items, key = [], []
for i, r in enumerate(picked, 1):
    p = probs[r["ds"]][r["problem_id"]]
    inp = p["base_input" if r["failing_suite"] == "base" else "plus_input"][r["failing_index"]]
    ns = {}
    exec(p["prompt"] + p["canonical_solution"], ns)
    exp = ns[p["entry_point"]](*copy.deepcopy(inp))
    items.append({"n": i, "pid": r["problem_id"], "prompt": p["prompt"].strip("\n"), "code": r["solution"].strip("\n"),
                  "call": f"{p['entry_point']}({', '.join(short(a, 300) for a in inp)})", "expected": short(exp),
                  "how": {"wrong_output": "It returned something else.", "error": "It crashed.",
                          "timeout": "It did not finish in time."}[r["failure_category"]]})
    key.append({"n": i, "pid": r["problem_id"], "corpus": r["corpus"], "candidate": r["candidate_id"],
                "subtle": r["base_status"] == "pass", "failure_category": r["failure_category"]})
out = Path("results/failure_types"); out.mkdir(parents=True, exist_ok=True)
(out / "key.json").write_text(json.dumps(key, indent=1)); (out / "items.json").write_text(json.dumps(items, ensure_ascii=False))
print(len(items), "items;", sum(k["subtle"] for k in key), "subtle;", {c: sum(k["failure_category"] == c for k in key) for c in ("wrong_output", "error", "timeout")})
