"""Build the Verifier Lab demo data from logged held-out runs (Qwen-7B verifier).

Picks a small set of real candidates that illustrate each failure mode, and exports
for each: the problem, the candidate, its EvalPlus label, every strategy's seed-0
verdict, whether it passes the examples printed in the problem (no model), the
selftest-v2 tests and the diffref-v2 reference the verifier wrote, and the sandbox
execution summary. HumanEval+ only (MIT-licensed problems).

    .venv/bin/python web/build_data.py        -> web/data.json and web/index.html (template.html with the data in it, and web/team.json from build_team.py)
"""
from __future__ import annotations

import json
import random
import sys
from collections import defaultdict
from pathlib import Path

from verifier.analysis.statement_examples import passed
from verifier.corpus.labelling import load_problems
from verifier.strategies import parse_verdict
from verifier.strategies.exec_based import extract_code

CORPUS, VERIFY, GEN = "heldout-mac-q15b", "verify-heldout-mac-x7b", "gen-heldout-mac-x7b"
STRATS = ["direct", "direct-swapped", "selftest-v2", "diffref-v2"]
WEB = Path(__file__).resolve().parent
# The report's Appendix C discusses the cases in this order (its table numbers them 1 to 11).
ORDER = ["124 T0.8-2", "155 T0.2-2", "117 T0.2-2", "103 T0.8-3", "95 T0.2-2", "154 T0.8-4", "154 T0.8-0", "141 T0.8-3", "55 T0.2-3", "131 T0.8-0", "59 T0.2-1"]
# A label that is wrong by the problem statement (found on 30 December 2026, verifier.analysis.original_tests). The verdicts stay marked by EvalPlus's label.
LABEL_NOTES = {"95 T0.2-2": "EvalPlus labels this program correct, but it crashes on the third example in the problem, where one key is the number 8. EvalPlus keeps its test "
                            "inputs in a file that turns such keys into text, so its tests never try one. The verifier's reference gets the same example wrong in another way: it ignores the "
                            "number. The rejection is therefore right, for the wrong reason. The verdicts below are marked by EvalPlus's label."}


def page(template: str, cases: list[dict], runs: list[dict], team: dict) -> str:
    """The finished page. '<' is escaped so that no code sample can close a data block. `team` is the report on the two agents."""
    safe = lambda x: json.dumps(x).replace("<", "\\u003c")
    ways = team["both writers"]["ways"]
    bars = [[name, round(100 * ways[way]["wrong but accepted"]["value"]), way == "other model checks"] for way, name in TEAM_BARS.items()]
    return template.replace("__DATA__", safe(cases)).replace("__TEAM__", safe(runs)).replace("__TEAMBARS__", safe(bars)).replace("__TEAMNOTE__", team_note(team))


def team_note(team: dict) -> str:
    """The price of the second agent, and how sure it is that another model checks better (O9). `team` holds the result by the rule that was amended before
    the run, and under "as first registered" by the first rule."""
    pc = lambda x: round(100 * x["value"])
    ways, sure = team["both writers"]["ways"], lambda t: t["first answers"]["contrasts"]["stopped"]
    now, first = sure(team), sure(team["as first registered"])["same minus other"]["ci"][1] < 0
    holds = now["same minus other"]["ci"][1] < 0
    tail = "That was predicted before the run." if holds and first else "That was predicted before the run, but it holds only by a rule that was changed shortly before it. By the first rule it would just have missed." if holds else "The first number was predicted to be lower, but the difference is not clear."
    return (f"The price: right programs are thrown away too. With an agent of the other model {pc(ways['other model checks']['right and accepted'])}% of the runs end with a right program, with the examples only {pc(ways['examples']['right and accepted'])}%. "
            f"Of the wrong first programs that pass the examples, an agent of the same model stopped {pc(now['same model'])}%, one of the other model {pc(now['other model'])}%. {tail}")


TEAM_BARS = {"writer alone": "No check", "examples": "Printed examples only", "same model checks": "Examples, and an agent of the same model", "other model checks": "Examples, and an agent of the other model"}


