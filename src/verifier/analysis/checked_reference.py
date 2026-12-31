"""The examples in the statement check the verifier's own reference too (plan of 2026-12-30 in the notebook, fixed before any number; exploratory)

Rule: (1) reject a candidate that fails an example; (2) run the examples on the verifier's reference, and if it fails one or gives no usable verdict, ignore it
and accept the candidate; (3) otherwise the candidate must also agree with the reference. "New attempts": the first of the references of seeds 0, 1 and 2 that is
usable and passes the examples.

    python -m verifier.analysis.checked_reference prepare            -> results/refs-<set>/ (saved references as "candidates") and results/gen-examples-refs-<set>/
    scripts/chains/examples_chain.sh push | fetch refs-heldout refs-mbpp150 refs-mbpp126        CI only, no model calls
    python -m verifier.analysis.checked_reference score --out reports/checked-reference
    python -m verifier.analysis.checked_reference older              the same rule on the 140 older problems (second plan)
    python -m verifier.analysis.checked_reference seeds              the main question again with all three references of the 7B per problem (added 2026-12-31, after `score`)

Main question: does the 7B's checked reference beat the examples alone (MCC, seed 0, benchmark labels, 95% bootstrap over problems)?

Added after these numbers: the same without the problems whose reference is a near-copy of the official solution (`recall_similarity`), and the cost of the rules
when a false accept costs k times as much as a false reject (as in `error_costs`).
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from verifier.analysis.compare import load_items
from verifier.analysis.error_costs import K, errors, spans
from verifier.analysis.metrics import Item
from verifier.analysis.multiplicity import both, confusion
from verifier.analysis.open_models import HE, MB, PLAIN, REF, RUNS, SWAPPED
from verifier.analysis.statement_examples import BOOT, PAIRS, _ok, after, alone, passed, rates, versus
from verifier.strategies.exec_based import extract_code

HAIKU = "Haiku's code, held-out"
# set of references -> (candidate set whose examples are used, generation runs that hold the references)
SETS = {"refs-heldout": ("heldout-mac-q15b", ["gen-heldout-mac-x7b", "gen-heldout-mac-x14b", "gen-heldout-mac-xds", "gen-heldout-claude-haiku", "gen-heldout-claude-sonnet", "gen-heldout-claude", "gen-heldout-haiku-gen-xopus"]),
        "refs-mbpp150": ("mbpp150-unseen-q15b", ["gen-mbpp150-unseen-x7b", "gen-mbpp150-unseen-x7b-s12", "gen-mbpp150-unseen-x14b", "gen-mbpp150-unseen-xds"]),
        "refs-mbpp126": ("mbpp126-rest-q15b", ["gen-mbpp126-rest-x7b", "gen-mbpp126-rest-x7b-s12", "gen-mbpp126-rest-x14b", "gen-mbpp126-rest-xds"]),
        # tried last (second plan of 2026-12-30)
        "refs-pilot": ("pilot-mac-q15b", ["gen-pilot-mac-x7b", "gen-pilot-mac-x14b"]),
        "refs-mbpp100": ("mbpp100-mac-q15b", ["gen-mbpp100-mac-x7b"]),
        "refs-makers-he": ("heldout-mac-q15b", ["gen-heldout-mac-xgemma", "gen-heldout-mac-xministral", "gen-heldout-mac-xphi"])}  # for `more_makers`
CANDIDATES = {HE: ["heldout-mac-q15b"], MB: ["mbpp150-unseen-q15b", "mbpp126-rest-q15b"], HAIKU: ["heldout-haiku-gen"]}
WHERE = {HE: ["refs-heldout"], MB: ["refs-mbpp150", "refs-mbpp126"], HAIKU: ["refs-heldout"]}
ROWS = {**PAIRS, ("7B", HAIKU): ["verify-heldout-haiku-gen-x7b"], ("Claude Opus", HAIKU): ["verify-heldout-haiku-gen-xopus"]}
OLDER = {"7B, 140 older problems": (["verify-pilot-mac-x7b", "verify-mbpp100-mac-x7b"], ["pilot-mac-q15b", "mbpp100-mac-q15b"], ["refs-pilot", "refs-mbpp100"]),
         "14B, 40 pilot problems": (["verify-pilot-mac-x14b"], ["pilot-mac-q15b"], ["refs-pilot"]),
         "7B, all 539 problems": (["verify-pilot-mac-x7b", "verify-mbpp100-mac-x7b", *RUNS["7B", HE], *RUNS["7B", MB]], ["pilot-mac-q15b", "mbpp100-mac-q15b", *CANDIDATES[HE], *CANDIDATES[MB]], ["refs-pilot", "refs-mbpp100", *WHERE[HE], *WHERE[MB]])}
PRICE = 2  # fixed in the second plan: a missed bug costs twice as much as a needless rejection
SAME = {"gen-heldout-haiku-gen-x7b": "gen-heldout-mac-x7b"}  # the 7B's references for both kinds of code are the same texts


def _jl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.open() if line.strip()]


def prepare(results: str, names: list[str] | None = None) -> dict:
    from verifier.analysis.recall_similarity import official
    entry, R, made = {k: v[1] for k, v in official().items()}, Path(results), {}
    for name, (source, runs) in ((k, v) for k, v in SETS.items() if (k in names if names else all((R / r / "log.jsonl").exists() for r in v[1]))):
        d, g = R / name, R / f"gen-examples-{name}"
        d.mkdir(exist_ok=True)
        g.mkdir(exist_ok=True)
        rows = []
        for run in runs:
            files = [f for f in (R / run / "artefact_checks.jsonl", R / run / "artefact_checks.v2.jsonl") if f.exists()]  # the pilot keeps the second version apart
            right = {(r["problem_id"], r["seed"]): bool(r["canonical_accepted"]) for f in files for r in _jl(f) if r["strategy"] == REF}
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


def shares(x: dict[str, float], base: dict[str, float], chance: dict[str, float], best: dict[str, float]) -> dict:
    """Share of problems solved, the difference from the examples, and the share of the possible gain that is captured (0: chance, 1: an oracle), each with its 95% interval."""
    p = sorted(x)
    a, b, lo, hi = (np.array([y[k] for k in p]) for y in (x, base, chance, best))
    i = np.random.default_rng(2026).integers(0, len(p), (BOOT, len(p)))
    q = lambda v: [float(z) for z in np.percentile(v, [2.5, 97.5])]
    return {"solved": float(a.mean()), "minus examples": float((a - b).mean()), "ci": q((a - b)[i].mean(1)),
            "captured": float((a - lo).mean() / (hi - lo).mean()), "captured ci": q((a - lo)[i].mean(1) / (hi - lo)[i].mean(1))}


def costs(rule: list[Item], rivals: dict[str, list[Item]]) -> dict:
    """k at which the rule is cheaper than each rival, by the estimate and clearly (95% interval of the difference below zero), and the share of accepted programs that are wrong."""
    price, out = np.stack([K, np.ones_like(K)]), {}
    share = lambda t: float(t[2] / (t[0] + t[2]))
    clear_all, lead_all = np.ones(len(K), bool), np.ones(len(K), bool)
    for name, items in rivals.items():
        x = both(confusion(rule), confusion(items))
        w = np.random.default_rng(2026).multinomial(len(x), np.full(len(x), 1 / len(x)), size=BOOT)
        d = errors(x[:, :4]) - errors(x[:, 4:])
        lead, clear = d.sum(0) @ price < 0, np.percentile((w @ d) @ price, 97.5, axis=0) < 0
        out[name] = {"cheaper": spans(K, lead), "clearly": spans(K, clear), "wrong among accepted": share(x[:, 4:].sum(0))}
        lead_all, clear_all = lead_all & lead, clear_all & clear
    return {"wrong among accepted": share(np.array(list(confusion(rule).values()), float).sum(0)), "against": out, "cheapest of all": spans(K, lead_all), "clearly": spans(K, clear_all)}


def cost_at(a: list[Item], b: list[Item], k: float = PRICE) -> dict:
    """(k * false accepts + false rejects) of a minus those of b, for each 100 candidates, with the 95% interval over problems."""
    x = both(confusion(a), confusion(b))
    w = np.random.default_rng(2026).multinomial(len(x), np.full(len(x), 1 / len(x)), size=BOOT)
    d, n = (errors(x[:, :4]) - errors(x[:, 4:])) @ [k, 1], x[:, :4].sum(1)
    return {"diff": float(100 * d.sum() / n.sum()), "ci": [float(q) for q in np.percentile(100 * (w @ d) / (w @ n), [2.5, 97.5])]}


def switch_price(a: list[Item], b: list[Item]) -> dict | None:
    """The price k of a missed bug, in needless rejections, at which rules a and b cost the same, where a rejects less correct code and b misses fewer bugs.
    Below it a is cheaper, above it b. With the 95% interval over problems. None if the two rules do not differ in this way."""
    x = both(confusion(a), confusion(b))
    w = np.random.default_rng(2026).multinomial(len(x), np.full(len(x), 1 / len(x)), size=BOOT)
    d = errors(x[:, :4]) - errors(x[:, 4:])  # false accepts, false rejects
    if not (d.sum(0)[0] > 0 > d.sum(0)[1]):
        return None
    price = lambda t: -t[..., 1] / t[..., 0]
    t = w @ d
    with np.errstate(divide="ignore", invalid="ignore"):
        q = np.where(t[:, 0] > 0, price(t), np.inf)  # b no longer misses fewer bugs: a is cheaper at every price
    return {"price": float(price(d.sum(0))), "ci": [float(v) for v in np.percentile(q, [2.5, 97.5], method="nearest")]}  # the end can be infinite


def older(results: str = "results", only_right: bool = False) -> dict:
    """The rule on the problems it was not made or tried on (second plan)."""
    out = {}
    for name, (runs, candidates, where) in OLDER.items():
        ok, refs = passed(results, candidates, only_right), passed(results, where, only_right)
        tags = {f"{r.replace('verify-', 'gen-')}-s0" for r in runs}
        good = {p: next(x for c, x in m.items() if c in tags) for p, m in refs.items() if any(c in tags for c in m)}
        ref = load_items(results, runs, REF, 0)
        if missing := {split(i)[0] for i in ref} & set(ok) - set(good):
            raise ValueError(f"{name}: no example result for the references of {sorted(missing)[:3]}")
        right = {r["problem_id"]: r["correct"] for n in where for r in _jl(Path(results) / n / "corpus.jsonl") if r["candidate_id"] in tags}
        E, C, U = alone(ref, ok), checked(ref, ok, good), after(ref, ok)
        rules = {"examples": E, "reference": ref, "examples, then reference": U, "checked": C}
        for s, order in ((SWAPPED, "INCORRECT first"), (PLAIN, "CORRECT first")):
            read = load_items(results, runs, s, 0)
            rules |= {f"reading, {order}": read, f"examples, then reading, {order}": after(read, ok)}
        out[name] = {"problems": len({i.problem_id for i in ref}), "incorrect candidates": sum(not i.correct for i in ref), "rates": {k: rates(x) for k, x in rules.items()},
                     "references": {n: {"all": sum(right[p] is y for p in good), "pass the examples": sum(right[p] is y and good[p] for p in good)} for n, y in (("right", True), ("wrong", False))},
                     "cost, checked minus": {k: cost_at(C, x) for k, x in rules.items() if k != "checked"}, "mcc, checked minus": {k: versus(C, x) for k, x in rules.items() if k != "checked"},
                     "costs": costs(C, {k: rules[k] for k in ("examples", "examples, then reading, INCORRECT first", "examples, then reading, CORRECT first")}),
                     "price above which the unchecked rule is cheaper": switch_price(C, U)}
    return out


def first_sample(results: str = "results") -> dict:
    """The first MBPP+ sample, where Claude Opus also judged: what the 7B's checked reference reaches, and Opus by reading against it and against the examples (added last)."""
    where, tag = ["refs-mbpp100"], "gen-mbpp100-mac-x7b-s0"
    ok, refs = passed(results, ["mbpp100-mac-q15b"]), passed(results, where)
    C = checked(load_items(results, ["verify-mbpp100-mac-x7b"], REF, 0), ok, {p: m[tag] for p, m in refs.items() if tag in m})
    O = load_items(results, ["verify-mbpp100-claude"], SWAPPED, 0)
    E = alone(O, ok)
    return {"examples": rates(E), "7B, checked": rates(C), "Opus, reading": rates(O), "7B, checked, minus examples": versus(C, E), "Opus, reading, minus 7B, checked": versus(O, C),
            "cost, Opus, reading, minus examples": cost_at(O, E), "cost, 7B, checked, minus examples": cost_at(C, E)}


