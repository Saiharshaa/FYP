"""Agents that write and agents that check: who is asked again, how an answer is checked, and what the tables count. All data here is made up."""
import importlib.util
import json
from pathlib import Path

import pytest

from verifier.analysis import team as an, team_as_it_stands as asis
from verifier.harness import team as tm

N = 6  # problems; the last one has no example in its statement
PID = "HumanEval/{}".format


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def answer(p, r):
    """Right from the start for problems 0, 1 and 5. Problem 2 is right from the second answer on, 3 passes the example but is wrong, 4 never passes it."""
    return {"ok": p in (0, 1, 5) or p == 2 and r > 0, "examples": p != 4 and not (p == 2 and r == 0)}


def world(root, key="he"):
    v = tm.SETS[key]
    write(root / v["corpus"] / "corpus.jsonl", [{"problem_id": PID(p), "candidate_id": f"T0.2-{i}", "solution": "", "correct": True} for p in range(N) for i in range(2)])
    ex = root / f"gen-examples-{v['corpus']}"
    write(ex / "log.jsonl", [{"run_id": "x", "problem_id": PID(p), "response": "```python\nassert f(1) == 1\n```"} for p in range(N - 1)])
    (ex / "verify_meta.json").write_text(json.dumps({"corpus_run": v["corpus"]}))
    (ex / "verifier_config.txt").write_text("configs/examples.toml\n")
    (ex / "exec_args.txt").write_text("--strategies selftest-v2\n")
    for m in tm.MODELS:
        d = root / v["references"].format(m)
        write(d / "log.jsonl", [{"run_id": "v", "problem_id": PID(p), "seed": s, "strategy": tm.REFERENCE, "response": f"```python\ndef reference(x):\n    return '{m}'\n```"} for p in range(N) for s in v["seeds"]])
        (d / "verify_meta.json").write_text(json.dumps({"strategies": {tm.REFERENCE: {}}}))
    # both references of problem 1 fail the example, so they are not used, although they would reject a right answer
    write(root / f"gen-examples-refs-team-{key}" / "exec_records.jsonl", [{"problem_id": PID(p), "candidate_id": f"{m}-s{s}", "verdict": p != 1} for p in range(N - 1) for m in tm.MODELS for s in v["seeds"]])
    for w in tm.MODELS:
        for r in range(tm.ROUNDS):
            run = tm.run_name(w, key, r)
            a = {(p, s): answer(int(p.split("/")[1]), r) for p, s in tm.todo(root, w, key, r)}
            write(root / run / "corpus.jsonl", [{"problem_id": p, "candidate_id": f"s{s}", "solution": "", "correct": x["ok"]} for (p, s), x in a.items()])
            write(root / f"gen-examples-{run}" / "exec_records.jsonl", [{"problem_id": p, "candidate_id": f"s{s}", "verdict": x["examples"]} for (p, s), x in a.items() if p != PID(N - 1)])
            for m in tm.MODELS:  # the bug in problem 3 is missed by the writer's own model, and found by the other one except in the third start
                miss = lambda p, k: p == PID(3) and (m == w or k == v["seeds"][-1] and len(v["seeds"]) == 3)
                write(root / f"gen-{run}-{m}" / "exec_records.jsonl", [{"problem_id": p, "candidate_id": f"s{s}", "seed": k, "verdict": x["ok"] and p != PID(1) or miss(p, k)} for (p, s), x in a.items() for k in v["seeds"]])
                write(root / f"gen-{run}-{m}" / "artefact_checks.jsonl", [{"problem_id": PID(p), "strategy": tm.REFERENCE, "seed": s, "canonical_accepted": p != 1} for p in range(N) for s in v["seeds"]])
    return root


def test_a_writer_is_asked_again_only_where_some_way_of_checking_is_not_done(tmp_path):
    root = world(tmp_path)
    asked = [set(tm.todo(root, "x7b", "he", r)) for r in range(tm.ROUNDS)]
    assert len(asked[0]) == 3 * N and tm.todo(root, "x7b", "he", 0)[:2] == [(PID(0), 0), (PID(1), 0)]
    assert asked[1] == {(PID(p), s) for p in (2, 3, 4) for s in range(3)}  # start 2 of problem 3 is accepted by all, but it is wrong: the perfect check goes on
    assert asked[2] == {(PID(p), s) for p in (3, 4) for s in range(3)}  # problem 2 is right by now


