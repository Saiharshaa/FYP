from verifier.analysis.selection import evaluate, problem_outcome, summarise


def test_problem_outcome_exact_expectations():
    # 4 candidates, 1 correct; verifier accepts the correct one and one wrong one
    o = problem_outcome([True, False, False, False], [True, True, False, False])
    assert o["random"] == 0.25 and o["verifier"] == 0.5 and o["oracle"] == 1.0
    assert o["n_accepted"] == 2 and not o["fallback"]


def test_no_accepts_falls_back_to_random():
    o = problem_outcome([True, False], [False, False])
    assert o["verifier"] == o["random"] == 0.5 and o["fallback"]


def test_accept_all_equals_random_gain_zero():
    s = summarise([problem_outcome([True, False, False], [True, True, True])])
    assert s["lift"] == 0 and s["gain_captured"] == 0


def test_perfect_verifier_captures_all_gain():
    s = summarise([problem_outcome([True, False], [True, False]),
                   problem_outcome([False, False], [False, False])])
    assert s["oracle"] == 0.5 and s["verifier"] == 0.5 and s["gain_captured"] == 1.0


def test_no_headroom_gain_undefined():
    s = summarise([problem_outcome([True, True], [True, False])])
    assert s["gain_captured"] is None


def test_evaluate_averages_runs_and_bootstraps():
    rows = [{"problem_id": p, "candidate_id": c, "correct": ok}
            for p, cs in {"P1": [("a", True), ("b", False)],
                          "P2": [("a", False), ("b", False)]}.items() for c, ok in cs]
    perfect = {("P1", "a"): True, ("P1", "b"): False, ("P2", "a"): False, ("P2", "b"): False}
    yes = {k: True for k in perfect}
    r = evaluate(rows, [perfect, yes], n_boot=200)
    # perfect: 0.5 + 0 ; accept-all: 0.25 + 0  -> mean verifier = 0.375
    assert r["n_runs"] == 2 and abs(r["verifier"] - 0.375) < 1e-9
    assert r["ci95"]["verifier"] is not None
