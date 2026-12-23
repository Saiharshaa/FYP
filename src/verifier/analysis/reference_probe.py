"""Do references written from the problem text alone give the benchmark's answer on the tests that code failed? (exploratory)

    python -m verifier.analysis.reference_probe items --out results/refprobe        # Mac: which inputs, which references
    python -m verifier.analysis.reference_probe run --dir results/refprobe          # CI only: executes model-written code
    python -m verifier.analysis.reference_probe report --dir results/refprobe --out reports/reference-probe

If the text determines the expected output, independent references should usually produce it. If it does not, they should often
miss it, and may agree with each other on another answer.
The same run also executes every reviewed solution on all tests, since labelling stopped at the first failure. No rater is involved in this measurement; the first rater's labels are
used only to group the cases in the report. The benchmark's own checker decides equality, with a longer time limit.
"""
from __future__ import annotations

import argparse
import base64
import json
import pickle
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

from verifier.strategies.exec_based import extract_code, problem_imports

LIMIT_S, LONG_S, BUDGET_S = 10.0, 50.0, 240.0
REFS, FULL = "exec_records.refs.jsonl", "exec_records.full.jsonl"
CORPORA = {
    "heldout": {"dataset": "humaneval", "corpora": ["heldout-mac-q15b", "heldout-haiku-gen"],
                "refs": ["gen-heldout-claude", "gen-heldout-claude-sonnet", "gen-heldout-claude-haiku", "gen-heldout-mac-x7b"]},
    "mbpp100": {"dataset": "mbpp", "corpora": ["mbpp100-mac-q15b"], "refs": ["gen-mbpp100-claude", "gen-mbpp100-mac-x7b"]},
}


def items(results: str, out: str) -> None:
    """(1) Every distinct first failing test of the incorrect candidates, and every diffref-v2 reference for its problem.
    (2) Every distinct solution whose failure was reviewed, to be run on all tests."""
    from verifier.harness.runlog import RunLog
    cases, refs, sols = {}, defaultdict(list), {}

    def add_solutions(corpus, dataset, rows, all_failures):
        for r in rows:
            if not r["correct"] and (all_failures or r["base_status"] == "pass"):
                k = (dataset, r["problem_id"], r["solution"])
                sols.setdefault(k, {"dataset": dataset, "problem": r["problem_id"], "code": r["solution"], "candidates": []})
                sols[k]["candidates"].append([corpus, r["candidate_id"], r["failing_suite"], r["failing_index"]])

    def rows_of(corpus):
        return [json.loads(line) for line in Path(results, corpus, "corpus.jsonl").open()]
    for s in CORPORA.values():
        need = set()
        for c in s["corpora"]:
            rows = rows_of(c)
            add_solutions(c, s["dataset"], rows, c == "heldout-haiku-gen")
            for r in rows:
                if not r["correct"] and r["failing_index"] is not None:
                    k = f"{r['problem_id']} {r['failing_suite']}#{r['failing_index']}"
                    cases[k] = {"dataset": s["dataset"], "problem": r["problem_id"], "suite": r["failing_suite"], "index": r["failing_index"]}
                    need.add(r["problem_id"])
        for g in s["refs"]:
            for rec in RunLog(g, results).records():
                if rec.strategy == "diffref-v2" and rec.problem_id in need:
                    refs[rec.problem_id].append({"model": rec.model, "seed": rec.seed, "code": extract_code(rec.response)})
    for c, d in (("pilot-mac-q15b", "humaneval"), ("mbpp150-unseen-q15b", "mbpp")):
        add_solutions(c, d, rows_of(c), False)
    o = Path(out); o.mkdir(parents=True, exist_ok=True)
    (o / "items.json").write_text(json.dumps({"cases": cases, "refs": refs, "solutions": list(sols.values())}))
    print(f"{len(cases)} cases, {len(refs)} problems, {sum(map(len, refs.values()))} references; "
          f"{len(sols)} distinct solutions of {sum(len(x['candidates']) for x in sols.values())} candidates")


_SHOW = """import base64, pickle, signal, sys
{imports}
{code}
_a = pickle.loads(base64.b64decode({data!r}))
signal.alarm({limit})
try:
    _r = repr(reference(*_a))
except BaseException as e:
    _r = "raised " + type(e).__name__
print({mark!r} + _r[:2000])
"""


def _load(folder: str):
    from verifier.corpus.labelling import load_expected, load_problems
    P = {n: load_problems([], n) for n in ("humaneval", "mbpp")}
    return json.loads(Path(folder, "items.json").read_text()), P, {n: load_expected(P[n], n) for n in P}