def test_a_reference_that_fails_an_example_is_not_used(tmp_path):
    c = tm.outcomes(world(tmp_path), "xds", "he", 0)
    assert c[PID(1), 0] == {"ok": True, "examples": True, "same": None, "other": None} and tm.WAYS["other model checks"](c[PID(1), 0])
    assert c[PID(5), 2] == {"ok": True, "examples": True, "same": True, "other": True}  # no example in the statement: nothing to fail, for the answer and for the references
    assert [c[PID(3), s]["same"] for s in range(3)] == [True] * 3 and [c[PID(3), s]["other"] for s in range(3)] == [False, False, True]  # each start has its own references
    a = tm.judged(tmp_path, "xds", "he", 0)
    assert a[PID(3), 0]["other"] == {6: False, 7: False, 8: True} and a[PID(1), 0]["same"] == {6: None, 7: None, 8: None}  # the main number uses all of them


def test_a_missing_check_is_an_error(tmp_path):
    root = world(tmp_path)
    f = root / "gen-team-x7b-he-r0-xds" / "exec_records.jsonl"
    write(f, [x for x in map(json.loads, f.read_text().splitlines()) if (x["problem_id"], x["candidate_id"], x["seed"]) != (PID(0), "s0", 6)])
    with pytest.raises(KeyError):
        tm.outcomes(root, "x7b", "he", 0)
    with pytest.raises(ValueError, match="a round is missing"):
        tm.follow([{"ok": False, "examples": False, "same": None, "other": None}], "examples")


def test_the_tables_count_what_the_user_is_handed(tmp_path):
    d = an.build("he", str(world(tmp_path)))
    f = d["first answers"]
    assert f["counts"]["wrong, pass the examples"] == [[9, 9], [9, 9]] and f["counts"]["stopped"] == [[0, 6], [6, 0]]  # problem 3 only: three programs meet three references of each checker
    assert round(f["contrasts"]["stopped"]["same minus other"]["value"], 4) == round(-2 / 3, 4) and d["O9"] == "confirmed" and f["models"] == ["7B", "DeepSeek"]
    assert f["counts"]["right, pass the examples"] == [[27, 27], [27, 27]] and f["counts"]["rejected"] == [[0, 0], [0, 0]]
    w = d["writers"]["7B"]; s = lambda way, name: round(w["ways"][way][name]["value"], 4)
    assert w["answers asked for"] == [18, 9, 6] and w["first answers right"]["value"] == 0.5 and d["writers"]["DeepSeek"]["ways"] == w["ways"] == d["both writers"]["ways"]
    assert s("writer alone", "solved") == 0.5 and s("writer alone", "wrong but accepted") == 0.5 and s("writer alone", "answers") == 1
    assert s("examples", "solved") == round(4 / 6, 4) and s("examples", "wrong but accepted") == round(1 / 6, 4) and s("examples", "none accepted") == round(1 / 6, 4)
    assert s("same model checks", "wrong but accepted") == round(1 / 6, 4) and s("other model checks", "wrong but accepted") == round(1 / 18, 4) and s("other model checks", "none accepted") == round(5 / 18, 4)
    assert s("perfect check", "wrong but accepted") == 0 and s("perfect check", "solved") == round(4 / 6, 4)
    for x in d["both writers"]["ways"].values():  # the three ways to end leave nothing out
        assert x["right and accepted"]["value"] + x["wrong but accepted"]["value"] + x["none accepted"]["value"] == pytest.approx(1) and x["right and accepted"]["value"] <= x["solved"]["value"]
    assert s("other model checks", "right and accepted") == round(4 / 6, 4)
    # against the examples, two ninths of problem 3's starts no longer end with a wrong answer, and the same two end without one
    assert d["both writers"]["runs without an answer per wrong answer avoided"] == {"same model checks": {"value": None, "ci": [None, None]}, "other model checks": {"value": pytest.approx(1), "ci": [pytest.approx(1), None]}}
    assert an.price(an.np.array([0.3, 0.2, 0.1]), an.np.array([-0.1, -0.2, 0.0]))["value"] == pytest.approx(2)
    assert w["first answers"]["examples"]["far"] == 3 / 9 and w["first answers"]["other model checks"]["far"] == 1 / 9
    more = {way: v["diff"] for way, v in w["first answers, minus the examples"].items()}
    assert more["same model checks"] == 0 and more["other model checks"] == pytest.approx(w["first answers"]["other model checks"]["mcc"] - w["first answers"]["examples"]["mcc"])
    x = d["both writers"]["differences"]["other model checks minus same model checks"]
    assert round(x["wrong but accepted"]["value"], 4) == round(-2 / 18, 4) and x["solved"]["value"] == 0 and d["references"]["7B"] == {"references": 18, "right": 15 / 18, "usable": 1.0, "cut off": 0, "closed": 0}
    y = {what: [round(c[k]["value"], 4) for k in ("same model", "other model")] for what, c in d["why"].items()}  # in this world every reference for problem 3 is right
    assert y == {"the checker's reference is right": [1, 1], "stopped by a right reference": [0, round(2 / 3, 4)], "stopped by a wrong one": [0, 0]}
    text = an.markdown(d, "he")
    assert "(O9: confirmed, O10: not confirmed)" in text and "| 7B | 3, 1 | 0% | 67% |" in text


