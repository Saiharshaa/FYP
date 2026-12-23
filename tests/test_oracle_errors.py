import json

from verifier.analysis.oracle_errors import decompose, to_markdown


def _write(path, recs):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r) for r in recs) + "\n")


def test_splits_errors_by_reference_validity(tmp_path):
    # P1: reference wrong; P2: reference consistent with canonical
    _write(tmp_path / "c" / "corpus.jsonl", [
        {"problem_id": "P1", "candidate_id": "a", "correct": False},
        {"problem_id": "P1", "candidate_id": "b", "correct": True},
        {"problem_id": "P2", "candidate_id": "a", "correct": False},
        {"problem_id": "P2", "candidate_id": "b", "correct": False},
    ])
    _write(tmp_path / "g" / "artefact_checks.jsonl", [
        {"problem_id": "P1", "strategy": "diffref-v2", "seed": 0, "canonical_accepted": False},
        {"problem_id": "P2", "strategy": "diffref-v2", "seed": 0, "canonical_accepted": True},
    ])
    acc, rej = "VERDICT: CORRECT\n{}", "VERDICT: INCORRECT\n{}"
    _write(tmp_path / "v" / "log.jsonl", [
        {"problem_id": "P1", "candidate_id": "a", "strategy": "diffref-v2", "seed": 0, "response": acc},  # shared
        {"problem_id": "P1", "candidate_id": "b", "strategy": "diffref-v2", "seed": 0, "response": rej},  # FR, ref wrong
        {"problem_id": "P2", "candidate_id": "a", "strategy": "diffref-v2", "seed": 0, "response": acc},  # coverage
        {"problem_id": "P2", "candidate_id": "b", "strategy": "diffref-v2", "seed": 0, "response": rej},  # true reject
        {"problem_id": "P2", "candidate_id": "b", "strategy": "direct", "seed": 0, "response": acc},      # ignored
    ])
    t = decompose(tmp_path, "v", "g", "c", n_boot=50)
    assert t["judgements"] == 4 and t["references_wrong"] == 1
    assert t["false_accept_shared_error"] == 1 and t["false_accept_coverage_gap"] == 1
    assert t["false_reject_wrong_reference"] == 1 and t["false_reject_other"] == 0
    assert t["p_accept_wrong_given_ref_wrong"] == 1.0 and t["p_accept_wrong_given_ref_consistent"] == 0.5
    assert "Caveats" in to_markdown(t)


def test_unusable_reference_is_not_counted_as_wrong(tmp_path):
    _write(tmp_path / "c" / "corpus.jsonl", [{"problem_id": "P1", "candidate_id": "a", "correct": True},
                                             {"problem_id": "P1", "candidate_id": "b", "correct": False}])
    _write(tmp_path / "g" / "artefact_checks.jsonl", [
        {"problem_id": "P1", "strategy": "diffref-v2", "seed": 0, "canonical_accepted": None},
        {"problem_id": "P1", "strategy": "diffref-v2", "seed": 1, "canonical_accepted": False}])
    _write(tmp_path / "v" / "log.jsonl", [
        {"problem_id": "P1", "candidate_id": c, "strategy": "diffref-v2", "seed": s, "response": x}
        for s, x in ((0, "no usable reference"), (1, "VERDICT: INCORRECT\n{}")) for c in "ab"])
    t = decompose(tmp_path, "v", "g", "c", n_boot=10)
    assert (t["references"], t["references_wrong"], t["references_unusable"]) == (2, 1, 1)
    assert t["false_reject_wrong_reference"] == 1 and t["correct_no_verdict"] == 1