def _probe_case(key, c, p, inp, want, refs) -> list[dict]:
    from evalplus.eval import PASS, untrusted_check
    from verifier.sandbox import load_config, make_sandbox
    box, imports, out = make_sandbox(load_config()["sandbox"]), problem_imports(p["prompt"]), []
    for r in refs:
        code, t0 = f"{imports}\n{r['code']}\n{p['entry_point']} = reference\n", time.monotonic()
        stat, _ = untrusted_check(c["dataset"], code, [inp], p["entry_point"], [want], p["atol"], [0.1], fast_check=True, min_time_limit=LIMIT_S)
        row = {"case": key, "model": r["model"], "seed": r["seed"], "match": stat == PASS}
        if stat != PASS and time.monotonic() - t0 >= LIMIT_S:
            row["output"] = None  # out of time
        elif stat != PASS:
            data = base64.b64encode(pickle.dumps(inp)).decode()
            res = box.run(_SHOW.format(imports=imports, code=r["code"], data=data, limit=int(LIMIT_S), mark="@@out@@"), LIMIT_S + 10, 4096)
            s = res["stdout"].rsplit("@@out@@", 1)
            row["output"] = s[1].strip() if len(s) == 2 else None  # None: unusable reference
        out.append(row)
    return out


def _all_tests(x, p, e) -> dict:
    """Every failing test of one solution (the labelling run stopped at the first), then the first ones again with LONG_S."""
    from evalplus.eval import PASS, untrusted_check
    tests = [("base", i) for i in range(len(p["base_input"]))] + [("plus", i) for i in range(len(p["plus_input"]))]
    inp = [p[f"{s}_input"][i] for s, i in tests]
    want, ref_t = [e[s][i] for s, i in tests], [e[f"{s}_time"][i] for s, i in tests]
    check = lambda i, j, floor: untrusted_check(x["dataset"], x["code"], inp[i:j], p["entry_point"], want[i:j], p["atol"], ref_t[i:j],
                                                fast_check=False, min_time_limit=floor)
    fails, i, t0 = [], 0, time.monotonic()
    while i < len(tests) and time.monotonic() - t0 < BUDGET_S:
        _, det = check(i, len(tests), 2.0)
        det = list(det)
        fails += [i + k for k, ok in enumerate(det) if not ok]
        i += len(det)
        if i < len(tests):  # the worker was stopped inside this test
            fails.append(i); i += 1
    again = {}
    for k in fails[:5]:
        stat, _ = check(k, k + 1, LONG_S)
        again["#".join(map(str, tests[k]))] = stat == PASS
    return {"problem": x["problem"], "candidates": x["candidates"], "tests": len(tests), "tests_run": i,
            "failing": ["#".join(map(str, tests[k])) for k in fails], "passes_with_more_time": again}


def run(folder: str, workers: int = 3) -> None:
    from concurrent.futures import ProcessPoolExecutor, as_completed
    from verifier.corpus.labelling import require_posix
    require_posix()
    d, P, E = _load(folder)
    with ProcessPoolExecutor(workers) as ex:
        jobs = {}
        for key, c in d["cases"].items():
            p, e = P[c["dataset"]][c["problem"]], E[c["dataset"]][c["problem"]]
            jobs[ex.submit(_probe_case, key, c, p, p[f"{c['suite']}_input"][c["index"]], e[c["suite"]][c["index"]], d["refs"][c["problem"]])] = REFS
        for x in d["solutions"]:
            jobs[ex.submit(_all_tests, x, P[x["dataset"]][x["problem"]], E[x["dataset"]][x["problem"]])] = FULL
        for j in as_completed(jobs):
            r = j.result()
            with Path(folder, jobs[j]).open("a") as f:
                f.writelines(json.dumps(row) + "\n" for row in (r if isinstance(r, list) else [r]))


def launch(folder: str) -> int:
    """Used by exec-verify.yml (`execute --probe`): cache the datasets, then run everything without a network."""
    _load(folder)
    return subprocess.run(["unshare", "--net", "--map-root-user", sys.executable, "-m", "verifier.analysis.reference_probe", "run",
                           "--dir", folder]).returncode


def _first_labels() -> dict:
    """"Mbpp/3 plus#4" -> first rater's label, for every reviewed failure."""
    main, new = (json.loads(Path("reports", f).read_text()) for f in ("subtle-review/labels.json", "mbpp150-unseen/labels.json"))
    out = {k: v["label"] for k, v in main["haiku_labels"].items()}
    for lab in (main["labels"], new["labels"]):
        for k, v in lab.items():
            pid, i = k.split("#")
            out[f"{pid} plus#{i}"] = v["label"]
    return out


