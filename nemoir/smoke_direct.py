"""Smoke test: the NemoIR-compiled DirectVerdict workflow against the local
llama.cpp server (OpenAI-compatible), on a few held-out candidates.
Model calls only; candidate code is sent as text and never executed.

    nemoir/.venv/bin/python nemoir/smoke_direct.py --n 3
"""
import argparse
import asyncio
import json
import time

from direct_verdict import Agent, AgentInput

MODEL = {"name": "openai/qwen2.5-coder-7b-instruct-q4km", "api_base": "http://127.0.0.1:8080/v1",
         "api_key": "local", "temperature": 0.7}


async def main(n: int) -> None:
    from verifier.corpus.labelling import load_problems
    rows = [json.loads(l) for l in open("results/heldout-mac-q15b/corpus.jsonl")][:n]
    probs = load_problems(["HumanEval/32"], "humaneval")
    from nemoir_runtime import ToolRegistry
    agent = Agent(model=MODEL, tools=ToolRegistry([]))
    for r in rows:
        t0 = time.perf_counter()
        res = await agent.run(AgentInput(problem=probs[r["problem_id"]]["prompt"], candidate=r["solution"]))
        print(json.dumps({"problem": r["problem_id"], "candidate": r["candidate_id"],
                          "label_correct": r["correct"], "nemoir_correct": res.output.correct,
                          "reason": res.output.reason[:160], "seconds": round(time.perf_counter() - t0, 1)}))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3)
    asyncio.run(main(ap.parse_args().n))
