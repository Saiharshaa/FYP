"""The analysis of the OpenClaw skill with the 7B, on made-up turns, and the runner's list of turns."""
import json
import sys
from pathlib import Path

import pytest

from verifier.analysis import openclaw_skill as oc

sys.path.insert(0, str(Path(__file__).parents[1] / "openclaw"))


def write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


@pytest.fixture
def results(tmp_path):
    """Four problems with two candidates each (one right). The skill is right on problems 0-2 and unusable on 3; asking accepts everything."""
    corpus = [{"problem_id": f"HumanEval/{p}", "candidate_id": c, "correct": c == "good", "solution": "", "failure_category": "none"} for p in range(4) for c in ("good", "bad")]
    write(tmp_path / "heldout" / "corpus.jsonl", corpus)
    log = lambda run, s, seeds, say: [{"run_id": run, "problem_id": r["problem_id"], "candidate_id": r["candidate_id"], "strategy": s, "seed": k, "prompt": "", "response": say(r), "verdict": None, "input_tokens": 0,
                                       "output_tokens": 0, "latency_s": 0, "timestamp": "", "model": "m", "temperature": 0.7, "max_tokens": 1, "finish_reason": "stop"} for k in seeds for r in corpus]
    right = lambda r: "NO VERDICT" if r["problem_id"].endswith("3") else "VERDICT: CORRECT" if r["correct"] else "VERDICT: INCORRECT"
    yes = lambda r: "VERDICT: CORRECT"
    write(tmp_path / oc.RUN / "log.jsonl", log(oc.RUN, oc.SKILL, oc.S3, right) + log(oc.RUN, oc.ASKED, [0], yes))
    write(tmp_path / oc.HARNESS / "log.jsonl", log(oc.HARNESS, "direct-swapped", oc.S3, yes) + log(oc.HARNESS, "diffref-v2", oc.S3, right))
    for run in (oc.RUN, oc.HARNESS):
        (tmp_path / run / "verify_meta.json").write_text(json.dumps({"corpus_run": "heldout"}))
    turns = [(p, k) for k in oc.S3 for p in range(4)]
    write(tmp_path / oc.GEN / "log.jsonl", [{"problem_id": f"HumanEval/{p}", "strategy": oc.SKILL, "seed": k, "response": ""} for p, k in turns])
    write(tmp_path / oc.GEN / "turns.jsonl", [{"problem_id": f"HumanEval/{p}", "seed": k, "tools": None if (p, k) == (0, 0) else {"calls": 1, "tools": ["read"], "failures": int((p, k) == (1, 0))}} for p, k in turns])
    write(tmp_path / oc.GEN / "artefact_checks.jsonl", [{"problem_id": f"HumanEval/{p}", "strategy": oc.SKILL, "seed": k, "canonical_accepted": None if p == 3 else p != 2} for p, k in turns])
    return tmp_path


def test_turns_and_outcomes(results):
    d = oc.build(str(results))
    t = d["turns"]
    assert (t["turns"], t["loaded"], t["usable"], t["right"], t["loaded_and_usable"]) == (12, 10, 9, 6, 7)
    assert d["O3"] == "not confirmed" and d["skill_vs_asked"]["mcc"]["diff"] > 0.5 and d["skill_vs_harness_reference"]["mcc"]["diff"] == 0
    assert "| skill, against" in oc.markdown(d) and "second version" not in d
    assert [d["by_seed"][k]["turns"]["loaded"] for k in oc.S3] == [0, 0, 0]  # by the stricter rule: these turns only used `read`


def test_the_share_is_reported_while_the_run_without_the_skill_is_not_finished(results):
    whole, path = oc.build(str(results)), results / oc.RUN / "log.jsonl"
    rows = [json.loads(x) for x in path.read_text().splitlines()]
    write(path, [r for r in rows if r["strategy"] == oc.SKILL] + [r for r in rows if r["strategy"] == oc.ASKED][:3])
    d = oc.build(str(results))
    assert d["O3"] == whole["O3"] and d["turns"] == whole["turns"] and d["O4"] == "open" and "skill_vs_asked" not in d and whole["O4"] != "open"
    assert d["skill_vs_harness_reading"] == whole["skill_vs_harness_reading"] and "not finished" in oc.markdown(d) and "| open | open |" in oc.markdown(d)


