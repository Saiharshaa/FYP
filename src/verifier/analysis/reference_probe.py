"""Do references written from the problem text alone give the benchmark's answer on the tests that code failed? (exploratory)

    python -m verifier.analysis.reference_probe items --out results/refprobe        # Mac: which inputs, which references
    python -m verifier.analysis.reference_probe run --dir results/refprobe          # CI only: executes model-written code
    python -m verifier.analysis.reference_probe report --dir results/refprobe --out reports/reference-probe

If the text determines the expected output, independent references should usually produce it. If it does not, they should often
miss it, and may agree with each other on another answer. No rater is involved in this measurement; the first rater's labels are
used only to group the cases in the report. The benchmark's own checker decides equality, with a longer time limit.
"""
from __future__ import annotations

import argparse
import base64
import json
import pickle
import time
from collections import Counter, defaultdict
from pathlib import Path

from verifier.strategies.exec_based import extract_code, problem_imports

LIMIT_S = 10.0
CORPORA = {
    "heldout": {"dataset": "humaneval", "corpora": ["heldout-mac-q15b", "heldout-haiku-gen"],
                "refs": ["gen-heldout-claude", "gen-heldout-claude-sonnet", "gen-heldout-claude-haiku", "gen-heldout-mac-x7b"]},
    "mbpp100": {"dataset": "mbpp", "corpora": ["mbpp100-mac-q15b"], "refs": ["gen-mbpp100-claude", "gen-mbpp100-mac-x7b"]},
}


def items(results: str, out: str) -> None:
    """Every distinct first failing test of the incorrect candidates, and every diffref-v2 reference for its problem."""
    from verifier.harness.runlog import RunLog
    cases, refs = {}, defaultdict(list)
    for s in CORPORA.values():
        need = set()
        for c in s["corpora"]:
            for line in Path(results, c, "corpus.jsonl").open():
                r = json.loads(line)
                if not r["correct"] and r["failing_index"] is not None:
                    k = f"{r['problem_id']} {r['failing_suite']}#{r['failing_index']}"
                    cases[k] = {"dataset": s["dataset"], "problem": r["problem_id"], "suite": r["failing_suite"], "index": r["failing_index"]}
                    need.add(r["problem_id"])
        for g in s["refs"]:
            for rec in RunLog(g, results).records():
                if rec.strategy == "diffref-v2" and rec.problem_id in need:
                    refs[rec.problem_id].append({"model": rec.model, "seed": rec.seed, "code": extract_code(rec.response)})
    o = Path(out); o.mkdir(parents=True, exist_ok=True)
    (o / "items.json").write_text(json.dumps({"cases": cases, "refs": refs}))
    print(f"{len(cases)} cases, {len(refs)} problems, {sum(map(len, refs.values()))} references")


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


def run(folder: str) -> None:
    from evalplus.eval import PASS, untrusted_check
    from verifier.corpus.labelling import load_expected, load_problems, require_posix
    from verifier.sandbox import load_config, make_sandbox
    require_posix()
    box = make_sandbox(load_config()["sandbox"])
    d = json.loads(Path(folder, "items.json").read_text())
    P = {n: load_problems([], n) for n in ("humaneval", "mbpp")}
    E = {n: load_expected(P[n], n) for n in P}
    with Path(folder, "probe.jsonl").open("w") as f:
        for key, c in d["cases"].items():
            p, exp = P[c["dataset"]][c["problem"]], E[c["dataset"]][c["problem"]]
            inp, want = p[f"{c['suite']}_input"][c["index"]], exp[c["suite"]][c["index"]]
            for r in d["refs"][c["problem"]]:
                imports = problem_imports(p["prompt"])
                code = f"{imports}\n{r['code']}\n{p['entry_point']} = reference\n"
                t0 = time.monotonic()
                stat, _ = untrusted_check(c["dataset"], code, [inp], p["entry_point"], [want], p["atol"], [LIMIT_S / 4],
                                          fast_check=True, min_time_limit=LIMIT_S)
                row = {"case": key, "model": r["model"], "seed": r["seed"], "match": stat == PASS}
                if stat != PASS and time.monotonic() - t0 >= LIMIT_S:
                    row["output"] = None  # out of time
                elif stat != PASS:
                    data = base64.b64encode(pickle.dumps(inp)).decode()
                    res = box.run(_SHOW.format(imports=imports, code=r["code"], data=data, limit=int(LIMIT_S), mark="@@out@@"), LIMIT_S + 10, 4096)
                    s = res["stdout"].rsplit("@@out@@", 1)
                    row["output"] = s[1].strip() if len(s) == 2 else None  # None: unusable reference
                f.write(json.dumps(row) + "\n")
                f.flush()


def report(folder: str, out: str) -> dict:
    L = json.loads(Path("reports/subtle-review/labels.json").read_text())
    by_case = defaultdict(list)
    for line in Path(folder, "probe.jsonl").open():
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
