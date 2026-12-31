"""The scoring of the two people's answers, on made-up answers."""
import json

import pytest

from verifier.analysis import hand_check as hc

A = lambda how, unsure=False, seen=False: {"label": hc.ANSWERS[how], "how": how, "unsure": unsure, "seen": seen, "t": 1}


def item(q, problem, first, suite="plus", index=0, rule="genuine"):
    return {"q": q, "test": (problem, suite, index), "labels": {"first AI rater": first, "Claude's references": rule}}


def test_answers_become_labels_and_the_later_answer_counts():
    docs = [{"who": "ab", "answers": {"1": {"a": "yes", "t": 5}, "2": {"a": "silent", "t": 5, "u": True}, "3": {"n": "a note, no answer", "t": 9}}},
            {"who": "AB", "answers": {"1": {"a": "against", "t": 8, "s": True}, "2": {"a": "yes", "t": 1}}}, {"who": "CD", "answers": {"1": {"a": "outside", "t": 2}}}]
    p = hc.people(docs)
    assert set(p) == {"AB", "CD"} and set(p["AB"]) == {1, 2}
    assert (p["AB"][1]["label"], p["AB"][1]["how"], p["AB"][1]["seen"]) == ("contested", "against", True)
    assert (p["AB"][2]["label"], p["AB"][2]["unsure"]) == ("contested", True)
    assert p["CD"][1]["label"] == "contested"
    assert "a note" not in json.dumps(p)


@pytest.mark.parametrize("a, b, both, either", [("yes", "yes", False, False), ("silent", "yes", False, True), ("yes", "outside", False, True), ("against", "silent", True, True)])
def test_the_main_rule_needs_both_people(a, b, both, either):
    assert hc.says("both people", A(a), A(b)) is both and hc.says("either person", A(a), A(b)) is either
    assert hc.says(hc.AUTHOR, A(a), A(b)) is (a != "yes") and hc.says(hc.OTHER, A(a), A(b)) is (b != "yes")


def test_counts_leave_out_blank_unsure_and_seen_cases():
    items = [item(1, "P/1", "contested"), item(2, "P/2", "contested"), item(3, "P/3", "genuine"), item(4, "P/4", "contested")]
    a = {1: A("silent"), 2: A("silent", unsure=True), 3: A("yes")}  # 4 is blank
    b = {1: A("silent"), 2: A("yes"), 3: A("against", seen=True), 4: A("silent")}
    c = hc.counts(items, a, b)
    x = c["all"]["disputed by the first AI rater"]
    assert (x["both people"]["contested"], x["both people"]["of"]) == (1, 2) and x["either person"]["contested"] == 2
    assert c["all"]["not disputed"]["either person"]["contested"] == 1
    assert c["without unsure answers"]["disputed by the first AI rater"]["both people"]["of"] == 1
    assert c["without cases seen before"]["not disputed"]["both people"]["of"] == 0


def test_share_resamples_problems_and_not_cases():
    same = hc.share([("P/1", True)] * 9 + [("P/2", False)])
    assert same["share"] == 0.9 and same["ci"] == [0.0, 1.0] and same["problems"] == 2
    assert hc.share([]) == {"contested": 0, "of": 0, "problems": 0, "share": None, "ci": None}


def test_agreement_skips_cases_that_a_rule_never_saw():
    items = [item(1, "P/1", "contested", rule="contested"), item(2, "P/2", "genuine", rule=None), item(3, "P/3", "slow", rule="genuine")]
    a, b = {1: A("silent"), 2: A("yes"), 3: A("yes")}, {1: A("silent"), 2: A("silent"), 3: A("yes")}
    g = hc.agreement(items, a, b)
    assert g["the author / the other person"]["cases"] == 3 and g["the author / the other person"]["agreement"] == pytest.approx(2 / 3)
    assert g["the author / first AI rater"]["agreement"] == 1.0 and g["the author / Claude's references"]["cases"] == 2


def test_new_labels_reach_every_copy_of_a_test_and_nothing_else():
    base = {"labels": {"P/1#0": {"label": "contested"}, "P/2#7": {"label": "contested"}, "P/3#0": {"label": "genuine"}, "P/9#1": {"label": "slow"}, "P/4#0": {"label": "genuine"}},
            "haiku_labels": {"P/1 plus#0": {"label": "contested"}, "P/4 base#0": {"label": "genuine"}}}
    items = [item(1, "P/1", "contested"), item(2, "P/2", "contested", index=7), item(3, "P/3", "genuine"), item(4, "P/4", "genuine", suite="base"), item(5, "P/9", "slow", index=1)]
    a, b = {q: A("yes" if q == 1 else "silent") for q in (1, 3, 4, 5)}, {q: A("yes" if q == 1 else "against") for q in (1, 2, 3, 4, 5)}
    new = hc.relabel(base, items, a, b, "both people")
    assert new["labels"]["P/1#0"]["label"] == new["haiku_labels"]["P/1 plus#0"]["label"] == "genuine"  # both copies
    assert new["labels"]["P/2#7"]["label"] == "contested"  # left blank by one: the first rater's label stays
    assert new["labels"]["P/3#0"]["label"] == "contested" and new["labels"]["P/9#1"]["label"] == "slow"
    assert new["haiku_labels"]["P/4 base#0"]["label"] == "contested" and new["labels"]["P/4#0"]["label"] == "genuine"  # an original test is not the added test with the same number
    assert base["labels"]["P/1#0"]["label"] == "contested"
