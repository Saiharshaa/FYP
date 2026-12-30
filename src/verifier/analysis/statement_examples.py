"""What do the examples in the problem statement catch without any model? (plan of 2026-12-30 in the notebook, fixed before any number; exploratory)

Every MBPP+ statement shows one assert, and most HumanEval+ statements show calls with their results. Running them is free, so a verifier is worth having only
if it adds something. The rule here: reject a candidate that fails an example, accept every other one, also when the statement shows none.

    python -m verifier.analysis.statement_examples prepare           -> results/gen-examples-<corpus>/ (the examples as "self-tests")
    scripts/chains/examples_chain.sh push | fetch                    CI only, no model calls
    python -m verifier.analysis.statement_examples score --out reports/statement-examples

`by_script` reads the examples. BY_HAND holds those that a script cannot read, typed from the statement. `prepare` runs all of them on the official solutions
first and lists every one that fails: a copying mistake is corrected here, a mistake in the statement is kept, because a user would run it too.

Main question: once the examples have been run, is the reference still more reliable than reading? MCC of "examples, then reference" minus MCC of "examples,
then reading", seed 0, benchmark labels, no verdict = reject, 95% bootstrap over problems. Second: do they beat the examples alone?
"""
from __future__ import annotations

import argparse
import ast
import doctest
import json
import re
from dataclasses import asdict
from pathlib import Path

import numpy as np

from verifier.analysis.compare import load_items
from verifier.analysis.metrics import Item
from verifier.analysis.multiplicity import both, confusion, mcc
from verifier.analysis.open_models import HE, MB, PLAIN, REF, RUNS, SWAPPED
from verifier.harness.exec_verify import ARTEFACT
from verifier.harness.runlog import LogRecord, _now
from verifier.harness.verify import load_corpus

