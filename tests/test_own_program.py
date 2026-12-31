"""Keeping the verifier's own program against picking a candidate, on two problems worked by hand."""
import pytest

from verifier.analysis.own_program import READ, REF, compare, outcomes

CORRECT = {"A": {"a": True, "b": False}, "B": {"a": False, "b": True}}
ACCEPTED = {REF: {("A", 0): {"a"}, ("A", 1): set(), ("B", 0): {"a", "b"}, ("B", 1): {"a"}}, READ: {("A", 0): {"a", "b"}, ("B", 0): {"b"}}}
OWN = {("A", 0): True, ("A", 1): True, ("B", 0): False, ("B", 1): True}


def test_rules():
    x = {k: list(v) for k, v in outcomes(CORRECT, ACCEPTED, OWN).items()}
    assert x["own"] == [1.0, 0.5]
    assert x["reference"] == [0.75, 0.25]  # A: 1 and a random candidate (0.5); B: one of two (0.5) and the incorrect one (0)
    assert x["fallback"] == [1.0, 0.25]  # A, second seed: nothing accepted, so its own correct program
    assert x["reading"] == [0.5, 1.0] and x["random"] == [0.5, 0.5] and x["best"] == [1.0, 1.0]


def test_summary_and_labels():
    d = compare(CORRECT, ACCEPTED, OWN, {("A", 0): "right", ("A", 1): "unusable", ("B", 0): "wrong", ("B", 1): "wrong"})
    assert d["own_minus_reference"]["value"] == pytest.approx(0.25) and d["none_accepted"] == 0.25
    assert d["labels"]["wrong"] == {"programs": 2, "correct": 1, "share": 0.5} and d["labels"]["right"]["share"] == 1.0
