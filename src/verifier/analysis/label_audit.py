"""Are programs labelled "correct" also right on inputs that the benchmark never tried? (exploratory, 2026-12-30)

The label review of December only covered code labelled incorrect. Here the benchmark's official solution, with the benchmark's own rule for
valid inputs (its "contract"), is run on every input that a verifier's reference came with, and each program labelled correct is compared
with it (strategy diffref-v2-contract, scripts/chains/contract_chain.sh; CI only). A program that crashes or answers differently on a valid
input is wrong by the benchmark's own standard. That standard can itself be wrong, so every such program was read against the problem statement
on its shortest input (reports/label-audit/reading.json, one reading by Claude, not blind). A program without a reading is reported as unread.

    python -m verifier.analysis.label_audit --out reports/label-audit

The inputs come from the verifiers under test. The result therefore says how good the labels are; it must not be used to re-score the
comparison of the strategies, because the reference strategy would profit from its own inputs.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from verifier.harness.verify import load_corpus

HE, HO, MS, U1, U2, HK = "pilot-mac-q15b", "heldout-mac-q15b", "mbpp100-mac-q15b", "mbpp150-unseen-q15b", "mbpp126-rest-q15b", "heldout-haiku-gen"
NAMES = {HE: "HumanEval+ pilot", HO: "HumanEval+ held-out", MS: "MBPP+ sample", U1: "MBPP+ unused (150)", U2: "MBPP+ unused (126)", HK: "Code by Claude Haiku, held-out"}
RUNS = {"pilot-mac-x7b": HE, "pilot-mac-x14b": HE, "heldout-claude": HO, "heldout-claude-haiku": HO, "heldout-claude-sonnet": HO, "heldout-mac-x14b": HO,
        "heldout-mac-x7b": HO, "heldout-mac-xds": HO, "mbpp100-claude": MS, "mbpp100-mac-x7b": MS, "mbpp150-unseen-x7b": U1, "mbpp150-unseen-x7b-s12": U1,
        "mbpp150-unseen-x14b": U1, "mbpp150-unseen-xds": U1, "mbpp126-rest-x7b": U2, "mbpp126-rest-x7b-s12": U2, "mbpp126-rest-x14b": U2, "mbpp126-rest-xds": U2,
        "heldout-haiku-gen-x7b": HK, "heldout-haiku-gen-xopus": HK}
GROUPS = {"HumanEval+": (HE, HO), "MBPP+": (MS, U1, U2), "Code by Claude Haiku": (HK,)}
READINGS = {"wrong": "The program is wrong", "official": "The official solution is wrong", "open": "The statement does not settle it", "outside": "The statement rules the input out", "unread": "Not read"}


def result(record: dict) -> dict:
    lines = record["response"].split("\n", 1)
    return (json.loads(lines[1]).get("result") if len(lines) > 1 else None) or {}


def audit(rows: list[dict], records: dict[str, list[dict]]) -> dict:
    """rows: the corpus; records: {run: execution records}. Differences on valid inputs, timeouts apart."""
    correct = {(r["problem_id"], r["candidate_id"]) for r in rows if r["correct"]}
    differs, slow, example, inputs, crash = defaultdict(set), set(), {}, {}, defaultdict(lambda: True)
    for run, recs in records.items():
        seen, n = set(), Counter()
        for r in recs:
            x, k = result(r), (r["problem_id"], r["candidate_id"])
            if x.get("status") != "ok" and x.get("why") != "no evaluable input":
                continue
            if (r["problem_id"], r["seed"]) not in seen:  # the inputs are the same for every program of the problem
                seen.add((r["problem_id"], r["seed"])); n["inputs"] += x["n_inputs"]; n["valid"] += x.get("n_valid", 0)
            if k not in correct or x["status"] != "ok":
                continue
            if x["mismatches"] > x["candidate_timeouts"]:
                differs[k].add(run); e = x.get("example"); crash[k] &= x["candidate_errors"] + x["candidate_timeouts"] == x["mismatches"]
                if e and e["how"] != "timeout" and (k not in example or len(e["args"]) < len(example[k]["args"])):
                    example[k] = {**e, "run": run}
            elif x["mismatches"]:
                slow.add(k)
        inputs[run] = dict(n)
    for k in differs:  # the sandbox only keeps an example of up to 400 characters
        example.setdefault(k, {"args": "too long to show", "expected": "", "how": "raised" if crash[k] else "returned", "got": "", "run": sorted(differs[k])[0]})
    return {"labelled correct": len(correct), "differ": [{"problem": k[0], "program": k[1], "runs": sorted(v), "example": example[k]} for k, v in sorted(differs.items())],
            "only too slow": sorted(map(list, slow - set(differs))), "inputs": inputs}


def reading_of(readings: dict, problem: str, program: str) -> str:
    """A reading holds for the whole problem unless the program has one of its own."""
    return (readings.get(f"{problem} {program}") or readings.get(problem) or ["unread"])[0]


def false_rejects(results: str, bad: dict, wrong: dict) -> dict:
    """Of the programs labelled correct that a verifier rejected (seed 0), how many are among those that differ, and among those read as wrong?"""
    from verifier.analysis.compare import load_items

    out = {}
    for who, runs in {"7B": ["verify-pilot-mac-x7b", "verify-heldout-mac-x7b"], "14B": ["verify-heldout-mac-x14b"], "Claude Haiku": ["verify-heldout-claude-haiku"],
                      "Claude Sonnet": ["verify-heldout-claude-sonnet"], "Claude Opus": ["verify-heldout-claude"], "Claude Opus, MBPP+": ["verify-mbpp100-claude"],
                      "7B, unused MBPP+": ["verify-mbpp150-unseen-x7b", "verify-mbpp126-rest-x7b"]}.items():
        for s, name in (("direct-swapped", "reading"), ("diffref-v2", "reference")):
            items = load_items(results, runs, s, [0]); fr = [i for i in items if i.correct and i.verdict is not True]
            hit = lambda d: sum(i.candidate_id.rsplit("#s", 1)[0] in d.get(i.problem_id, ()) for i in fr)
            out[f"{who}, {name}"] = {"false rejects": len(fr), "labelled correct": sum(i.correct for i in items), "on programs that differ": hit(bad), "on programs read as wrong": hit(wrong)}
    return out


def by_original_tests(report: Path) -> dict[str, set]:
    """{part: programs labelled correct that fail an original test because of EvalPlus's file format} (verifier.analysis.original_tests)."""
    d = json.loads(report.read_text())["corpora"] if report.exists() else {}
    return {name: {(p, c) for p, c, _, cause in x["labelled_correct_but_fails"] if cause == "file format"} for name, x in d.items()}


def score(results: str, readings: dict, format_errors: dict = {}) -> dict:
    out, bad, wrong = {"corpora": {}}, defaultdict(set), defaultdict(set)
    for corpus, name in NAMES.items():
        rows, _ = load_corpus(results, corpus)
        recs = {run: [json.loads(x) for x in (Path(results) / f"gen-{run}" / "exec_records.contract.jsonl").open()] for run, c in RUNS.items() if c == corpus}
        a = audit(rows, recs); a["official solutions that differ from themselves"] = sorted(
            {json.loads(x)["problem_id"] for run in recs for x in (Path(results) / f"gen-{run}" / "artefact_checks.contract.jsonl").open() if json.loads(x)["canonical_accepted"] is False})
        out["corpora"][name] = a
        for d in a["differ"]:
            d["reading"] = reading_of(readings, d["problem"], d["program"]); bad[f"{corpus}:{d['problem']}"].add(d["program"])
            if d["reading"] == "wrong":
                wrong[f"{corpus}:{d['problem']}"].add(d["program"])
    out["groups"] = {}
    for g, cs in GROUPS.items():
        xs = [out["corpora"][NAMES[c]] for c in cs]; skip = {p for x in xs for p in x["official solutions that differ from themselves"]}
        d = [e for x in xs for e in x["differ"] if e["problem"] not in skip]; n = Counter(e["reading"] for e in d)
        out["groups"][g] = {"labelled correct": sum(x["labelled correct"] for x in xs), "differ": len(d), "problems": len({e["problem"] for e in d}),
                            **{r: [n[r], len({e["problem"] for e in d if e["reading"] == r})] for r in READINGS}, "left out": sorted(skip)}
        both = {(e["problem"], e["program"]) for e in d if e["reading"] == "wrong"}.union(*(format_errors.get(NAMES[c], set()) for c in cs))
        out["groups"][g]["wrong by either check"] = [len(both), len({p for p, _ in both})]
    out["false rejects"] = false_rejects(results, bad, wrong)
    return out


def render(o: dict) -> str:
    L = ["# Programs labelled correct that differ from the official solution on a valid input", "",
         "Inputs: all that the verifiers' references came with. Valid: by the benchmark's own contract. Results are compared by EvalPlus's rules, and a difference in time only is not counted.",
         "The readings are by Claude Opus 5.6, which helped to run the study, and not blind (`reading.json`). Programs (problems) in each column.", "",
         "| Programs | Labelled correct | Differ on a valid input | " + " | ".join(READINGS.values()) + " |", "|---" * (3 + len(READINGS)) + "|"]
    for g, x in o["groups"].items():
        L.append(f"| {g} | {x['labelled correct']} | {x['differ']} ({100 * x['differ'] / x['labelled correct']:.1f}%) on {x['problems']} | " + " | ".join(f"{x[r][0]} ({x[r][1]})" for r in READINGS) + " |")
    out = [f"{g}: {', '.join(x['left out'])}" for g, x in o["groups"].items() if x["left out"]]
    L += ["", "Wrong by this check or by the original tests (`reports/original-tests`): " + "; ".join(
        f"{g} {x['wrong by either check'][0]} of {x['labelled correct']} ({100 * x['wrong by either check'][0] / x['labelled correct']:.1f}%), on {x['wrong by either check'][1]} problems" for g, x in o["groups"].items()) + "."]
    L += ["", "Left out, because the official solution differs from itself: " + ("; ".join(out) or "none") + "."]
    L += ["", "## Shortest input", "", "Programs that share a problem, a reading and an input are in one row.", "", "| Problem | Programs | Input | Official answer | The program | Reading |", "|---|---|---|---|---|---|"]
    esc = lambda s: s.replace("|", "\\|").replace("\n", " ")[:90]
    for name, x in o["corpora"].items():
        rows = defaultdict(list)
        for d in x["differ"]:
            e = d["example"]; rows[d["problem"], d["reading"], e["args"], e["expected"], e["how"], e["got"]].append(d["program"])
        for (p, r, args, exp, how, got), who in sorted(rows.items(), key=lambda t: (int(t[0][0].split("/")[1]), t[1])):
            L.append(f"| {p} ({name}) | {len(who)}: {', '.join(who)} | `{esc(args)}` | `{esc(exp)}` | {how} `{esc(got)}` | {READINGS[r]} |")
    L += ["", "## Inputs outside the problem, by the benchmark's rule", "", "| Run | Inputs | Not valid |", "|---|---|---|"]
    for x in o["corpora"].values():
        L += [f"| {r} | {n['inputs']} | {100 * (1 - n['valid'] / n['inputs']):.1f}% |" for r, n in x["inputs"].items()]
    L += ["", "## False rejects that fall on these programs (seed 0)", "", "| Verifier | Labelled correct | False rejects | On programs that differ | On programs read as wrong |", "|---|---|---|---|---|"]
    L += [f"| {k} | {v['labelled correct']} | {v['false rejects']} | {v['on programs that differ']} | {v['on programs read as wrong']} |" for k, v in o["false rejects"].items()]
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.label_audit")
    ap.add_argument("--results", default="results"); ap.add_argument("--out", default="reports/label-audit")
    a = ap.parse_args(argv); d = Path(a.out); d.mkdir(parents=True, exist_ok=True); f = d / "reading.json"
    o = score(a.results, json.loads(f.read_text())["readings"] if f.exists() else {}, by_original_tests(d.parent / "original-tests/original_tests.json"))
    (d / "label_audit.json").write_text(json.dumps(o, indent=2)); (d / "label_audit.md").write_text(render(o)); print(render(o))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
