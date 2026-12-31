"""Two people judge the failures that the AI raters disputed. Written on 2026-12-31, before either of them had answered.

A private page shows a problem's text, one failing call, the value that the benchmark expects and the program's own, and asks whether the text settles that the
benchmark is right. "Yes" is a genuine failure. "The text doesn't say", "the text says something else" and "this input isn't allowed" are contested, the same rule
as for the AI raters. The page holds every failure that an AI rater disputed in the three main sets, mixed with some that none disputed. Each person answers alone
and sees neither the raters' labels nor the other person's answers.

    python -m verifier.analysis.hand_check --answers FILE --key FILE --author INITIALS --other INITIALS --out reports/hand-check

The answers as the page saved them have initials and notes, so they stay private, and so does the key. The report says "the author" and "the other person".

Fixed before any answer:
  main rule    a failure is contested if both people say so. The wide rule needs only one of them. Each person alone is given as well.
  not shown    a failure that was not on the page keeps the first AI rater's label. None of those is contested.
  unanswered   a case that one of them left blank keeps the first AI rater's label too, and is left out of the counts.
  doubts       the counts are repeated without answers marked "not sure", and without those marked "seen before".
Nobody changes an answer afterwards, and the two do not settle their differences.
"""
from __future__ import annotations

import argparse
import copy
import json
import random
from pathlib import Path

from verifier.analysis import label_sensitivity as ls
from verifier.analysis.second_rater import kappa

ANSWERS = {"yes": "genuine", "silent": "contested", "against": "contested", "outside": "contested"}
AUTHOR, OTHER = "the author", "the other person"
RULES = ("both people", "either person", AUTHOR, OTHER)
SETS = {"HumanEval+ held-out, code by the 1.5B": "heldout-mac-q15b", "MBPP+ first 100, code by the 1.5B": "mbpp100-mac-q15b", "HumanEval+ held-out, code by Claude Haiku": "heldout-haiku-gen"}
HAIKU = {"7B": "verify-heldout-haiku-gen-x7b", "Claude Opus": "verify-heldout-haiku-gen-xopus"}
BY_LABEL = {"7B, HumanEval+": "verify-heldout-mac-x7b", "7B, MBPP+ first 100": "verify-mbpp100-mac-x7b", "Claude Opus, HumanEval+": "verify-heldout-claude", "Claude Opus, MBPP+ first 100": "verify-mbpp100-claude"}
HOW = {"reading": "direct-swapped", "reference": "diffref-v2"}


def people(docs: list[dict]) -> dict[str, dict[int, dict]]:
    """Initials -> question -> answer. Somebody who used two devices has two documents, and the later answer to a question counts."""
    out: dict = {}
    for d in docs:
        mine = out.setdefault(d["who"].upper(), {})
        for q, a in d["answers"].items():
            if a.get("a") and a.get("t", 0) >= mine.get(int(q), {}).get("t", -1):
                mine[int(q)] = {"label": ANSWERS[a["a"]], "how": a["a"], "unsure": bool(a.get("u")), "seen": bool(a.get("s")), "t": a.get("t", 0)}
    return out


def shown(key: list[dict], cases: list[dict], reports: Path) -> list[dict]:
    """The questions of the page with the labels that each AI rater and the rule without a rater give to the same failing test. That rule was not run on the pilot problems (None)."""
    by, probe = {c["case"]: c for c in cases}, json.loads((reports / "reference-probe/reference_probe.json").read_text())["cases"]
    fresh = {n: {x["case"]: x["label"] for x in json.loads((reports / f"label-agreement/rater_{f}.json").read_text())} for n, f in (("fresh Claude Opus", "a"), ("Claude Sonnet", "b"))}
    ok = lambda x: 2 * x["usable"] >= x["references"] and 2 * x["match"] > x["usable"] > 0
    out = []
    for k in key:
        c = by[k["packet_case"]]
        r = probe.get(f"{c['problem']} {c['suite']}#{c['index']}")
        rule = lambda *who: None if r is None else "genuine" if any(ok(r[w]) for w in who) else "contested"
        labels = {"first AI rater": c["rater1"], **{n: v[c["case"]] for n, v in fresh.items()}, "Claude's references": rule("frontier"), "Claude's or the 7B's references": rule("frontier", "7B")}
        out.append({"q": k["q"], "test": (c["problem"], c["suite"], c["index"]), "labels": labels})
    return out