def older_markdown(r: dict) -> str:
    q = lambda x: f"{x['far']:.0%} / {x['frr']:.0%} / {x['mcc']:.2f}"
    c = lambda x, f: f"{x['diff']:{f}} [{x['ci'][0]:{f}}, {x['ci'][1]:{f}}]"
    span = lambda s: "never" if not s else ", ".join(f"{a:.2g} to {b:.2g}" for a, b in s)
    md = ["# The rule on the older problems (second plan)", "", f"Main question: is the 7B's checked reference cheaper than the examples alone on the 140 older problems, at k = {PRICE}? Cost: {PRICE} * false accepts + false rejects for each 100 candidates."]
    for name, d in r.items():
        a, w = d["references"]["right"], d["references"]["wrong"]
        md += ["", f"## {name}", "", f"{d['problems']} problems, {d['incorrect candidates']} incorrect candidates. References that pass the examples: {a['pass the examples']} of {a['all']} right ones, {w['pass the examples']} of {w['all']} wrong ones. "
               f"Clearly cheaper than the examples for k = {span(d['costs']['against']['examples']['clearly'])}.", "",
               "| rule | incorrect accepted / correct rejected / MCC | cost, checked minus this rule [95% CI] | MCC, checked minus this rule |", "|---|---|---|---|"]
        for k, x in d["rates"].items():
            md.append(f"| {k} | {q(x)} | " + ("- | - |" if k == "checked" else f"{c(d['cost, checked minus'][k], '+.1f')} | {c(d['mcc, checked minus'][k], '+.2f')} |"))
        if s := d["price above which the unchecked rule is cheaper"]:
            md += ["", f"Ignoring a reference that fails an example is cheaper than keeping it while a missed bug costs less than {s['price']:.1f} needless rejections [{s['ci'][0]:.1f}, {s['ci'][1]:.1f}]."]
    return "\n".join(md) + "\n"


