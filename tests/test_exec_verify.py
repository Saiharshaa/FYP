"""execute -> merge plumbing with trusted fixtures and a plain-interpreter
fake sandbox (no model output is executed here)."""
import json
import subprocess
import sys
import time
from dataclasses import asdict

import verifier.corpus.labelling as labelling
from verifier.analysis.report import build_report
from verifier.harness import exec_verify
from verifier.harness.runlog import LogRecord, RunLog

PROB = {"HumanEval/0": {"prompt": "def add(a, b):\n    \"\"\"Add two ints.\"\"\"\n",
                        "canonical_solution": "    return a + b\n", "entry_point": "add"}}


class FakeSandbox:
    def run(self, code, timeout_s, memory_mb):
        t0 = time.perf_counter()
        p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                           timeout=timeout_s)
        return {"stdout": p.stdout, "stderr": p.stderr, "exit_code": p.returncode,
                "timed_out": False, "duration_s": time.perf_counter() - t0}


def _rec(run, cand, strat, seed, response, verdict=None):
    return LogRecord(run_id=run, problem_id="HumanEval/0", candidate_id=cand, strategy=strat,
                     seed=seed, prompt="p", response=response, verdict=verdict, input_tokens=100,
                     output_tokens=50, latency_s=2.0, timestamp="t", model="m", temperature=0.7,
                     max_tokens=768, finish_reason="stop")


def test_execute_then_merge(tmp_path, monkeypatch):
    monkeypatch.setattr(labelling, "load_problems", lambda exclude=(): PROB)
    res = tmp_path
    (res / "C").mkdir()
    rows = [{"problem_id": "HumanEval/0", "candidate_id": "ok", "correct": True,
             "solution": "def add(a, b):\n    return a + b\n", "temperature": 0.2,
             "failure_category": None},
            {"problem_id": "HumanEval/0", "candidate_id": "bad", "correct": False,
             "solution": "def add(a, b):\n    return a * b\n", "temperature": 0.2,
             "failure_category": "wrong_output"}]
    (res / "C" / "corpus.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    meta = {"corpus_run": "C", "verifier_model": "m", "generator_models": ["g"], "strategies": {
        "selftest": {"seeds": [0, 1], "temperature": 0.7, "max_tokens": 768}}}
    (res / "G").mkdir()
    (res / "G" / "verify_meta.json").write_text(json.dumps(meta))
    g = RunLog("G", res)
    g.append(_rec("G", "*", "selftest", 0, "```python\nassert add(2, 3) == 5\n```"))
    g.append(_rec("G", "*", "selftest", 1, "no asserts here"))

    out = exec_verify.execute_stage(str(res), "G", sandbox=FakeSandbox())
    assert out == {"executed": 4, "artefacts": 2}
    recs = [json.loads(l) for l in (res / "G" / "exec_records.jsonl").read_text().splitlines()]
    v = {(r["candidate_id"], r["seed"]): r["verdict"] for r in recs}
    assert v == {("ok", 0): True, ("bad", 0): False, ("ok", 1): None, ("bad", 1): None}
    assert recs[0]["input_tokens"] == 50  # amortised over k=2 candidates
    checks = [json.loads(l) for l in (res / "G" / "artefact_checks.jsonl").read_text().splitlines()]
    assert [c["canonical_accepted"] for c in checks] == [True, None]
    # resumable: nothing re-run
    assert exec_verify.execute_stage(str(res), "G", sandbox=FakeSandbox())["executed"] == 0

    (res / "V").mkdir()
    (res / "V" / "verify_meta.json").write_text(json.dumps(
        {"corpus_run": "C", "verifier_model": "m", "generator_models": ["g"],
         "condition": "cross", "strategies": {}}))
    assert exec_verify.merge(str(res), "G", "V") == 4
    assert exec_verify.merge(str(res), "G", "V") == 0  # idempotent
    rep = build_report(res, "V", n_boot=50)
    assert rep["parser_check"]["v1_reparse_mismatches"] == 0
    st = rep["strategies"]["v1"]["selftest"]
    assert st["seeds_complete"] == [0, 1] and "vote" in st


def test_alias_strategy_runs_source_artefacts_into_suffixed_files(tmp_path, monkeypatch):
    monkeypatch.setattr(labelling, "load_problems", lambda exclude=(): PROB)
    res = tmp_path
    (res / "C").mkdir()
    row = {"problem_id": "HumanEval/0", "candidate_id": "ok", "correct": True,
           "solution": "def add(a, b):\n    return a + b\n", "temperature": 0.2,
           "failure_category": None}
    (res / "C" / "corpus.jsonl").write_text(json.dumps(row) + "\n")
    (res / "G").mkdir()
    (res / "G" / "verify_meta.json").write_text(json.dumps(
        {"corpus_run": "C", "verifier_model": "m", "generator_models": ["g"], "strategies": {
            "selftest": {"seeds": [0], "temperature": 0.7, "max_tokens": 768}}}))
    RunLog("G", res).append(_rec("G", "*", "selftest", 0,
                                 "```python\ndef test_a():\n    assert add(2, 3) == 5\n```"))
    v1 = exec_verify.execute_stage(str(res), "G", sandbox=FakeSandbox())
    v2 = exec_verify.execute_stage(str(res), "G", sandbox=FakeSandbox(),
                                   strategies=["selftest-v2"], suffix=".v2")
    assert v1["executed"] == 1 and v2["executed"] == 1
    r1 = json.loads((res / "G" / "exec_records.jsonl").read_text())
    r2 = json.loads((res / "G" / "exec_records.v2.jsonl").read_text())
    assert r1["strategy"] == "selftest" and r1["verdict"] is None      # v1: no top-level asserts
    assert r2["strategy"] == "selftest-v2" and r2["verdict"] is True   # v2: runs test_a
    (res / "V").mkdir()
    (res / "V" / "verify_meta.json").write_text(json.dumps(
        {"corpus_run": "C", "verifier_model": "m", "generator_models": ["g"],
         "condition": "cross", "strategies": {}}))
    assert exec_verify.merge(str(res), "G", "V") == 1
    assert exec_verify.merge(str(res), "G", "V", records="exec_records.v2.jsonl") == 1
    meta = json.loads((res / "V" / "verify_meta.json").read_text())["strategies"]
    assert meta["selftest-v2"]["harness"] == 2 and meta["selftest-v2"]["artefact_strategy"] == "selftest"
    assert meta["selftest"]["harness"] == 1