def says(rule: str, a: dict, b: dict) -> bool:
    """Is a failure contested by this rule, given the author's and the other person's answer?"""
    x, y = a["label"] == "contested", b["label"] == "contested"
    return {"both people": x and y, "either person": x or y, AUTHOR: x, OTHER: y}[rule]


def share(rows: list[tuple[str, bool]], n_boot: int = 2000) -> dict:
    """[(problem, contested?)] -> count and share, with a 95% interval that resamples problems."""
    by: dict = {}
    for p, v in rows:
        by.setdefault(p, []).append(v)
    rng, ps, bs = random.Random(0), sorted(by), []
    for _ in range(n_boot if ps else 0):
        v = [x for p in rng.choices(ps, k=len(ps)) for x in by[p]]
        bs.append(sum(v) / len(v))
    bs.sort()
    n = len(rows)
    return {"contested": sum(v for _, v in rows), "of": n, "problems": len(ps), "share": sum(v for _, v in rows) / n if n else None, "ci": [bs[int(.025 * (n_boot - 1))], bs[int(.975 * (n_boot - 1))]] if bs else None}


def counts(items: list[dict], A: dict, B: dict) -> dict:
    out = {}
    for name, keep in (("all", lambda a, b: True), ("without unsure answers", lambda a, b: not (a["unsure"] or b["unsure"])), ("without cases seen before", lambda a, b: not (a["seen"] or b["seen"]))):
        rows = [(x, A[x["q"]], B[x["q"]]) for x in items if x["q"] in A and x["q"] in B and keep(A[x["q"]], B[x["q"]])]
        out[name] = {g: {r: share([(x["test"][0], says(r, a, b)) for x, a, b in rows if (x["labels"]["first AI rater"] == "contested") == want]) for r in RULES}
                     for g, want in (("disputed by the first AI rater", True), ("not disputed", False))}
    return out


def agreement(items: list[dict], A: dict, B: dict) -> dict:
    both = [x for x in items if x["q"] in A and x["q"] in B]
    lab = {AUTHOR: [A[x["q"]]["label"] for x in both], OTHER: [B[x["q"]]["label"] for x in both]}
    lab.update({n: [x["labels"][n] if x["labels"][n] in ("contested", None) else "genuine" for x in both] for n in items[0]["labels"]})
    out = {}
    for p, n in [(AUTHOR, OTHER)] + [(p, n) for p in (AUTHOR, OTHER) for n in items[0]["labels"]]:
        x, y = zip(*[(a, b) for a, b in zip(lab[p], lab[n]) if b])
        out[f"{p} / {n}"] = {"cases": len(x), "agreement": sum(a == b for a, b in zip(x, y)) / len(x), "kappa": kappa(x, y)}
    return out


def relabel(base: dict, items: list[dict], A: dict, B: dict, rule: str) -> dict:
    """The label file with the people's labels in place of the first rater's, wherever both have answered."""
    L = copy.deepcopy(base)
    for x in items:
        if x["q"] in A and x["q"] in B:
            p, suite, i = x["test"]
            new = "contested" if says(rule, A[x["q"]], B[x["q"]]) else "genuine"
            for d, k in ((L["labels"], f"{p}#{i}" if suite == "plus" else None), (L["haiku_labels"], f"{p} {suite}#{i}")):
                if k in d and d[k]["label"] != "slow":
                    d[k]["label"] = new
    return L