def test_the_second_version_has_its_own_run_and_a_stricter_rule(results):
    import shutil
    move = lambda x: {**x, "seed": x["seed"] + 3}
    for a, b in ((oc.GEN, oc.GEN2), (oc.RUN, oc.RUN2)):
        for f in (results / a).glob("*.jsonl"):
            write(results / b / f.name, [move(json.loads(x)) for x in f.read_text().splitlines()])
    shutil.copy(results / oc.RUN / "verify_meta.json", results / oc.RUN2)
    path = results / oc.GEN2 / "turns.jsonl"
    write(path, [{**x, "tools": {"calls": 2, "tools": ["read"] if x["seed"] == 4 else ["read", "skills_read"], "failures": 1}} for x in map(json.loads, path.read_text().splitlines())])
    d = oc.build(str(results)); two = d["second version"]
    assert two["turns"]["turns"] == 12 and two["turns"]["loaded"] == 8 and two["turns"]["loaded_and_usable"] == 6 and two["O5"] == "not confirmed"
    assert [two["by_seed"][k]["turns"]["loaded"] for k in oc.NEW3] == [4, 0, 4] and two["skill_vs_asked"]["mcc"]["diff"] == d["skill_vs_asked"]["mcc"]["diff"]
    assert "Second version" in oc.markdown(d) and "| 4 | 0 of 4 |" in oc.markdown(d)


def later(results, gen, run, shift, change=lambda x: x):
    """Another version: the first one's files with later seeds and one change per line."""
    import shutil
    for a, b in ((oc.GEN, gen), (oc.RUN, run)):
        for f in (results / a).glob("*.jsonl"):
            write(results / b / f.name, [change({**x, "seed": x["seed"] + shift}) for x in map(json.loads, f.read_text().splitlines())])
    shutil.copy(results / oc.RUN / "verify_meta.json", results / run)


def test_a_limit_that_only_the_estimate_keeps_is_met_and_not_confirmed():
    say = lambda share, low: oc.verdicts({"turns": {"share": share, "share_ci": [low, 1.0]}})[0]
    assert (say(0.95, 0.9), say(0.8, 0.8), say(0.81, 0.77), say(0.79, 0.7)) == ("confirmed", "confirmed", oc.MET, "not confirmed")
    ci = oc.share_interval([("a", True), ("a", True), ("b", True), ("b", False)])
    assert ci == [0.5, 1.0] and oc.share_interval([("a", True), ("b", True)]) == [1.0, 1.0]  # problems are drawn, not turns


def test_replies_with_another_function_name_are_counted_by_seed(tmp_path):
    write(tmp_path / "g" / "log.jsonl", [{"seed": 3, "response": "def reference(x):"}, {"seed": 4, "response": "def string_xor(a, b):"}, {"seed": 4, "response": "def reference(a):"}])
    assert oc.other_name(str(tmp_path), "g") == {3: 0, 4: 1}


def test_the_third_version_is_compared_with_the_second_one(results):
    def better(x):  # the skill was loaded and the reference is right in every turn
        return {**x, **({"tools": {"calls": 1, "tools": ["skills_read"], "failures": 0}} if "tools" in x else {}), **({"canonical_accepted": True} if "canonical_accepted" in x else {})}
    later(results, oc.GEN3, oc.RUN3, 6, better)
    d = oc.build(str(results)); own = d["third version"]
    assert own["O7"] == "open" and "the second version is not finished" in oc.markdown(d) and own["turns"]["loaded"] == own["turns"]["turns"] == 12 and "O5" not in own
    assert own["O8"] == d["O4"] and own["skill_vs_asked"] == d["skill_vs_asked"] and list(own["by_seed"]) == oc.LAST3
    later(results, oc.GEN2, oc.RUN2, 3)
    d = oc.build(str(results)); x = d["third version"]["right references per turn"]
    assert (x["a"], x["b"], x["diff"], x["turns"]) == (1, 0.5, 0.5, [12, 12]) and d["third version"]["O7"] == ("confirmed" if x["ci"][0] > 0 else "not confirmed") and "O7 (" in oc.markdown(d)