def near_copies(results: str, runs: list[str]) -> set[str]:
    from verifier.analysis.recall_similarity import LIMIT, official, references, similarity, tokens
    S = official()
    return {p for (p, s), r in references(results, [g.replace("verify-", "gen-") for g in runs]).items() if s == 0 and (similarity(tokens(r["code"], "reference"), tokens(*S[p])) or 0) >= LIMIT}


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


def pooled(results: str, ok: dict, parts: list[tuple]) -> tuple[dict, list[Item]]:
    """The rule with several references per problem. parts: (references, verdicts, strategy, seeds, set with the examples' results on them, the name of seed k in it).
    Each reference counts as one more run over the same candidates, and the intervals are over problems. Also returns the verdicts of the rule."""
    rule, plain, first, per, count = [], [], [], {}, {n: {"all": 0, "pass the examples": 0} for n in ("right", "wrong")}
    for gen, run, strategy, seeds, where, tag in parts:
        refs = passed(results, [where])
        right = {(c["problem_id"], c["seed"]): c["canonical_accepted"] for c in _jl(Path(results) / gen / "artefact_checks.jsonl") if c["strategy"] == strategy}
        for k in seeds:
            items = load_items(results, [run], strategy, k)
            good = {p: m[tag.format(k)] for p, m in refs.items() if tag.format(k) in m}
            if missing := {split(i)[0] for i in items if i.verdict is not None} & set(ok) - set(good):
                raise ValueError(f"{run}, seed {k}: no example result for the references of {sorted(missing)[:3]}")
            for p in good:
                if (r := right.get((p, k))) is not None:
                    count["right" if r else "wrong"]["all"] += 1
                    count["right" if r else "wrong"]["pass the examples"] += good[p]
            same = lambda x: [Item(i.problem_id, f"{split(i)[1]}#s{k}", i.correct, i.verdict) for i in x]
            a, b = same(checked(items, ok, good)), same(alone(items, ok))
            rule += a; first += b; plain += same(items)
            seen = per.setdefault(k, ([], [])); seen[0].extend(a); seen[1].extend(b)
    return {"seeds": sorted(per), "references": count, "rates": {"examples": rates(first), "reference": rates(plain), "checked": rates(rule)}, "checked minus examples": versus(rule, first),
            "by seed": {k: {"checked": rates(a), "checked minus examples": versus(a, b)} for k, (a, b) in sorted(per.items())}}, rule