def main_results(results: str, cases: list[dict], L: dict) -> dict:
    """What the main comparisons, the contested shares and the accepted bugs become with the labels L."""
    lab = lambda c: L["haiku_labels"][f"{c['problem']} {c['suite']}#{c['index']}"]["label"] if c["group"] == "heldout-haiku-gen" else L["labels"][f"{c['problem']}#{c['index']}"]["label"]
    out: dict = {"contested share": {}, "comparisons": {}, "code by Haiku, uncontested": {}, "accepted, by label": {}}
    for name, g in SETS.items():
        cs = [c for c in cases if c["group"] == g and c["rater1"]]
        out["contested share"][name] = {"candidates": sum(c["candidates"] for c in cs if lab(c) == "contested"), "of": sum(c["candidates"] for c in cs), "tests": sum(lab(c) == "contested" for c in cs), "of tests": len(cs)}
    for name, (ra, sa, rb, sb, seeds) in ls.TESTS.items():
        X, Y = ls.load(results, ra, sa, seeds, L), ls.load(results, rb, sb, seeds, L)
        c = ls.compare(X, Y, ("contested",))
        acc = [v for v in Y.values() if v[0] != "correct" and v[1]]
        out["comparisons"][name] = {"mcc_diff": c["mcc_diff"], "mcc_ci": c["mcc_ci"], "accepted by the second": len(acc), "of these contested": sum(v[0] == "contested" for v in acc)}
    for v, run in HAIKU.items():
        for how, s in HOW.items():
            xs = [a for lab_, a in ls.load(results, [run], s, [0], L).values() if lab_ not in ("correct", "contested")]
            out["code by Haiku, uncontested"][f"{v} {how}"] = {"accepted": sum(xs), "of": len(xs)}
    for v, run in BY_LABEL.items():
        for how, s in HOW.items():
            X = ls.load(results, [run], s, [0, 1, 2], L).values()
            out["accepted, by label"][f"{v}, {how}"] = {k: {"accepted": sum(a for l_, a in X if l_ == k), "of": sum(l_ == k for l_, _ in X)} for k in ("obvious", "genuine", "contested", "slow")}
    return out


def build(docs: list[dict], key: list[dict], author: str, other: str, results: str = "results", reports: str = "reports") -> dict:
    P, cases, R = people(docs), json.loads(Path(results, "label_agreement/key.json").read_text()), Path(reports)
    A, B, items = P[author.upper()], P[other.upper()], shown(key, cases, R)
    on = {x["test"] for x in items}
    hidden = [c["case"] for c in cases if c["group"] in SETS.values() and c["rater1"] == "contested" and (c["problem"], c["suite"], c["index"]) not in on]
    if hidden:
        raise ValueError(f"disputed by the first rater, but not on the page: {hidden}")
    base = json.loads((R / "subtle-review/labels.json").read_text())
    out = {"people": {n: {"answered": len(X), "of": len(items), "not sure": sum(x["unsure"] for x in X.values()), "seen before": sum(x["seen"] for x in X.values()),
                          "answers": {h: sum(x["how"] == h for x in X.values()) for h in ANSWERS}} for n, X in ((AUTHOR, A), (OTHER, B))},
           "both answered": sum(x["q"] in A and x["q"] in B for x in items), "counts": counts(items, A, B), "agreement": agreement(items, A, B),
           "rules": {"first AI rater": main_results(results, cases, base)}}
    out["rules"].update({r: main_results(results, cases, relabel(base, items, A, B, r)) for r in RULES})
    return out


