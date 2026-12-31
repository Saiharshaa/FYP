"""The repair pipeline: what the coder is told, which answers are sent back, and where each verifier stops."""
import json

import pytest

from verifier.analysis import repair_pipeline as rp
from verifier.harness import repair_chain as rc

PROBLEM = {"prompt": "def f(x):\n    \"\"\"Double x.\"\"\"\n", "entry_point": "f"}


def test_the_prompt_is_the_one_of_the_first_experiment_plus_the_fact():
    plain = rc.repair_prompt(PROBLEM, "def f(x):\n    return x\n")
    assert plain.endswith("\nYour previous solution:\n```python\ndef f(x):\n    return x\n```\n\nA reviewer checked this solution and judged it incorrect. Write a corrected, complete solution in a markdown code block.\n")
    told = rc.repair_prompt(PROBLEM, "def f(x):\n    return x\n", rc.fact("f", {"status": "ok", "example": {"args": "3", "expected": "6", "how": "returned", "got": "3"}}))
    assert "judged it incorrect. The call f(3) returned 3, but the correct result is 6. Write a corrected" in told
    assert rc.fact("f", {"status": "artefact_invalid"}) == "" == rc.fact("f", None)
    assert rc.fact("f", {"status": "ok", "example": {"args": "3", "expected": "6", "how": "timeout", "got": ""}}) == "The call f(3) did not finish within 2 seconds, but the correct result is 6."
    assert rc.fact("f", {"status": "candidate_error", "error": "NameError"}) == "It could not be run (NameError)."


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def test_only_rejected_answers_are_sent_back_with_a_fact(tmp_path):
    row = lambda s, v, res: {"problem_id": "P", "candidate_id": s, "verdict": v, "response": "VERDICT\n" + json.dumps({"result": res})}
    write(tmp_path / "pipe-first-he/corpus.jsonl", [{"problem_id": "P", "candidate_id": f"s{i}", "solution": f"def f(x): return {i}"} for i in range(3)])
    write(tmp_path / "gen-pipe-first-he-x7b/exec_records.jsonl", [row("s0", True, {"status": "ok", "example": None}), row("s1", False, {"status": "ok", "example": {"args": "1", "expected": "2", "how": "returned", "got": "1"}}),
                                                               row("s2", None, {"status": "artefact_invalid"})])
    plain, told = rc.tasks(tmp_path, "again1", "he", {"P": PROBLEM}), rc.tasks(tmp_path, "told1", "he", {"P": PROBLEM})
    assert [(t.candidate_id, t.seed) for t in plain] == [("s0", 10), ("s1", 11), ("s2", 12)] and [t.candidate_id for t in told] == ["s1", "s2"]
    assert "The call f(1) returned 1" in told[0].prompt and told[1].prompt == plain[2].prompt  # an unusable reference has nothing to tell


CASE = {"start": "s0", "ok": {"first": False, "again1": True, "again2": False, "told1": True, "told2": True}, "reading": {"first": True, "again1": True}, "reference": {"first": None, "again1": False, "told1": True}}


@pytest.mark.parametrize("pipe, solved, calls, fixed, broken", [
    ("no verifier", False, 1, 0, 0), ("every answer rejected", False, 3, 1, 1), ("7B, reading", False, 1, 0, 0), ("7B, reference", False, 3, 1, 1),
    ("7B, reference or else reading", False, 1, 0, 0), ("7B, reference, failing call told", True, 2, 1, 0), ("perfect verifier", True, 2, 1, 0)])
def test_where_each_pipeline_stops(pipe, solved, calls, fixed, broken):
    assert rp.follow(CASE, pipe) == {"solved": solved, "calls": calls, "fixed": fixed, "broken": broken}