CORPORA = ("heldout-mac-q15b", "mbpp150-unseen-q15b", "mbpp126-rest-q15b", "pilot-mac-q15b", "mbpp100-mac-q15b", "heldout-haiku-gen")
PAIRS = {**RUNS, ("Claude Haiku", HE): ["verify-heldout-claude-haiku"], ("Claude Sonnet", HE): ["verify-heldout-claude-sonnet"], ("Claude Opus", HE): ["verify-heldout-claude"]}
BOOT = 10_000
NONE = {"HumanEval/38", "HumanEval/41", "HumanEval/50", "HumanEval/83"}  # statements without any example
BY_HAND = {
    "HumanEval/68": ["pluck([4,2,3]) == [2, 1]", "pluck([1,2,3]) == [2, 1]", "pluck([]) == []", "pluck([5, 0, 3, 0, 4, 2]) == [0, 1]"],
    "HumanEval/78": ['hex_key("AB") == 1', 'hex_key("1077E") == 2', 'hex_key("ABED1A33") == 4', 'hex_key("123456789ABCDEF0") == 6', 'hex_key("2020") == 2'],
    "HumanEval/80": ['is_happy("a") == False', 'is_happy("aa") == False', 'is_happy("abcd") == True', 'is_happy("aabb") == False', 'is_happy("adb") == True', 'is_happy("xyy") == False'],
    "HumanEval/81": ["numerical_letter_grade([4.0, 3, 1.7, 2, 3.5]) == ['A+', 'B', 'C-', 'C', 'A-']"],
    "HumanEval/84": ['solve(1000) == "1"', 'solve(150) == "110"', 'solve(147) == "1100"'],
    "HumanEval/94": ["skjkasdkd([0,3,2,1,3,5,7,4,5,5,5,2,181,32,4,32,3,2,32,324,4,3]) == 10", "skjkasdkd([1,0,1,8,2,4597,2,1,3,40,1,2,1,2,4,2,5,1]) == 25",
                     "skjkasdkd([1,3,1,32,5107,34,83278,109,163,23,2323,32,30,1,9,3]) == 13", "skjkasdkd([0,724,32,71,99,32,6,0,5,91,83,0,5,6]) == 11",
                     "skjkasdkd([0,81,12,3,1,21]) == 3", "skjkasdkd([0,8,1,2,1,7]) == 7"],
    "HumanEval/105": ['by_length([2, 1, 1, 4, 5, 8, 2, 3]) == ["Eight", "Five", "Four", "Three", "Two", "Two", "One", "One"]', "by_length([]) == []", "by_length([1, -1 , 55]) == ['One']"],
    "HumanEval/107": ["even_odd_palindrome(3) == (1, 2)", "even_odd_palindrome(12) == (4, 6)"],
    "HumanEval/112": ["reverse_delete('abcde', 'ae') == ('bcd',False)", "reverse_delete('abcdef', 'b') == ('acdef',False)", "reverse_delete('abcdedcba', 'ab') == ('cdedc',True)"],
    "HumanEval/115": ["max_fill([[0,0,1,0], [0,1,0,0], [1,1,1,1]], 1) == 6", "max_fill([[0,0,1,1], [0,0,0,0], [1,1,1,1], [0,1,1,1]], 2) == 5", "max_fill([[0,0,0], [0,0,0]], 5) == 0"],
    "HumanEval/116": ["sort_array([1, 5, 2, 3, 4]) == [1, 2, 3, 4, 5]", "sort_array([-2, -3, -4, -5, -6]) == [-6, -5, -4, -3, -2]", "sort_array([1, 0, 2, 3, 4]) == [0, 1, 2, 3, 4]"],  # the last "==" is missing
    "HumanEval/120": ["maximum([-3, -4, 5], 3) == [-4, -3, 5]", "maximum([4, -4, 4], 2) == [4, 4]", "maximum([-3, 2, 1, 2, -1, -2, 1], 1) == [2]"],
    "HumanEval/122": ["add_elements([111,21,3,4000,5,6,7,8,9], 4) == 24"],
    "HumanEval/129": ["minPath([ [1,2,3], [4,5,6], [7,8,9]], 3) == [1, 2, 1]", "minPath([ [5,9,3], [4,1,6], [7,8,2]], 1) == [1]"],
    "HumanEval/130": ["tri(3) == [1, 3, 2, 8]"],  # the other lines define the sequence, they are not calls of the function
    "HumanEval/133": ["sum_squares([1,2,3]) == 14", "sum_squares([1,4,9]) == 98", "sum_squares([1,3,5,7]) == 84", "sum_squares([1.4,4.2,0]) == 29", "sum_squares([-2.4,1,1]) == 6"],
    "HumanEval/142": ["sum_squares([1,2,3]) == 6", "sum_squares([]) == 0", "sum_squares([-1,-5,2,-1,-5]) == -126"],
    "HumanEval/143": ['words_in_sentence("This is a test") == "is"', 'words_in_sentence("lets go for swimming") == "go for"'],
    "HumanEval/147": ["get_max_triples(5) == 1"],
    "HumanEval/149": ['sorted_list_sum(["aa", "a", "aaa"]) == ["aa"]', 'sorted_list_sum(["ab", "a", "aaa", "cd"]) == ["ab", "cd"]'],
    "HumanEval/158": ['find_max(["name", "of", "string"]) == "string"', 'find_max(["name", "enam", "game"]) == "enam"', 'find_max(["aaaaaaa", "bb" ,"cc"]) == "aaaaaaa"'],
    "HumanEval/160": ["do_algebra(['+', '*', '-'], [2, 3, 4, 5]) == 9"],
}
RESULT = re.compile(r"\s*(?:#\s*)?(?:==>|=>|==|➞|->|=|returns|should return)\s*([^\n]+)")


def _value(text: str) -> str | None:
    """The result at the start of a line, as Python: the longest beginning that is a literal. In "2 - 1 = 1" the value stands last."""
    text = re.sub(r"\btrue\b", "True", re.sub(r"\bfalse\b", "False", text.rsplit(" = ", 1)[-1])).strip()
    for end in range(len(text), 0, -1):
        try:
            start = text[:end].strip()
            ast.literal_eval(start)
            value = ast.get_source_segment(start, ast.parse(start, mode="eval").body)  # without a comment behind it
            return value if re.fullmatch(r"[\s.,]*(?:[#(].*|\w[\w ,]*)?", text[end:]) else None
        except (ValueError, SyntaxError, TypeError):
            continue
    return None


