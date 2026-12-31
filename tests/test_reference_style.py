"""Counting the statements of a reference, on made-up replies."""
import json

import pytest

from verifier.analysis import reference_style as rs


def reply(body: str, name: str = "reference") -> str:
    return f"```python\nfrom typing import List\n\ndef {name}(x):\n{body}\n\ndef gen_inputs():\n    return [(1,)]\n```"


def test_statements():
    assert rs.statements(reply("    return sorted(x)")) == 1
    assert rs.statements(reply('    """What it does."""\n    return sorted(x)')) == 1  # a docstring is not a statement
    assert rs.statements(reply("    out = []\n    for v in x:\n        if v:\n            out.append(v)\n    return out")) == 5
    assert rs.statements(reply("    return x", "other")) is None and rs.statements("no code") is None and rs.statements("```python\ndef reference(x:\n```") is None


def test_shares(tmp_path, monkeypatch):
    monkeypatch.setattr(rs, "RUNS", {"a": ("gen-a", "s"), "missing": ("gen-b", "s")})
    d = tmp_path / "gen-a"; d.mkdir()
    texts = {"p1": "    return x", "p2": "    return x", "p3": "    y = x\n    return y"}
    (d / "log.jsonl").write_text("".join(json.dumps({"problem_id": p, "seed": 0, "strategy": k, "response": reply(t)}) + "\n" for p, t in texts.items() for k in ("s", "t")))
    (d / "artefact_checks.jsonl").write_text("".join(json.dumps({"problem_id": p, "seed": 0, "strategy": "s", "canonical_accepted": v}) + "\n" for p, v in (("p1", True), ("p2", False), ("p3", True))))
    out = rs.build(str(tmp_path))
    assert list(out) == ["a"] and out["a"]["references"] == 3 and out["a"]["one statement"]["n"] == 3 and abs(out["a"]["one statement"]["share"] - 2 / 3) < 1e-9
    assert out["a"]["right, one statement"]["share"] == 0.5 and out["a"]["right, more"]["share"] == 1.0 and "| a | 3 |" in rs.markdown(out)


def test_a_reference_without_a_check_stops_the_count(tmp_path):
    d = tmp_path / "gen-a"; d.mkdir()
    (d / "log.jsonl").write_text(json.dumps({"problem_id": "p", "seed": 0, "strategy": "s", "response": reply("    return x")}) + "\n")
    (d / "artefact_checks.jsonl").write_text(json.dumps({"problem_id": "p", "seed": 1, "strategy": "s", "canonical_accepted": True}) + "\n")
    with pytest.raises(KeyError):
        rs.rows(str(tmp_path), "gen-a", "s")


def test_pairs_of_the_same_problem_and_seed():
    r = lambda p, n, right, seed=0: {"problem": p, "seed": seed, "statements": n, "right": right}
    a, b = [r("p", 4, True), r("q", 3, True), r("s", 1, False)], [r("p", 1, False), r("q", 5, True), r("s", 1, True), r("p", 1, True, 9)]
    assert rs.pairs(a, b) == {"more, then more": {"references": 1, "right in the first": 1, "right in the second": 1, "lost": 0},
                              "more, then one": {"references": 1, "right in the first": 1, "right in the second": 0, "lost": 1},
                              "one, then one": {"references": 1, "right in the first": 0, "right in the second": 1, "lost": 0}}


def test_right_of_all_turns_counts_unusable_replies_and_pairs_the_problems():
    r = lambda p, seed, right: {"problem": p, "seed": seed, "statements": 1, "right": right}
    a, b = [r("p", 0, True), r("p", 1, None), r("q", 0, True), r("q", 1, True)], [r("p", 5, False), r("q", 5, True)]
    d = rs.difference(a, b)
    assert (d["a"], d["b"], d["diff"], d["turns"]) == (0.75, 0.5, 0.25, [4, 2]) and d["ci"][0] <= 0.25 <= d["ci"][1]
    with pytest.raises(ValueError):
        rs.difference(a, b[:1])