def test_the_registered_differences_by_hand():
    good = {"start": "s0", "ok": {"first": True, "again1": True, "again2": True}, "reading": {"first": True, "again1": True}, "reference": {"first": True, "again1": True}}
    cases = {("he", f"P{i}"): [CASE] for i in range(3)} | {("mb", f"Q{i}"): [good] for i in range(5)}
    pool = {"s0": {"ok": False, "reading": True, "reference": False}, "s1": {"ok": True, "reading": True, "reference": True}, "s2": {"ok": False, "reading": True, "reference": None}}
    d = rp.analyse(cases, {p: pool for p in cases}, {p: True for p in cases})
    assert d["pipelines"]["no verifier"]["solved"]["all"]["share"] == pytest.approx(5 / 8) and d["pipelines"]["perfect verifier"]["solved"]["all"]["share"] == 1
    assert d["registered"]["L5"]["diff"] == 0 and d["registered"]["L7"]["diff"] == pytest.approx(3 / 8) and d["registered"]["L7"]["by_benchmark"]["MBPP+ unused"]["diff"] == 0
    r = d["repairs"]
    assert r["wrong answers that the repair fixes"]["share"] == 1 and r["repair minus fresh answer"]["share"] == 0.5 and r["right answers that stay right"]["of"] == 5
    assert "L7 (confirmed)" in rp.markdown(d) or "L7 (not confirmed)" in rp.markdown(d)


def test_two_separate_programs_agree_on_a_made_up_experiment(tmp_path, monkeypatch):
    """The analysis and scripts/independent_check.py read the same files and share no code. Verdicts and labels are random."""
    import importlib.util
    import random
    from pathlib import Path
    rng = random.Random(3)
    says = lambda c, v: {"problem_id": c[0], "candidate_id": c[1], "strategy": "direct-swapped", "seed": 0, "verdict": v,
                         "response": "VERDICT: " + {True: "CORRECT", False: "INCORRECT", None: "NONE"}[v] + "\n" + json.dumps({"result": {}})}
    label = lambda cs: [{"problem_id": p, "candidate_id": s, "correct": rng.random() < 0.6} for p, s in cs]
    verdict = lambda cs: {c: rng.choice([True, False, None]) for c in cs}
    for key, k in rc.KEYS.items():
        parts = [[f"{key}{i}{j}" for j in range(4)] for i in range(len(k["reading"]))]
        cases = [(p, f"s{s}") for ps in parts for p in ps for s in range(3)]
        for ps, run in zip(parts, k["reading"]):
            write(tmp_path / run / "log.jsonl", [says((p, f"T0.8-{s}"), rng.random() < 0.6) for p in ps for s in range(3)])
        for step in ("first", "again1", "again2"):
            write(tmp_path / f"pipe-{step}-{key}/corpus.jsonl", label(cases))
        first, told = verdict(cases), {}
        sent = [c for c in cases if first[c] is not True]
        told = verdict(sent)
        write(tmp_path / f"pipe-told1-{key}/corpus.jsonl", label(sent))
        write(tmp_path / f"pipe-told2-{key}/corpus.jsonl", label([c for c in sent if told[c] is not True]))
        for step, v in (("first", first), ("again1", verdict(cases)), ("told1", told)):
            write(tmp_path / f"gen-pipe-{step}-{key}-x7b/exec_records.jsonl", [says(c, x) for c, x in v.items()])
        write(tmp_path / f"verify-pipe-again1-{key}-x7b/log.jsonl", [says(c, rng.random() < 0.6) for c in cases])
    cases = rp.load(str(tmp_path))
    pool = {f"s{s}": {"ok": True, "reading": True, "reference": True} for s in range(3)}
    d = rp.analyse(cases, {p: pool for p in cases}, {p: True for p in cases})["registered"]
    spec = importlib.util.spec_from_file_location("independent_check", Path(__file__).parents[1] / "scripts/independent_check.py")
    ic = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ic)
    monkeypatch.setattr(ic, "R", tmp_path)
    other = ic.pipelines()
    assert len(cases) == 12 and {k: len(v) for k, v in other.items()} == {"L5": 12, "L6": 12, "L7": 12}
    for k in d:
        assert d[k]["diff"] == pytest.approx(sum(a - b for a, b in other[k].values()) / 12), k
    assert any(abs(x["diff"]) > 0.01 for x in d.values())