def full_report(folder: str, label: dict) -> dict:
    """What the first failing test hid. Slow: does the solution pass its failing tests with LONG_S? Contested: which other tests
    does it fail, that nobody has judged yet or that were already judged genuine?"""
    slow, contested, partial = [], [], 0
    for line in Path(folder, FULL).open():
        r = json.loads(line)
        first = {f"{r['problem']} {suite}#{i}" for _, _, suite, i in r["candidates"]}
        labs = {label[k] for k in first if k in label}
        partial += r["tests_run"] < r["tests"]
        n, more = len(r["candidates"]), r["passes_with_more_time"]
        if "slow" in labs:
            slow.append({"problem": r["problem"], "candidates": n, "failing": len(r["failing"]), "rerun": len(more), "pass_with_more_time": sum(more.values())})
        if "contested" in labs:
            other = [t for t in r["failing"] if label.get(f"{r['problem']} {t}") != "contested"]
            contested.append({"problem": r["problem"], "candidates": n, "first": sorted(first), "failing": len(r["failing"]), "not_contested": other[:40],
                              "known_genuine": [t for t in other if label.get(f"{r['problem']} {t}") == "genuine"]})
    return {"solutions_not_run_on_all_tests": partial, "slow": slow, "contested": contested}


def report(folder: str, out: str) -> dict:
    L = json.loads(Path("reports/subtle-review/labels.json").read_text())
    by_case = defaultdict(list)
    for line in Path(folder, REFS).open():
        r = json.loads(line)
        by_case[r["case"]].append(r)
    label = {}
    for k in by_case:
        pid, t = k.split(" ")
        if k in L["haiku_labels"]:
            label[k] = L["haiku_labels"][k]["label"]
        if t.startswith("plus#") and f"{pid}#{t[5:]}" in L["labels"]:
            label[k] = L["labels"][f"{pid}#{t[5:]}"]["label"]
        label.setdefault(k, "original test (not reviewed)")
    usable = lambda r: r["match"] or (r["output"] is not None and not r["output"].startswith("raised "))
    fam = {"frontier": lambda m: m.startswith("claude"), "7B": lambda m: m.startswith("qwen")}
    rep = {"limit_s": LIMIT_S, "cases": {}, "by_label": {}}
    for k, rs in sorted(by_case.items()):
        e = {"label": label[k]}
        for f, is_f in fam.items():
            xs = [r for r in rs if is_f(r["model"])]
            us = [r for r in xs if usable(r)]
            wrong = Counter(r["output"] for r in us if not r["match"])
            e[f] = {"references": len(xs), "usable": len(us), "match": sum(r["match"] for r in us),
                    "most_common_other": wrong.most_common(1)[0][1] if wrong else 0}
        rep["cases"][k] = e
    for f in fam:
        t = defaultdict(list)
        for k, e in rep["cases"].items():
            if e[f]["usable"]:
                t[e["label"]].append((k.split(" ")[0], e[f]))
        rep["by_label"][f] = {}
        for lab, xs in sorted(t.items()):
            share = [x["match"] / x["usable"] for _, x in xs]
            rep["by_label"][f][lab] = {
                "cases": len(xs), "problems": len({p for p, _ in xs}), "mean_share_matching": sum(share) / len(share),
                "cases_majority_match": sum(s > .5 for s in share), "cases_none_match": sum(s == 0 for s in share),
                "cases_majority_agree_on_another_answer": sum(x["most_common_other"] > x["usable"] / 2 for _, x in xs)}
    if Path(folder, FULL).exists():
        rep["all_tests"] = full_report(folder, _first_labels())
    o = Path(out); o.mkdir(parents=True, exist_ok=True)
    (o / "reference_probe.json").write_text(json.dumps(rep, indent=1))
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.reference_probe")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("items"); a.add_argument("--results", default="results"); a.add_argument("--out", default="results/refprobe")
    b = sub.add_parser("run"); b.add_argument("--dir", default="results/refprobe")
    c = sub.add_parser("report"); c.add_argument("--dir", default="results/refprobe"); c.add_argument("--out", default="reports/reference-probe")
    x = ap.parse_args(argv)
    if x.cmd == "items":
        items(x.results, x.out)
    elif x.cmd == "run":
        run(x.dir)
    else:
        r = report(x.dir, x.out)
        print(json.dumps(r["by_label"], indent=1))


if __name__ == "__main__":
    main()
