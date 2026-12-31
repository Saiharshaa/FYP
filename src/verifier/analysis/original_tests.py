"""The benchmarks' original test code as a second check of the labels.

EvalPlus keeps its test inputs in JSON files, and JSON has no tuples and allows only text as the key of a dictionary. A candidate's
label can therefore differ from what the original test code says. `prepare` writes that code as one set of "self-tests" per
problem, so that the ordinary sandbox job runs it on every candidate; `score` compares the outcome with the label.

    python -m verifier.analysis.original_tests prepare               -> results/gen-orig-<corpus>/
    scripts/chains/original_chain.sh push | fetch                    CI only, no model calls
    python -m verifier.analysis.original_tests score --out reports/original-tests

The original tests are only the benchmark's base tests, so they can show that a "correct" label is wrong, not that it is right.
"""
from __future__ import annotations

import argparse
import ast
import json
from collections import Counter, defaultdict
from dataclasses import asdict, replace
from pathlib import Path

from verifier.analysis.compare import load_items, paired
from verifier.harness.exec_verify import ARTEFACT
from verifier.harness.runlog import LogRecord, _now
from verifier.harness.verify import load_corpus

CORPORA = {"pilot-mac-q15b": "HumanEval+ pilot", "heldout-mac-q15b": "HumanEval+ held-out", "mbpp100-mac-q15b": "MBPP+ sample",
           "mbpp150-unseen-q15b": "MBPP+ unused (150)", "mbpp126-rest-q15b": "MBPP+ unused (126)",
           "heldout-haiku-gen": "Code by Claude Haiku, held-out"}
MBPP_CONFIG = "configs/mbpp_local.toml"
# comparisons that are recomputed with the wrong "correct" labels turned into "incorrect"
CHECKS = {"H1 7B, held-out, reference - reading, seed 0": (["verify-heldout-mac-x7b"], "diffref-v2", "direct-swapped", [0]),
          "7B, all of HumanEval+, reference - reading, three seeds": (["verify-pilot-mac-x7b", "verify-heldout-mac-x7b"], "diffref-v2", "direct-swapped", [0, 1, 2]),
          "F1 Opus, held-out, reference - reading, seed 0": (["verify-heldout-claude"], "diffref-v2", "direct-swapped", [0]),
          "M3 14B, held-out, reference - reading, seed 0": (["verify-heldout-mac-x14b"], "diffref-v2", "direct-swapped", [0])}


def original_tests(problem: dict) -> str:
    """The benchmark's own tests as top-level asserts on the entry point (HumanEval: the body of `check`; MBPP: the assertions)."""
    entry = problem["entry_point"]
    if "test" not in problem:
        code = problem["assertion"].strip() + "\n"
        return code if "math." not in code or "import math" in code else "import math\n" + code  # some tests rely on the program's own import

    class Rename(ast.NodeTransformer):
        def visit_Name(self, node):
            return ast.copy_location(ast.Name(entry, node.ctx), node) if node.id == "candidate" else node

    check = next(n for n in ast.parse(problem["test"]).body if isinstance(n, ast.FunctionDef) and n.name == "check")
    # helper functions of the problem statement, which some tests call (38: encode_cyclic, 50: encode_shift)
    out = [ast.unparse(n) for n in ast.parse(problem.get("prompt", "")).body if isinstance(n, ast.FunctionDef) and n.name != entry]
    for i, n in enumerate(check.body):
        n = ast.fix_missing_locations(Rename().visit(n))
        if isinstance(n, ast.For):  # a loop of asserts is one test; as a plain statement its failures would be ignored
            n = ast.fix_missing_locations(ast.FunctionDef(f"test_loop_{i}", ast.arguments([], [], None, [], [], None, []), [n], [], None, None, []))
        out.append(ast.unparse(n))
    return "\n".join(out) + "\n"