def test_asking_afresh_averages_over_every_order_of_the_other_answers():
    pool = {"s0": {"ok": False, "reading": True, "reference": False}, "s1": {"ok": True, "reading": True, "reference": True}, "s2": {"ok": False, "reading": True, "reference": None}, "s3": {"ok": False, "reading": True, "reference": True}}
    assert rp.ask_afresh(pool, "s0", "reading") == {"solved": 0, "calls": 1, "fixed": 0, "broken": 0}  # reading accepts the wrong answer at once
    # the reference rejects s0; then s1 (right, accepted), s3 (wrong, accepted) or s2 (rejected) followed by s1 or s3: 2 + 2 orders of 2 calls, 2 of 3 calls
    x = rp.ask_afresh(pool, "s0", "reference")
    assert x["solved"] == pytest.approx(3 / 6) and x["calls"] == pytest.approx((4 * 2 + 2 * 3) / 6)


def test_an_answer_that_comes_back_unchanged_is_recognised():
    a = "import math\ndef f(x):\n    \"\"\"Double x.\"\"\"\n    return 2 * x  # twice\n"
    assert rp.program(a) == rp.program("import math\n\n\ndef f(x):\n    # no docstring\n    return (2 * x)\n") != rp.program("import math\ndef f(x):\n    return x + x\n")
    assert rp.program("def f(:") == rp.program("def  f(:\n") and rp.program("def f():\n    'only text'\n") == rp.program("def f():\n    'other text'\n")
    case = lambda same, ok: {"start": "s0", "ok": {"first": False, "again1": ok, "told1": False}, "same": {"again1": same, "told1": True}}
    pool = {s: {"ok": False} for s in ("s0", "s1")}
    r = rp.repairs({("he", "P"): [case(True, False), case(False, True)], ("he", "Q"): [case(False, False)]}, {("he", "P"): pool, ("he", "Q"): pool})
    assert r["wrong answers that come back as the same program"]["share"] == pytest.approx(1 / 3) and r["changed programs that are right"]["share"] == 0.5
    assert r["changed programs that are right"]["of"] == 2 and r["with a failing call told, the same program"]["share"] == 1


def test_the_printed_examples_and_the_checked_reference_as_judges():
    answer = lambda ok, ref: {"ok": ok, "reading": True, "reference": ref}
    fresh = {("he", "P/1"): {"s0": answer(False, True), "s1": answer(False, False), "s2": answer(True, None)}, ("he", "P/2"): {"s0": answer(True, False)}, ("mb", "P/3"): {"s0": answer(False, False)}}
    rp.add_examples(fresh, {"P/1": {"T0.8-0": False, "T0.8-1": True, "T0.8-2": True}, "P/3": {"T0.8-0": True}}, {"P/1": True, "P/3": False})
    judged = {(k[1], a): (x["examples"], x["checked"]) for k, pool in fresh.items() for a, x in pool.items()}
    assert judged == {("P/1", "s0"): (False, False),  # fails an example, whatever the reference says
                      ("P/1", "s1"): (True, False), ("P/1", "s2"): (True, True),  # the reference rejects; it is unusable, so the examples decide
                      ("P/2", "s0"): (True, False),  # no example is printed, so the reference counts
                      ("P/3", "s0"): (True, True)}  # the reference fails the example itself and is ignored
    assert rp.ask_afresh(fresh["he", "P/1"], "s0", "examples") == {"solved": 0.5, "calls": 2, "fixed": 0, "broken": 0}
    assert rp.ask_afresh(fresh["he", "P/1"], "s0", "checked") == {"solved": 1, "calls": 2.5, "fixed": 0, "broken": 0}
    # from s0 (rejected) by the examples: s1 first (accepted, wrong) or s2 first (accepted, right); by the checked reference: s1 is rejected, so s2 always comes
    assert rp.slip(fresh["he", "P/1"], "s0", "examples") == 0.5 and rp.slip(fresh["he", "P/1"], "s0", "checked") == 0 and rp.slip(fresh["he", "P/1"], "s0", "reading") == 1
    with pytest.raises(KeyError):
        rp.add_examples({("he", "P/1"): {"s7": answer(True, True)}}, {"P/1": {"T0.8-0": True}}, {"P/1": True})
