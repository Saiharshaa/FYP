"""Who writes, who checks. All data here is made up."""
import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest

from verifier.analysis import shared_mistakes as sm

N = 8  # problems; the last one prints no example


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def world(root, key="mbpp", stops=lambda writer, checker, p: writer != checker, bad_ref=()):
    """Every program of problems 0 to 3 is wrong and passes its example, that of problem 4 is wrong and fails it, the others are right.
    A reference stops a wrong program if `stops` says so, and also rejects the right program of problem 5."""
    m, pid = sm.SETS[key]["models"], lambda p: f"Mbpp/{p}"
    where = {name: runs[0] for name, (_, runs) in m.items()}
    for name, (own, runs) in m.items():
        write(root / own / "corpus.jsonl", [{"problem_id": pid(p), "candidate_id": f"own-s{s}", "solution": f"# {name}", "correct": p > 4} for p in range(N) for s in sm.SEEDS])
        (root / own / "verifier_config.txt").write_text("configs/x.toml\n")
        for run in runs:
            write(root / run / "log.jsonl", [{"run_id": run, "problem_id": pid(p), "seed": s, "strategy": k, "response": "x"} for p in range(N) for s in sm.SEEDS for k in (sm.REF, "direct")] if run == where[name] else [])
            (root / run / "verify_meta.json").write_text(json.dumps({"strategies": {sm.REF: {"a": 1}, "direct": {}}, "corpus_run": "old"}))
    asked = [{"problem_id": pid(p), "result": {"outcomes": ["pass"]}} for p in range(N - 1)]
    write(root / f"gen-examples-writers-{key}" / "artefact_checks.jsonl", asked)
    write(root / f"gen-examples-writers-{key}" / "exec_records.jsonl", [{"problem_id": pid(p), "candidate_id": f"{name}-s{s}", "verdict": p != 4} for p in range(N - 1) for name in m for s in sm.SEEDS])
    for n, (refs, source) in enumerate(sm.SETS[key]["examples"].items()):
        write(root / f"gen-examples-{source}" / "log.jsonl", [{"run_id": "old", "problem_id": pid(p)} for p in range(N - 1) if p % 2 == n])
        (root / f"gen-examples-{source}" / "verify_meta.json").write_text(json.dumps({"corpus_run": source}))
        (root / f"gen-examples-{source}" / "exec_args.txt").write_text("--strategies selftest-v2\n")
        (root / f"gen-examples-{source}" / "verifier_config.txt").write_text("configs/examples.toml\n")
        write(root / f"gen-examples-{refs}" / "artefact_checks.jsonl", asked if n == 0 else [])
        write(root / f"gen-examples-{refs}" / "exec_records.jsonl", [{"problem_id": pid(p), "candidate_id": f"{where[name]}-s{s}", "verdict": p != 4 and (name, p, s) not in bad_ref} for p in range(N - 1) for name in m for s in sm.SEEDS] if n == 0 else [])
    for checker in m:
        write(root / f"gen-writers-{key}-{checker}" / "exec_records.jsonl", [{"problem_id": pid(p), "candidate_id": f"{writer}-s{s}", "seed": t, "verdict": not (stops(writer, checker, p) if p <= 4 else p == 5)} for p in range(N) for writer in m for s in sm.SEEDS for t in sm.SEEDS])
    return root


def test_a_model_that_misses_only_its_own_mistakes(tmp_path):
    d = sm.score(world(tmp_path), "mbpp")
    assert d["shares"]["stopped"] == [[0, 1], [1, 0]] and d["contrasts"]["stopped"]["same minus other"] == {"value": -1, "ci": [-1, -1]} and d["W2"] == "confirmed"
    n = d["counts"]
    assert n["wrong, pass the examples"] == [[24, 24], [24, 24]]  # 4 problems x 3 programs x 2 references of another seed
    assert n["programs"] == [[48, 48], [48, 48]] and n["handed over wrong"] == [[24, 0], [0, 24]]
    assert n["right, pass the examples"] == [[18, 18], [18, 18]] and n["rejected"] == [[6, 6], [6, 6]]  # problem 5
    assert d["contrasts"]["right but rejected"]["same minus other"]["value"] == 0 and d["problems with a wrong program that passes the examples"] == [4, 4]
    text = sm.markdown(d, "mbpp")
    assert "| 7B | 12, 4 | **0%** | 100% |" in text and "(W2: confirmed)" in text