def test_the_agent_of_its_own_is_compared_with_the_third_version(results):
    def always_right(x):  # as an agent, with a right reference in every turn
        return {**x, **({"strategy": oc.AGENT} if x.get("strategy") == oc.SKILL else {}), **({"canonical_accepted": True} if "canonical_accepted" in x else {})}
    later(results, oc.GEN3, oc.RUN3, 6)
    later(results, oc.GEN4, oc.RUN4, 9, always_right)
    (results / oc.GEN4 / "turns.jsonl").unlink()  # nothing is loaded, so nobody asks which tools were called
    replies = [json.loads(x) for x in (results / oc.GEN4 / "log.jsonl").read_text().splitlines()]
    write(results / oc.AS_WRITTEN / "log.jsonl", [{**x, "response": "def f(x): ..." if x["problem_id"] == "HumanEval/0" else x["response"]} for x in replies])
    d = oc.build(str(results)); own, x, y = d["agent of its own"], d["agent of its own"]["right references per turn"], d["agent of its own"]["right references per turn, the task's name not accepted"]
    assert own["turns"] == {"turns": 12, "usable": 12, "right": 12, "name of the task": 3} and own["turns, the task's name not accepted"] == {"turns": 12, "usable": 9, "right": 9}
    assert (x["a"], x["b"], x["turns"]) == (1, 0.5, [12, 12]) and (y["a"], y["b"]) == (0.75, 0.5) and own["O11"] == ("confirmed" if x["ci"][0] > 0 else "not confirmed")
    assert own["O12"] == d["O4"] and own["skill_vs_asked"] == d["skill_vs_asked"] and own["skill_vs_harness_reference"]["mcc"]["diff"] == 0 and list(own["by_seed"]) == oc.OWN3
    text = oc.markdown(d)
    assert "O11 (" in text and "3 had the function name of the task. If that name is not accepted: 9 usable, 9 right" in text and "| agent, against the 7B asked for a verdict in OpenClaw |" in text and "| 11 | 4 of 4 | 4 |" in text
    rows = [json.loads(x) for x in (results / oc.RUN / "log.jsonl").read_text().splitlines()]
    write(results / oc.RUN / "log.jsonl", [r for r in rows if r["strategy"] == oc.SKILL])  # the 7B has not been asked for a verdict yet
    d = oc.build(str(results))
    assert d["agent of its own"]["O12"] == "open" and d["agent of its own"]["O11"] == own["O11"] and "O12 (open)" in oc.markdown(d)


def test_only_the_function_name_of_the_task_is_changed_and_only_where_there_is_no_reference():
    from accept_name import accept
    wrong = "```python\ndef mean(xs):\n    return sum(xs) / len(xs)\n\ndef gen_inputs():\n    return [([1, 2],)]  # meaning: mean of two\n```"
    assert accept(wrong, "mean") == wrong.replace("def mean(", "def reference(").replace("mean of two", "reference of two")
    both = wrong + "\ndef reference(xs):\n    return mean(xs)"
    assert accept(both, "mean") == both and accept(wrong, "median") == wrong and accept("no code", "mean") == "no code"


