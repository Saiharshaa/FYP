"""Blind second rating of the failure labels, and what the main numbers do under each rater (exploratory).

    python -m verifier.analysis.second_rater packet --out DIR            # DIR/packet.md for raters, DIR/key.json
    python -m verifier.analysis.second_rater agree --key DIR/key.json --rater NAME=FILE [...] --out reports/label-agreement

The packet holds every reviewed group (one candidate per problem and first failing test) plus CONTROLS obvious failures of
the 1.5B's code from other problems, shuffled. It shows the problem text, the failing input, the benchmark's expected output
and the code. It does not show the first rater's labels, any verdict, the generator, or which cases are controls.
No model-written code is run: expected outputs come from the benchmark's own solutions.
"""
from __future__ import annotations

import argparse
import ast
import copy
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

CONTROLS, SEED = 30, 20261222
LABELS = ("genuine", "slow", "contested")
SMALL = [("pilot-mac-q15b", "humaneval"), ("heldout-mac-q15b", "humaneval"), ("mbpp100-mac-q15b", "mbpp")]
NEW = [("mbpp150-unseen-q15b", "mbpp", "reports/mbpp150-unseen/labels.json")]


def _body(code: str) -> str:
    try:
        t = ast.parse(code)
        for n in ast.walk(t):
            if isinstance(n, ast.FunctionDef) and ast.get_docstring(n):
                n.body = n.body[1:] or [ast.Pass()]
        return ast.unparse(t)
    except SyntaxError:
        return code


def _short(x, n=300) -> str:
    s = repr(x)
    return s if len(s) <= n else s[:n] + f"... ({len(s)} characters)"


def groups(results: str, only: tuple[str, str, str] | None = None, controls: int = CONTROLS) -> list[dict]:
    """One entry per reviewed group, then the controls. `only` = (corpus, dataset, label file) restricts it to one new corpus."""
    first = json.loads(Path("reports/subtle-review/labels.json").read_text())
    out, obvious = [], defaultdict(list)

    def rows(corpus):
        return [json.loads(l) for l in Path(results, corpus, "corpus.jsonl").open()]

    def add(rs, dataset, group, label):
        rep = min(rs, key=lambda r: (len(_body(r["solution"])), r["candidate_id"]))
        out.append({"group": group, "dataset": dataset, "problem": rep["problem_id"], "suite": rep["failing_suite"],
                    "index": rep["failing_index"], "timeout": rep["failure_category"] == "timeout",
                    "code": _body(rep["solution"]), "candidates": len(rs), "rater1": label})

    sources = [(c, d, first["labels"]) for c, d in SMALL]
    sources += [(c, d, json.loads(Path(f).read_text())["labels"]) for c, d, f in NEW]
    if only:
        sources = [(only[0], only[1], json.loads(Path(only[2]).read_text())["labels"])]
    for corpus, dataset, labels in sources:
        g = defaultdict(list)
        for r in rows(corpus):
            if not r["correct"]:
                if r["base_status"] == "pass":
                    g[f"{r['problem_id']}#{r['failing_index']}"].append(r)
                elif r["failing_index"] is not None:
                    obvious[(dataset, r["problem_id"])].append(r)
        for k, rs in sorted(g.items()):
            add(rs, dataset, corpus, labels[k]["label"])
    g = defaultdict(list)
    for r in [] if only else rows("heldout-haiku-gen"):
        if not r["correct"]:
            g[f"{r['problem_id']} {r['failing_suite']}#{r['failing_index']}"].append(r)
    for k, rs in sorted(g.items()):
        add(rs, "humaneval", "heldout-haiku-gen", first["haiku_labels"][k]["label"])
    used = {x["problem"] for x in out}
    pool = sorted(k for k in obvious if k[1] not in used)
    rng = random.Random(SEED)
    for k in rng.sample(pool, controls):
        add([rng.choice(sorted(obvious[k], key=lambda r: r["candidate_id"]))], k[0], "control", None)
    rng.shuffle(out)
    return out


def packet(results: str, out: str, only=None, controls: int = CONTROLS) -> None:
    from verifier.corpus.labelling import load_problems
    sys.setrecursionlimit(5000)
    probs = {d: load_problems([], d) for d in ("humaneval", "mbpp")}
    cases, md = groups(results, only, controls), []
    for i, c in enumerate(cases, 1):
        c["case"] = f"c{i:03d}"
        p = probs[c["dataset"]][c["problem"]]
        inp = p[f"{c['suite']}_input"][c["index"]]
        ns: dict = {}
        try:
            exec(p["prompt"] + p["canonical_solution"], ns)  # the benchmark's own solution, not model code
            exp = _short(ns[p["entry_point"]](*copy.deepcopy(inp)))
        except Exception as e:  # noqa: BLE001
            exp = f"(the benchmark's solution raised {type(e).__name__})"
        md += [f"## {c['case']}", "", "Problem text:", "```", p["prompt"].strip(), "```",
               f"Failing input: `{', '.join(_short(a) for a in inp)}`", "", f"Benchmark expects: `{exp}`", "",
               "What happened: " + ("the code ran out of time on this input" if c["timeout"] else "the code gave another result or crashed"),
               "", "Code:", "```python", c.pop("code")[:1500], "```", ""]
    o = Path(out); o.mkdir(parents=True, exist_ok=True)
    (o / "packet.md").write_text("\n".join(md))
    (o / "key.json").write_text(json.dumps(cases, indent=1))
    print(f"{len(cases)} cases: {dict(Counter(c['group'] for c in cases))}")


