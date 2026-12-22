import json

from verifier.analysis import auto_labels as al


def write(d, refs, full=()):
    d.mkdir()
    (d / al.REFS).write_text("".join(json.dumps({"case": c, "model": m, "seed": 0, "match": ok, **({} if ok else {"output": o})}) + "\n" for c, m, ok, o in refs))
    (d / al.FULL).write_text("".join(json.dumps(r) + "\n" for r in full))


def test_support_needs_half_usable_and_a_majority(tmp_path):
    write(tmp_path / "a", [("P/1 plus#0", "claude-a", True, None), ("P/1 plus#0", "claude-b", False, "raised KeyError"), ("P/1 plus#0", "claude-c", False, None),
                           ("P/1 plus#1", "claude-a", True, None), ("P/1 plus#1", "claude-b", False, "3"),
                           ("P/1 plus#2", "claude-a", True, None), ("P/1 plus#2", "claude-b", True, None), ("P/1 plus#2", "claude-c", False, "3"),
                           ("P/1 plus#3", "claude-a", False, "3"), ("P/1 plus#3", "qwen-7b", True, None)])
    s = al.support([tmp_path / "a"])
    assert [s[f"P/1 plus#{i}"]["frontier"] for i in range(4)] == [False, False, True, False]
    assert s["P/1 plus#3"]["7B"]


def test_one_supported_failing_test_is_enough(tmp_path, monkeypatch):
    c = "heldout-mac-q15b"
    full = [{"problem": "P/1", "candidates": [[c, "0", "plus", 0], ["other", "9", "plus", 0]], "failing": ["plus#0", "plus#1"]},
            {"problem": "P/1", "candidates": [[c, "1", "plus", 0]], "failing": ["plus#0"]},
            {"problem": "P/2", "candidates": [[c, "0", "plus", 5]], "failing": ["plus#5"]}]
    write(tmp_path / "a", [("P/1 plus#0", "claude-a", False, "3"), ("P/1 plus#0", "qwen-7b", True, None), ("P/1 plus#1", "claude-a", True, None)], full)
    monkeypatch.setattr(al, "_first_labels", lambda: {"P/1 plus#0": "contested", "P/2 plus#5": "slow"})
    sup = al.support([tmp_path / "a"])
    assert al.candidate_labels(tmp_path / "a", sup, "frontier") == {(c, "P/1", "0"): "supported", (c, "P/1", "1"): "unsupported", (c, "P/2", "0"): "slow"}
    assert al.candidate_labels(tmp_path / "a", sup, "either")[c, "P/1", "1"] == "supported"
