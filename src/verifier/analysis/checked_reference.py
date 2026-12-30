"""The examples in the statement check the verifier's own reference too (plan of 2026-12-30 in the notebook, fixed before any number; exploratory)

Rule: (1) reject a candidate that fails an example; (2) run the examples on the verifier's reference, and if it fails one or gives no usable verdict, ignore it
and accept the candidate; (3) otherwise the candidate must also agree with the reference. "New attempts": the first of the references of seeds 0, 1 and 2 that is
usable and passes the examples.

    python -m verifier.analysis.checked_reference prepare            -> results/refs-<set>/ (saved references as "candidates") and results/gen-examples-refs-<set>/
    scripts/chains/examples_chain.sh push | fetch refs-heldout refs-mbpp150 refs-mbpp126        CI only, no model calls
    python -m verifier.analysis.checked_reference score --out reports/checked-reference

Main question: does the 7B's checked reference beat the examples alone (MCC, seed 0, benchmark labels, 95% bootstrap over problems)?
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from verifier.analysis.compare import load_items
from verifier.analysis.metrics import Item
from verifier.analysis.open_models import HE, MB, PLAIN, REF, RUNS, SWAPPED
from verifier.analysis.statement_examples import BOOT, PAIRS, _ok, after, alone, passed, rates, versus
from verifier.strategies.exec_based import extract_code

HAIKU = "Haiku's code, held-out"
# set of references -> (candidate set whose examples are used, generation runs that hold the references)
SETS = {"refs-heldout": ("heldout-mac-q15b", ["gen-heldout-mac-x7b", "gen-heldout-mac-x14b", "gen-heldout-mac-xds", "gen-heldout-claude-haiku", "gen-heldout-claude-sonnet", "gen-heldout-claude", "gen-heldout-haiku-gen-xopus"]),
        "refs-mbpp150": ("mbpp150-unseen-q15b", ["gen-mbpp150-unseen-x7b", "gen-mbpp150-unseen-x7b-s12", "gen-mbpp150-unseen-x14b", "gen-mbpp150-unseen-xds"]),
        "refs-mbpp126": ("mbpp126-rest-q15b", ["gen-mbpp126-rest-x7b", "gen-mbpp126-rest-x7b-s12", "gen-mbpp126-rest-x14b", "gen-mbpp126-rest-xds"])}
CANDIDATES = {HE: ["heldout-mac-q15b"], MB: ["mbpp150-unseen-q15b", "mbpp126-rest-q15b"], HAIKU: ["heldout-haiku-gen"]}
WHERE = {HE: ["refs-heldout"], MB: ["refs-mbpp150", "refs-mbpp126"], HAIKU: ["refs-heldout"]}
ROWS = {**PAIRS, ("7B", HAIKU): ["verify-heldout-haiku-gen-x7b"], ("Claude Opus", HAIKU): ["verify-heldout-haiku-gen-xopus"]}
SAME = {"gen-heldout-haiku-gen-x7b": "gen-heldout-mac-x7b"}  # the 7B's references for both kinds of code are the same texts


def _jl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.open() if line.strip()]


def prepare(results: str) -> dict:
    from verifier.analysis.recall_similarity import official
    entry, R, made = {k: v[1] for k, v in official().items()}, Path(results), {}
    for name, (source, runs) in SETS.items():
        d, g = R / name, R / f"gen-examples-{name}"
        d.mkdir(exist_ok=True)
        g.mkdir(exist_ok=True)
        rows = []
        for run in runs:
            right = {(r["problem_id"], r["seed"]): bool(r["canonical_accepted"]) for r in _jl(R / run / "artefact_checks.jsonl") if r["strategy"] == REF}
            rows += [{"problem_id": r["problem_id"], "candidate_id": f"{run}-s{r['seed']}", "solution": f"{extract_code(r['response'])}\n\n{entry[r['problem_id']]} = reference\n", "correct": right[r["problem_id"], r["seed"]]}
                     for r in _jl(R / run / "log.jsonl") if r["strategy"] == REF]
        (d / "corpus.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
        (g / "log.jsonl").write_text("".join(json.dumps({**r, "run_id": g.name}) + "\n" for r in _jl(R / f"gen-examples-{source}" / "log.jsonl")))
        meta = json.loads((R / f"gen-examples-{source}" / "verify_meta.json").read_text())
        (g / "verify_meta.json").write_text(json.dumps({**meta, "run_id": g.name, "corpus_run": name}, indent=2))
        for f in ("exec_args.txt", "verifier_config.txt"):
            (g / f).write_text((R / f"gen-examples-{source}" / f).read_text())
        made[name] = len(rows)
    return made


def split(i: Item) -> tuple[str, str]:
    return i.problem_id.split(":", 1)[-1], i.candidate_id.split("#s")[0]


def checked(items: list[Item], ok: dict, good: dict[str, bool]) -> list[Item]:
    """items: verdicts of the reference. ok: do the candidates pass the examples? good: problem -> does the reference pass them (absent: no example)?"""
    out = []
    for i in items:
        use = i.verdict is not None and good.get(split(i)[0], True)
        out.append(Item(i.problem_id, i.candidate_id, i.correct, _ok(i, ok) and (bool(i.verdict) if use else True)))
    return out


def attempts(by_seed: list[list[Item]], good: list[dict[str, bool]]) -> tuple[list[Item], dict[str, bool], dict[str, int]]:
    """Per problem the first seed whose reference is usable and passes the examples. Returns its verdicts, whether one was found, and the number of references written."""
    verdicts = [defaultdict(list) for _ in by_seed]
    for v, items in zip(verdicts, by_seed):
        for i in items:
            v[split(i)[0]].append(i)
    out, found, n = [], {}, {}
    for p in verdicts[0]:
        fit = [s for s, v in enumerate(verdicts) if good[s].get(p, True) and all(i.verdict is not None for i in v[p])]
        s = fit[0] if fit else 0
        found[p], n[p] = bool(fit), (s + 1 if fit else len(by_seed))
        out += [Item(i.problem_id, i.candidate_id.split("#s")[0], i.correct, i.verdict) for i in verdicts[s][p]]
    return out, found, n


def solved(levels: list[list[Item]]) -> dict[str, float]:
    """problem -> chance of a correct pick: at random among the accepted candidates of the first level that accepts any, else among all."""
    by = defaultdict(lambda: [[] for _ in levels])
    for n, items in enumerate(levels):
        for i in items:
            by[split(i)[0]][n].append((bool(i.verdict), i.correct))
    out = {}
    for p, lv in by.items():
        pool = next(([c for a, c in x if a] for x in lv if any(a for a, _ in x)), [c for _, c in lv[0]])
        out[p] = float(np.mean(pool))
    return out


def shares(x: dict[str, float], base: dict[str, float]) -> dict:
    p = sorted(x)
    a, b = np.array([x[k] for k in p]), np.array([base[k] for k in p])
    d = (a - b)[np.random.default_rng(2026).integers(0, len(p), (BOOT, len(p)))].mean(1)
    return {"solved": float(a.mean()), "minus examples": float((a - b).mean()), "ci": [float(q) for q in np.percentile(d, [2.5, 97.5])]}


def seeds_of(results: str, v: str, b: str, runs: list[str]) -> list[list[str]] | None:
    """The runs that hold the references of seeds 0, 1 and 2, or None if not all are saved."""
    try:
        if (v, b) == ("7B", MB):
            return [runs] + [[f"{r}-s12" for r in runs]] * 2
        for s in (1, 2):
            load_items(results, runs, REF, s)
        return [runs] * 3
    except (ValueError, FileNotFoundError):
        return None


def score(results: str = "results", only_right: bool = False) -> dict:
    ran = {b: passed(results, CANDIDATES[b], only_right) for b in CANDIDATES}
    refs = {b: passed(results, WHERE[b], only_right) for b in WHERE}
    truth = {(r["problem_id"], r["candidate_id"]): r["correct"] for n in SETS for r in _jl(Path(results) / n / "corpus.jsonl")}
    out = {}
    for (v, b), runs in ROWS.items():
        ok = ran[b]

        def good(names: list[str], s: int) -> dict[str, bool]:
            tags = {f"{SAME.get(g, g)}-s{s}" for g in (n.replace("verify-", "gen-") for n in names)}
            return {p: next(x for c, x in m.items() if c in tags) for p, m in refs[b].items() if any(c in tags for c in m)}

        ref = load_items(results, runs, REF, 0)
        g0 = good(runs, 0)
        if missing := {split(i)[0] for i in ref} & set(ok) - set(g0):
            raise ValueError(f"{v}, {b}: no example result for the references of {sorted(missing)[:3]}")
        E, C, U = alone(ref, ok), checked(ref, ok, g0), after(ref, ok)
        tags = {f"{SAME.get(g, g)}-s0" for g in (n.replace("verify-", "gen-") for n in runs)}
        right = {p: y for (p, c), y in truth.items() if c in tags}
        d = {"problems": len({i.problem_id for i in ref}), "incorrect candidates": sum(not i.correct for i in ref),
             "references": {name: {"all": sum(right[p] is y for p in g0), "pass the examples": sum(right[p] is y and g0[p] for p in g0)} for name, y in (("right", True), ("wrong", False))},
             "examples": rates(E), "reference": rates(ref), "examples, then reference": rates(U), "checked": rates(C),
             "checked minus examples": versus(C, E), "checked minus unchecked": versus(C, U)}
        picks = {"reference": [ref], "examples, then reference": [U, E], "checked": [C, E]}
        for s, name in ((SWAPPED, "INCORRECT first"), (PLAIN, "CORRECT first")):
            try:
                read = load_items(results, runs, s, 0)
            except (FileNotFoundError, ValueError):
                continue
            d[name] = {"reading": rates(read), "examples, then reading": rates(after(read, ok)), "checked minus examples, then reading": versus(C, after(read, ok))}
            picks |= {f"reading, {name}": [read], f"examples, then reading, {name}": [after(read, ok), E]}
        if by := seeds_of(results, v, b, runs):
            got, found, n = attempts([load_items(results, names, REF, s) for s, names in enumerate(by)], [good(names, s) for s, names in enumerate(by)])
            T = checked(got, ok, found)
            base = [Item(i.problem_id, i.candidate_id.split("#s")[0], i.correct, i.verdict) for i in E]
            d["new attempts"] = {**rates(T), "minus examples": versus(T, base), "references per problem": float(np.mean(list(n.values()))), "problems with a reference": sum(found.values())}
            picks["checked, new attempts"] = [T, base]
        base = solved([E])
        d["picking"] = {"random": float(np.mean(list(solved([[Item(i.problem_id, i.candidate_id, i.correct, True) for i in ref]]).values()))),
                        "best possible": float(np.mean(list(solved([[Item(i.problem_id, i.candidate_id, i.correct, i.correct) for i in ref]]).values()))),
                        "examples": shares(base, base), **{k: shares(solved(x), base) for k, x in picks.items()}}
        out[f"{v}, {b}"] = d
    return out


def to_markdown(r: dict) -> str:
    q = lambda x: f"{x['far']:.0%} / {x['frr']:.0%} / {x['mcc']:.2f}"
    c = lambda x: f"{x['diff']:+.2f} [{x['ci'][0]:+.2f}, {x['ci'][1]:+.2f}]"
    md = ["# The examples check the reference too (exploratory, planned before any number)", "", "Cells: incorrect code accepted / correct code rejected / MCC. Seed 0. Main question in bold.", "",
          "| verifier, problems | right references that pass the examples | wrong ones that pass | examples alone | examples, then reference | checked reference | with new attempts (references per problem) |", "|---|---|---|---|---|---|---|"]
    for k, d in r.items():
        a, w, t = d["references"]["right"], d["references"]["wrong"], d.get("new attempts")
        md.append(f"| {k} | {a['pass the examples']} of {a['all']} | {w['pass the examples']} of {w['all']} | {q(d['examples'])} | {q(d['examples, then reference'])} | {q(d['checked'])} | {q(t) + ' (' + format(t['references per problem'], '.2f') + ')' if t else '-'} |")
    md += ["", "Differences in MCC [95% CI].", "", "| verifier, problems | checked minus examples | with new attempts minus examples | checked minus unchecked | checked minus examples + reading, INCORRECT first | the same, CORRECT first |", "|---|---|---|---|---|---|"]
    for k, d in r.items():
        bold = "**" if k in (f"7B, {HE}", f"7B, {MB}") else ""
        md.append(f"| {k} | {bold}{c(d['checked minus examples'])}{bold} | {c(d['new attempts']['minus examples']) if 'new attempts' in d else '-'} | {c(d['checked minus unchecked'])} | " +
                  " | ".join(c(d[s]["checked minus examples, then reading"]) if s in d else "-" for s in ("INCORRECT first", "CORRECT first")) + " |")
    md += ["", "## Choosing one of ten candidates", "", "Share of problems solved when one accepted candidate is picked at random, in %. In brackets: minus the examples alone, in points [95% CI].", "",
           "| verifier, problems | random | best possible | rule | solved |", "|---|---|---|---|---|"]
    for k, d in r.items():
        x = d["picking"]
        for name, y in x.items():
            if isinstance(y, dict):
                md.append(f"| {k} | {100 * x['random']:.1f} | {100 * x['best possible']:.1f} | {name} | {100 * y['solved']:.1f}" + ("" if name == "examples" else f" ({100 * y['minus examples']:+.1f} [{100 * y['ci'][0]:+.1f}, {100 * y['ci'][1]:+.1f}])") + " |")
    return "\n".join(md) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.checked_reference")
    ap.add_argument("mode", choices=("prepare", "score"))
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/checked-reference")
    a = ap.parse_args(argv)
    if a.mode == "prepare":
        print(prepare(a.results))
        return
    rep, right, out = score(a.results), score(a.results, True), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    text = to_markdown(rep) + "\n# Without the examples that the official solution fails\n\n" + to_markdown(right).split("\n", 2)[2]
    (out / "checked_reference.json").write_text(json.dumps({"as stated": rep, "without wrong examples": right}, indent=2))
    (out / "checked_reference.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
