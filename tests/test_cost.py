import json

from verifier.analysis.cost import cost_table, to_markdown


def _write(path, recs):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r) for r in recs) + "\n")


def _rec(pid, cid, strategy, seed=0, out=10, inp=100, lat=1.0, response="VERDICT: CORRECT", finish="stop"):
    return {"problem_id": pid, "candidate_id": cid, "strategy": strategy, "seed": seed, "output_tokens": out,
            "input_tokens": inp, "latency_s": lat, "response": response, "finish_reason": finish}


def test_amortises_artefact_cost_over_candidates(tmp_path):
    sandbox = 'VERDICT: CORRECT\n{"duration_s": 0.5}'
    verify = [_rec("P1", f"c{i}", "direct", out=5) for i in range(4)]
    verify += [_rec("P1", f"c{i}", "diffref-v2", response=sandbox) for i in range(4)]
    _write(tmp_path / "v" / "log.jsonl", verify)
    _write(tmp_path / "g" / "log.jsonl", [_rec("P1", "*", "diffref-v2", out=400, inp=80, lat=20.0, finish="length")])
    t = cost_table(tmp_path, "v", ["g"])
    d, x = t["strategies"]["direct"], t["strategies"]["diffref-v2"]
    assert d["model_calls_per_candidate"] == 1.0 and d["out_tokens_per_candidate"] == 5
    assert x["model_calls_per_candidate"] == 0.25          # one artefact, four candidates
    assert x["out_tokens_per_candidate"] == 100             # 400 / 4
    assert x["truncated_artefacts"] == 1
    assert x["sandbox_s_per_candidate"] == 0.5
    assert "diffref-v2" in to_markdown(t)
