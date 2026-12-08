"""Build the blind label-check page: 20 held-out candidates (10 labelled correct,
10 incorrect by EvalPlus), shuffled with seed 2026. The key stays local."""
import html, json, random
from pathlib import Path
from verifier.corpus.labelling import load_problems

rows = [json.loads(l) for l in open("results/heldout-mac-q15b/corpus.jsonl")]
rng = random.Random(2026)
correct = rng.sample([r for r in rows if r["correct"]], 10)
wrong = rng.sample([r for r in rows if not r["correct"]], 10)
picked = correct + wrong
rng.shuffle(picked)
probs = load_problems(["HumanEval/32"], "humaneval")
items, key = [], []
for i, r in enumerate(picked, 1):
    p = probs[r["problem_id"]]
    items.append({"n": i, "pid": r["problem_id"], "prompt": p["prompt"].strip("\n"),
                  "code": r["solution"].strip("\n")})
    key.append({"n": i, "pid": r["problem_id"], "candidate": r["candidate_id"],
                "evalplus_correct": r["correct"], "failure_category": r.get("failure_category")})
out = Path("results/label_check"); out.mkdir(parents=True, exist_ok=True)
(out / "key.json").write_text(json.dumps(key, indent=2))
data = json.dumps(items).replace("</", "<\\/")
page = Path("/Users/saiharshav/.claude/jobs/b5c085ef/tmp/label_check_template.html").read_text()
(out / "index.html").write_text(page.replace("__DATA__", data))
print("items", len(items), "correct", sum(k["evalplus_correct"] for k in key))
