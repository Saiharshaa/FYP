"""The error model on a small made-up log: two problems, two seeds."""
import json

import pytest

from verifier.analysis.error_model import add, count, load, model, recurring


def _write(path, recs):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r) for r in recs) + "\n")


@pytest.fixture
def rows(tmp_path):
    acc, rej, none = "VERDICT: CORRECT\n{}", "VERDICT: INCORRECT\n{}", "no usable reference"
    _write(tmp_path / "c" / "corpus.jsonl", [{"problem_id": p, "candidate_id": c, "correct": c == "ok"} for p in ("P1", "P2") for c in ("ok", "bad")])
    # P1: right reference both times; P2: wrong with seed 0, unusable with seed 1
    _write(tmp_path / "g" / "artefact_checks.jsonl", [
        {"problem_id": "P1", "strategy": "diffref-v2", "seed": 0, "canonical_accepted": True},
        {"problem_id": "P1", "strategy": "diffref-v2", "seed": 1, "canonical_accepted": True},
        {"problem_id": "P2", "strategy": "diffref-v2", "seed": 0, "canonical_accepted": False},
        {"problem_id": "P2", "strategy": "diffref-v2", "seed": 1, "canonical_accepted": None}])
    ref = {("P1", "ok", 0): acc, ("P1", "ok", 1): acc, ("P1", "bad", 0): acc, ("P1", "bad", 1): rej,
           ("P2", "ok", 0): rej, ("P2", "ok", 1): none, ("P2", "bad", 0): acc, ("P2", "bad", 1): none}
    read = {("P1", "ok"): acc, ("P1", "bad"): acc, ("P2", "ok"): acc, ("P2", "bad"): rej}
    _write(tmp_path / "v" / "log.jsonl",
           [{"problem_id": p, "candidate_id": c, "strategy": "diffref-v2", "seed": s, "response": x} for (p, c, s), x in ref.items()]
           + [{"problem_id": p, "candidate_id": c, "strategy": "direct-swapped", "seed": s, "response": x} for (p, c), x in read.items() for s in (0, 1)])
    return load(tmp_path, "v", "g", "c")


def test_parts_add_up_to_the_error_rates(rows):
    m = model(add(count(r) for r in rows.values()))
    assert m["far"] == 0.5 and m["frr"] == 0.5
    # false accepts: wrong references that agree with the bug, plus right references whose inputs miss it
    assert m["far"] == pytest.approx(m["wrong_incorrect"] * m["s"] + (1 - m["wrong_incorrect"] - m["unusable_incorrect"]) * m["g"])
    # false rejects: unusable references, wrong references, and correct code that a right reference rejects
    assert m["frr"] == pytest.approx(m["unusable_correct"] + m["wrong_correct"] * m["d"] + (1 - m["wrong_correct"] - m["unusable_correct"]) * m["e"])
    assert m["error_reading"] == 0.5 and m["error_perfect_references"] == 0.5  # reading: 1 of 2 bugs; right references: 1 of 2, no false reject


def test_recurring_needs_every_seed(rows):
    r = recurring(add(count(x) for x in rows.values()))
    assert r["far_single"] == 0.5 and r["far_all"] == 0.0  # no bug is accepted with both seeds
    assert r["frr_single"] == 0.5 and r["frr_all"] == 0.5