def _calls(doc: str, entry: str) -> list[str]:
    """Every call of the function in the text that is followed by a sign for "gives" and a value."""
    out = []
    for m in re.finditer(rf"\b{re.escape(entry)}\s*\(", doc):
        depth, quote, i = 1, "", m.end()
        while depth and i < len(doc):
            ch = doc[i]
            quote = ("" if ch == quote else quote) if quote else (ch if ch in "'\"" else "")
            depth += 0 if quote or ch in "'\"" else (ch in "([{") - (ch in ")]}")
            i += 1
        r = RESULT.match(doc, i)
        value = _value(r.group(1)) if r else None
        if value is not None:
            out.append(f"{' '.join(doc[m.start():i].split(chr(10)))} == {value}")
    return out


def by_script(problem: dict) -> list[str]:
    """The examples of a statement as Python conditions (without the word assert)."""
    prompt, entry = problem["prompt"], problem["entry_point"]
    if f"def {entry}" not in prompt:  # MBPP+: a sentence and one assert
        return [ast.unparse(n.test) for n in ast.parse("\n".join(x for x in prompt.split("\n") if x.startswith("assert "))).body]
    doc = prompt[prompt.rindex(f"def {entry}"):].split("\n", 1)[1]
    if ">>>" in doc:
        parts = doc.replace("'''", '"""').split('"""')
        found = [(e.source.strip(), e.want.strip()) for e in doctest.DocTestParser().get_examples(parts[1] if len(parts) > 1 else doc)]
        # no result shown: either the line states it itself ("f(2) == 4"), or the call gives None
        return [f"{src} == {ast.unparse(ast.parse(want or 'None', mode='eval'))}" if want or "==" not in src else src for src, want in found]
    return _calls(doc, entry)


def examples(pid: str, problem: dict) -> list[str]:
    return [] if pid in NONE else BY_HAND.get(pid) or by_script(problem)


def fails_official(problem: dict, tests: list[str], limit: float = 5.0) -> list[str]:
    """The examples that the benchmark's own solution fails (its code, not a model's)."""
    import signal

    ns, bad = {}, []
    code = problem["canonical_solution"] if f"def {problem['entry_point']}" in problem["canonical_solution"] else problem["prompt"] + problem["canonical_solution"]
    exec(code, ns)
    exec("import math", ns)
    for t in tests:
        signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError()))
        signal.setitimer(signal.ITIMER_REAL, limit)
        try:
            ok = bool(eval(t, ns))
        except Exception:
            ok = False
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
        if not ok:
            bad.append(t)
    return bad


def prepare(results: str, corpora=CORPORA) -> dict:
    from evalplus.data import get_human_eval_plus, get_mbpp_plus

    P, made, wrong = {**get_human_eval_plus(), **get_mbpp_plus()}, {}, {}
    for corpus in corpora:
        rows, _ = load_corpus(results, corpus)
        pids = sorted({r["problem_id"] for r in rows}, key=lambda p: int(p.split("/")[1]))
        run = f"gen-examples-{corpus}"
        d = Path(results) / run
        d.mkdir(exist_ok=True)
        n = none = 0
        with open(d / "log.jsonl", "w") as f:
            for p in pids:
                tests = examples(p, P[p])
                if bad := fails_official(P[p], tests):
                    wrong[p] = bad
                n, none = n + len(tests), none + (not tests)
                if tests:
                    code = ("import math\n" if any("math." in t for t in tests) else "") + "".join(f"assert {t}\n" for t in tests)
                    f.write(json.dumps(asdict(LogRecord(run_id=run, problem_id=p, candidate_id=ARTEFACT, strategy="selftest", seed=0, prompt="[the examples in the problem statement]",
                                                        response=f"```python\n{code}```", verdict=None, input_tokens=0, output_tokens=0, latency_s=0.0, timestamp=_now(),
                                                        model="statement-examples", temperature=0.0, max_tokens=0, finish_reason="stop"))) + "\n")
        (d / "verify_meta.json").write_text(json.dumps({"run_id": run, "corpus_run": corpus, "generator_models": [], "verifier_model": "statement-examples",
                                                        "strategies": {"selftest": {"seeds": [0], "note": "the examples in the problem statement"}}}, indent=2))
        (d / "exec_args.txt").write_text("--strategies selftest-v2\n")
        cfg = Path(results) / f"gen-orig-{corpus}" / "verifier_config.txt"
        (d / "verifier_config.txt").write_text(cfg.read_text())
        made[corpus] = {"problems": len(pids), "examples": n, "problems without an example": none}
    return {"corpora": made, "failed by the official solution": wrong}