def cut(code: str) -> str:
    return f"```python\n{code}{tm.CUT}. The text above is partial."


REF = "def reference(s):\n    return s.count('(')\n\ndef gen_inputs():\n"


@pytest.mark.parametrize("written, whole", [
    ("    return [\n        ('a, (b',),  # one, two\n        ('c',),\n        ('d", "    return [\n        ('a, (b',),  # one, two\n        ('c',)]\n"),  # in the middle of an input
    ("    return [('a',), ('b',), ('c", "    return [('a',), ('b',)]\n"),  # all on one line
    ("    inputs = [\n        ('a', [1, 2]),\n        ('b', [3,", "    inputs = [\n        ('a', [1, 2])]\n    return inputs\n"),  # the list has a name
    ("    inputs = []\n    inputs.append(('a',))\n    inputs.append(('b'", "    inputs = []\n    inputs.append(('a',))\n    return inputs\n"),  # one line per input
])
def test_a_list_of_inputs_that_was_cut_off_is_closed(written, whole):
    assert tm.whole(cut(REF + written)) == f"```python\n{REF}{whole}```"


@pytest.mark.parametrize("reply", [
    f"```python\n{REF}    return [('a',)]\n```",  # not cut off
    cut("def reference(s):\n    x = [1, 2,"), cut(REF.split("def gen")[0] + "def gen_inputs():\n"),  # no list of inputs yet
    cut(REF + "    return [\n        ('No 'x' in it',),\n        ('b',),\n        ('c"),  # the model's own mistake is not repaired
    "OPENCLAW ERROR: timeout",
])
def test_any_other_reply_stays_as_it_is(reply):
    assert tm.whole(reply) == reply


def test_the_rehearsal_has_one_start_and_no_verdict(tmp_path):
    d = an.build("pilot", str(world(tmp_path, "pilot")))
    assert "O9" not in d and d["writers"]["7B"]["starts"] == N and "rehearsal" in an.markdown(d, "pilot")


