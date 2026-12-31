"""The two-agent runs: who is asked again, how an answer is checked, and what the table counts. All data here is made up."""
import json

import pytest

from verifier.analysis import team as an
from verifier.harness import team as tm

N = 6  # problems; the last one has no example in its statement


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def answer(p, s, r, coder):
    """Right from the start for problems 0, 1 and 5. Problem 2 is right from the second answer on, 3 passes the example but is wrong, 4 never passes it."""
    return {"ok": p in (0, 1, 5) or p == 2 and r > 0, "examples": p != 4 and not (p == 2 and r == 0)}


def world(root, team="b", key="he", coder=answer):
    v, pid = tm.SETS[key], lambda p: f"HumanEval/{p}"
    write(root / v["corpus"] / "corpus.jsonl", [{"problem_id": pid(p), "candidate_id": f"T0.2-{i}", "solution": "", "correct": True} for p in range(N) for i in range(2)])
    write(root / f"gen-examples-{v['corpus']}" / "log.jsonl", [{"run_id": "x", "problem_id": pid(p), "response": "```python\nassert f(1) == 1\n```"} for p in range(N - 1)])
    (root / f"gen-examples-{v['corpus']}" / "verify_meta.json").write_text(json.dumps({"corpus_run": v["corpus"]}))
    (root / f"gen-examples-{v['corpus']}" / "verifier_config.txt").write_text("configs/heldout_local.toml\n")
    write(root / v["verifier"] / "log.jsonl", [{"run_id": "v", "problem_id": pid(p), "seed": s, "strategy": tm.REFERENCE, "response": "```python\ndef reference(x):\n    return x\n```"} for p in range(N) for s in v["seeds"]])
    (root / v["verifier"] / "verify_meta.json").write_text(json.dumps({"strategies": {tm.REFERENCE: {}}}))
    write(root / v["verifier"] / "artefact_checks.jsonl", [{"problem_id": pid(p), "strategy": tm.REFERENCE, "seed": s, "canonical_accepted": p != 1} for p in range(N) for s in v["seeds"]])
    # the reference of problem 1 fails the example, so it is not used, although it would reject a right answer
    write(root / f"gen-examples-refs-team-{key}" / "exec_records.jsonl", [{"problem_id": pid(p), "candidate_id": f"s{s}", "verdict": p != 1} for p in range(N - 1) for s in v["seeds"]])
    for r in range(tm.ROUNDS):
        ask, run = tm.todo(root, team, key, r), tm.run_name(team, key, r)
        a = {(p, s): coder(int(p.split("/")[1]), s, r, team) for p, s in ask}
        write(root / run / "corpus.jsonl", [{"problem_id": p, "candidate_id": f"s{s}", "solution": "", "correct": x["ok"]} for (p, s), x in a.items()])
        write(root / f"gen-examples-{run}" / "exec_records.jsonl", [{"problem_id": p, "candidate_id": f"s{s}", "verdict": x["examples"]} for (p, s), x in a.items() if p != pid(N - 1)])
        # starts 0 and 1 have a reference that finds the bug in problem 3, start 2 has one that does not
        write(root / f"gen-{run}-x7b" / "exec_records.jsonl", [{"problem_id": p, "candidate_id": f"s{s}", "seed": k, "verdict": x["ok"] and p != pid(1) or p == pid(3) and k == v["seeds"][2]} for (p, s), x in a.items() for k in v["seeds"]])
    return root


def test_the_coder_is_asked_again_only_where_some_way_of_checking_is_not_done(tmp_path):
    root = world(tmp_path)
    asked = [set(tm.todo(root, "b", "he", r)) for r in range(tm.ROUNDS)]
    assert len(asked[0]) == 3 * N and tm.todo(root, "b", "he", 0)[:2] == [("HumanEval/0", 0), ("HumanEval/1", 0)]
    assert asked[1] == {(f"HumanEval/{p}", s) for p in (2, 3, 4) for s in range(3)}  # start 2 of problem 3 is accepted but wrong: only the perfect check goes on
    assert asked[2] == {(f"HumanEval/{p}", s) for p in (3, 4) for s in range(3)}  # problem 2 is right by now


def test_a_reference_that_fails_an_example_is_not_used(tmp_path):
    c = tm.outcomes(world(tmp_path), "b", "he", 0)
    assert c["HumanEval/1", 0] == {"ok": True, "examples": True, "reference": None, "plain": False} and tm.WAYS["team"](c["HumanEval/1", 0])
    assert c["HumanEval/5", 2]["examples"] is True and c["HumanEval/5", 2]["reference"] is True  # no example in the statement: nothing to fail, for the answer and for the reference
    assert c["HumanEval/3", 0]["reference"] is False and c["HumanEval/3", 2]["reference"] is True  # each start has its own reference


def test_a_missing_check_is_an_error(tmp_path):
    root = world(tmp_path)
    f = root / "gen-team-b-he-r0-x7b" / "exec_records.jsonl"
    write(f, [x for x in map(json.loads, f.read_text().splitlines()) if (x["problem_id"], x["candidate_id"], x["seed"]) != ("HumanEval/0", "s0", 6)])
    with pytest.raises(KeyError):
        tm.outcomes(root, "b", "he", 0)
    with pytest.raises(ValueError, match="a round is missing"):
        tm.follow([{"ok": False, "examples": False, "reference": None}], "examples")