def prepare(results: str, corpora=CORPORA) -> dict:
    from verifier.corpus.labelling import load_problems  # dataset only

    made = {}
    for corpus in corpora:
        rows, meta = load_corpus(results, corpus)
        pids = sorted({r["problem_id"] for r in rows}, key=lambda p: int(p.split("/")[1]))
        ds = "mbpp" if pids[0].startswith("Mbpp") else "humaneval"
        P, run = load_problems([], ds), f"gen-orig-{corpus}"
        d = Path(results) / run; d.mkdir(exist_ok=True)
        with open(d / "log.jsonl", "w") as f:
            for p in pids:
                f.write(json.dumps(asdict(LogRecord(run_id=run, problem_id=p, candidate_id=ARTEFACT, strategy="selftest", seed=0,
                                                    prompt="[the benchmark's original tests]", response=f"```python\n{original_tests(P[p])}```",
                                                    verdict=None, input_tokens=0, output_tokens=0, latency_s=0.0, timestamp=_now(),
                                                    model="benchmark-original-tests", temperature=0.0, max_tokens=0, finish_reason="stop"))) + "\n")
        (d / "verify_meta.json").write_text(json.dumps({"run_id": run, "corpus_run": corpus, "generator_models": meta.get("generator_models", []),
                                                        "verifier_model": "benchmark-original-tests",
                                                        "strategies": {"selftest": {"seeds": [0], "note": "the benchmark's original tests"}}}, indent=2))
        (d / "exec_args.txt").write_text("--strategies selftest-v2\n")  # self-tests are stored as "selftest" and run by the second harness
        (d / "verifier_config.txt").write_text((MBPP_CONFIG if ds == "mbpp" else "configs/pilot_local.toml") + "\n")
        made[run] = len(pids)
    return made


def outcome(record: dict) -> dict:
    """{"passed": bool | None, "outcomes": [...]} of one execution record."""
    lines = record["response"].split("\n", 1); det = json.loads(lines[1]) if len(lines) > 1 else {}
    return {"passed": record["verdict"], "outcomes": (det.get("result") or {}).get("outcomes", []), "status": (det.get("result") or {}).get("status")}


def plain(x):
    """A value without what JSON changes: tuples as lists, keys as text."""
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    return sorted(map(str, x)) if isinstance(x, (set, frozenset)) else x


def original_inputs(problem: dict) -> list:
    """The arguments of the original tests, as far as they are plain values."""
    names, out = {"candidate", problem["entry_point"]}, []
    for c in ast.walk(ast.parse(problem.get("test") or problem.get("assertion") or "")):
        if isinstance(c, ast.Call) and getattr(c.func, "id", None) in names:
            try:
                out.append([ast.literal_eval(a) for a in c.args])
            except (ValueError, TypeError, SyntaxError):
                pass
    return out


def cause(problem: dict, outcomes) -> str:
    """Why can a program pass the stored tests and fail the original ones? A fixed rule, no judgement of single programs."""
    from evalplus.eval._special_oracle import MBPP_OUTPUT_SET_EQ_TASKS
    orig, stored = original_inputs(problem), [list(a) for a in problem["base_input"]]
    if any(plain(a) not in [plain(b) for b in stored] for a in orig):
        return "EvalPlus changed the input"
    if problem["entry_point"] in MBPP_OUTPUT_SET_EQ_TASKS and "error" not in outcomes:
        return "EvalPlus ignores the order"
    if any(repr(a) not in [repr(b) for b in stored] for a in orig):
        return "file format"
    return "other"


def compare_labels(rows: list[dict], got: dict) -> dict:
    """rows: corpus rows; got: {(problem, candidate): outcome}. Counts, and every candidate whose two results contradict each other."""
    n, wrong_correct, base_differs = Counter(), [], []
    for r in rows:
        o = got[(r["problem_id"], r["candidate_id"])]; n["candidates"] += 1
        n["labelled correct" if r["correct"] else "labelled incorrect"] += 1
        if o["passed"] is None:
            n["tests not usable"] += 1; continue
        if r["correct"] and not o["passed"]:
            wrong_correct.append([r["problem_id"], r["candidate_id"], dict(Counter(o["outcomes"])) or o["status"]])
        if (r["base_status"] == "pass") != o["passed"]:
            base_differs.append([r["problem_id"], r["candidate_id"], r["base_status"], r.get("failure_category"), dict(Counter(o["outcomes"])) or o["status"]])
    return {"counts": dict(n), "labelled_correct_but_fails": wrong_correct, "base_result_differs": base_differs}