def passed(results: str, corpora, only_right: bool = False) -> dict[str, dict[str, bool]]:
    """problem -> candidate -> does it pass every example? Problems without an example are not in it.
    only_right=True leaves out the examples that the official solution fails, i.e. the mistakes in the statements."""
    out: dict[str, dict[str, bool]] = {}
    for c in corpora:
        run = Path(results) / f"gen-examples-{c}"
        right = {r["problem_id"]: [o == "pass" for o in r["result"]["outcomes"]] for r in map(json.loads, (run / "artefact_checks.jsonl").open())}
        for r in map(json.loads, (run / "exec_records.jsonl").open()):
            keep = right[r["problem_id"]]
            if not only_right or all(keep):
                ok = r["verdict"] is True
            elif any(keep):
                got = (json.loads(r["response"].split("\n", 1)[1]).get("result") or {}).get("outcomes") or ["fail"] * len(keep)
                ok = all(o == "pass" for o, used in zip(got, keep, strict=True) if used)
            else:
                continue
            out.setdefault(r["problem_id"], {})[r["candidate_id"]] = ok
    return out


def _ok(i: Item, ok: dict[str, dict[str, bool]]) -> bool:
    """`load_items` writes "corpus:problem" and "candidate#s0". A candidate that was not run is an error, not a pass."""
    p, c = i.problem_id.split(":", 1)[-1], i.candidate_id.split("#s")[0]
    return ok[p][c] if p in ok else True


def after(items: list[Item], ok: dict) -> list[Item]:
    """The same verdicts, but a candidate that failed an example is rejected."""
    return [i if _ok(i, ok) else Item(i.problem_id, i.candidate_id, i.correct, False) for i in items]


def alone(items: list[Item], ok: dict) -> list[Item]:
    return [Item(i.problem_id, i.candidate_id, i.correct, _ok(i, ok)) for i in items]


def rates(items: list[Item]) -> dict:
    t = np.array(list(confusion(items).values()), float).sum(0)
    return {"far": t[2] / (t[2] + t[3]), "frr": t[1] / (t[0] + t[1]), "mcc": float(mcc(t))}


def versus(a: list[Item], b: list[Item]) -> dict:
    """MCC of a minus MCC of b, with its 95% interval over problems."""
    x = both(confusion(a), confusion(b))
    w = np.random.default_rng(2026).multinomial(len(x), np.full(len(x), 1 / len(x)), size=BOOT) @ x
    d, s = mcc(w[:, :4]) - mcc(w[:, 4:]), x.sum(0)
    return {"diff": float(mcc(s[:4]) - mcc(s[4:])), "ci": [float(q) for q in np.percentile(d, [2.5, 97.5])]}


def score(results: str = "results", only_right: bool = False) -> dict:
    corpora = {HE: ("heldout-mac-q15b",), MB: ("mbpp150-unseen-q15b", "mbpp126-rest-q15b")}
    out = {"pairs": {}, "examples alone": {}}
    for (v, b), runs in PAIRS.items():
        ok = passed(results, corpora[b], only_right)
        ref = load_items(results, runs, REF, 0)
        E = alone(ref, ok)
        if b not in out["examples alone"]:
            none = {p for p in {i.problem_id.split(":", 1)[-1] for i in ref} if p not in ok}
            out["examples alone"][b] = {**rates(E), "problems": len({i.problem_id for i in ref}), "problems without an example": len(none), "candidates that pass": sum(i.verdict for i in E),
                                        "wrong among those": sum(i.verdict and not i.correct for i in E)}
        d = {"reference": rates(ref), "examples, then reference": rates(after(ref, ok)), "reference minus examples": versus(ref, E), "examples, then reference, minus examples": versus(after(ref, ok), E),
             "examples, then reference, minus reference": versus(after(ref, ok), ref)}
        for s, name in ((SWAPPED, "INCORRECT first"), (PLAIN, "CORRECT first")):
            try:
                read = load_items(results, runs, s, 0)
            except (FileNotFoundError, ValueError):
                continue
            d[name] = {"reading": rates(read), "examples, then reading": rates(after(read, ok)), "reading minus examples": versus(read, E), "examples, then reading, minus examples": versus(after(read, ok), E),
                       "main": versus(after(ref, ok), after(read, ok)), "without the examples": versus(ref, read)}
        out["pairs"][f"{v}, {b}"] = d
    return out


