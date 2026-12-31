"""Does the reference's advantage come from solutions that the verifier remembers? (plan of 2026-12-30 in the notebook, fixed before any number; exploratory)

HumanEval and MBPP solutions may be in a model's training data. If a verifier writes down what it remembers, its references should look like the
official solutions. Every saved reference is therefore compared with the official one:

  program      the function and what it uses, without the list of inputs
  normal form  no comments, docstrings, type hints or imports; every name the program defines is renamed in order of appearance; then Python tokens
  similarity   1 - edit distance between the token lists / length of the longer one ("names kept": without the renaming)
  near-copy    similarity of at least 0.8 (0.5, 0.6, 0.7 and 0.9 are given too); a reply that cannot be parsed is not one

Main number: MCC of the reference minus MCC of reading, without the problems whose reference is a near-copy. This favours reading, because every wrong or
unusable reference stays in. With several seeds, a problem is left out for the seeds whose reference is a near-copy. 95% bootstrap over problems.

"others" (added after the first numbers): how often are other models' right programs near-copies? Claude's references come from the same prompt.

"how alike": for the right references of seed 0, the similarity with the official solution against that with the right references of the three Claude models
(same prompt) and with the correct candidates of the 1.5B. If the official solution is no closer than those, nothing points to copying.

    python -m verifier.analysis.recall_similarity --out reports/recall-similarity
"""
from __future__ import annotations

import argparse
import ast
import io
import json
import tokenize
import warnings
from collections import defaultdict
from pathlib import Path

import numpy as np

from verifier.analysis.compare import load_items
from verifier.analysis.multiplicity import both, confusion, mcc
from verifier.analysis.open_models import HE, MB, PLAIN, REF, RUNS, SWAPPED
from verifier.strategies.exec_based import extract_code

LIMIT, LIMITS, BOOT = 0.8, (0.5, 0.6, 0.7, 0.8, 0.9), 10_000
CORPORA = {HE: ("heldout-mac-q15b",), MB: ("mbpp150-unseen-q15b", "mbpp126-rest-q15b")}
CLAUDE = {HE: {"Claude Haiku": "gen-heldout-claude-haiku", "Claude Sonnet": "gen-heldout-claude-sonnet", "Claude Opus": "gen-heldout-claude"}, MB: {}}
SKIP = {tokenize.NEWLINE, tokenize.NL, tokenize.INDENT, tokenize.DEDENT, tokenize.COMMENT, tokenize.ENDMARKER}