def test_the_files_for_the_sandbox_hold_this_round_only(tmp_path, monkeypatch):
    root = world(tmp_path)
    assert tm.checks(root, "team-xds-he-r1") == ["gen-examples-team-xds-he-r1", "gen-team-xds-he-r1-x7b", "gen-team-xds-he-r1-xds"]
    a, b = tm.jsonl(root / "gen-examples-team-xds-he-r1" / "log.jsonl"), tm.jsonl(root / "gen-team-xds-he-r1-x7b" / "log.jsonl")
    assert {x["problem_id"] for x in a} == {PID(2), PID(3), PID(4)} and len(b) == 9 and {x["run_id"] for x in b} == {"gen-team-xds-he-r1-x7b"} and "x7b" in b[0]["response"]
    d = root / "gen-team-xds-he-r1-x7b"
    assert json.loads((d / "verify_meta.json").read_text())["corpus_run"] == "team-xds-he-r1" and (d / "exec_args.txt").read_text() == f"--strategies {tm.REFERENCE}\n" and (d / "verifier_config.txt").read_text() == "configs/heldout_local.toml\n"
    from verifier.analysis import recall_similarity
    monkeypatch.setattr(recall_similarity, "official", lambda: {PID(p): ("", "f") for p in range(N)})
    assert tm.references(root, "he") == "refs-team-he"
    rows = tm.jsonl(root / "refs-team-he" / "corpus.jsonl")
    assert len(rows) == 36 and rows[0]["solution"].endswith("\n\nf = reference\n") and {x["candidate_id"] for x in rows} == {f"{m}-s{s}" for m in tm.MODELS for s in (6, 7, 8)}
    with pytest.raises(ValueError):
        tm.parts("team-x14b-he-r0")


def test_all_agents_get_the_same_problem(tmp_path, monkeypatch):
    import importlib
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parents[1] / "openclaw"))
    import run_local_skill as runner
    for name in ("CONFIG", "LOCAL_WORKSPACE", "STRATEGY", "MODEL", "TEMPERATURE", "MAX_TOKENS", "settings", "turns"):
        monkeypatch.setattr(runner, name, getattr(runner, name))  # put back afterwards
    monkeypatch.setattr(runner.server_up, "__defaults__", runner.server_up.__defaults__)
    agents, root = importlib.import_module("run_team"), world(tmp_path)
    problems = {PID(p): {"entry_point": "f", "prompt": "def f(x):\n    '''Same.'''\n"} for p in range(N)}
    role, args = agents.prepare("team-xds-he-r1", str(root))
    turns = runner.turns("skill", [], problems, [])
    assert role == "writer" and len(turns) == 9 and turns[0][0] == 10 + int(turns[0][2][1:]) and turns[0][3].startswith("Function name: f\n\nSpecification:")
    q = runner.settings(11)["agents"]["defaults"]; params = q["models"][q["model"]["primary"]]["params"]
    assert q["model"]["primary"] == "fyp-llamacpp/deepseek-coder-v2-lite-instruct-q4km" and params["extra_body"]["seed"] == 11 and (params["temperature"], params["maxTokens"]) == (0.8, 1024)
    assert runner.STRATEGY == {"skill": "generate"} and runner.LOCAL_WORKSPACE.name == "workspace-coder" and args[:5] == ["skill", "--corpus", "heldout-mac-q15b", "--run-id", "team-xds-he-r1"]
    role, args = agents.prepare("gen-heldout-mac-xds-openclaw-steps", str(root))
    refs = runner.turns("skill", [], problems, [])
    assert role == "checker" and len(refs) == 18 and {(t[0], t[2]) for t in refs} == {(s, "*") for s in (6, 7, 8)} and refs[0][3] == runner.NAMED_SKILL + "/diffref-oracle " + turns[0][3] and runner.STRATEGY == {"skill": tm.REFERENCE} and args[-3:] == ["6", "7", "8"]
    assert runner.LOCAL_WORKSPACE.name == "workspace-steps" and runner.MAX_TOKENS == 1536 and runner.server_up.__defaults__ == ("http://127.0.0.1:8081/health",)
    writes, checks = ((runner.HERE / f"openclaw-team{x}.json5").read_text() for x in ("", "-checker"))
    assert all(f'id: "{m}"' in text for m in tm.MODELS.values() for text in (writes, checks)) and "supportsTools: true" not in writes and "supportsTools: false" not in checks
    rules = lambda text: text[text.index("  tools: {"):]
    assert rules(checks) == rules((runner.HERE / "openclaw-local-skill.json5").read_text())  # a checker may do what the 7B may do in the registered tests
    last = [(runner.HERE / f"workspace-{x}" / "AGENTS.md").read_text().splitlines()[-1] for x in ("coder", "steps")]
    assert last[0] == last[1] and "reference" not in (runner.HERE / "workspace-coder" / "AGENTS.md").read_text()


