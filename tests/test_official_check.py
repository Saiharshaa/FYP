"""Official solutions in place of the references, on a made-up log: P1 has a right reference, P2 a wrong one, P3 no usable inputs."""
import json

import pytest

from verifier.analysis.official_check import analyse


def _write(path, recs):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r) for r in recs) + "\n")


def _logs(tmp, official):
    ps, cs = ("P1", "P2", "P3"), ("ok", "bad")
    _write(tmp / "c" / "corpus.jsonl", [{"problem_id": p, "candidate_id": c, "correct": c == "ok"} for p in ps for c in cs])
    _write(tmp / "g" / "artefact_checks.jsonl", [{"problem_id": p, "strategy": "diffref-v2", "seed": 0, "canonical_accepted": a} for p, a in zip(ps, (True, False, None))])
    own = {("P1", "ok"): "CORRECT", ("P1", "bad"): "INCORRECT", ("P2", "ok"): "INCORRECT", ("P2", "bad"): "CORRECT"}
    log = [{"problem_id": p, "candidate_id": c, "strategy": "diffref-v2", "seed": 0, "response": f"VERDICT: {own[p, c]}" if (p, c) in own else "NO VERDICT"} for p in ps for c in cs]
    log += [{"problem_id": p, "candidate_id": c, "strategy": "direct-swapped", "seed": 0, "response": "VERDICT: CORRECT"} for p in ps for c in cs]
    _write(tmp / "v" / "log.jsonl", log)
    _write(tmp / "g" / "exec_records.official.jsonl", [{"problem_id": p, "candidate_id": c, "strategy": "diffref-v2-official", "seed": 0, "verdict": v} for (p, c), v in official.items()])


def test_observed_and_predicted(tmp_path):
    # the inputs written with the wrong reference (P2) do not expose the bug, so the prediction of the error model is too low
    _logs(tmp_path, {("P1", "ok"): True, ("P1", "bad"): False, ("P2", "ok"): True, ("P2", "bad"): True, ("P3", "ok"): None, ("P3", "bad"): None})
    d = analyse(tmp_path, {"x": [("v", "g", "c")]})["x"]
    assert (d["predicted"], d["reading"]) == (0.0, 1.0)
    assert (d["far"], d["frr"], d["minus_predicted"]) == (0.5, 0.0, 0.5)
    assert d["incorrect_accepted_by_state"] == {"right": 0.0, "wrong": 1.0, "unusable": None}
    assert (d["judgements_without_inputs"], d["judgements"]) == (2, 6)
    assert d["own_reference"] == pytest.approx(1 / 3 + 2 / 3) and d["minus_own_reference"] == pytest.approx(-0.5)
    x = d["failed_references"]  # P2 alone: its bug is accepted, its correct program too
    assert (x["judgements"], x["far"], x["frr"], x["observed"], x["minus_predicted"]) == (2, 1.0, 0.0, 1.0, 1.0)


def test_every_candidate_must_be_judged(tmp_path):
    _logs(tmp_path, {("P1", "ok"): True})
    with pytest.raises(ValueError):
        analyse(tmp_path, {"x": [("v", "g", "c")]})


def test_a_problem_whose_official_solution_fails_itself_is_also_left_out(tmp_path):
    # Mbpp/737 returns a match object, which equals nothing else: the planned numbers keep the problem, a second set leaves it out
    _logs(tmp_path, {("P1", "ok"): True, ("P1", "bad"): False, ("P2", "ok"): False, ("P2", "bad"): False, ("P3", "ok"): None, ("P3", "bad"): None})
    _write(tmp_path / "g" / "artefact_checks.official.jsonl", [{"problem_id": p, "canonical_accepted": a} for p, a in (("P1", True), ("P2", False), ("P3", None))])
    d = analyse(tmp_path, {"x": [("v", "g", "c")]})["x"]
    assert (d["frr"], d["minus_predicted"]) == (0.5, 0.5)
    rest = d["without_problems_the_official_solution_fails"]
    assert (rest["problems"], rest["observed"], rest["minus_predicted"], rest["minus_reading"]) == (["P2"], 0.0, 0.0, -1.0)


def test_a_problem_spread_over_two_runs_is_one_problem(tmp_path):
    # the same three problems with other seeds in a second run: rates are pooled, and the bootstrap still draws three problems
    good = {("P1", "ok"): True, ("P1", "bad"): False, ("P2", "ok"): True, ("P2", "bad"): True, ("P3", "ok"): None, ("P3", "bad"): None}
    _logs(tmp_path / "a", good)
    _logs(tmp_path / "b", {**good, ("P2", "bad"): False})
    for f in ("c", "g", "v"):  # one results folder with the runs c, g, v and c2, g2, v2
        (tmp_path / "b" / f).rename(tmp_path / "a" / f"{f}2")
    d = analyse(tmp_path / "a", {"x": [("v", "g", "c"), ("v2", "g2", "c2")]})["x"]
    assert (d["far"], d["frr"]) == (0.25, 0.0)
    assert (d["judgements_without_inputs"], d["judgements"]) == (4, 12)


def test_valid_inputs_only_reads_the_other_records(tmp_path):
    from verifier.analysis.official_check import VALID
    _logs(tmp_path, {("P1", "ok"): True, ("P1", "bad"): False, ("P2", "ok"): False, ("P2", "bad"): False, ("P3", "ok"): None, ("P3", "bad"): None})
    # with the validity rule the input on which P2's correct program was rejected is skipped
    _write(tmp_path / "g" / "exec_records.contract.jsonl", [{"problem_id": p, "candidate_id": c, "strategy": "diffref-v2-contract", "seed": 0, "verdict": v} for (p, c), v in
           {("P1", "ok"): True, ("P1", "bad"): False, ("P2", "ok"): True, ("P2", "bad"): False, ("P3", "ok"): None, ("P3", "bad"): None}.items()])
    a, b = (analyse(tmp_path, {"x": [("v", "g", "c")]}, s)["x"] for s in (False, VALID))
    assert (a["failed_references"]["frr"], b["failed_references"]["frr"]) == (1.0, 0.0) and a["reading"] == b["reading"] and a["own_reference"] == b["own_reference"]