def program(code: str, name: str) -> list[ast.stmt] | None:
    """The function `name` and the top-level definitions it uses, in order of first use. None if the code cannot be parsed or has no such function."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            body = ast.parse(code).body
    except (SyntaxError, ValueError):
        return None
    defs = {}
    for n in body:
        for key in ([n.name] if isinstance(n, (ast.FunctionDef, ast.ClassDef)) else
                    [t.id for t in (n.targets if isinstance(n, ast.Assign) else [n.target]) if isinstance(t, ast.Name)] if isinstance(n, (ast.Assign, ast.AnnAssign)) else []):
            defs[key] = n  # a later definition replaces an earlier one, as in Python
    if not isinstance(defs.get(name), ast.FunctionDef):
        return None
    out, queue = [], [name]
    while queue:
        n = defs[queue.pop(0)]
        if n not in out:
            out.append(n)
            queue += [x.id for x in ast.walk(n) if isinstance(x, ast.Name) and x.id in defs]
    return out


class _Strip(ast.NodeTransformer):
    def visit_Expr(self, n):
        return None if isinstance(n.value, ast.Constant) and isinstance(n.value.value, str) else self.generic_visit(n)

    def visit_Import(self, n):
        return None

    visit_ImportFrom = visit_Import

    def visit_arg(self, n):
        n.annotation = None
        return n

    def visit_AnnAssign(self, n):
        return ast.Assign([self.generic_visit(n.target)], self.visit(n.value)) if n.value else None

    def generic_visit(self, n):
        super().generic_visit(n)
        if isinstance(n, ast.FunctionDef):
            n.returns = None
        if hasattr(n, "body") and n.body == []:
            n.body = [ast.Pass()]
        return n


class _Rename(ast.NodeTransformer):
    def __init__(self, bound: set[str], main: str):
        self.bound, self.new = bound, {main: "f"}

    def name(self, s: str) -> str:
        return self.new.setdefault(s, f"v{len(self.new) - 1}") if s in self.bound or s in self.new else s

    def visit_FunctionDef(self, n):
        n.name = self.name(n.name)
        return self.generic_visit(n)

    visit_ClassDef = visit_FunctionDef

    def visit_arg(self, n):
        n.arg = self.name(n.arg)
        return n

    def visit_Name(self, n):
        n.id = self.name(n.id)
        return n

    def visit_ExceptHandler(self, n):
        n.name = self.name(n.name) if n.name else None
        return self.generic_visit(n)


def tokens(code: str, name: str, rename: bool = True) -> list[str] | None:
    """The program as a list of tokens in normal form. rename=False keeps the names, except that of the function itself."""
    nodes = program(code, name)
    if nodes is None:
        return None
    tree = _Strip().visit(ast.Module(nodes, []))
    bound = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)} | {n.arg for n in ast.walk(tree) if isinstance(n, ast.arg)} \
        | {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.ExceptHandler)) and n.name}
    text = ast.unparse(ast.fix_missing_locations(_Rename(bound if rename else set(), name).visit(tree)))
    return [t.string for t in tokenize.generate_tokens(io.StringIO(text).readline) if t.type not in SKIP]


def distance(a: list[str], b: list[str]) -> int:
    """Edit distance: the fewest tokens to insert, delete or replace."""
    ids = {t: i for i, t in enumerate(dict.fromkeys(a + b))}
    y, at = np.array([ids[t] for t in b], int), np.arange(len(b) + 1)
    row = at.copy()
    for i, t in enumerate(a, 1):
        new = np.empty_like(row)
        new[0], new[1:] = i, np.minimum(row[1:] + 1, row[:-1] + (y != ids[t]))
        row = np.minimum.accumulate(new - at) + at  # insertions
    return int(row[-1])


def similarity(a: list[str] | None, b: list[str] | None) -> float | None:
    return None if a is None or b is None else 1 - distance(a, b) / max(len(a), len(b))


def official() -> dict[str, tuple[str, str]]:
    from evalplus.data import get_human_eval_plus, get_mbpp_plus
    return {k: (p["prompt"] + p["canonical_solution"], p["entry_point"]) for d in (get_human_eval_plus(), get_mbpp_plus()) for k, p in d.items()}


def _jl(path: Path):
    return [json.loads(line) for line in path.open() if line.strip()] if path.exists() else []


def references(results: str, gens) -> dict[tuple[str, int], dict]:
    """(problem, seed) -> {"code", "right"} of every saved reference of these runs. Runs with more seeds end in -s12."""
    out = {}
    for g in gens:
        for run in (Path(results) / g, Path(results) / f"{g}-s12"):
            right = {(r["problem_id"], r["seed"]): bool(r["canonical_accepted"]) for r in _jl(run / "artefact_checks.jsonl") if r["strategy"] == REF}
            for r in _jl(run / "log.jsonl"):
                if r["strategy"] == REF:
                    k = r["problem_id"], r["seed"]
                    out[k] = {"code": extract_code(r["response"]), "right": right[k]}
    return out


def gain(tables: dict[str, np.ndarray]) -> dict | None:
    """tables: problem -> [tp, fn, fp, tn] of the reference, then of reading. MCC of both, the difference and its 95% interval."""
    if len(tables) < 2:
        return None
    x = np.array([tables[p] for p in sorted(tables)], float)
    s, w = x.sum(0), np.random.default_rng(2026).multinomial(len(x), np.full(len(x), 1 / len(x)), size=BOOT) @ x
    d = mcc(w[:, :4]) - mcc(w[:, 4:])
    return {"problems": len(x), "candidates": int(s[:4].sum()), "reference": float(mcc(s[:4])), "reading": float(mcc(s[4:])), "diff": float(mcc(s[:4]) - mcc(s[4:])), "ci": [float(q) for q in np.percentile(d, [2.5, 97.5])]}


def verdict_tables(results: str, runs: dict[int, list[str]], read: str) -> dict[int, dict[str, np.ndarray]]:
    """seed -> problem -> the eight counts for `gain`. runs: seed -> the runs that hold it."""
    return {s: by_problem(*(confusion(load_items(results, names, x, [s])) for x in (REF, read))) for s, names in runs.items()}


def by_problem(a: dict, b: dict) -> dict[str, np.ndarray]:
    """`load_items` calls a problem "corpus:problem". Back to the problem's own name, which must stay unique."""
    out = {k.split(":", 1)[-1]: row for k, row in zip(sorted(a), both(a, b))}
    if len(out) != len(a):
        raise ValueError("two corpora share a problem")
    return out


