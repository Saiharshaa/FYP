"""Error rates by type of failure (verifier.analysis.by_category), pooled over two made-up runs."""
import json

import pytest

from verifier.analysis import by_category

SAY = {True: "VERDICT: CORRECT", False: "VERDICT: INCORRECT", None: "nothing"}


def _run(root, name, rows, verdicts, model="m"):
    """rows: (problem, candidate, correct, category); verdicts: (strategy, seed) -> one verdict per row, or fewer for an unfinished run."""
    for d in (f"corp-{name}", name):
        (root / d).mkdir()
    (root / name / "verify_meta.json").write_text(json.dumps({"corpus_run": f"corp-{name}", "verifier_model": model}))
    (root / f"corp-{name}/corpus.jsonl").write_text("".join(json.dumps({"problem_id": p, "candidate_id": c, "solution": "x", "correct": ok, "failure_category": cat}) + "\n" for p, c, ok, cat in rows))
    (root / name / "log.jsonl").write_text("".join(json.dumps(
        {"run_id": name, "problem_id": p, "candidate_id": c, "strategy": s, "seed": seed, "prompt": "q", "response": SAY[v], "verdict": v, "input_tokens": 1, "output_tokens": 10 if v else 20, "latency_s": 2.0,
         "timestamp": "2026-01-01T00:00:00Z", "model": model, "temperature": 0.7, "max_tokens": 16, "finish_reason": "stop"}) + "\n" for (s, seed), vs in verdicts.items() for (p, c, _, _), v in zip(rows, vs)))


A = [("p1", "c0", True, None), ("p1", "c1", False, "wrong_output"), ("p1", "c2", False, "timeout")]
B = [("p1", "c0", True, None), ("p1", "c1", False, "wrong_output")]  # the same problem number in another corpus is another problem


def test_rates_by_type_of_failure_over_two_runs(tmp_path):
    _run(tmp_path, "a", A, {("direct", 0): [True, True, True], ("direct", 1): [True, True], ("reason", 0): [True, True, True]})
    _run(tmp_path, "b", B, {("direct", 0): [None, False]})
    per, model = by_category.collect(str(tmp_path), ["a", "b"])
    assert model == "m" and set(per) == {"direct"}  # reasoning was run on one of the two only
    d = by_category.summarise(per["direct"], 20)
    assert (d["n_calls"], d["n_problems"]) == (5, 2)  # the unfinished seed 1 is left out
    assert (d["far"], d["frr"]) == (2 / 3, 1 / 2)     # no verdict on correct code is a rejection
    c = d["categories"]
    assert (c["wrong_output"]["accepted"], c["wrong_output"]["n"]) == (1, 2) and (c["timeout"]["accepted"], c["timeout"]["n"]) == (1, 1)
    assert set(c) == {"wrong_output", "timeout"} and d["mean_out_tokens"] == pytest.approx((3 * 10 + 2 * 20) / 5) and d["mean_latency_s"] == 2


def test_runs_of_two_verifiers_are_not_pooled(tmp_path):
    _run(tmp_path, "a", A, {("direct", 0): [True, True, True]}); _run(tmp_path, "b", B, {("direct", 0): [True, True]}, model="other")
    with pytest.raises(ValueError, match="different verifiers"):
        by_category.collect(str(tmp_path), ["a", "b"])


def test_the_interval_resamples_whole_problems():
    share = lambda xs: sum(xs) / len(xs)
    assert by_category._ci({"p": [1, 0, 0, 0]}, share, 50) == (0.25, 0.25)  # one problem: every resample is the same
    assert by_category._ci({"p": [1, 1], "q": [0, 0]}, share, 200) == (0, 1)
    assert by_category._ci({"p": [1]}, lambda xs: None, 5) is None
