"""Combined verdicts (verifier.analysis.hybrid) on two made-up problems whose results can be worked out by hand."""
import json

import pytest

from verifier.analysis import hybrid

SAY = {True: "VERDICT: CORRECT", False: "VERDICT: INCORRECT", None: "no usable reference"}
# problem, candidate -> (label, reference, self-tests, reading)
CASES = {("p1", "c0"): (True, True, True, True), ("p1", "c1"): (False, True, False, False),
         ("p2", "c0"): (True, None, True, True), ("p2", "c1"): (False, None, False, True)}


def _run(tmp_path, skip=()):
    for d in ("corp", "ver"):
        (tmp_path / d).mkdir()
    (tmp_path / "ver/verify_meta.json").write_text(json.dumps({"corpus_run": "corp", "verifier_model": "m"}))
    (tmp_path / "corp/corpus.jsonl").write_text("".join(json.dumps({"problem_id": p, "candidate_id": c, "solution": "x", "correct": v[0]}) + "\n" for (p, c), v in CASES.items()))
    lines = []
    for (p, c), (_, ref, tests, read) in CASES.items():
        for s, v, seeds in (("diffref-v2", ref, (0, 1)), ("selftest-v2", tests, (0, 1)), ("direct-swapped", read, (0,))):
            lines += [{"run_id": "ver", "problem_id": p, "candidate_id": c, "strategy": s, "seed": seed, "prompt": "q", "response": SAY[v], "verdict": v, "input_tokens": 1, "output_tokens": 1,
                       "latency_s": 0.1, "timestamp": "2026-01-01T00:00:00Z", "model": "m", "temperature": 0.7, "max_tokens": 16, "finish_reason": "stop"} for seed in seeds if s not in skip]
    (tmp_path / "ver/log.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lines))


def test_each_rule_gives_the_result_worked_out_by_hand(tmp_path):
    _run(tmp_path)
    d = hybrid.build(str(tmp_path), "ver", n_boot=20)
    assert d["seeds"] == [0, 1] and d["swapped_seeds"] == [0]  # reading has one seed, which then serves both
    both, fallback, vote = (d["hybrids"][k] for k in ("and(diffref-v2, selftest-v2)", "diffref-v2, fallback to direct-swapped", "vote(direct-swapped, selftest-v2, diffref-v2)"))
    assert (both["far"], both["frr"]) == (0, 0.5)          # p2 has no usable reference, so its correct program is rejected
    assert (fallback["far"], fallback["frr"]) == (1, 0)    # without a reference the verdict by reading counts, and it is wrong for p2 c1
    assert (vote["far"], vote["frr"], vote["mcc"]) == (0, 0, 1)
    assert [x["gain_captured"] for x in (both, fallback, vote)] == pytest.approx([0.5, 0, 1])


def test_a_missing_strategy_is_an_error(tmp_path):
    _run(tmp_path, skip=("selftest-v2",))
    with pytest.raises(ValueError, match="selftest-v2"):
        hybrid.build(str(tmp_path), "ver", n_boot=5)