def again(root, forgot):
    """The examples once more without the problem's import lines. forgot: (writer, round, problem, start) of the answers that need them."""
    for w in tm.MODELS:
        for r in range(tm.ROUNDS):
            run = tm.run_name(w, "he", r)
            rows = [json.loads(x) for x in (root / f"gen-examples-{run}" / "exec_records.jsonl").read_text().splitlines()]
            write(root / f"gen-examples-asis-{run}" / "exec_records.jsonl", [{**x, "verdict": x["verdict"] and (w, r, x["problem_id"], x["candidate_id"]) not in forgot} for x in rows])


def test_a_program_that_forgot_an_import_does_not_pass_the_examples(tmp_path):
    root = world(tmp_path)
    again(root, {("x7b", 0, PID(3), "s0")})
    d = asis.build("he", str(root)); f = d["first answers"]
    assert f["counts"]["wrong, pass the examples"] == [[6, 6], [9, 9]] and f["counts"]["stopped"] == [[0, 4], [6, 0]]  # one program less of the 7B
    assert d["answers that need the problem's imports, by round"] == {"7B": [{"answers": 1, "problems": 1}, *[{"answers": 0, "problems": 0}] * 2], "DeepSeek": [{"answers": 0, "problems": 0}] * 3}
    assert d["as first registered"] == an.build("he", str(root)) and d["as first registered"]["first answers"]["counts"]["wrong, pass the examples"] == [[9, 9], [9, 9]]
    one = lambda x: x["writers"]["7B"]["ways"]["examples"]["answers"]["value"]
    assert one(d) - one(d["as first registered"]) == pytest.approx(1 / 18)  # the examples send it back, and the next answer is the one that counts
    text = asis.markdown(d, "he")
    assert "pass the examples only with them, by round: 7B 1, 0, 0; DeepSeek 0, 0, 0." in text and "| stopped, same minus other model (O9) | -66.7 " in text


def test_the_amended_step_needs_its_own_run_and_never_fails_a_right_answer(tmp_path):
    root = world(tmp_path)
    with pytest.raises(FileNotFoundError):
        asis.build("he", str(root))
    again(root, {("xds", 0, PID(0), "s1")})  # a right answer cannot need the imports, since the hidden tests do not add them
    with pytest.raises(ValueError, match="right, but it does not run|a round is missing"):
        asis.build("he", str(root))
    f = root / "gen-examples-asis-team-x7b-he-r0" / "exec_records.jsonl"
    f.write_text("".join(f.read_text().splitlines(keepends=True)[1:]))
    with pytest.raises(ValueError, match="not run again on these answers"):
        asis.judged(root, "x7b", "he", 0)


def test_the_examples_are_run_again_with_the_check_that_adds_nothing(tmp_path):
    d = tmp_path / "gen-examples-team-xds-he-r1"
    write(d / "log.jsonl", [{"run_id": d.name, "problem_id": PID(3), "response": "```python\nassert f(1) == 1\n```"}])
    (d / "verify_meta.json").write_text(json.dumps({"corpus_run": "team-xds-he-r1", "run_id": d.name})); (d / "verifier_config.txt").write_text("configs/examples.toml\n")
    assert asis.prepare(tmp_path, "he") == ["team-xds-he-r1"]
    new = tmp_path / "gen-examples-asis-team-xds-he-r1"
    assert (new / "exec_args.txt").read_text() == "--strategies selftest\n" and json.loads((new / "verify_meta.json").read_text()) == {"corpus_run": "team-xds-he-r1", "run_id": new.name}
    assert [json.loads(x)["run_id"] for x in (new / "log.jsonl").read_text().splitlines()] == [new.name] and (new / "verifier_config.txt").read_text() == "configs/examples.toml\n"


@pytest.mark.parametrize("harness, status", [(1, "candidate_error"), (2, "ok")])
def test_only_the_second_version_of_the_check_hides_a_missing_import(harness, status):
    """The scripts themselves, on a snippet of our own."""
    import subprocess
    import sys
    from verifier.strategies.exec_based import build_script, parse_result
    code = build_script("selftest", "def f(x: List[int]) -> int:\n    return len(x)\n", "assert f([1]) == 1\n", "f", "@@n@@", harness=harness, imports="from typing import List")
    assert parse_result(subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, timeout=30).stdout, "@@n@@")["status"] == status