def livecodebench(results: str = "results") -> dict:
    """No new run: the labels say whether a program failed one of the public tests, which are the examples in the statement (added later)."""
    out = {}
    for name, corpus in (("1.5B's code", "lcb50-mac-q15b"), ("Claude Haiku's code", "lcb50-haiku-gen")):
        rows, _ = load_corpus(results, corpus)
        items = [Item(r["problem_id"], r["candidate_id"], bool(r["correct"]), r["base_status"] == "pass") for r in rows]
        out[name] = {**rates(items), "correct": sum(i.correct for i in items), "incorrect": sum(not i.correct for i in items), "incorrect that pass": sum(i.verdict and not i.correct for i in items)}
    return out


def on_all_humaneval(results: str = "results", only_right: bool = False) -> dict:
    """The examples alone on the 40 pilot and the 123 held-out problems, for the table of strategies (added later)."""
    corpora = ("pilot-mac-q15b", "heldout-mac-q15b")
    ok, items = passed(results, corpora, only_right), []
    for c in corpora:
        items += alone([Item(f"{c}:{r['problem_id']}", r["candidate_id"], bool(r["correct"]), None) for r in load_corpus(results, c)[0]], ok)
    t = np.array(list(confusion(items).values()), float)
    w = np.random.default_rng(2026).multinomial(len(t), np.full(len(t), 1 / len(t)), size=BOOT) @ t
    return {"problems": len(t), **rates(items), "mcc_ci95": [float(q) for q in np.percentile(mcc(w), [2.5, 97.5])]}


def _in_tests(problem: dict, tests: list[str]) -> tuple[int, int, int]:
    """How many examples there are, and how many of their inputs also stand in the benchmark's original and only in its extended tests (a list counts as a tuple)."""
    norm = lambda x: [norm(v) for v in x] if isinstance(x, (list, tuple)) else {str(k): norm(v) for k, v in x.items()} if isinstance(x, dict) else sorted(map(repr, x)) if isinstance(x, set) else x
    key = lambda args: json.dumps(norm(args), sort_keys=True, default=repr)
    base, plus = ({key(i) for i in problem[k]} for k in ("base_input", "plus_input"))
    calls = [n for t in tests for n in ast.walk(ast.parse(t)) if isinstance(n, ast.Call) and getattr(n.func, "id", None) == problem["entry_point"]]
    args = [key([ast.literal_eval(a) for a in n.args]) for n in calls]
    return len(args), sum(a in base for a in args), sum(a not in base and a in plus for a in args)


def _also_fail(rows: list[dict], ok: dict[str, dict[str, bool]], in_plus: set[str]) -> dict:
    """Of the incorrect programs that fail an example: how many also fail an extended test, although no example of their problem is one?"""
    bad = [r for r in rows if not r["correct"] and not ok.get(r["problem_id"], {}).get(r["candidate_id"], True)]
    return {"incorrect that fail an example": len(bad), "also fail another test": sum(r["plus_status"] != "pass" and r["problem_id"] not in in_plus for r in bad),
            "not known": sum(r["problem_id"] in in_plus for r in bad)}


def own_tests(results: str = "results") -> dict:
    """Are the printed examples also among the benchmark's own tests, and do the labels hang on that? (added later) EvalPlus runs the original and the extended tests
    apart and stops each at the first failure. So a program that fails an example would be called incorrect without that example too, if it also fails an extended test."""
    from evalplus.data import get_human_eval_plus, get_mbpp_plus

    P, out = {**get_human_eval_plus(), **get_mbpp_plus()}, {}
    for b, corpora in ((HE, ("heldout-mac-q15b",)), (MB, ("mbpp150-unseen-q15b", "mbpp126-rest-q15b"))):
        rows = [r for c in corpora for r in load_corpus(results, c)[0]]
        shown = {p: _in_tests(P[p], examples(p, P[p])) for p in {r["problem_id"] for r in rows}}
        n, base, plus = (sum(x) for x in zip(*shown.values()))
        out[b] = {"examples": n, "in the original tests": base, "in the extended tests": plus, **_also_fail(rows, passed(results, corpora), {p for p, x in shown.items() if x[2]})}
    return out