def split(tables: dict[int, dict[str, np.ndarray]], copies: set[tuple[str, int]]) -> dict:
    """The gain without near-copies, and on them alone. copies: (problem, seed)."""
    if lost := {k for k in copies if k[0] not in tables.get(k[1], {})}:
        raise KeyError(f"no verdicts for {sorted(lost)[:3]}")
    parts = {"without": defaultdict(lambda: np.zeros(8)), "copies only": defaultdict(lambda: np.zeros(8))}
    for s, t in tables.items():
        for p, row in t.items():
            parts["copies only" if (p, s) in copies else "without"][p] += row
    return {k: gain(v) for k, v in parts.items()}


def mean_ci(x: list[float]) -> dict:
    v = np.array(x)
    return {"problems": len(v), "mean": float(v.mean()), "ci": [float(q) for q in np.percentile(v[np.random.default_rng(2026).integers(0, len(v), (BOOT, len(v)))].mean(1), [2.5, 97.5])]}


def analyse(results: str = "results") -> dict:
    solution = official()
    norm = {k: tokens(*v) for k, v in solution.items()}
    kept = {k: tokens(*v, rename=False) for k, v in solution.items()}
    good, claude = {b: defaultdict(list) for b in CORPORA}, {b: defaultdict(list) for b in CORPORA}
    right = {b: defaultdict(lambda: defaultdict(list)) for b in CORPORA}  # model -> problem -> right programs of seed 0
    for b, names in CORPORA.items():
        for c in names:
            for r in _jl(Path(results) / c / "corpus.jsonl"):
                if r["correct"]:
                    good[b][r["problem_id"]].append(tokens(r["solution"], solution[r["problem_id"]][1]))
        for m, g in CLAUDE[b].items():
            for (p, s), r in references(results, [g]).items():
                if r["right"]:
                    claude[b][p].append(tokens(r["code"], "reference"))
                    if s == 0:
                        right[b][m][p].append(claude[b][p][-1])
        right[b]["1.5B's correct candidates"] = good[b]
    out = {"limit": LIMIT, "pairs": {}, "others": {}}
    for (v, b), runs in RUNS.items():
        refs = references(results, [r.replace("verify-", "gen-") for r in runs])
        n = len({p for p, _ in refs})
        seeds = [s for s in (0, 1, 2) if sum(k[1] == s for k in refs) == n]
        sims = {k: similarity(tokens(r["code"], "reference"), norm[k[0]]) for k, r in refs.items()}
        same = {k: similarity(tokens(r["code"], "reference", rename=False), kept[k[0]]) for k, r in refs.items()}
        first = {k: x for k, x in sims.items() if k[1] == 0}
        d = {"problems": n, "seeds": seeds, "right": sum(refs[k]["right"] for k in first), "not parsed": sum(x is None for x in first.values()),
             "near-copies": {str(t): sum((x or 0) >= t for x in first.values()) for t in LIMITS}, "near-copies, names kept": {str(t): sum((same[k] or 0) >= t for k in first) for t in LIMITS},
             "near-copies that are right": sum((x or 0) >= LIMIT and refs[k]["right"] for k, x in first.items()),
             "median similarity": float(np.median([x for x in first.values() if x is not None])),
             "median tokens of the official solution": {name: float(np.median([len(norm[k[0]]) for k, x in first.items() if ((x or 0) >= LIMIT) == c] or [np.nan])) for name, c in (("near-copies", True), ("others", False))}}
        for read, label in ((SWAPPED, "INCORRECT first"), (PLAIN, "CORRECT first")):
            t = verdict_tables(results, {0: runs}, read)
            d[label] = {"all": gain(t[0]), **{str(lim): split(t, {k for k, x in first.items() if (x or 0) >= lim}) for lim in LIMITS}}
        if len(seeds) == 3 and (v, b) != ("DeepSeek", MB):
            try:
                more = [f"{r}-s12" for r in runs] if b == MB else runs
                t = verdict_tables(results, {0: runs, 1: more, 2: more}, SWAPPED)
                d["INCORRECT first, three seeds"] = {"all": split(t, set())["without"], str(LIMIT): split(t, {k for k, x in sims.items() if (x or 0) >= LIMIT})}
            except (FileNotFoundError, KeyError, ValueError) as e:
                print(f"three seeds left out: {v}, {b}: {type(e).__name__}: {str(e)[:80]}")
        alike = defaultdict(list)
        for (p, s), r in refs.items():
            mine = tokens(r["code"], "reference")
            if s or not r["right"] or mine is None:
                continue
            right[b][v][p].append(mine)
            o = similarity(mine, norm[p])
            for name, others in (("Claude's right references", claude[b][p]), ("correct candidates of the 1.5B", good[b][p])):
                xs = [similarity(mine, x) for x in others if x is not None]
                if xs:
                    alike[name].append((o, float(np.mean(xs))))
        d["how alike"] = {k: {"official": float(np.mean([o for o, _ in x])), "other": float(np.mean([y for _, y in x])), "official minus other": mean_ci([o - y for o, y in x])} for k, x in alike.items()}
        out["pairs"][f"{v}, {b}"] = d
    for b, models in right.items():
        near = {m: {p: float(np.mean([similarity(t, norm[p]) >= LIMIT for t in ts if t])) for p, ts in x.items() if any(ts)} for m, x in models.items()}
        out["others"][b] = {m: {"near-copies": mean_ci(list(x.values())), "7B minus this": mean_ci([near["7B"][p] - x[p] for p in sorted(set(x) & set(near["7B"]))]) if m != "7B" else None} for m, x in near.items()}
    return out


