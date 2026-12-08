"""NemoIR pilot: run the DiffrefVerdict workflow (nemoir/workflows/diffref_verdict.nemo)
through nemoir-runtime against the local llama.cpp server, once per (problem, seed).

The workflow's exec stage calls http.fetch; the host registers a capture tool for it,
so the artefact (reference + gen_inputs) is recorded instead of being executed here.
Artefacts are written as a standard gen-run log (strategy "diffref-nemoir",
candidate_id "*") for the existing CI sandbox path (exec-verify.yml) to execute.
Nothing is executed on this machine. Resumable.

    nemoir/.venv/bin/python nemoir/run_diffref_pilot.py --corpus pilot-mac-q15b \
        --run-id gen-pilot-mac-x7b-nemoir --model qwen2.5-coder-7b-instruct-q4km --seeds 0 1 2
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import time
from pathlib import Path

from diffref_verdict import Agent, AgentInput
from nemoir_runtime import ToolContext, ToolRegistry, tool
from nemoir_runtime.models import ModelSpec
from verifier.harness.runlog import LogRecord, RunLog, _now
from verifier.harness.verify import load_corpus

WORKFLOW = Path("nemoir/workflows/diffref_verdict.nemo")
PROVENANCE = Path("nemoir/build/diffref_verdict/diffref_verdict/trace-provenance.json")
SANDBOX_URL = "https://sandbox.invalid/run"  # never contacted: the capture tool handles it
STRATEGY, TEMPERATURE, MAX_TOKENS = "diffref-nemoir", 0.7, 1536

captured: dict[str, object] = {}


@tool(capability="http.fetch",
      description="Host sandbox endpoint: records the artefact for execution in the isolated Linux CI sandbox.",
      returns={"artefact_ok": bool, "verdicts": dict, "log": str})
async def sandbox_capture(*, url: str, method: str, headers: dict | None = None, body: dict | None = None,
                          ctx: ToolContext) -> dict:
    captured[ctx.inputs["batch_id"]] = body
    return {"artefact_ok": True, "verdicts": {}, "log": "captured; executed later in the CI sandbox"}


def write_meta(results: str, run_id: str, corpus: str, corpus_meta: dict, model: str, seeds: list[int]) -> None:
    prov = json.loads(PROVENANCE.read_text())
    path = Path(results) / run_id / "verify_meta.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "run_id": run_id, "corpus_run": corpus, "generator_models": corpus_meta.get("models", []),
        "verifier_model": model, "condition": "cross",
        "strategies": {STRATEGY: {
            "seeds": seeds, "temperature": TEMPERATURE, "max_tokens": MAX_TOKENS,
            "template_sha256": hashlib.sha256(WORKFLOW.read_bytes()).hexdigest(),
            "nemoir_ir_sha256": prov["ir_sha256"], "nemoir_compiler": prov["compiler_version"],
            "runtime": "nemoir-runtime 0.11.1"}}}, indent=2))


async def main(a: argparse.Namespace) -> None:
    from verifier.corpus.labelling import load_problems
    rows, corpus_meta = load_corpus(a.results, a.corpus)
    problems = load_problems()
    pids = list(dict.fromkeys(r["problem_id"] for r in rows))[: a.limit or None]
    write_meta(a.results, a.run_id, a.corpus, corpus_meta, a.model, a.seeds)
    log = RunLog(a.run_id, a.results)
    done = log.completed()
    prov = json.loads(PROVENANCE.read_text())
    agent_tools = ToolRegistry([sandbox_capture])
    for seed in a.seeds:
        model = ModelSpec(name=f"openai/{a.model}", temperature=TEMPERATURE, max_tokens=MAX_TOKENS,
                          extra={"api_base": a.base_url, "api_key": "local", "seed": seed})
        agent = Agent(model=model, tools=agent_tools)
        for pid in pids:
            if (pid, "*", STRATEGY, seed) in done:
                continue
            p, batch = problems[pid], f"{pid}|{seed}"
            t0 = time.perf_counter()
            try:
                await agent.run(AgentInput(problem=p["prompt"], entry_point=p["entry_point"],
                                           batch_id=batch, sandbox_url=SANDBOX_URL))
                body = captured.pop(batch, None)
                code = body.get("code") if isinstance(body, dict) else None
                response = f"```python\n{code}\n```" if isinstance(code, str) and code.strip() else "NO ARTEFACT"
                finish = "nemoir-ok"
            except Exception as e:  # schema failure, model error, policy denial
                response, finish = f"NEMOIR ERROR: {type(e).__name__}: {str(e)[:300]}", "nemoir-error"
            log.append(LogRecord(
                run_id=a.run_id, problem_id=pid, candidate_id="*", strategy=STRATEGY, seed=seed,
                prompt=f"[NemoIR DiffrefVerdict ir {prov['ir_sha256'][:23]}]", response=response, verdict=None,
                input_tokens=0, output_tokens=0, latency_s=round(time.perf_counter() - t0, 6),
                timestamp=_now(), model=a.model, temperature=TEMPERATURE, max_tokens=MAX_TOKENS,
                finish_reason=finish))
            print(json.dumps({"problem": pid, "seed": seed, "finish": finish,
                              "seconds": round(time.perf_counter() - t0, 1)}), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--model", required=True, help="served alias, e.g. qwen2.5-coder-7b-instruct-q4km")
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--limit", type=int, help="first N problems only (smoke tests)")
    ap.add_argument("--base-url", default="http://127.0.0.1:8080/v1")
    ap.add_argument("--results", default="results")
    asyncio.run(main(ap.parse_args()))
