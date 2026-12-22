import json
from pathlib import Path

import pytest

from verifier.analysis import second_rater as sr


def test_kappa():
    assert sr.kappa(["a", "b", "a", "b"], ["a", "b", "a", "b"]) == 1
    assert sr.kappa(["a", "a", "b", "b"], ["a", "b", "a", "b"]) == 0
    assert sr.kappa(["a", "a"], ["a", "a"]) == 1


def test_agree_rejects_missing_or_invalid_cases(tmp_path):
    key = tmp_path / "key.json"
    key.write_text(json.dumps([{"case": "c001", "rater1": "genuine"}, {"case": "c002", "rater1": None}]))
    f = tmp_path / "r.json"
    f.write_text(json.dumps([{"case": "c001", "label": "genuine", "confidence": "clear"}]))
    with pytest.raises(ValueError, match="missing"):
        sr.agree(str(key), {"r": str(f)}, str(tmp_path), "results")
    f.write_text(json.dumps([{"case": c, "label": "maybe", "confidence": "clear"} for c in ("c001", "c002")]))
    with pytest.raises(ValueError, match="invalid"):
        sr.agree(str(key), {"r": str(f)}, str(tmp_path), "results")


@pytest.mark.skipif(not Path("results/heldout-haiku-gen/corpus.jsonl").exists(), reason="needs local results")
def test_groups_match_the_first_review():
    gs = sr.groups("results")
    assert sum(g["group"] == "control" for g in gs) == sr.CONTROLS
    assert all((g["rater1"] is None) == (g["group"] == "control") for g in gs)
    assert not {g["problem"] for g in gs if g["group"] == "control"} & {g["problem"] for g in gs if g["group"] != "control"}