SEEDS = {HE: [("gen-heldout-mac-x7b", "verify-heldout-mac-x7b", REF, [0, 1, 2], "refs-heldout", "gen-heldout-mac-x7b-s{}")],
         MB: [(f"gen-{n}-x7b{x}", f"verify-{n}-x7b{x}", REF, k, where, f"gen-{n}-x7b{x}-s{{}}") for n, where in (("mbpp150-unseen", "refs-mbpp150"), ("mbpp126-rest", "refs-mbpp126")) for x, k in (("", [0]), ("-s12", [1, 2]))]}


def seeds_markdown(d: dict) -> str:
    q = lambda x: f"{x['far']:.0%} / {x['frr']:.0%} / {x['mcc']:.2f}"
    c = lambda x: f"{x['diff']:+.2f} [{x['ci'][0]:+.2f}, {x['ci'][1]:+.2f}]"
    L = ["# The 7B's checked reference with all three references per problem (added later, exploratory)", "", "Cells: incorrect code accepted / correct code rejected / MCC. Differences in MCC [95% CI over problems].", "",
         "| problems | examples alone | checked reference | checked minus examples | seed 0 | seed 1 | seed 2 | right references that pass the examples | wrong ones |", "|---|---|---|---|---|---|---|---|---|"]
    for b, x in d.items():
        n = lambda w: f"{x['references'][w]['pass the examples']} of {x['references'][w]['all']}"
        L.append(f"| {b} | {q(x['rates']['examples'])} | {q(x['rates']['checked'])} | {c(x['checked minus examples'])} | " + " | ".join(c(y["checked minus examples"]) for y in x["by seed"].values()) + f" | {n('right')} | {n('wrong')} |")
    return "\n".join(L) + "\n"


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
        rivals = {"examples": E}
        if (v, b) in RUNS:
            near = near_copies(results, runs)
            keep = lambda x: [i for i in x if split(i)[0] not in near]
            d["without near-copies"] = {"left out": len(near), "checked": rates(keep(C)), "examples": rates(keep(E)), "checked minus examples": versus(keep(C), keep(E))}
        picks = {"reference": [ref], "examples, then reference": [U, E], "checked": [C, E]}
        for s, name in ((SWAPPED, "INCORRECT first"), (PLAIN, "CORRECT first")):
            try:
                read = load_items(results, runs, s, 0)
            except (FileNotFoundError, ValueError):
                continue
            d[name] = {"reading": rates(read), "reference minus reading": versus(ref, read), "examples, then reading": rates(after(read, ok)), "examples, then reading, minus examples": versus(after(read, ok), E),
                       "checked minus examples, then reading": versus(C, after(read, ok))}
            rivals[f"examples, then reading, {name}"] = after(read, ok)
            picks |= {f"reading, {name}": [read], f"examples, then reading, {name}": [after(read, ok), E]}
        d["costs"] = costs(C, rivals)
        if by := seeds_of(results, v, b, runs):
            got, found, n = attempts([load_items(results, names, REF, s) for s, names in enumerate(by)], [good(names, s) for s, names in enumerate(by)])
            T = checked(got, ok, found)
            base = [Item(i.problem_id, i.candidate_id.split("#s")[0], i.correct, i.verdict) for i in E]
            d["new attempts"] = {**rates(T), "minus examples": versus(T, base), "references per problem": float(np.mean(list(n.values()))), "problems with a reference": sum(found.values())}
            picks["checked, new attempts"] = [T, base]
        base, chance, best = solved([E]), solved([[Item(i.problem_id, i.candidate_id, i.correct, True) for i in ref]]), solved([[Item(i.problem_id, i.candidate_id, i.correct, i.correct) for i in ref]])
        d["picking"] = {"random": float(np.mean(list(chance.values()))), "best possible": float(np.mean(list(best.values()))),
                        "examples": shares(base, base, chance, best), **{k: shares(solved(x), base, chance, best) for k, x in picks.items()}}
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
    md += ["", "## Without the near-copies of the official solutions (added later)", "", "| verifier, problems | left out | examples alone | checked reference | difference in MCC [95% CI] |", "|---|---|---|---|---|"]
    md += [f"| {k} | {x['left out']} | {q(x['examples'])} | {q(x['checked'])} | {c(x['checked minus examples'])} |" for k, d in r.items() if (x := d.get("without near-copies"))]
    span = lambda s: "never" if not s else ", ".join(f"{a:.2g} to {b:.2g}" for a, b in s)
    md += ["", "## When a false accept costs k times as much as a false reject (added later)", "", "k from 0.25 to 32. Clearly: the 95% interval of the difference in cost lies below zero.", "",
           "| verifier, problems | wrong among accepted: examples | checked | checked is cheaper than the examples for k | clearly | cheaper than the examples and both readings after them | clearly |", "|---|---|---|---|---|---|---|"]
    for k, d in r.items():
        x = d["costs"]
        e = x["against"]["examples"]
        md.append(f"| {k} | {e['wrong among accepted']:.1%} | {x['wrong among accepted']:.1%} | {span(e['cheaper'])} | {span(e['clearly'])} | {span(x['cheapest of all'])} | {span(x['clearly'])} |")
    md += ["", "## Choosing one of ten candidates", "", "Share of problems solved when one accepted candidate is picked at random, in %. In brackets: minus the examples alone, in points [95% CI].", "",
           "| verifier, problems | random | best possible | rule | solved | share of the possible gain [95% CI] |", "|---|---|---|---|---|---|"]
    for k, d in r.items():
        x = d["picking"]
        for name, y in x.items():
            if isinstance(y, dict):
                md.append(f"| {k} | {100 * x['random']:.1f} | {100 * x['best possible']:.1f} | {name} | {100 * y['solved']:.1f}" + ("" if name == "examples" else f" ({100 * y['minus examples']:+.1f} [{100 * y['ci'][0]:+.1f}, {100 * y['ci'][1]:+.1f}])") + f" | {y['captured']:.2f} [{y['captured ci'][0]:.2f}, {y['captured ci'][1]:.2f}] |")
    return "\n".join(md) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.checked_reference")
    ap.add_argument("mode", choices=("prepare", "score", "older", "seeds"))
    ap.add_argument("names", nargs="*", help="prepare: only these sets")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/checked-reference")
    a = ap.parse_args(argv)
    if a.mode == "prepare":
        print(prepare(a.results, a.names))
        return
    if a.mode == "seeds":
        rep = {b: pooled(a.results, passed(a.results, CANDIDATES[b]), parts)[0] for b, parts in SEEDS.items()}
        Path(a.out).mkdir(parents=True, exist_ok=True)
        (Path(a.out) / "three_seeds.json").write_text(json.dumps(rep, indent=1))
        (Path(a.out) / "three_seeds.md").write_text(text := seeds_markdown(rep))
        print(text)
        return
    if a.mode == "older":
        rep, right, first = older(a.results), older(a.results, True), first_sample(a.results)
        text = older_markdown(rep) + "\n# Without the examples that the official solution fails\n" + older_markdown(right).split("\n", 3)[3]
        show = lambda x: f"{x['far']:.0%} / {x['frr']:.0%} / {x['mcc']:.2f}" if "far" in x else f"{x['diff']:+.2f} [{x['ci'][0]:+.2f}, {x['ci'][1]:+.2f}]"
        text += f"\n# The first MBPP+ sample, 100 problems, with Claude Opus (added last)\n\nIncorrect accepted / correct rejected / MCC, differences in MCC, and costs for each 100 candidates at k = {PRICE}.\n\n| | |\n|---|---|\n" + "".join(f"| {k} | {show(x)} |\n" for k, x in first.items())
        Path(a.out).mkdir(parents=True, exist_ok=True)
        (Path(a.out) / "older_problems.json").write_text(json.dumps({"as stated": rep, "without wrong examples": right, "first MBPP+ sample": first}, indent=2))
        (Path(a.out) / "older_problems.md").write_text(text)
        print(text)
        return
    with ProcessPoolExecutor(2) as both:  # the two halves do not depend on each other
        rep, right = both.map(score, [a.results] * 2, [False, True])
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    text = to_markdown(rep) + "\n# Without the examples that the official solution fails\n\n" + to_markdown(right).split("\n", 2)[2]
    (out / "checked_reference.json").write_text(json.dumps({"as stated": rep, "without wrong examples": right}, indent=2))
    (out / "checked_reference.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