def kappa(a: list[str], b: list[str]) -> float:
    n, ca, cb = len(a), Counter(a), Counter(b)
    po, pe = sum(x == y for x, y in zip(a, b)) / n, sum(ca[k] * cb[k] for k in ca) / n**2
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def agree(key: str, raters: dict[str, str], out: str, results: str) -> dict:
    from verifier.analysis import label_sensitivity as ls
    cases = json.loads(Path(key).read_text())
    lab = {"rater1": {c["case"]: (c["rater1"], "clear") for c in cases if c["rater1"]}}
    for name, f in raters.items():
        got = {x["case"]: (x["label"], x["confidence"]) for x in json.loads(Path(f).read_text())}
        bad = [k for k, v in got.items() if v[0] not in LABELS or v[1] not in ("clear", "doubtful")]
        if bad or set(got) != {c["case"] for c in cases}:
            raise ValueError(f"{name}: invalid or missing cases {bad[:5]}")
        lab[name] = got
    reviewed = [c for c in cases if c["rater1"]]
    ids, names = [c["case"] for c in reviewed], list(lab)
    rep = {"cases": len(cases), "reviewed": len(ids), "pairs": {}, "contested_share": {}, "controls": {}, "main_results": {}}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            x, y = [lab[a][k][0] for k in ids], [lab[b][k][0] for k in ids]
            two = lambda v: ["contested" if t == "contested" else "other" for t in v]
            rep["pairs"][f"{a} / {b}"] = {"agreement": sum(p == q for p, q in zip(x, y)) / len(ids), "kappa": kappa(x, y),
                                          "agreement_contested_or_not": sum(p == q for p, q in zip(two(x), two(y))) / len(ids),
                                          "kappa_contested_or_not": kappa(two(x), two(y))}
    con = {n: {k for k in ids if lab[n][k][0] == "contested"} for n in names}
    votes = Counter(k for s in con.values() for k in s)
    rules = {**con, "majority": {k for k, v in votes.items() if v > len(names) / 2}, "unanimous": {k for k, v in votes.items() if v == len(names)},
             "any": set(votes)}
    for n in names[1:]:
        rules[f"{n}, clear only"] = {k for k in con[n] if lab[n][k][1] == "clear"}
    sets = {"HumanEval+ subtle (1.5B)": ("pilot-mac-q15b", "heldout-mac-q15b"), "MBPP+ subtle (1.5B), 100 problems": ("mbpp100-mac-q15b",),
            "MBPP+ subtle (1.5B), 150 unseen": ("mbpp150-unseen-q15b",), "HumanEval+ failures of Claude Haiku": ("heldout-haiku-gen",)}
    for r, s in rules.items():
        rep["contested_share"][r] = {}
        for t, gs in sets.items():
            cs = [c for c in reviewed if c["group"] in gs]
            n = sum(c["candidates"] for c in cs)
            rep["contested_share"][r][t] = [sum(c["candidates"] for c in cs if c["case"] in s), n, sum(c["case"] in s for c in cs), len(cs)]
    for n in names[1:]:
        cs = [c for c in cases if c["group"] == "control"]
        rep["controls"][n] = dict(Counter(lab[n][c["case"]][0] for c in cs))
    # Main results with contested candidates dropped under each rule (existing runs only).
    base = json.loads(Path("reports/subtle-review/labels.json").read_text())
    for r, s in rules.items():
        L = copy.deepcopy(base)
        for c in reviewed:
            if c["group"] in ("mbpp150-unseen-q15b",):
                continue
            hk = c["group"] == "heldout-haiku-gen"
            d = L["haiku_labels"] if hk else L["labels"]
            k = f"{c['problem']} {c['suite']}#{c['index']}" if hk else f"{c['problem']}#{c['index']}"
            d[k]["label"] = "contested" if c["case"] in s else "genuine"
        rep["main_results"][r] = {}
        for name, (ra, sa, rb, sb, seeds) in ls.TESTS.items():
            A, B = ls.load(results, ra, sa, seeds, L), ls.load(results, rb, sb, seeds, L)
            x = ls.compare(A, B, ("contested",))
            y = {"mcc_diff": x["mcc_diff"], "mcc_ci": x["mcc_ci"], "far_reference": x["a"]["far"], "far_reading": x["b"]["far"]}
            acc = [v for v in B.values() if v[0] != "correct" and v[1]]
            y["reading_accepts"], y["reading_accepts_contested"] = len(acc), sum(v[0] == "contested" for v in acc)
            rep["main_results"][r][name] = y
    o = Path(out); o.mkdir(parents=True, exist_ok=True)
    (o / "agreement.json").write_text(json.dumps(rep, indent=1))
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.second_rater")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("packet"); p.add_argument("--out", required=True); p.add_argument("--results", default="results")
    p.add_argument("--only", nargs=3, metavar=("CORPUS", "DATASET", "LABELS")); p.add_argument("--controls", type=int, default=CONTROLS)
    g = sub.add_parser("agree"); g.add_argument("--key", required=True); g.add_argument("--rater", nargs="+", required=True)
    g.add_argument("--out", default="reports/label-agreement"); g.add_argument("--results", default="results")
    a = ap.parse_args(argv)
    if a.cmd == "packet":
        packet(a.results, a.out, a.only and tuple(a.only), a.controls)
    else:
        print(json.dumps(agree(a.key, dict(r.split("=", 1) for r in a.rater), a.out, a.results), indent=1))


if __name__ == "__main__":
    main()