def test_the_runner_asks_each_problem_or_each_candidate_once_per_seed():
    from run_local_skill import record, turns
    rows = [{"problem_id": p, "candidate_id": c, "solution": "return x"} for p in ("a", "b") for c in ("1", "2")]
    problems = {p: {"entry_point": f"f_{p}", "prompt": f"def f_{p}(x): ..."} for p in ("a", "b")}
    skill, asked = turns("skill", rows, problems, [0, 1]), turns("reading", rows, problems, [0])
    assert [x[:3] for x in skill] == [(0, "a", "*"), (0, "b", "*"), (1, "a", "*"), (1, "b", "*")] and "\n- diffref-oracle\n\nUser request:\n/diffref-oracle Function name: f_a" in skill[0][3]
    assert [x[:3] for x in asked] == [(0, "a", "1"), (0, "a", "2"), (0, "b", "1"), (0, "b", "2")] and "return x" in asked[0][3] and "diffref" not in asked[0][3]
    ok = {"ok": True, "final": "VERDICT: INCORRECT", "usage": {"input": 5, "output": 2}}
    assert record("reading", "r", 0, "a", "1", "m", ok, "", 1.0).verdict is False
    failed = record("reading", "r", 0, "a", "1", "m", {"ok": False, "error": {"kind": "incomplete_turn", "message": "x"}}, "", 1.0)
    assert failed.verdict is None and failed.finish_reason == "openclaw-error" and failed.response.startswith("OPENCLAW ERROR: incomplete_turn")


def test_the_7b_gets_the_same_skill_as_claude_and_the_words_that_the_adapter_looks_for():
    import run_local_skill as r
    import tool_adapter
    here = Path(r.HERE)
    assert (here / "workspace-local/skills/diffref-oracle/SKILL.md").read_bytes() == (here / "workspace/skills/diffref-oracle/SKILL.md").read_bytes()
    assert r.NAMED_SKILL.startswith(tool_adapter.NAMED) and "WORKSPACE_DIR" in r.CONFIG.read_text()


def test_the_agent_of_its_own_gets_the_skills_words_in_its_file_and_only_the_problem_in_a_message(monkeypatch):
    """run_agent.py changes the runner that it imports. The changes are undone after the test."""
    import importlib.util
    import run_local_skill as runner
    for name in ("CONFIG", "LOCAL_WORKSPACE", "STRATEGY", "NAMED_SKILL", "skill_message"):
        monkeypatch.setattr(runner, name, getattr(runner, name))
    monkeypatch.setattr(runner.server_up, "__defaults__", runner.server_up.__defaults__)
    folder = Path(runner.__file__).parent
    spec = importlib.util.spec_from_file_location("run_agent", folder / "run_agent.py")
    spec.loader.exec_module(importlib.util.module_from_spec(spec))
    rows, problems = [{"problem_id": "HumanEval/0", "candidate_id": "c"}], {"HumanEval/0": {"entry_point": "f", "prompt": "def f(x):\n    \"\"\"Double x.\"\"\"\n"}}
    ((seed, problem, candidate, message),) = runner.turns("skill", rows, problems, [6])
    assert (seed, problem, candidate) == (6, "HumanEval/0", "*") and message.startswith("Function name: f\n") and "Double x." in message and "/" not in message.splitlines()[0]
    r = runner.record("skill", "g", 6, problem, candidate, message, {"ok": True, "final": "x"}, "", 1.0)
    from verifier.strategies.exec_based import EXEC_STRATEGIES
    assert r.strategy == "diffref-openclaw-agent" and EXEC_STRATEGIES[r.strategy].kind == "diffref" and EXEC_STRATEGIES[r.strategy].harness == EXEC_STRATEGIES["diffref-v2"].harness
    skill, agents = (folder / "workspace-local/skills/diffref-oracle/SKILL.md").read_text().split("---\n", 2)[2].strip(), (runner.LOCAL_WORKSPACE / "AGENTS.md").read_text()
    note = (folder / "workspace-local/AGENTS.md").read_text().split("\n\n", 1)[1]
    assert agents == f"# Verifier agent\n\n{skill}\n\n{note}" and not (runner.LOCAL_WORKSPACE / "skills").exists()
    config = runner.CONFIG.read_text()
    assert "supportsTools: false" in config and 'deny: ["*"' in config and "127.0.0.1:8080" in config