def test_how_good_a_model_writes_or_checks_cancels_out(tmp_path):
    d = sm.score(world(tmp_path, stops=lambda w, c, p: c == "DeepSeek"), "mbpp")  # one checker stops all, the other nothing, whoever wrote it
    assert d["shares"]["stopped"] == [[0, 1], [0, 1]] and d["contrasts"]["stopped"]["same minus other"]["value"] == 0 and d["W2"] == "not confirmed"


def test_a_reference_that_fails_an_example_stops_nothing(tmp_path):
    d = sm.score(world(tmp_path, bad_ref={("DeepSeek", 0, 1)}), "mbpp")
    n = d["counts"]  # reference 1 of DeepSeek is out for problem 0, so two of the 7B's three programs lose one check; as a program it passes (the reply was cut off later)
    assert n["stopped"] == [[0, 22], [24, 0]] and n["wrong, pass the examples"] == [[24, 24], [24, 24]]


def test_missing_data_is_an_error(tmp_path):
    root = world(tmp_path)
    f = root / "gen-writers-mbpp-7B" / "exec_records.jsonl"
    rows = [json.loads(x) for x in f.read_text().splitlines()]
    write(f, [r for r in rows if (r["problem_id"], r["candidate_id"], r["seed"]) != ("Mbpp/7", "DeepSeek-s2", 1)])
    with pytest.raises(KeyError):
        sm.score(root, "mbpp")
    own = root / sm.SETS["mbpp"]["models"]["DeepSeek"][0] / "corpus.jsonl"
    write(own, [x for x in map(json.loads, own.read_text().splitlines()) if x["candidate_id"] == "own-s0"])  # as long as its seeds 1 and 2 do not exist
    with pytest.raises(ValueError, match="programs are missing"):
        sm.programs(root, "mbpp")


def test_the_files_for_the_sandbox(tmp_path):
    root = world(tmp_path)
    assert sm.prepare(root, "mbpp") == ["gen-examples-writers-mbpp", "gen-writers-mbpp-7B", "gen-writers-mbpp-DeepSeek"]
    assert len(sm.jl(root / "gen-examples-writers-mbpp" / "log.jsonl")) == N - 1 and (root / "gen-examples-writers-mbpp" / "exec_args.txt").read_text() == "--strategies selftest-v2\n"
    c, log = sm.jl(root / "writers-mbpp" / "corpus.jsonl"), sm.jl(root / "gen-writers-mbpp-DeepSeek" / "log.jsonl")
    assert len(c) == 6 * N and {x["candidate_id"] for x in c} == {f"{m}-s{s}" for m in ("7B", "DeepSeek") for s in range(3)} and c[0]["solution"] == "# 7B"
    assert len(log) == 3 * N and {(x["strategy"], x["run_id"]) for x in log} == {(sm.REF, "gen-writers-mbpp-DeepSeek")}
    meta = json.loads((root / "gen-writers-mbpp-DeepSeek" / "verify_meta.json").read_text())
    assert meta["corpus_run"] == "writers-mbpp" and list(meta["strategies"]) == [sm.REF]


def test_the_register_uses_the_same_number(tmp_path):
    root = world(tmp_path, stops=lambda w, c, p: (p + (w == c)) % 3 == 0)
    _, names, x = sm.counts(root, "mbpp")
    flat = x[..., :2].reshape(len(x), -1).sum(axis=0)
    assert np.isclose(sm.statistic(flat), sm.score(root, "mbpp")["contrasts"]["stopped"]["same minus other"]["value"]) and sm.statistic(np.stack([flat, flat])).shape == (2,)


def test_the_additive_fit_finds_the_effects_that_were_put_in():
    names = ["7B", "DeepSeek", "Haiku", "Sonnet", "Opus"]
    same, family = np.eye(5, dtype=bool), np.array([[i != j and i > 1 and j > 1 for j in range(5)] for i in range(5)])
    m = 0.5 + np.arange(5)[:, None] / 20 + np.arange(5)[None] / 10 - 0.3 * same - 0.1 * family
    assert np.allclose(sm.makers(m, names), [-0.3, -0.1]) and np.allclose(sm.makers(np.stack([m, m]), names), [[-0.3, -0.1]] * 2)