def test_the_worked_example_is_the_first_start_that_meets_the_rule():
    """The rule was fixed before the answers existed. The number of a problem counts, not its text (HumanEval/9 comes before HumanEval/10)."""
    from verifier.analysis import team_example as ex
    a = lambda ok, examples=True, same=None, other=None: {"ok": ok, "examples": examples, "same": same, "other": other}
    caught, right = a(False, same=True, other=False), a(True, same=True, other=True)
    seven = {("HumanEval/10", 0): [caught, right], ("HumanEval/9", 1): [caught, a(True, other=False), right], ("HumanEval/9", 0): [caught, a(False, other=True)],  # ends wrong
             ("HumanEval/1", 0): [a(False, same=False, other=False), right], ("HumanEval/2", 0): [a(False, examples=False, other=False), right], ("HumanEval/3", 0): [right]}
    deep = {("HumanEval/0", 0): [caught, right], ("HumanEval/4", 0): [a(True, other=False), a(True, other=False), a(True, other=False)]}
    assert ex.choose({"x7b": seven, "xds": deep}) == ("x7b", "HumanEval/9", 1)
    assert ex.choose({"x7b": {k: seven[k] for k in [("HumanEval/9", 0), ("HumanEval/3", 0)]}, "xds": deep}) == ("xds", "HumanEval/0", 0)  # the 7B's start ends wrong
    assert ex.choose({"x7b": {("HumanEval/9", 0): seven["HumanEval/9", 0]}, "xds": {("HumanEval/4", 0): deep["HumanEval/4", 0]}}) == ("x7b", "HumanEval/9", 0)  # without the last condition
    assert ex.choose({"x7b": {("HumanEval/3", 0): [right]}, "xds": {}}) is None
    n = ex.counts({"x7b": seven, "xds": deep})
    assert n["starts"] == {"7B": 6, "DeepSeek": 2} and n["meet the rule"] == {"7B": 2, "DeepSeek": 1} and n["right first answer stopped by the other model"] == {"7B": 0, "DeepSeek": 1}
    assert n["ends with a wrong answer that the other model let through"] == {"7B": 1, "DeepSeek": 0} == n["stopped only by the other model, without a right answer in the end"]


def test_the_cost_counts_the_answers_up_to_the_accepted_one_and_one_reference(tmp_path):
    from verifier.analysis import team_cost
    root = world(tmp_path)
    again(root, set())
    for m, n in (("x7b", 100), ("xds", 300)):
        f = root / tm.SETS["he"]["references"].format(m) / "log.jsonl"
        write(f, [{**json.loads(x), "output_tokens": n} for x in f.read_text().splitlines()])
        for r in range(tm.ROUNDS):
            write(root / tm.run_name(m, "he", r) / "log.jsonl", [{"problem_id": p, "candidate_id": f"s{s}", "output_tokens": 10 * (r + 1)} for p, s in tm.todo(root, m, "he", r)])
    d = team_cost.build("he", str(root))["output tokens per start"]; seven = d["7B"]
    assert seven["writer alone"] == {"writer": 10, "checker": 0} and seven["examples"]["writer"] == pytest.approx((4 * 10 + 30 + 60) / 6)  # problem 2 takes two answers, problem 4 three
    assert seven["other model checks"]["writer"] == pytest.approx((9 * 10 + 3 * 30 + 3 * 60 + 2 * 60 + 10) / 18) and seven["other model checks"]["checker"] == 300 == d["DeepSeek"]["same model checks"]["checker"]
    assert d["both writers"]["same model checks"]["checker"] == 200 and "| both writers | same model checks | " in team_cost.markdown({"output tokens per start": d})