def to_markdown(r: dict) -> str:
    g = lambda x: "-" if x is None else f"{x['reading']:.2f} | {x['reference']:.2f} | {x['diff']:+.2f} [{x['ci'][0]:+.2f}, {x['ci'][1]:+.2f}]"
    md = ["# Are the references copies of the official solutions? (exploratory, planned before any number)", "",
          f"Similarity of programs in normal form. Near-copy: at least {r['limit']}. Seed 0 unless said otherwise. Main number in bold.", "",
          "| verifier, problems | right references | near-copies | of them right | near-copies with the original names | median similarity | official solution, tokens: near-copies / others |", "|---|---|---|---|---|---|---|"]
    for k, d in r["pairs"].items():
        t = d["median tokens of the official solution"]
        md.append(f"| {k} | {d['right']} of {d['problems']} | {d['near-copies'][str(LIMIT)]} ({d['near-copies'][str(LIMIT)] / d['problems']:.0%}) | {d['near-copies that are right']} | {d['near-copies, names kept'][str(LIMIT)]} | {d['median similarity']:.2f} | {t['near-copies']:.0f} / {t['others']:.0f} |")
    cell = lambda x: "-" if x is None else f"{x['diff']:+.2f} [{x['ci'][0]:+.2f}, {x['ci'][1]:+.2f}] ({x['problems']})"
    md += ["", "## The gain without near-copies", "", "MCC of the reference minus MCC of reading [95% CI], and the number of problems left. Columns: which similarity counts as a copy.", "",
           "| verifier, problems | reading prompt | nothing left out | " + " | ".join(f"{t} or more" for t in sorted(LIMITS, reverse=True)) + " |", "|---|---|---|" + "---|" * len(LIMITS)]
    for k, d in r["pairs"].items():
        for label in ("INCORRECT first", "CORRECT first"):
            bold = lambda t, x: f"**{x}**" if (k, label, t) == (f"7B, {HE}", "INCORRECT first", LIMIT) else x
            md.append(f"| {k} | {label} | {cell(d[label]['all'])} | " + " | ".join(bold(t, cell(d[label][str(t)]["without"])) for t in sorted(LIMITS, reverse=True)) + " |")
        if "INCORRECT first, three seeds" in d:
            md.append(f"| {k} | INCORRECT first, three seeds | {cell(d['INCORRECT first, three seeds']['all'])} | " + " | ".join(cell(d["INCORRECT first, three seeds"][str(t)]["without"]) if t == LIMIT else "" for t in sorted(LIMITS, reverse=True)) + " |")
    md += ["", f"## Both parts (INCORRECT first, similarity of at least {LIMIT})", "", "| verifier, problems | part | problems | MCC reading | MCC reference | difference [95% CI] |", "|---|---|---|---|---|---|"]
    for k, d in r["pairs"].items():
        for part in ("without", "copies only"):
            x = d["INCORRECT first"][str(LIMIT)][part]
            md.append(f"| {k} | {'without near-copies' if part == 'without' else 'near-copies only'} | {x['problems'] if x else 0} | {g(x)} |")
    md += ["", "## How alike are programs written independently?", "", "Right references of seed 0. Mean similarity with the official solution and with other right programs for the same problem.", "",
           "| verifier, problems | compared with | problems | official solution | the others | official minus others [95% CI] |", "|---|---|---|---|---|---|"]
    for k, d in r["pairs"].items():
        for name, x in d["how alike"].items():
            m = x["official minus other"]
            md.append(f"| {k} | {name} | {m['problems']} | {x['official']:.2f} | {x['other']:.2f} | {m['mean']:+.3f} [{m['ci'][0]:+.3f}, {m['ci'][1]:+.3f}] |")
    md += ["", "## How often are right programs near-copies? (added after the first numbers)", "", "Mean per problem over the right programs of seed 0; the last column uses the problems that both solved.", "",
           "| problems | right programs of | problems | near-copies [95% CI] | 7B minus this model [95% CI] |", "|---|---|---|---|---|"]
    pct = lambda x: f"{100 * x['mean']:.0f}% [{100 * x['ci'][0]:.0f}, {100 * x['ci'][1]:.0f}]"
    for b, models in r["others"].items():
        for m, x in models.items():
            md.append(f"| {b} | {m} | {x['near-copies']['problems']} | {pct(x['near-copies'])} | {pct(x['7B minus this']) + ' (' + str(x['7B minus this']['problems']) + ')' if x['7B minus this'] else '-'} |")
    return "\n".join(md) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.recall_similarity")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/recall-similarity")
    a = ap.parse_args(argv)
    rep = analyse(a.results)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "recall_similarity.json").write_text(json.dumps(rep, indent=2))
    (out / "recall_similarity.md").write_text(to_markdown(rep))
    print(to_markdown(rep))


if __name__ == "__main__":
    main()