def markdown(d: dict) -> str:
    f = lambda x: f"{x['contested']} of {x['of']}" + (f" ({100 * x['share']:.0f}% [{100 * x['ci'][0]:.0f}, {100 * x['ci'][1]:.0f}])" if x["ci"] else "")
    pc = lambda x: f"{x['accepted']} of {x['of']}" + (f" ({100 * x['accepted'] / x['of']:.0f}%)" if x["of"] else "")
    L = ["# Two people judge the disputed failures", "", "Rules fixed on 2026-12-31, before either had answered (`src/verifier/analysis/hand_check.py`). 95% bootstrap over problems.", ""]
    L += [f"- {n}: {p['answered']} of {p['of']} answered, {p['not sure']} not sure, {p['seen before']} seen before; " + ", ".join(f"{k} {v}" for k, v in p["answers"].items()) for n, p in d["people"].items()] + [""]
    for name, c in d["counts"].items():
        L += [f"## Called contested ({name})", "", "| failures | " + " | ".join(RULES) + " |", "|---" * 5 + "|"] + [f"| {g} | " + " | ".join(f(x[r]) for r in RULES) + " |" for g, x in c.items()] + [""]
    L += ["## Agreement, contested or not", "", "The cases were chosen because they are disputed, so these numbers do not hold for all failures.", "", "| pair | cases | same | kappa |", "|---|---|---|---|"]
    L += [f"| {k} | {v['cases']} | {100 * v['agreement']:.0f}% | {v['kappa']:.2f} |" for k, v in d["agreement"].items()] + ["", "## The main comparisons without contested failures", ""]
    tests = list(d["rules"]["first AI rater"]["comparisons"])
    L += ["| rule | " + " | ".join(tests) + " |", "|---" * (len(tests) + 1) + "|"]
    L += [f"| {r} | " + " | ".join(f"{x['comparisons'][t]['mcc_diff']:+.2f} [{x['comparisons'][t]['mcc_ci'][0]:.2f}, {x['comparisons'][t]['mcc_ci'][1]:.2f}]" for t in tests) + " |" for r, x in d["rules"].items()]
    L += ["", "| rule | " + " | ".join(f"contested, {s}" for s in SETS) + " | Opus's false accepts by reading (held-out) that are contested |", "|---" * (len(SETS) + 2) + "|"]
    L += [f"| {r} | " + " | ".join(f"{x['contested share'][s]['candidates']} of {x['contested share'][s]['of']} candidates" for s in SETS) + f" | {x['comparisons']['F1 Opus held-out s0']['of these contested']} of {x['comparisons']['F1 Opus held-out s0']['accepted by the second']} |" for r, x in d["rules"].items()]
    hs = list(d["rules"]["first AI rater"]["code by Haiku, uncontested"])
    L += ["", "| rule | " + " | ".join(f"{h}, Haiku's code" for h in hs) + " |", "|---" * (len(hs) + 1) + "|"] + [f"| {r} | " + " | ".join(pc(x["code by Haiku, uncontested"][h]) for h in hs) + " |" for r, x in d["rules"].items()]
    vs = list(d["rules"]["first AI rater"]["accepted, by label"])
    L += ["", "Genuine subtle bugs accepted (seeds 0-2).", "", "| rule | " + " | ".join(vs) + " |", "|---" * (len(vs) + 1) + "|"] + [f"| {r} | " + " | ".join(pc(x["accepted, by label"][v]["genuine"]) for v in vs) + " |" for r, x in d["rules"].items()]
    return "\n".join(L) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.hand_check")
    for n in ("answers", "key", "author", "other"):
        ap.add_argument(f"--{n}", required=True)
    ap.add_argument("--results", default="results")
    ap.add_argument("--reports", default="reports")
    ap.add_argument("--out", default="reports/hand-check")
    a = ap.parse_args(argv)
    docs = json.loads(Path(a.answers).read_text())
    d = build([x.get("data", x) for x in (docs["docs"] if isinstance(docs, dict) else docs)], json.loads(Path(a.key).read_text())["key"], a.author, a.other, a.results, a.reports)
    o = Path(a.out)
    o.mkdir(parents=True, exist_ok=True)
    (o / "hand_check.json").write_text(json.dumps(d, indent=1) + "\n")
    (o / "hand_check.md").write_text(markdown(d))
    print(markdown(d))


if __name__ == "__main__":
    main()