def test_the_two_numbers_are_also_given_without_disputed_labels_and_without_any_single_problem(tmp_path):
    from verifier.analysis import team_robust
    root, reports = world(tmp_path / "results"), tmp_path / "reports"
    again(root, set())
    folder = reports / "label-agreement"
    folder.mkdir(parents=True)
    (folder / "cases.json").write_text(json.dumps([{"case": "a", "problem": PID(5), "group": "heldout-haiku-gen", "rater1": "genuine"}, {"case": "b", "problem": PID(4), "group": "another set", "rater1": "contested"}]))
    for x, label in (("a", "genuine"), ("b", "contested")):
        (folder / f"rater_{x}.json").write_text(json.dumps([{"case": "a", "label": label}, {"case": "b", "label": label}]))
    d, main = team_robust.build("he", str(root), str(reports)), asis.build("he", str(root))
    assert d["all"]["O9"] == main["first answers"]["contrasts"]["stopped"]["same minus other"]
    assert d["all"]["O10"] == main["both writers"]["differences"]["other model checks minus examples"]["wrong but accepted"]
    assert (d["problems"], d["without disputed labels"]["problems"]) == (N, N - 1) and d["without disputed labels"]["O9"]["value"] == d["all"]["O9"]["value"]  # one rater disputes problem 5, which holds no wrong program
    assert d["without disputed labels"]["O10"]["value"] == pytest.approx(d["all"]["O10"]["value"] * N / (N - 1))
    assert d["one problem left out"]["O9"]["problems left out"] == 0 and "| O9: stopped, same minus other model |" in team_robust.markdown(d)  # all wrong programs are on problem 3
    rows = team_robust.np.array([-0.5, 0, -0.1, 0.2])
    one = team_robust.one_out(rows, list("abcd"), rows != 0, team_robust.mean)
    assert one["problems left out"] == 3 and one["lowest"]["without"] == "d" and one["lowest"]["value"] == pytest.approx(-0.2) and one["highest"]["without"] == "a" and "a" in one["the interval reaches zero without"]


def test_the_reasons_are_counted_the_same_way_for_the_agents_and_for_the_saved_programs(tmp_path):
    """The shares of stopped programs have to add up to those of the two registered comparisons."""
    spec = importlib.util.spec_from_file_location("saved_world", Path(__file__).with_name("test_shared_mistakes.py"))
    spec.loader.exec_module(other := importlib.util.module_from_spec(spec))
    from verifier.analysis import shared_mistakes as sm, team_why
    a, b = tmp_path / "a", tmp_path / "b"
    again(world(a), set())
    x = team_why.table(team_why.agents(a, "he"))
    main = asis.build("he", str(a))["first answers"]
    adds_up = lambda t, stopped: [[p + q for p, q in zip(*rows)] for rows in zip(t["shares"]["stopped, right"], t["shares"]["stopped, wrong"])] == [[pytest.approx(v) for v in row] for row in stopped]
    assert x["meetings"] == main["counts"]["wrong, pass the examples"] and adds_up(x, main["shares"]["stopped"])
    assert x["shares"]["right"] == [[1, 1], [1, 1]] and x["contrasts"]["stopped, right"]["same minus other"]["value"] == pytest.approx(-2 / 3)  # every reference for problem 3 is right here
    # the saved programs: each model misses its own mistakes, and DeepSeek's references for problems 0 and 1 are wrong themselves
    other.world(b, "he")
    for name, m in (("7B", "x7b"), ("DeepSeek", "xds")):
        write(b / sm.SETS["he"]["models"][name][1][0] / "artefact_checks.jsonl", [{"problem_id": f"Mbpp/{p}", "strategy": sm.REF, "seed": s, "canonical_accepted": not (m == "xds" and p < 2)} for p in range(other.N) for s in sm.SEEDS])
    y, saved = team_why.table(team_why.programs(b, "he")), sm.score(b, "he")
    assert y["meetings"] == [[24, 24], [24, 24]] and adds_up(y, [row[:2] for row in saved["shares"]["stopped"][:2]])
    assert y["shares"] == {"right": [[1, 0.5], [1, 0.5]], "stopped, right": [[0, 0.5], [1, 0]], "stopped, wrong": [[0, 0.5], [0, 0]]}
    text = team_why.markdown({"models": ["7B", "DeepSeek"], "two agents": x, "saved programs of the same two models": y})
    assert "| 7B | DeepSeek | 24 | 50% | 50% | 50% |" in text and "## Saved programs of the same two models" in text