def test_the_reasons_add_up_and_the_price_is_counted(tmp_path):
    root = world(tmp_path)
    own = root / sm.SETS["mbpp"]["models"]["DeepSeek"][0] / "corpus.jsonl"
    write(own, [{**x, "correct": x["correct"] or x["problem_id"] == "Mbpp/0"} for x in map(json.loads, own.read_text().splitlines())])  # DeepSeek solves problem 0
    d = sm.score(root, "mbpp")
    why = d["why"]
    parts = [k for k in sm.REASONS if k != sm.REASONS[0]]
    for side in ("same model", "other model"):
        assert np.isclose(sum(why[k][side]["value"] for k in parts), 1)
    # of the 7B's 4 wrong problems DeepSeek has solved one, of DeepSeek's 3 the 7B none; every other model's check stops all of them
    assert np.isclose(why["the checker's own program is right"]["other model"]["value"], (1 / 4 + 0) / 2) and why["the checker's own program is right"]["same model"]["value"] == 0
    assert np.isclose(why["stopped, its own program is wrong too"]["other model"]["value"], (3 / 4 + 1) / 2) and why["missed, its own program is wrong too"]["same model"]["value"] == 1
    assert d["other checker minus the writer's own"]["7B"] == {"DeepSeek": {"value": 1.0, "ci": [1.0, 1.0]}}
    n, cost = d["counts"], d["cost per program, by how many needless rejections a missed bug is worth"]
    for r in (0, 1, 2, 3):
        same = np.mean([(r * n["handed over wrong"][i][i] + n["rejected"][i][i]) / n["programs"][i][i] for i in range(2)])
        assert np.isclose(cost[str(r)]["same model"]["value"], same)
    assert "missed, its own program is wrong too | 100.0%" in sm.markdown(d, "mbpp")


def test_problems_with_a_disputed_label_can_be_left_out(tmp_path):
    root, reports = world(tmp_path / "results", stops=lambda w, c, p: w != c and p != 1), tmp_path / "reports"
    for folder, group, cases in (("label-agreement", "mbpp150-unseen-q15b", {"c1": ("Mbpp/1", "genuine"), "c2": ("Mbpp/2", "genuine")}), ("label-agreement/mbpp126-rest", "mbpp126-rest-q15b", {"c1": ("Mbpp/3", "slow")})):
        (reports / folder).mkdir(parents=True)
        (reports / folder / "cases.json").write_text(json.dumps([{"case": c, "problem": p, "group": group, "rater1": r} for c, (p, r) in cases.items()] + [{"case": "c9", "problem": "Mbpp/0", "group": "control", "rater1": "contested"}]))
        for x in "ab":  # only rater b disputes problem 1
            (reports / folder / f"rater_{x}.json").write_text(json.dumps([{"case": c, "label": "contested" if x == "b" and p == "Mbpp/1" else "genuine"} for c, (p, _) in cases.items()] + [{"case": "c9", "label": "contested"}]))
    assert sm.disputed(reports, "mbpp") == {"Mbpp/1"}
    d = sm.score(root, "mbpp", reports)
    assert d["contrasts"]["stopped"]["other model"]["value"] == 3 / 4 and d["without disputed labels"]["stopped"]["other model"]["value"] == 1 and d["without disputed labels"]["problems"] == N - 1


def test_the_second_calculation_gives_the_same_number(tmp_path, monkeypatch):
    """scripts/independent_check.py reads the same files and shares no code with the analysis."""
    spec = importlib.util.spec_from_file_location("independent_check", Path(__file__).parents[1] / "scripts/independent_check.py")
    second = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(second)
    root = world(tmp_path, stops=lambda w, c, p: w != c and p != 1)
    monkeypatch.setattr(second, "R", root)
    d, lo, hi = second.who_checks("W2", n=200)
    assert np.isclose(d, sm.score(root, "mbpp")["contrasts"]["stopped"]["same minus other"]["value"]) and lo <= d <= hi and d < 0


def test_programs_that_are_only_too_slow_can_be_left_out(tmp_path):
    root = world(tmp_path)
    own = root / sm.SETS["mbpp"]["models"]["DeepSeek"][0] / "corpus.jsonl"
    before = sm.score(root, "mbpp")
    slow = [{**x, "failure_category": "timeout" if not x["correct"] and x["problem_id"] == "Mbpp/1" else "wrong_output"} for x in map(json.loads, own.read_text().splitlines())]
    write(own, slow)
    d = sm.score(root, "mbpp"); w = d["without programs that are too slow"]
    n = sum(not x["correct"] and x["problem_id"] == "Mbpp/1" for x in slow)
    assert n > 0 and w["of these left out as too slow"] == [0, n] and w["wrong, pass the examples"][0] == before["without programs that are too slow"]["wrong, pass the examples"][0]
    assert d["contrasts"] == before["contrasts"] and f"DeepSeek {n})" in sm.markdown(d, "mbpp")  # the registered number does not move