def score(results: str) -> dict:
    from verifier.corpus.labelling import load_problems  # dataset only

    out, bad = {"corpora": {}, "comparisons": {}}, defaultdict(set)
    P = {**load_problems([], "humaneval"), **load_problems([], "mbpp")}
    for corpus, name in CORPORA.items():
        rows, _ = load_corpus(results, corpus); d = Path(results) / f"gen-orig-{corpus}"
        got = {(r["problem_id"], r["candidate_id"]): outcome(r) for r in map(json.loads, (d / "exec_records.jsonl").open())}
        off = [json.loads(l) for l in (d / "artefact_checks.jsonl").open()]
        x = compare_labels(rows, got); x["official solutions that fail"] = [r["problem_id"] for r in off if r["canonical_accepted"] is not True]
        x["official solutions"] = len(off); out["corpora"][name] = x
        for row in x["labelled_correct_but_fails"]:
            row.append(cause(P[row[0]], row[2]))
            if row[3] == "file format":  # the other causes are deliberate repairs by EvalPlus
                bad[f"{corpus}:{row[0]}"].add(row[1])
    for name, (runs, a, b, seeds) in CHECKS.items():
        A, B = load_items(results, runs, a, seeds), load_items(results, runs, b, seeds)
        flip = lambda items: [replace(i, correct=False) if i.candidate_id.rsplit("#s", 1)[0] in bad[i.problem_id] else i for i in items]
        row = {}
        for key, (X, Y) in {"labels as used": (A, B), "corrected labels": (flip(A), flip(B))}.items():
            d = paired(X, Y); row[key] = {m: {"a": d[m]["a"], "b": d[m]["b"], "diff": d[m]["diff"], "ci": list(d[m]["diff_ci95"])} for m in ("mcc", "far", "frr")}
        out["comparisons"][name] = row
    return out


def render(o: dict) -> str:
    L = ["# The benchmarks' original tests against the labels", "", "Base tests in their original form, run on every candidate in the sandbox (no model calls).", "",
         "| Corpus | Candidates | Labelled correct | of these, fail an original test | Base result differs from the stored tests | Official solutions that fail |", "|---|---|---|---|---|---|"]
    for name, x in o["corpora"].items():
        c = x["counts"]; L.append(f"| {name} | {c['candidates']} | {c.get('labelled correct', 0)} | {len(x['labelled_correct_but_fails'])} | {len(x['base_result_differs'])} | {len(x['official solutions that fail'])} of {x['official solutions']} |")
    L += ["", "## Labelled correct, but fails an original test", ""]
    for name, x in o["corpora"].items():
        g = defaultdict(list)
        for p, c, r, why in x["labelled_correct_but_fails"]:
            g[(why, p)].append(c)
        L += [f"- {name}: {p} ({why}): {len(cs)} programs, {', '.join(cs)}" for (why, p), cs in sorted(g.items())]
    L += ["", "## Base result differs in any direction", ""]
    for name, x in o["corpora"].items():
        L += [f"- {name}: {p} {c}, stored tests {b} ({f}), original tests {r}" for p, c, b, f, r in x["base_result_differs"]]
    n = sum(r[3] == "file format" for x in o["corpora"].values() for r in x["labelled_correct_but_fails"])
    L += ["", f"## Comparisons with the {n} labels corrected that are wrong because of the file format", "", "| Comparison | Labels | MCC | Difference | FAR | FRR |", "|---|---|---|---|---|---|"]
    for name, row in o["comparisons"].items():
        for k, d in row.items():
            m = d["mcc"]; L.append(f"| {name} | {k} | {m['a']:.3f} against {m['b']:.3f} | {m['diff']:+.3f} [{m['ci'][0]:.3f}, {m['ci'][1]:.3f}] | {100*d['far']['a']:.1f}% against {100*d['far']['b']:.1f}% | {100*d['frr']['a']:.1f}% against {100*d['frr']['b']:.1f}% |")
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.original_tests")
    ap.add_argument("cmd", choices=["prepare", "score"]); ap.add_argument("--results", default="results"); ap.add_argument("--out", default="reports/original-tests")
    a = ap.parse_args(argv)
    if a.cmd == "prepare":
        print(json.dumps(prepare(a.results), indent=1)); return 0
    o = score(a.results); d = Path(a.out); d.mkdir(parents=True, exist_ok=True)
    (d / "original_tests.json").write_text(json.dumps(o, indent=2)); (d / "original_tests.md").write_text(render(o)); print(render(o))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