def disputed(results: str = "results", corpus: str = "mbpp100-mac-q15b") -> dict[str, set[tuple[str, str]]]:
    """Labelling rule -> the incorrect candidates (problem, candidate) whose label it calls contested. The first rule drops the most, the second needs no rater."""
    from verifier.analysis.auto_labels import candidate_labels, support
    from verifier.analysis.label_sensitivity import label
    L = json.loads(Path("reports/subtle-review/labels.json").read_text())
    probes = [str(Path(results) / d) for d in ("refprobe", "refprobe2")]
    return {"first rater": {(r["problem_id"], r["candidate_id"]) for r in load_corpus(results, corpus)[0] if label(r, corpus, L) == "contested"},
            "Claude's references": {k[1:] for k, v in candidate_labels(probes[0], support(probes), "frontier").items() if k[0] == corpus and v == "unsupported"}}


def first_mbpp_sample(results: str = "results") -> dict:
    """The 100 MBPP+ problems of the first sample, the only MBPP+ problems that a frontier model judged (added last, see the notebook). With and without contested labels."""
    ok, drop = passed(results, ["mbpp100-mac-q15b"]), {"all labels": set(), **disputed(results)}
    out = {"examples alone": {}, "minus the examples": {}, "left out": {k: len(v) for k, v in drop.items()}, "incorrect let through": {}}
    for v, run in (("7B", "verify-mbpp100-mac-x7b"), ("Claude Opus", "verify-mbpp100-claude")):
        for name, strategy in (("reading, INCORRECT first", SWAPPED), ("reading, CORRECT first", PLAIN), ("reference", REF)):
            for seed in (0, 1, 2):
                try:
                    items = load_items(results, [run], strategy, seed)
                except (FileNotFoundError, ValueError):
                    continue
                for rule, gone in drop.items():
                    x = [i for i in items if (i.problem_id.split(":", 1)[-1], i.candidate_id.split("#s")[0]) not in gone]
                    out["examples alone"].setdefault(rule, rates(alone(x, ok)))
                    out["minus the examples"][f"{v}, {name}, seed {seed}, {rule}"] = {**rates(x), **versus(x, alone(x, ok))}
                if strategy == SWAPPED and seed == 0:  # do the two let through the same incorrect candidates?
                    let = lambda t: {(i.problem_id.split(":", 1)[-1], i.candidate_id.split("#s")[0]) for i in t if i.verdict and not i.correct}
                    a, b = let(items), let(alone(items, ok))
                    out["incorrect let through"][v] = {"verifier": len(a), "examples": len(b), "both": len(a & b), **{f"contested, {k}": {"verifier": len(a & g), "examples": len(b & g)} for k, g in drop.items() if g}}
    return out


