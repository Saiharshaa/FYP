"""Are programs labelled "correct" also right on inputs that the benchmark never tried? (exploratory, 2026-12-30)

The label review of December only covered code labelled incorrect. Here the benchmark's official solution, with the benchmark's own rule for
valid inputs (its "contract"), is run on every input that a verifier's reference came with, and each program labelled correct is compared
with it (strategy diffref-v2-contract, scripts/chains/contract_chain.sh; CI only). A program that crashes or answers differently on a valid
input is wrong by the benchmark's own standard. That standard can itself be wrong, so the shortest input of every such problem is listed.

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


def result(record: dict) -> dict:
    lines = record["response"].split("\n", 1)
    return (json.loads(lines[1]).get("result") if len(lines) > 1 else None) or {}


def audit(rows: list[dict], records: dict[str, list[dict]]) -> dict:
    """rows: the corpus; records: {run: execution records}. Differences on valid inputs, timeouts apart."""
    correct = {(r["problem_id"], r["candidate_id"]) for r in rows if r["correct"]}
    differs, slow, example, inputs = defaultdict(set), set(), {}, {}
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
                differs[k].add(run); e = x.get("example")
                if e and e["how"] != "timeout" and (k[0] not in example or len(e["args"]) < len(example[k[0]]["args"])):
                    example[k[0]] = {**e, "program": k[1], "run": run}
            elif x["mismatches"]:
                slow.add(k)
        inputs[run] = dict(n)
    return {"labelled correct": len(correct), "differ": sorted([*k, sorted(v)] for k, v in differs.items()), "only too slow": sorted(map(list, slow - set(differs))),
            "examples": example, "inputs": inputs}


def false_rejects(results: str, bad: dict) -> dict:
    """Of the programs labelled correct that a verifier rejected (seed 0), how many are among those that differ?"""
    from verifier.analysis.compare import load_items

    out = {}
    for who, runs in {"7B": ["verify-pilot-mac-x7b", "verify-heldout-mac-x7b"], "14B": ["verify-heldout-mac-x14b"], "Claude Haiku": ["verify-heldout-claude-haiku"],
                      "Claude Sonnet": ["verify-heldout-claude-sonnet"], "Claude Opus": ["verify-heldout-claude"], "Claude Opus, MBPP+": ["verify-mbpp100-claude"],
                      "7B, unused MBPP+": ["verify-mbpp150-unseen-x7b", "verify-mbpp126-rest-x7b"]}.items():
        for s, name in (("direct-swapped", "reading"), ("diffref-v2", "reference")):
            fr = [i for i in load_items(results, runs, s, [0]) if i.correct and i.verdict is not True]
            hit = [i for i in fr if i.candidate_id.rsplit("#s", 1)[0] in bad.get(i.problem_id, ())]
            out[f"{who}, {name}"] = {"false rejects": len(fr), "on programs that differ": len(hit), "programs that differ": sum(len(bad[p]) for p in bad if p.split(":")[0] in {i.problem_id.split(":")[0] for i in fr})}
    return out


def score(results: str) -> dict:
    out, bad = {"corpora": {}}, defaultdict(set)
    for corpus, name in NAMES.items():
        rows, _ = load_corpus(results, corpus)
        recs = {run: [json.loads(x) for x in (Path(results) / f"gen-{run}" / "exec_records.contract.jsonl").open()] for run, c in RUNS.items() if c == corpus}
        a = audit(rows, recs); a["official solutions that differ from themselves"] = sorted(
            {json.loads(x)["problem_id"] for run in recs for x in (Path(results) / f"gen-{run}" / "artefact_checks.contract.jsonl").open() if json.loads(x)["canonical_accepted"] is False})
        out["corpora"][name] = a
        for p, c, _ in a["differ"]:
            bad[f"{corpus}:{p}"].add(c)
    out["groups"] = {}
    for g, cs in GROUPS.items():
        xs = [out["corpora"][NAMES[c]] for c in cs]; skip = {p for x in xs for p in x["official solutions that differ from themselves"]}
        d = [(p, c) for x in xs for p, c, _ in x["differ"] if p not in skip]
        out["groups"][g] = {"labelled correct": sum(x["labelled correct"] for x in xs), "differ": len(d), "problems": len({p for p, _ in d}), "left out": sorted(skip)}
    out["false rejects"] = false_rejects(results, bad)
    return out


def render(o: dict) -> str:
    L = ["# Programs labelled correct that differ from the official solution on a valid input", "",
         "Inputs: all that the verifiers' references came with. Valid: by the benchmark's own contract. A difference in time only is not counted.", "",
         "| Programs | Labelled correct | Differ on a valid input | Problems | Left out, because the official solution differs from itself |", "|---|---|---|---|---|"]
    for g, x in o["groups"].items():
        L.append(f"| {g} | {x['labelled correct']} | {x['differ']} ({100 * x['differ'] / x['labelled correct']:.1f}%) | {x['problems']} | {', '.join(x['left out']) or 'none'} |")
    L += ["", "## Shortest input for each problem", "", "| Problem | Programs | Input | Official answer | The program |", "|---|---|---|---|---|"]
    for name, x in o["corpora"].items():
        n = Counter(p for p, _, _ in x["differ"])
        for p, e in sorted(x["examples"].items(), key=lambda t: (t[0].split("/")[0], int(t[0].split("/")[1]))):
            esc = lambda s: s.replace("|", "\\|").replace("\n", " ")[:90]
            L.append(f"| {p} ({name}) | {n[p]} | `{esc(e['args'])}` | `{esc(e['expected'])}` | {e['how']} `{esc(e['got'])}` |")
    L += ["", "## Inputs outside the problem, by the benchmark's rule", "", "| Run | Inputs | Not valid |", "|---|---|---|"]
    for x in o["corpora"].values():
        L += [f"| {r} | {n['inputs']} | {100 * (1 - n['valid'] / n['inputs']):.1f}% |" for r, n in x["inputs"].items()]
    L += ["", "## False rejects that fall on these programs (seed 0)", "", "| Verifier | False rejects | On programs that differ | Such programs in all |", "|---|---|---|---|"]
    L += [f"| {k} | {v['false rejects']} | {v['on programs that differ']} | {v['programs that differ']} |" for k, v in o["false rejects"].items()]
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.label_audit")
    ap.add_argument("--results", default="results"); ap.add_argument("--out", default="reports/label-audit")
    a = ap.parse_args(argv); o = score(a.results); d = Path(a.out); d.mkdir(parents=True, exist_ok=True)
    (d / "label_audit.json").write_text(json.dumps(o, indent=2)); (d / "label_audit.md").write_text(render(o)); print(render(o))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
