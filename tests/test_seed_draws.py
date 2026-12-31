import json

import numpy as np
import pytest

from verifier.analysis.seed_draws import differ, right, spread, to_markdown, together


def test_share_of_candidates_with_another_verdict():
    v = {0: {"a": True, "b": False, "c": True, "d": True}, 1: {"a": True, "b": True, "c": True, "d": True}, 2: {"a": True, "b": True, "c": True, "d": False}}
    assert differ(v) == {"0 and 1": 0.25, "0 and 2": 0.5, "1 and 2": 0.25}


def drawn(shift, sets=40, problems=150, seed=3):
    """Three seeds of right or wrong references; `shift` moves the chance of all problems of one seed together."""
    rng, out = np.random.default_rng(seed), {}
    for i in range(sets):
        p, move = rng.uniform(0.2, 0.9, problems), rng.normal(0, shift, 3) if shift else np.zeros(3)
        out[str(i)] = spread({s: {str(j): bool(rng.random() < np.clip(x + move[s], 0, 1)) for j, x in enumerate(p)} for s in range(3)})
    return together(out, draws=20_000)


def test_independent_draws_give_a_ratio_of_one_and_good_or_bad_seeds_a_larger_one():
    fair, moved = drawn(0.0), drawn(0.1)
    assert fair["degrees_of_freedom"] == 80 and fair["chance"][0] < fair["ratio"] < fair["chance"][1]
    assert moved["ratio"] > 2 * moved["chance"][1]


def test_right_references_by_seed(tmp_path):
    (tmp_path / "g").mkdir()
    rows = [("p1", 0, True), ("p2", 0, None), ("p1", 1, False), ("p2", 1, True)]
    (tmp_path / "g" / "a.jsonl").write_text("\n".join(json.dumps({"problem_id": p, "seed": s, "strategy": "diffref-v2", "canonical_accepted": c}) for p, s, c in rows)
                                            + "\n" + json.dumps({"problem_id": "p1", "seed": 0, "strategy": "selftest-v2", "canonical_accepted": False}))
    v = right(tmp_path, [("g", "a.jsonl"), ("missing", "a.jsonl")])
    assert v == {0: {"p1": True, "p2": False}, 1: {"p1": False, "p2": True}}
    x = spread(v)
    assert x["right"] == [0.5, 0.5] and x["between_seeds"] == 0 and x["chance"] == pytest.approx(0.25)
    assert "| s | 2 |" in to_markdown({"reading": {"s": {"0 and 1": 0.1}}, "references": {"s": x}, "together": together({"s": x, "t": x}, draws=100)})
