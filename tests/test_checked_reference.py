import pytest

from verifier.analysis import checked_reference as cr
from verifier.analysis.metrics import Item

OK = {"P/1": {"a": True, "b": True, "c": False}, "P/2": {"a": True, "b": False}}


def items(seed, v1, v2, v3=(True, False)):
    rows = [("P/1", c, y, v) for c, y, v in zip("abc", (True, False, False), v1)] + [("P/2", c, y, v) for c, y, v in zip("ab", (True, False), v2)] + [("P/3", c, y, v) for c, y, v in zip("ab", (True, False), v3)]
    return [Item(f"set:{p}", f"{c}#s{seed}", y, v) for p, c, y, v in rows]


def test_a_reference_that_fails_the_examples_is_ignored():
    x = items(0, (False, True, True), (False, True))
    assert [i.verdict for i in cr.checked(x, OK, {"P/1": True, "P/2": False})] == [False, True, False, True, False, True, False]


def test_the_price_at_which_two_rules_cost_the_same():
    a, b = items(0, (True, True, False), (True, False)), items(0, (False, False, False), (False, False))  # b misses one bug less and rejects two right programs more
    s = cr.switch_price(a, b)
    assert s["price"] == 2 and s["ci"][0] <= 2 <= s["ci"][1]
    assert cr.cost_at(a, b, 1.9)["diff"] < 0 < cr.cost_at(a, b, 2.1)["diff"]
    assert cr.switch_price(b, a) is None and cr.switch_price(a, a) is None


def test_no_usable_verdict_means_the_examples_decide():
    x = items(0, (None, None, None), (True, True), (None, None))
    assert [i.verdict for i in cr.checked(x, OK, {"P/1": True, "P/2": True})] == [True, True, False, True, False, True, True]


def test_first_attempt_that_passes_is_used():
    by = [items(0, (False, True, True), (None, None)), items(1, (True, False, True), (None, None)), items(2, (True, True, True), (True, False))]
    got, found, n = cr.attempts(by, [{"P/1": False, "P/2": True}, {"P/1": True, "P/2": True}, {"P/1": True, "P/2": True}])
    assert n == {"P/1": 2, "P/2": 3, "P/3": 1} and all(found.values())
    assert {(i.problem_id, i.candidate_id): i.verdict for i in got}["set:P/1", "a"] is True
    _, found, n = cr.attempts(by, [{"P/1": False, "P/2": True}] * 3)
    assert found["P/1"] is False and n["P/1"] == 3


def test_picking_falls_back_level_by_level():
    top, base = items(0, (False, False, False), (False, False), (True, False)), items(0, (True, True, False), (False, False), (True, True))
    assert cr.solved([top, base]) == {"P/1": 0.5, "P/2": 0.5, "P/3": 1.0}
    assert cr.solved([top])["P/1"] == pytest.approx(1 / 3)
    chance, best = {"P/1": 1 / 3, "P/2": 0.5, "P/3": 0.5}, {"P/1": 1.0, "P/2": 1.0, "P/3": 1.0}
    s = cr.shares(cr.solved([top, base]), cr.solved([base]), chance, best)
    assert s["solved"] == pytest.approx(2 / 3) and s["minus examples"] == pytest.approx(0.5 / 3)
    assert s["captured"] == pytest.approx((2 - 4 / 3) / (3 - 4 / 3))  # 0 is chance, 1 always finds a right program where there is one
    assert cr.shares(chance, chance, chance, best)["captured"] == 0 and cr.shares(best, chance, chance, best)["captured ci"] == [1, 1]


def test_costs_of_two_rules():
    # ten problems with two good and two bad candidates; the rule rejects one good one in each, its rival accepts one bad one more
    rule = [Item(f"s:P/{p}", c, c in "ab", c == "a") for p in range(10) for c in "abcd"]
    rival = [Item(f"s:P/{p}", c, c in "ab", c in "abc") for p in range(10) for c in "abcd"]
    r = cr.costs(rule, {"rival": rival})
    assert r["wrong among accepted"] == 0 and r["against"]["rival"]["wrong among accepted"] == pytest.approx(1 / 3)
    (low, high), = r["against"]["rival"]["clearly"]
    assert 1 < low < 1.1 and high == pytest.approx(32) and r["clearly"] == r["cheapest of all"] == [[low, high]]


