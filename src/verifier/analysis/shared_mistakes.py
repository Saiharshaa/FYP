"""Does a reference miss the mistakes of its own model? Who writes the program, and who checks it (W1 and W2, registered on 2026-12-30 before these checks ran).

Several models wrote references for the same problems. A reference is a program too, and the hidden tests have graded it. So every model can be the writer and the
checker here: a program of one model meets the reference of another seed, from the same model or from another one. The check is the one that the report
recommends. A program must pass the examples printed in the problem, and then agree with the reference, unless that fails an example itself or does not run.
(A reply that was cut off inside its list of inputs does not run as a reference, but its program can be complete. So the examples are run on both.)

Counted are the wrong programs that pass the examples. How many does the reference stop?

    same minus other = mean of the diagonal of writers x checkers, minus the mean of the rest

Every model is the writer in one cell of the diagonal and the checker in one, and equally often outside it. So how well a model writes or checks cancels out.

W1  held-out HumanEval+, five models with three seeds each: same minus other < 0
W2  the 276 unused MBPP+ problems, Qwen 7B and DeepSeek: the same (needs DeepSeek's seeds 1 and 2)
V6  held-out HumanEval+, Gemma, Ministral and Phi-4 with two seeds each: the same (registered on 2026-12-31, `more_makers`)

    python -m verifier.analysis.shared_mistakes prepare he       # one corpus with all programs, and each checker's saved references for the sandbox
    scripts/chains/shared_mistakes_chain.sh he                   # runs them on GitHub, no model calls
    python -m verifier.analysis.shared_mistakes score he --out reports/shared-mistakes
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

REF, SEEDS, BOOT = "diffref-v2", (0, 1, 2), 10_000
CLAUDE = ("Haiku", "Sonnet", "Opus")
SETS = {  # examples on the references: run -> where the examples come from; model -> (its graded programs, the runs that hold its references)
    "he": {"examples": {"refs-heldout": "heldout-mac-q15b"}, "models": {
        "7B": ("own-heldout-x7b", ["gen-heldout-mac-x7b"]), "DeepSeek": ("own-heldout-xds", ["gen-heldout-mac-xds"]),
        "Haiku": ("own-heldout-haiku", ["gen-heldout-claude-haiku"]), "Sonnet": ("own-heldout-sonnet", ["gen-heldout-claude-sonnet"]), "Opus": ("own-heldout-opus", ["gen-heldout-claude"])}},
    "mbpp": {"examples": {"refs-mbpp150": "mbpp150-unseen-q15b", "refs-mbpp126": "mbpp126-rest-q15b"}, "models": {
        "7B": ("own-mbpp276-x7b", ["gen-mbpp150-unseen-x7b", "gen-mbpp150-unseen-x7b-s12", "gen-mbpp126-rest-x7b", "gen-mbpp126-rest-x7b-s12"]),
        "DeepSeek": ("own-mbpp276-xds", ["gen-mbpp150-unseen-xds", "gen-mbpp150-unseen-xds-s12", "gen-mbpp126-rest-xds", "gen-mbpp126-rest-xds-s12"])}},
    "makers": {"seeds": (0, 1), "examples": {"refs-makers-he": "heldout-mac-q15b"}, "models": {
        "Gemma": ("own-heldout-xgemma", ["gen-heldout-mac-xgemma"]), "Ministral": ("own-heldout-xministral", ["gen-heldout-mac-xministral"]), "Phi-4": ("own-heldout-xphi", ["gen-heldout-mac-xphi"])}},
}
REGISTERED = {"he": "W1", "mbpp": "W2", "makers": "V6"}
seeds_of = lambda key: SETS[key].get("seeds", SEEDS)
WEAK = {"he": (["heldout-mac-q15b"], {"7B": ["verify-heldout-mac-x7b"], "DeepSeek": ["verify-heldout-mac-xds"], "Haiku": ["verify-heldout-claude-haiku"], "Sonnet": ["verify-heldout-claude-sonnet"], "Opus": ["verify-heldout-claude"]}),
        "makers": (["heldout-mac-q15b"], {"Gemma": ["verify-heldout-mac-xgemma"], "Ministral": ["verify-heldout-mac-xministral"], "Phi-4": ["verify-heldout-mac-xphi"]})}
COUNTS = ("wrong, pass the examples", "stopped", "right, pass the examples", "rejected", "programs", "handed over wrong")
# exploratory, added after W1 was known: of the wrong programs that pass the examples, did the checker's own program for the problem pass the hidden tests?
REASONS = ("the checker's own program is right", "stopped, its own program is right", "stopped, its own program is wrong too", "missed, its own program is right", "missed, its own program is wrong too")
LABELS = {**{k: [("label-agreement", ("heldout-mac-q15b", "heldout-haiku-gen"))] for k in ("he", "makers")}, "mbpp": [("label-agreement", ("mbpp150-unseen-q15b",)), ("label-agreement/mbpp126-rest", ("mbpp126-rest-q15b",))]}


def jl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def programs(root: Path, key: str) -> dict[tuple[str, str, int], dict]:
    """(problem, writer, seed) -> the program and its grade. All writers must have all seeds of all problems."""
    out = {(r["problem_id"], m, int(r["candidate_id"].removeprefix("own-s"))): r for m, (own, _) in SETS[key]["models"].items() for r in jl(root / own / "corpus.jsonl")}
    want = {(p, m, s) for p in {k[0] for k in out} for m in SETS[key]["models"] for s in seeds_of(key)}
    if missing := want - out.keys():
        raise ValueError(f"{len(missing)} programs are missing, such as {sorted(missing)[0]}")
    return {k: out[k] for k in sorted(want)}


def write_run(d: Path, log: list[dict], meta: dict, args: str, config: str) -> str:
    """A folder that the sandbox job on GitHub can run."""
    d.mkdir(parents=True, exist_ok=True)
    (d / "log.jsonl").write_text("".join(json.dumps({**r, "run_id": d.name}, ensure_ascii=False) + "\n" for r in log), encoding="utf-8")
    (d / "verify_meta.json").write_text(json.dumps({**meta, "run_id": d.name}, indent=1))
    (d / "exec_args.txt").write_text(args + "\n")
    (d / "verifier_config.txt").write_text(config)
    return d.name


def prepare(root: Path, key: str) -> list[str]:
    """The corpus of all programs, the examples for it, and one run per checker with its saved references. Nothing is executed here."""
    setup, corpus, made = SETS[key], f"writers-{key}", []
    (root / corpus).mkdir(parents=True, exist_ok=True)
    (root / corpus / "corpus.jsonl").write_text("".join(json.dumps({**r, "candidate_id": f"{m}-s{s}"}, ensure_ascii=False) + "\n" for (_, m, s), r in programs(root, key).items()), encoding="utf-8")
    config = (root / next(iter(setup["models"].values()))[0] / "verifier_config.txt").read_text()
    sources = [root / f"gen-examples-{c}" for c in setup["examples"].values()]
    made.append(write_run(root / f"gen-examples-{corpus}", [r for d in sources for r in jl(d / "log.jsonl")], {**json.loads((sources[0] / "verify_meta.json").read_text()), "corpus_run": corpus}, (sources[0] / "exec_args.txt").read_text().strip(), (sources[0] / "verifier_config.txt").read_text()))
    for m, (_, runs) in setup["models"].items():
        log = [r for run in runs for r in jl(root / run / "log.jsonl") if r["strategy"] == REF and r["seed"] in seeds_of(key)]
        if len({(r["problem_id"], r["seed"]) for r in log}) != len(log) or len(log) != len(seeds_of(key)) * len({r["problem_id"] for r in log}):
            raise ValueError(f"{m}: {len(log)} references are not one per problem and seed")
        meta = json.loads((root / runs[0] / "verify_meta.json").read_text())
        made.append(write_run(root / f"gen-{corpus}-{m}", log, {**meta, "corpus_run": corpus, "strategies": {REF: meta["strategies"][REF]}, "copied_from": runs}, f"--strategies {REF}", config))
    return made


def tally(passes: bool, good: bool, no: bool) -> tuple:
    """One program and one check, in the order of COUNTS. passes: the printed examples; good: the hidden tests; no: the checked reference rejects it."""
    return passes and not good, passes and not good and no, passes and good, passes and good and no, 1, passes and not good and not no


def meetings(root: Path, key: str, without=lambda program: False) -> tuple[list[str], list[tuple]]:
    """Every program and every reference of another seed: (problem, writer, checker, the program passes the examples, it is right, the checked reference rejects
    it, the checker's own program is right). A check that is missing is an error. Programs for which `without` is true are left out as writers' programs."""
    from verifier.analysis.statement_examples import passed  # here, because it imports the register's module, which imports this one
    setup, own = SETS[key], programs(root, key)
    shown, on_refs = passed(str(root), [f"writers-{key}"]), passed(str(root), setup["examples"])  # problem -> program or reference -> passes every example
    tag = {(p, m, s): next((on_refs[p][f"{run}-s{s}"] for run in setup["models"][m][1] if f"{run}-s{s}" in on_refs[p]), None) if p in on_refs else True for p, m, s in own}
    if shown.keys() != on_refs.keys() or not shown.keys() <= {k[0] for k in own} or (unknown := [k for k, v in tag.items() if v is None]):
        raise KeyError("some programs or references were not run on the examples")
    names, out = list(setup["models"]), []
    for checker in names:
        said = {(r["problem_id"], r["candidate_id"], r["seed"]): r["verdict"] for r in jl(root / f"gen-writers-{key}-{checker}" / "exec_records.jsonl")}
        for p, writer, s in own:
            if without(own[p, writer, s]):
                continue
            passes = p not in shown or shown[p][f"{writer}-s{s}"]
            for t in seeds_of(key):
                if t != s:  # with the same seed, the reference of the same model is the program itself
                    out.append((p, writer, checker, passes, bool(own[p, writer, s]["correct"]), said[p, f"{writer}-s{s}", t] is False and tag[p, checker, t], bool(own[p, checker, t]["correct"])))
    return names, out


def arrange(names: list[str], rows: list[tuple], what, width: int) -> tuple[list[str], np.ndarray]:
    """problems x writers x checkers x counts, where `what` gives the counts of one row from its last four fields."""
    problems = sorted({r[0] for r in rows})
    n, k, x = {p: i for i, p in enumerate(problems)}, {m: i for i, m in enumerate(names)}, np.zeros((len({r[0] for r in rows}), len(names), len(names), width))
    for p, writer, checker, *rest in rows:
        x[n[p], k[writer], k[checker]] += what(*rest)
    return problems, x


def counts(root: Path, key: str) -> tuple[list[str], list[str], np.ndarray]:
    """problems x writers x checkers x COUNTS."""
    names, rows = meetings(root, key)
    problems, x = arrange(names, rows, lambda passes, good, no, _: tally(passes, good, no), len(COUNTS))
    return problems, names, x


def too_slow(program: dict) -> bool:
    """Wrong only at the hidden tests' time limit. The writers' prompt asks for brute force, which invites such programs, and the checkers' small inputs hide them."""
    return not program["correct"] and program.get("failure_category") in ("timeout", "slow")


def without_slow(root: Path, key: str) -> dict:
    """The registered comparison without the programs that are too slow (added on 2026-12-31, after a reader had asked what the writers' programs are)."""
    names, rows = meetings(root, key, too_slow)
    _, x = arrange(names, rows, lambda passes, good, no, _: tally(passes, good, no), len(COUNTS))
    half = len(seeds_of(key)) - 1  # every program meets the references of each checker with another seed
    _, y = arrange(names, meetings(root, key)[1], lambda passes, good, no, _: tally(passes, good, no), len(COUNTS))
    wrong = lambda z: (z[:, :, 0, 0].sum(axis=0) / half).astype(int).tolist()
    return {"wrong, pass the examples": wrong(x), "of these left out as too slow": [a - b for a, b in zip(wrong(y), wrong(x))], "stopped": balance(cells(x.sum(axis=0))["stopped"], cells(resample(x))["stopped"])}


def disputed(reports: Path, key: str) -> set[str]:
    """Problems on which at least one of the three raters disputes a label. The rated programs are the 1.5B's and Haiku's solutions, not these ones."""
    out = set()
    for folder, groups in LABELS[key]:
        load = lambda name: json.loads((reports / folder / name).read_text())
        raters = [{r["case"]: r["label"] for r in load(f"rater_{x}.json")} for x in "ab"]
        out |= {c["problem"] for c in load("cases.json") if c["group"] in groups and "contested" in (c["rater1"], *(r[c["case"]] for r in raters))}
    return out


def cells(x: np.ndarray) -> dict[str, np.ndarray]:
    """The matrices of shares, writers x checkers, from summed counts."""
    with np.errstate(divide="ignore", invalid="ignore"):
        return {"stopped": x[..., 1] / x[..., 0], "right but rejected": x[..., 3] / x[..., 2], "handed over wrong": x[..., 5] / x[..., 4]}


def same_minus_other(m: np.ndarray) -> np.ndarray:
    k = m.shape[-1]
    return m[..., np.eye(k, dtype=bool)].mean(-1) - m[..., ~np.eye(k, dtype=bool)].mean(-1)


def statistic(s: np.ndarray) -> np.ndarray:
    """same minus other, from the sums of (wrong and pass the examples, stopped) for every pair, laid out in one row. For the register."""
    k = round((s.shape[-1] / 2) ** 0.5)
    return same_minus_other(cells(np.concatenate([(y := s.reshape(*s.shape[:-1], k, k, 2)), np.ones((*y.shape[:-1], 4))], axis=-1))["stopped"])


def makers(m: np.ndarray, names: list[str]) -> np.ndarray:
    """Additive fit to the matrix: writer + checker + same model + another model of the same maker. Returns the last two effects, against another maker's model."""
    k, claude = len(names), np.array([n in CLAUDE for n in names])
    i, j = np.divmod(np.arange(k * k), k)
    design = np.column_stack([np.eye(k)[i], np.eye(k)[j][:, 1:], i == j, (i != j) & claude[i] & claude[j]]).astype(float)
    return m.reshape(*m.shape[:-2], k * k) @ np.linalg.pinv(design)[-2:].T


def span(v: np.ndarray) -> list[float]:
    return [float(a) for a in np.nanpercentile(v, [2.5, 97.5])]


def resample(x: np.ndarray) -> np.ndarray:
    """Sums over bootstrap samples of the problems."""
    return np.tensordot(np.random.default_rng(0).multinomial(len(x), np.full(len(x), 1 / len(x)), size=BOOT), x, axes=1)


def balance(total: np.ndarray, draws: np.ndarray) -> dict:
    """The mean of the diagonal (same model), the mean of the rest (other model) and their difference, with 95% intervals."""
    k = np.eye(total.shape[-1], dtype=bool)
    one = lambda f: {"value": float(f(total)), "ci": span(f(draws))}
    return {"same model": one(lambda m: m[..., k].mean(-1)), "other model": one(lambda m: m[..., ~k].mean(-1)), "same minus other": one(same_minus_other)}


def summary(names: list[str], x: np.ndarray) -> dict:
    """The matrices, and same model against other model with 95% intervals, from problems x writers x checkers x COUNTS."""
    total, draws = cells(x.sum(axis=0)), cells(resample(x))
    return {"problems": len(x), "models": names, "counts": {c: x[..., n].sum(axis=0).astype(int).tolist() for n, c in enumerate(COUNTS)},
            "problems with a wrong program that passes the examples": [int((x[:, i, 0, 0] > 0).sum()) for i in range(len(names))],
            "shares": {what: m.tolist() for what, m in total.items()},
            "contrasts": {what: balance(total[what], draws[what]) for what in total}}


def explain(problems: list[str], names: list[str], rows: list[tuple], x: np.ndarray, left_out: set[str] | None) -> dict:
    """Exploratory, added after W1 was known: why, for every writer, at what price, and without the problems that have a disputed label."""
    _, y = arrange(names, rows, lambda passes, good, no, own: [(passes and not good) * v for v in (1, own, no and own, no and not own, not no and own, not no and not own)], 1 + len(REASONS))
    ys, yd, xs, xd = y.sum(axis=0), resample(y), x.sum(axis=0), resample(x)
    with np.errstate(divide="ignore", invalid="ignore"):
        out = {"why": {what: balance(ys[..., n] / ys[..., 0], yd[..., n] / yd[..., 0]) for n, what in enumerate(REASONS, 1)}}
        share, drawn = cells(xs)["stopped"], cells(xd)["stopped"]
        out["other checker minus the writer's own"] = {w: {c: {"value": float(share[i, j] - share[i, i]), "ci": span(drawn[:, i, j] - drawn[:, i, i])} for j, c in enumerate(names) if j != i} for i, w in enumerate(names)}
        cost = lambda v, ratio: (ratio * v[..., 5] + v[..., 3]) / v[..., 4]
        out["cost per program, by how many needless rejections a missed bug is worth"] = {str(r): balance(cost(xs, r), cost(xd, r)) for r in (0, 1, 2, 3)}
        if left_out is not None:
            z = x[[p not in left_out for p in problems]]
            out["without disputed labels"] = {"problems": len(z), "wrong, pass the examples": z[:, :, 0, 0].sum(axis=0).astype(int).tolist(), "stopped": balance(cells(z.sum(axis=0))["stopped"], cells(resample(z))["stopped"])}
    return out


def weak_writer(root: Path, key: str) -> dict:
    """For comparison, outside the registered number: the same references against the solutions of the 1.5B, which is not one of the checkers. Saved verdicts."""
    from verifier.analysis.checked_reference import split
    from verifier.analysis.compare import load_items
    from verifier.analysis.statement_examples import passed
    corpora, runs = WEAK[key]
    shown, on_refs = passed(str(root), corpora), passed(str(root), SETS[key]["examples"])
    out = {}
    for m, verify in runs.items():
        per: dict[str, np.ndarray] = {}
        for t in seeds_of(key):
            for i in load_items(str(root), verify, REF, t):
                p, c = split(i)
                ok = p not in on_refs or next(on_refs[p][r] for run in SETS[key]["models"][m][1] if (r := f"{run}-s{t}") in on_refs[p])
                per[p] = per.get(p, np.zeros(len(COUNTS))) + tally(p not in shown or shown[p][c], i.correct, i.verdict is False and ok)
        if not shown.keys() <= per.keys():
            raise KeyError(f"{m}: the examples belong to other problems")
        x = np.array(list(per.values()))
        out[m] = {what: {"value": float(v), "ci": span(d)} for (what, v), d in zip(cells(x.sum(axis=0)).items(), cells(resample(x)).values())}
        out[m]["wrong, pass the examples"] = int(x[:, 0].sum()) // len(seeds_of(key))
    return out


def score(root: Path, key: str, reports: Path | None = None) -> dict:
    names, rows = meetings(root, key)
    problems, names, x = counts(root, key)
    out = {**summary(names, x), **explain(problems, names, rows, x, disputed(reports, key) if reports else None)}
    out["without programs that are too slow"] = without_slow(root, key)
    if len(names) > 2:
        total, draws = cells(x.sum(axis=0)), cells(resample(x))
        one = lambda f, what: {"value": float(f(total[what])), "ci": span(f(draws[what]))}
        fit = {n: {"value": float(makers(total["stopped"], names)[q]), "ci": span(makers(draws["stopped"], names)[..., q])} for q, n in enumerate(("same model", "another model of the same maker"))}
        out["against another maker's model (additive fit)"] = fit
        out["pairs"] = {f"{names[a]} and {names[b]}": one(lambda m: same_minus_other(m[..., [[a], [b]], [a, b]]), "stopped") for a in range(len(names)) for b in range(a + 1, len(names))}
    if key in WEAK and all((root / r).exists() for runs in WEAK[key][1].values() for r in runs):
        out["the 1.5B writes"] = weak_writer(root, key)
    out[REGISTERED[key]] = "confirmed" if out["contrasts"]["stopped"]["same minus other"]["ci"][1] < 0 else "not confirmed"
    return out


def markdown(d: dict, key: str) -> str:
    pc, pts = lambda v: f"{100 * v:.0f}%", lambda v: f"{100 * v['value']:+.1f} [{100 * v['ci'][0]:.1f}, {100 * v['ci'][1]:.1f}]"
    lv = lambda v: f"{100 * v['value']:.1f}% [{100 * v['ci'][0]:.1f}, {100 * v['ci'][1]:.1f}]"
    names, n = d["models"], d["counts"]
    word = {2: "two", 3: "three"}[len(seeds_of(key))]
    L = [f"# Who writes, who checks: {'unused MBPP+' if key == 'mbpp' else 'held-out HumanEval+'} ({REGISTERED[key]}: {d[REGISTERED[key]]})", "",
         f"{d['problems']} problems, {len(names)} models, {word} programs and {word} references each, never with the same seed. 95% bootstrap over problems.", "",
         "## Wrong programs that pass the printed examples: share stopped by the checked reference", "",
         "| writer | such programs, on problems | " + " | ".join(f"checked by {m}" for m in names) + " |", "|" + "---|" * (len(names) + 2)]
    half = len(seeds_of(key)) - 1  # every program meets the references with another seed
    L += [f"| {m} | {n[COUNTS[0]][i][0] // half}, {d['problems with a wrong program that passes the examples'][i]} | " + " | ".join(("**" if i == j else "") + pc(v) + ("**" if i == j else "") for j, v in enumerate(d["shares"]["stopped"][i])) + " |" for i, m in enumerate(names)]
    if "the 1.5B writes" in d:
        L += [f"| the 1.5B's solutions (for comparison) | {next(iter(d['the 1.5B writes'].values()))[COUNTS[0]]} | " + " | ".join(pc(d["the 1.5B writes"][m]["stopped"]["value"]) for m in names) + " |"]
    L += ["", "## Same model against another model, writers and checkers in balance", "", "| | same model | other model | same minus other, points |", "|---|---|---|---|"]
    L += [f"| {what} | {lv(c['same model'])} | {lv(c['other model'])} | {pts(c['same minus other'])} |" for what, c in d["contrasts"].items()]
    if "pairs" in d:
        L += ["", "Two models at a time, same minus other, points: " + "; ".join(f"{k} {pts(v)}" for k, v in d["pairs"].items()) + ".", "",
              "Additive fit, against a checker from another maker, points: " + "; ".join(f"{k} {pts(v)}" for k, v in d["against another maker's model (additive fit)"].items()) + "."]
    L += ["", "## Exploratory, added after the registered number was known", "", "Of the wrong programs that pass the examples:", "", "| | same model | other model | same minus other, points |", "|---|---|---|---|"]
    L += [f"| {what} | {lv(c['same model'])} | {lv(c['other model'])} | {pts(c['same minus other'])} |" for what, c in d["why"].items()]
    if "without programs that are too slow" in d:
        w = d["without programs that are too slow"]
        L += ["", f"Without the {sum(w['of these left out as too slow'])} of {sum(w['of these left out as too slow']) + sum(w['wrong, pass the examples'])} wrong programs that are only too slow ({', '.join(f'{m} {v}' for m, v in zip(names, w['of these left out as too slow']))}): same model {lv(w['stopped']['same model'])}, other model {lv(w['stopped']['other model'])}, {pts(w['stopped']['same minus other'])}."]
    if "without disputed labels" in d:
        w = d["without disputed labels"]
        L += [f"| stopped, on the {w['problems']} problems without a disputed label | {lv(w['stopped']['same model'])} | {lv(w['stopped']['other model'])} | {pts(w['stopped']['same minus other'])} |"]
    L += ["", "Another checker minus the writer's own check, share of wrong programs stopped, points:", ""] + [f"- {w} writes: " + "; ".join(f"{c} {pts(v)}" for c, v in row.items()) for w, row in d["other checker minus the writer's own"].items()]
    L += ["", "Cost per 100 programs (a needless rejection costs 1):", "", "| a missed bug costs | same model | other model | same minus other |", "|---|---|---|---|"]
    h = lambda v: f"{100 * v['value']:.1f} [{100 * v['ci'][0]:.1f}, {100 * v['ci'][1]:.1f}]"
    L += [f"| {r}{' (needless rejections only)' if r == '0' else ''} | {h(c['same model'])} | {h(c['other model'])} | {pts(c['same minus other'])} |" for r, c in d["cost per program, by how many needless rejections a missed bug is worth"].items()]
    L += ["", "## Right programs that pass the examples but are rejected", "", "| writer | " + " | ".join(f"checked by {m}" for m in names) + " |", "|" + "---|" * (len(names) + 1)]
    L += [f"| {m} | " + " | ".join(f"{100 * v:.1f}%" for v in d["shares"]["right but rejected"][i]) + " |" for i, m in enumerate(names)]
    return "\n".join(L) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.shared_mistakes")
    ap.add_argument("what", choices=["prepare", "score"])
    ap.add_argument("key", choices=list(SETS))
    ap.add_argument("--results", default="results")
    ap.add_argument("--labels", default="reports", help="where the label reviews are")
    ap.add_argument("--out", default="reports/shared-mistakes")
    a = ap.parse_args(argv)
    if a.what == "prepare":
        print("\n".join(prepare(Path(a.results), a.key)))
        return
    d, out = score(Path(a.results), a.key, Path(a.labels)), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{a.key}.json").write_text(json.dumps(d, indent=1))
    (out / f"{a.key}.md").write_text(text := markdown(d, a.key))
    print(text)


if __name__ == "__main__":
    main()