def jl(path):
    return [json.loads(l) for l in open(path) if l.strip()]


def main() -> None:
    rows = {(r["problem_id"], r["candidate_id"]): r for r in jl(f"results/{CORPUS}/corpus.jsonl")}
    verdict, detail = defaultdict(dict), defaultdict(dict)
    for rec in jl(f"results/{VERIFY}/log.jsonl"):
        if rec["seed"] == 0 and rec["strategy"] in STRATS:
            k = (rec["problem_id"], rec["candidate_id"])
            verdict[k][rec["strategy"]] = parse_verdict(rec["response"])
            if rec["strategy"] in ("selftest-v2", "diffref-v2"):
                body = rec["response"].split("\n", 1)[1] if "\n" in rec["response"] else "{}"
                try:
                    detail[k][rec["strategy"]] = json.loads(body).get("result")
                except ValueError:
                    detail[k][rec["strategy"]] = None
    art = {}
    for rec in jl(f"results/{GEN}/log.jsonl"):
        if rec["seed"] == 0 and rec["strategy"] in ("selftest", "diffref-v2"):
            art[(rec["problem_id"], rec["strategy"])] = extract_code(rec["response"])
    probs = load_problems(["HumanEval/32"], "humaneval")
    examples = passed("results", [CORPUS])

    def v(k, s):
        return verdict[k].get(s)

    buckets = {
        "reading-fooled": lambda k, r: not r["correct"] and v(k, "direct") is True and v(k, "direct-swapped") is True
                          and v(k, "diffref-v2") is False and r["failure_category"] == "wrong_output",
        "tests-too-strict": lambda k, r: r["correct"] and v(k, "selftest-v2") is False and v(k, "diffref-v2") is True,
        "reference-wrong": lambda k, r: r["correct"] and v(k, "diffref-v2") is False,
        "slow-slips-through": lambda k, r: not r["correct"] and r["failure_category"] == "timeout" and v(k, "diffref-v2") is True,
        "everyone-fooled": lambda k, r: not r["correct"] and all(v(k, s) is True for s in STRATS),
        "all-agree-correct": lambda k, r: r["correct"] and all(v(k, s) is True for s in STRATS),
    }
    rng = random.Random(2026)
    picked = []
    for name, test in buckets.items():
        pool = sorted(k for k, r in rows.items() if len(verdict[k]) == len(STRATS) and test(k, r))
        # one candidate per problem, up to 2 per bucket
        seen, chosen = set(), []
        for k in rng.sample(pool, len(pool)):
            if k[0] not in seen:
                chosen.append(k); seen.add(k[0])
            if len(chosen) == 2:
                break
        for k in chosen:
            r, p = rows[k], probs[k[0]]
            picked.append({
                "bucket": name, "problem_id": k[0], "candidate_id": k[1], "entry_point": p["entry_point"],
                "prompt": p["prompt"].strip("\n"), "candidate": r["solution"].strip("\n"),
                "correct": r["correct"], "failure_category": r["failure_category"],
                "verdicts": {"examples": examples[k[0]][k[1]], **{s: v(k, s) for s in STRATS}},
                "selftest_code": art.get((k[0], "selftest"), ""), "reference_code": art.get((k[0], "diffref-v2"), ""),
                "selftest_result": detail[k].get("selftest-v2"), "diffref_result": detail[k].get("diffref-v2"),
                **({"label_note": LABEL_NOTES[f"{k[0].split('/')[1]} {k[1]}"]} if f"{k[0].split('/')[1]} {k[1]}" in LABEL_NOTES else {}),
            })
        print(f"{name}: pool {len(pool)}, picked {len(chosen)}", file=sys.stderr)
    picked.sort(key=lambda c: ORDER.index(f"{c['problem_id'].split('/')[1]} {c['candidate_id']}"))
    (WEB / "data.json").write_text(json.dumps(picked, indent=1))
    (WEB / "index.html").write_text(page((WEB / "template.html").read_text(), picked, json.loads((WEB / "team.json").read_text()), json.loads(Path("reports/team/he_as_it_stands.json").read_text())))


if __name__ == "__main__":
    main()