def test_cost_of_a_missed_bug():
    # each problem: two good and two bad candidates. a rejects one good one, b accepts one bad one: 1 against 2 for each 4 candidates
    a = [Item(f"s:P/{p}", c, c in "ab", c == "a") for p in range(10) for c in "abcd"]
    b = [Item(f"s:P/{p}", c, c in "ab", c in "abc") for p in range(10) for c in "abcd"]
    r = cr.cost_at(a, b)
    assert r["diff"] == pytest.approx(-25) and r["ci"] == pytest.approx([-25, -25])
    assert cr.cost_at(a, b, k=1)["diff"] == pytest.approx(0)


def test_every_set_names_runs_that_the_rows_use():
    for runs, candidates, where in cr.OLDER.values():
        have = {g for w in where for g in cr.SETS[w][1]}
        assert {r.replace("verify-", "gen-") for r in runs} <= have and [cr.SETS[w][0] for w in where] == candidates


def test_several_references_per_problem_are_pooled(tmp_path):
    import json
    def write(path, rows):
        path.parent.mkdir(parents=True, exist_ok=True); path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    truth = {(p, c): c == "a" for p in ("P/1", "P/2") for c in "ab"}
    write(tmp_path / "set" / "corpus.jsonl", [{"problem_id": p, "candidate_id": c, "solution": "", "correct": y} for (p, c), y in truth.items()])
    # the references of seed 1 are swapped (they accept the wrong program), and the one of P/1 fails the example; the one of P/2 cannot be used
    verdict = lambda p, c, k: truth[p, c] if k == 0 else None if p == "P/2" else not truth[p, c]
    say = {True: "VERDICT: CORRECT", False: "VERDICT: INCORRECT", None: "no verdict"}
    rest = {"run_id": "v", "prompt": "", "input_tokens": 0, "output_tokens": 0, "latency_s": 0, "timestamp": "", "model": "m", "temperature": 0, "max_tokens": 1, "finish_reason": "stop"}
    write(tmp_path / "v" / "log.jsonl", [{**rest, "problem_id": p, "candidate_id": c, "strategy": "s", "seed": k, "verdict": verdict(p, c, k), "response": say[verdict(p, c, k)]} for p, c in truth for k in (0, 1)])
    (tmp_path / "v" / "verify_meta.json").write_text(json.dumps({"corpus_run": "set"}))
    write(tmp_path / "g" / "artefact_checks.jsonl", [{"problem_id": p, "strategy": "s", "seed": k, "canonical_accepted": k == 0 or (None if p == "P/2" else False)} for p in ("P/1", "P/2") for k in (0, 1)])
    write(tmp_path / "gen-examples-r" / "artefact_checks.jsonl", [{"problem_id": p, "result": {"outcomes": ["pass"]}} for p in ("P/1", "P/2")])
    write(tmp_path / "gen-examples-r" / "exec_records.jsonl", [{"problem_id": "P/1", "candidate_id": "x-s0", "verdict": True}, {"problem_id": "P/1", "candidate_id": "x-s1", "verdict": False}, {"problem_id": "P/2", "candidate_id": "x-s0", "verdict": True}])
    ok = {"P/1": {"a": True, "b": True}, "P/2": {"a": True, "b": False}}
    d, rule = cr.pooled(str(tmp_path), ok, [("g", "v", "s", [0, 1], "r", "x-s{}")])
    assert d["seeds"] == [0, 1] and len(rule) == 8 and d["references"] == {"right": {"all": 2, "pass the examples": 2}, "wrong": {"all": 1, "pass the examples": 0}}
    assert d["rates"]["examples"]["far"] == 0.5 and d["rates"]["checked"]["far"] == 0.25 and d["rates"]["checked"]["frr"] == 0  # only seed 0 finds the wrong program of P/1
    assert d["by seed"][0]["checked"]["mcc"] == 1 and "| set | 50% / 0% / 0.58 |" in cr.seeds_markdown({"set": d | {"by seed": {k: d["by seed"][min(k, 1)] for k in (0, 1, 2)}}})
    with pytest.raises(ValueError):
        cr.pooled(str(tmp_path), ok, [("g", "v", "s", [0], "r", "y-s{}")])