def to_markdown(r: dict) -> str:
    c = lambda x: f"{x['diff']:+.2f} [{x['ci'][0]:+.2f}, {x['ci'][1]:+.2f}]"
    q = lambda x: f"{x['far']:.0%} / {x['frr']:.0%} / {x['mcc']:.2f}"
    md = ["# The examples in the problem statement as a check without a model (exploratory, planned before any number)", "",
          "Reject a candidate that fails an example, accept all others. Seed 0. Cells: incorrect code accepted / correct code rejected / MCC.", "",
          "| problems | problems without an example | candidates that pass | wrong among those | examples alone |", "|---|---|---|---|---|"]
    for b, x in r["examples alone"].items():
        md.append(f"| {x['problems']} {b} | {x['problems without an example']} | {x['candidates that pass']} | {x['wrong among those']} | {q(x)} |")
    md += ["", "| verifier, problems | reading prompt | reading | reference | examples, then reading | examples, then reference |", "|---|---|---|---|---|---|"]
    for k, d in r["pairs"].items():
        for s in ("INCORRECT first", "CORRECT first"):
            if s in d:
                md.append(f"| {k} | {s} | {q(d[s]['reading'])} | {q(d['reference'])} | {q(d[s]['examples, then reading'])} | {q(d['examples, then reference'])} |")
    md += ["", "Differences in MCC [95% CI]. Main question in the last column.", "",
           "| verifier, problems | reading prompt | reading minus examples | reference minus examples | examples + reading minus examples | examples + reference minus examples | reference minus reading, no examples | the same after the examples |", "|---|---|---|---|---|---|---|---|"]
    for k, d in r["pairs"].items():
        for s in ("INCORRECT first", "CORRECT first"):
            if s in d:
                md.append(f"| {k} | {s} | {c(d[s]['reading minus examples'])} | {c(d['reference minus examples'])} | {c(d[s]['examples, then reading, minus examples'])} | {c(d['examples, then reference, minus examples'])} | {c(d[s]['without the examples'])} | {c(d[s]['main'])} |")
    return "\n".join(md) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.statement_examples")
    ap.add_argument("mode", choices=("prepare", "score"))
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/statement-examples")
    a = ap.parse_args(argv)
    if a.mode == "prepare":
        print(json.dumps(prepare(a.results), indent=1, ensure_ascii=False))
        return
    rep, right, out = score(a.results), score(a.results, True), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    text = to_markdown(rep) + "\n# Without the examples that the official solution fails (mistakes in the statements; added before any candidate was run)\n\n" + to_markdown(right).split("\n", 2)[2]
    lcb = livecodebench(a.results)
    text += "\n# LiveCodeBench, 50 problems (from the labels, added later)\n\n| code by | correct | incorrect | incorrect that pass the examples | accepted / rejected / MCC |\n|---|---|---|---|---|\n" \
        + "".join(f"| {k} | {x['correct']} | {x['incorrect']} | {x['incorrect that pass']} | {x['far']:.0%} / {x['frr']:.0%} / {x['mcc']:.2f} |\n" for k, x in lcb.items())
    he = on_all_humaneval(a.results)
    text += f"\n# All {he['problems']} HumanEval+ problems (added later)\n\nExamples alone: {he['far']:.0%} / {he['frr']:.0%} / {he['mcc']:.2f} [{he['mcc_ci95'][0]:.2f}, {he['mcc_ci95'][1]:.2f}]\n"
    own = own_tests(a.results)
    text += "\n# Are the examples among the benchmark's own tests, and do the labels hang on that? (added later)\n\n| problems | examples | also an original test | also an extended test | incorrect programs that fail an example | of these, also fail an extended test that is no example | not known |\n|---|---|---|---|---|---|---|\n" \
        + "".join(f"| {b} | " + " | ".join(str(v) for v in x.values()) + " |\n" for b, x in own.items())
    first = first_mbpp_sample(a.results)
    q = lambda x: f"{x['far']:.0%} / {x['frr']:.0%} / {x['mcc']:.2f}"
    text += "\n# The first MBPP+ sample, 100 problems, with Claude Opus (added last)\n\nExamples alone: " + "; ".join(f"{k}: {q(x)} ({first['left out'][k]} candidates left out)" for k, x in first["examples alone"].items()) \
        + ".\n\n| verifier, strategy, seed, labels | accepted / rejected / MCC | MCC minus the examples [95% CI] |\n|---|---|---|\n" \
        + "".join(f"| {k} | {q(x)} | {x['diff']:+.2f} [{x['ci'][0]:+.2f}, {x['ci'][1]:+.2f}] |\n" for k, x in first["minus the examples"].items()) \
        + "\nIncorrect candidates let through (reading, INCORRECT first, seed 0): " + "; ".join(f"{k} {x['verifier']}, the examples {x['examples']}, both {x['both']}" + "".join(f", {r} {y['verifier']} and {y['examples']}" for r, y in x.items() if r.startswith("contested")) for k, x in first["incorrect let through"].items()) + ".\n"
    (out / "statement_examples.json").write_text(json.dumps({**rep, "without wrong examples": right, "LiveCodeBench": lcb, "all HumanEval+": he, "own tests": own, "first MBPP+ sample": first}, indent=2))
    (out / "statement_examples.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