def test_the_table_counts_what_the_user_is_handed(tmp_path):
    for team in tm.CODERS:
        world(tmp_path, team)
    d = an.build("he", str(tmp_path)); t = d["b"]; w = t["ways"]; s = lambda way, name: round(w[way][name]["share"], 4)
    assert t["answers asked for"] == [18, 9, 6] and t["first answers right"]["share"] == 0.5 and d["a"]["ways"] == w
    assert s("coder alone", "solved") == 0.5 and s("coder alone", "wrong but accepted") == 0.5 and s("coder alone", "answers") == 1
    assert s("examples", "solved") == round(4 / 6, 4) and s("examples", "wrong but accepted") == round(1 / 6, 4) and s("examples", "none accepted") == round(1 / 6, 4)
    assert s("team", "wrong but accepted") == round(1 / 18, 4) and s("team", "none accepted") == round(5 / 18, 4) and s("team", "solved") == s("examples", "solved")
    assert s("perfect check", "wrong but accepted") == 0 and s("perfect check", "solved") == round(4 / 6, 4)
    assert t["wrong first answers that pass the examples"] == 3 and round(t["of these, stopped by the checked reference"]["share"], 4) == round(2 / 3, 4)
    assert t["first answers"]["examples"]["far"] == 3 / 9 and t["first answers"]["examples, then checked reference"]["far"] == 1 / 9 and t["first answers"]["reference"]["frr"] == 3 / 9
    assert "reading" not in t["first answers"]  # not read yet
    x = t["differences"]["team minus examples"]["wrong but accepted"]
    assert round(x["share"], 4) == round(-2 / 18, 4) and t["O10"] == ("confirmed" if x["ci"][1] < 0 else "not confirmed") and "O9" in d["a"] and "(O10: " in an.markdown(d, "he")


def test_a_reviewer_that_reads_is_added_when_its_verdicts_exist(tmp_path):
    for team in tm.CODERS:
        world(tmp_path, team)
    first = tm.outcomes(tmp_path, "b", "he", 0)  # with INCORRECT first the reader is right about every answer, with CORRECT first it accepts all
    write(tmp_path / "verify-team-b-he-r0-x7b" / "log.jsonl", [{"problem_id": p, "candidate_id": f"s{s}", "strategy": k, "response": "VERDICT: CORRECT" if c["ok"] or k == "direct" else "VERDICT: INCORRECT"} for (p, s), c in first.items() for k in ("direct-swapped", "direct")])
    d = an.build("he", str(tmp_path)); f = d["b"]["first answers"]
    assert f["reading"] == {"far": 0, "frr": 0, "mcc": 1} and f["reading, CORRECT first"]["far"] == 1 and f["examples, then reading, CORRECT first"] == f["examples"] and "reading" not in d["a"]["first answers"]
    assert d["b"]["first answers, minus examples, MCC"]["examples, then reading, CORRECT first"]["diff"] == 0 and "| examples, then reading | 0.0% | 0.0% | 1.00 | +" in an.markdown(d, "he")


def test_the_files_for_the_sandbox_hold_this_round_only(tmp_path, monkeypatch):
    root = world(tmp_path)
    tm.checks(root, "team-b-he-r1")
    a, b = tm.jsonl(root / "gen-examples-team-b-he-r1" / "log.jsonl"), tm.jsonl(root / "gen-team-b-he-r1-x7b" / "log.jsonl")
    assert {x["problem_id"] for x in a} == {"HumanEval/2", "HumanEval/3", "HumanEval/4"} and len(b) == 9 and {x["run_id"] for x in b} == {"gen-team-b-he-r1-x7b"}
    assert json.loads((root / "gen-team-b-he-r1-x7b" / "verify_meta.json").read_text())["corpus_run"] == "team-b-he-r1" and (root / "gen-team-b-he-r1-x7b" / "exec_args.txt").read_text() == f"--strategies {tm.REFERENCE}\n"
    from verifier.analysis import recall_similarity
    monkeypatch.setattr(recall_similarity, "official", lambda: {f"HumanEval/{p}": ("", "f") for p in range(N)})
    assert tm.references(root, "he") == "refs-team-he"
    rows = tm.jsonl(root / "refs-team-he" / "corpus.jsonl")
    assert len(rows) == 18 and rows[0]["solution"].endswith("\n\nf = reference\n") and {x["candidate_id"] for x in rows} == {"s6", "s7", "s8"}
    with pytest.raises(ValueError):
        tm.parts("team-c-he-r0")


def test_the_coder_gets_the_message_of_the_verifier_agent(tmp_path, monkeypatch):
    import importlib
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parents[1] / "openclaw"))
    import run_local_skill
    for name in ("CONFIG", "LOCAL_WORKSPACE", "STRATEGY", "MODEL", "TEMPERATURE", "MAX_TOKENS", "settings", "turns"):
        monkeypatch.setattr(run_local_skill, name, getattr(run_local_skill, name))  # put back afterwards
    monkeypatch.setattr(run_local_skill.server_up, "__defaults__", run_local_skill.server_up.__defaults__)
    coder = importlib.import_module("run_coder")
    root = world(tmp_path)
    coder.prepare("team-b-he-r1", str(root))
    problems = {f"HumanEval/{p}": {"entry_point": "f", "prompt": "def f(x):\n    '''Same.'''\n"} for p in range(N)}
    turns = run_local_skill.turns("skill", [], problems, [])
    assert len(turns) == 9 and turns[0][0] == 10 + int(turns[0][2][1:]) and turns[0][3].startswith("Function name: f\n\nSpecification:")
    q = run_local_skill.settings(11)["agents"]["defaults"]
    assert q["model"]["primary"].endswith("7b-instruct-q4km") and q["models"][q["model"]["primary"]]["params"]["extra_body"]["seed"] == 11 and run_local_skill.STRATEGY == {"skill": "generate"}
    texts = [(run_local_skill.HERE / f"workspace-{x}" / "AGENTS.md").read_text() for x in ("coder", "agent")]
    assert texts[0].splitlines()[-1] == texts[1].splitlines()[-1] and "reference" not in texts[0]
