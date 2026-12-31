"""The strategies in OpenClaw against the harness: the same candidates and seeds, and voting counted from three readings."""
import json
from pathlib import Path

from verifier.analysis import openclaw_strategies as oc
from verifier.harness.runlog import LogRecord, RunLog

PROBLEMS = [f"HumanEval/{i}" for i in range(4)]
CANDIDATES = [(p, c, c == "good") for p in PROBLEMS for c in ("good", "bad")]


def run(root: Path, name: str, rows: list[tuple[str, int, str, str, str]]) -> None:
    (root / name).mkdir(parents=True)
    (root / name / "verify_meta.json").write_text(json.dumps({"run_id": name, "corpus_run": "c", "strategies": {}}))
    log = RunLog(name, str(root))
    for strategy, seed, p, c, text in rows:
        log.append(LogRecord(run_id=name, problem_id=p, candidate_id=c, strategy=strategy, seed=seed, prompt="", response=text, verdict=None, input_tokens=1, output_tokens=1,
                             latency_s=1.0, timestamp="t", model="m", temperature=0.7, max_tokens=16, finish_reason="stop"))


def test_voting_takes_the_majority_and_an_unfinished_strategy_is_left_out(tmp_path):
    (tmp_path / "c").mkdir()
    (tmp_path / "c/corpus.jsonl").write_text("".join(json.dumps({"problem_id": p, "candidate_id": c, "correct": ok, "solution": "x", "failure_category": None}) + "\n" for p, c, ok in CANDIDATES))
    (tmp_path / "c/corpus_meta.json").write_text("{}")
    say = lambda ok: f"VERDICT: {'CORRECT' if ok else 'INCORRECT'}"
    harness = [("direct-swapped", s, p, c, say(True)) for s in range(3) for p, c, _ in CANDIDATES] + [("reason", 0, p, c, say(ok)) for p, c, ok in CANDIDATES]
    harness += [("selftest-v2", s, p, c, say(ok)) for s in range(3) for p, c, ok in CANDIDATES]
    # in OpenClaw two of three readings are right, and one of three has no verdict for the first problem
    ours = [("direct-swapped-openclaw-agent", s, p, c, "I cannot say." if s == 1 and p == PROBLEMS[0] else say(ok if s else True)) for s in range(3) for p, c, ok in CANDIDATES]
    parrot = (oc.OPENCLAW / oc.TEXTS["agent", "reasoning"]).read_text()  # its last line reads as INCORRECT, which is the right answer for a bad candidate
    ours += [("reason-openclaw-agent", 0, p, c, parrot if (p, ok) == (PROBLEMS[1], False) else say(ok)) for p, c, ok in CANDIDATES]
    run(tmp_path, oc.HARNESS, harness)
    run(tmp_path, oc.RUN.format("agent"), ours)
    d = oc.build(str(tmp_path))
    assert list(d) == ["agent"] and list(d["agent"]) == ["reading", "voting", "reasoning"]  # the tests have not been run yet
    r, v = d["agent"]["reading"], d["agent"]["voting"]
    assert v["no verdict"] == 2 / 24 and r["no verdict"] == 0 and r["far"]["reference"] == 1.0 == r["far"]["reading"] and r["frr"]["reference"] == 0  # reading: seed 0 only
    assert v["judgements"] == 8 and v["far"]["reference"] == 0 and v["frr"]["reference"] == 0 and v["far"]["reading"] == 1.0  # good on problem 0: two of three accept
    assert d["agent"]["reasoning"]["mcc"]["diff"] == 0
    assert d["agent"]["reasoning"]["repeats its instructions"] == 1 and r["repeats its instructions"] == 0 and "repeats its instructions" not in v
    assert "| voting | 3 | 8.3% |" in oc.markdown(d)


def test_the_references_verdicts_come_from_the_sandbox_file(tmp_path):
    (tmp_path / "c").mkdir()
    (tmp_path / "c/corpus.jsonl").write_text("".join(json.dumps({"problem_id": p, "candidate_id": c, "correct": ok, "solution": "x", "failure_category": None}) + "\n" for p, c, ok in CANDIDATES))
    (tmp_path / "c/corpus_meta.json").write_text("{}")
    run(tmp_path, oc.HARNESS, [("diffref-v2", s, p, c, "VERDICT: CORRECT") for s in range(3) for p, c, _ in CANDIDATES])
    name, strategy = oc.REFERENCE["skill"]
    (tmp_path / name).mkdir()
    (tmp_path / name / "verify_meta.json").write_text(json.dumps({"corpus_run": "c"}))
    rows = [{"problem_id": p, "candidate_id": c, "seed": s, "strategy": strategy, "verdict": None if (s, p) == (0, PROBLEMS[0]) else ok} for s in range(3) for p, c, ok in CANDIDATES]
    (tmp_path / name / "exec_records.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    d = oc.build(str(tmp_path))
    r = d["skill"]["reference"]
    assert list(d) == ["skill"] and list(d["skill"]) == ["reference"]
    assert r["no verdict"] == 2 / 24 and r["frr"]["reference"] == 1 / 12 and r["far"]["reference"] == 0 and r["far"]["reading"] == 1.0  # no verdict counts as a rejection
