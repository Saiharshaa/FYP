"""Run harness tasks on Claude through the Message Batches API (50% of the standard price).

Builds exactly the tasks the ordinary CLIs build (verify.verification_tasks for judgement strategies,
exec_verify.generation_tasks for execution-strategy artefacts) and appends the standard LogRecord, so
reports, CI execution (exec-verify.yml) and merge work unchanged. Model calls only; nothing executes.

    python -m verifier.harness.claude_batch submit --kind verify --corpus heldout-mac-q15b \
        --run-id verify-heldout-claude --strategy direct-swapped --seeds 0 1 2
    python -m verifier.harness.claude_batch submit --kind generate --corpus heldout-mac-q15b \
        --run-id gen-heldout-claude --strategy diffref-v2 --seeds 0 1 2
    python -m verifier.harness.claude_batch collect --run-id verify-heldout-claude [--wait]
    python -m verifier.harness.claude_batch status --run-id verify-heldout-claude

Resumable: submit skips tasks already logged or in a batch that is still pending; collect appends
succeeded results and leaves errored or expired ones unlogged, so a later submit retries them.
State (batch ids, task keys, prompts) lives in results/<run_id>/batches.json.
Protocol differences from the local runs are listed in harness.client.AnthropicClient.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

from verifier.harness.runlog import LogRecord, RunLog, Task, _now

API_DEFAULT_TEMPERATURE = 1.0  # not sent (the API rejects sampling params); recorded for the log schema


class _ModelTag:
    """What _record_meta needs from a client: the model name."""

    def __init__(self, model: str):
        self.model = model


def _state_path(results: str, run_id: str) -> Path:
    return Path(results) / run_id / "batches.json"


def _load_state(results: str, run_id: str) -> dict:
    p = _state_path(results, run_id)
    return json.loads(p.read_text()) if p.exists() else {"batches": []}


def _save_state(results: str, run_id: str, state: dict) -> None:
    p = _state_path(results, run_id)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=1))
    os.replace(tmp, p)


def build_tasks(kind: str, corpus: str, strategy_name: str, seeds: list[int], results: str,
                limit_problems: int | None = None, tasks_file: str | None = None):
    """Returns (tasks, strategy, corpus_meta, parse_verdict)."""
    from verifier.corpus.labelling import load_problems
    from verifier.harness.verify import load_corpus, verification_tasks
    rows, corpus_meta = load_corpus(results, corpus)
    pids = sorted({r["problem_id"] for r in rows}, key=lambda p: int(p.split("/")[1]))
    if limit_problems:
        keep = set(pids[:limit_problems])
        pids = pids[:limit_problems]
        rows = [r for r in rows if r["problem_id"] in keep]
    problems = load_problems()
    if kind == "tasks":
        # arbitrary candidate-generation prompts from a JSON file [{problem_id, candidate_id, prompt}], logged as
        # ordinary candidates (strategy "generate") so labelling and verification work unchanged (repair loop)
        from types import SimpleNamespace
        from verifier.config import load_config
        from verifier.corpus.build import STRATEGY as GEN_STRATEGY
        items = json.loads(Path(tasks_file).read_text())
        strat = SimpleNamespace(name=GEN_STRATEGY, max_tokens=load_config()["generation"]["max_tokens"], source=None,
                                template_sha256=None)
        return ([Task(problem_id=t["problem_id"], candidate_id=t["candidate_id"], strategy=GEN_STRATEGY, seed=0,
                      prompt=t["prompt"]) for t in items], strat, corpus_meta, None)
    if kind == "corpus":
        # candidate generation with the same instruction as the local generator; 10 samples per problem at the
        # API default sampling (temperature cannot be sent), recorded as candidate ids T1-0 .. T1-9
        from types import SimpleNamespace
        from verifier.corpus.build import STRATEGY as GEN_STRATEGY, generation_tasks as corpus_tasks
        from verifier.config import load_config
        gen_cfg = load_config()["generation"]
        n = gen_cfg["samples_per_temperature"] * len(gen_cfg["temperatures"])
        probs = {pid: problems[pid] for pid in pids}
        strat = SimpleNamespace(name=GEN_STRATEGY, max_tokens=gen_cfg["max_tokens"], source=None,
                                template_sha256=None)
        return corpus_tasks(probs, 1.0, n), strat, corpus_meta, None
    if kind == "verify":
        from verifier.strategies import STRATEGIES
        strat = STRATEGIES[strategy_name]
        return verification_tasks(rows, problems, strat, seeds), strat, corpus_meta, strat.parse_verdict
    from verifier.harness.exec_verify import generation_tasks
    from verifier.strategies.exec_based import EXEC_STRATEGIES
    strat = EXEC_STRATEGIES[strategy_name]
    if strat.source:
        raise SystemExit(f"{strat.name} executes {strat.source}'s artefacts; nothing to generate")
    return generation_tasks(problems, pids, strat, seeds), strat, corpus_meta, None


def submit(args) -> None:
    import anthropic
    from verifier.harness.client import AnthropicClient
    from verifier.harness.verify import _record_meta

    model = os.environ.get("VERIFIER_MODEL", "claude-opus-5-5")
    effort = os.environ.get("VERIFIER_EFFORT", "low")
    tasks, strat, corpus_meta, _ = build_tasks(args.kind, args.corpus, args.strategy, args.seeds,
                                               args.results, args.limit_problems, args.tasks_file)
    log = RunLog(args.run_id, args.results)

    state = _load_state(args.results, args.run_id)
    in_flight = {tuple(k) for b in state["batches"] if b["status"] != "collected"
                 for k in b["tasks"].values()}
    done = log.completed()
    todo = [t for t in tasks if t.key not in done and t.key not in in_flight]
    if not todo:
        print("nothing to submit")
        return
    max_tokens = strat.max_tokens + AnthropicClient.THINKING_HEADROOM
    requests, ids = [], {}
    for i, t in enumerate(todo):
        cid = f"t{i:05d}"
        ids[cid] = list(t.key)
        requests.append({"custom_id": cid, "params": {
            "model": model, "max_tokens": max_tokens, "output_config": {"effort": effort},
            "messages": [{"role": "user", "content": t.prompt}]}})
    if args.dry_run:
        print(json.dumps({"would_submit": len(requests), "model": model, "effort": effort,
                          "max_tokens": max_tokens}))
        return
    if args.kind in ("corpus", "tasks"):
        pids = list(dict.fromkeys(t.problem_id for t in tasks))
        pin = log.path.with_name("problems.json")
        if pin.exists() and json.loads(pin.read_text()) != pids:
            raise SystemExit(f"{pin} holds a different problem set; use a new run_id")
        pin.write_text(json.dumps(pids, indent=1))
        meta = None
    else:
        meta = _record_meta(log, args.corpus, corpus_meta, _ModelTag(model), strat, args.seeds,
                            API_DEFAULT_TEMPERATURE)
    if meta is not None:
        meta["strategies"][strat.name].update(effort=effort, thinking_headroom=AnthropicClient.THINKING_HEADROOM,
                                          api="message-batches", sdk=f"anthropic {anthropic.__version__}")
        log.path.with_name("verify_meta.json").write_text(json.dumps(meta, indent=2))
    client = anthropic.Anthropic()
    batch = client.messages.batches.create(requests=requests)
    state["batches"].append({"batch_id": batch.id, "status": "submitted", "submitted": _now(),
                             "kind": args.kind, "strategy": strat.name, "model": model, "effort": effort,
                             "answer_max_tokens": strat.max_tokens, "tasks": ids,
                             "prompts": {cid: t.prompt for cid, t in zip(ids, todo)}})
    _save_state(args.results, args.run_id, state)
    print(json.dumps({"batch_id": batch.id, "requests": len(requests), "model": model, "effort": effort}))


def collect(args) -> None:
    import anthropic
    client = anthropic.Anthropic()
    state = _load_state(args.results, args.run_id)
    log = RunLog(args.run_id, args.results)
    while True:
        pending = [b for b in state["batches"] if b["status"] != "collected"]
        if not pending:
            break
        for b in pending:
            info = client.messages.batches.retrieve(b["batch_id"])
            if info.processing_status != "ended":
                print(json.dumps({"batch_id": b["batch_id"], "status": info.processing_status,
                                  "counts": info.request_counts.to_dict()}))
                continue
            parse = None
            if b["kind"] == "verify":
                from verifier.strategies import STRATEGIES
                parse = STRATEGIES[b["strategy"]].parse_verdict
            done = log.completed()
            got = failed = 0
            usage = {"input": 0, "output": 0}
            for res in client.messages.batches.results(b["batch_id"]):
                key = tuple(b["tasks"][res.custom_id])
                if res.result.type != "succeeded":
                    failed += 1
                    continue
                if key in done:
                    continue
                m = res.result.message
                text = "".join(blk.text for blk in m.content if blk.type == "text")
                finish = {"end_turn": "stop", "max_tokens": "length", "stop_sequence": "stop"}.get(
                    m.stop_reason, m.stop_reason)
                if m.stop_reason == "refusal":
                    text = ""
                usage["input"] += m.usage.input_tokens
                usage["output"] += m.usage.output_tokens
                pid, cid, strategy, seed = key
                log.append(LogRecord(
                    run_id=args.run_id, problem_id=pid, candidate_id=cid, strategy=strategy, seed=seed,
                    prompt=b["prompts"][res.custom_id], response=text,
                    verdict=parse(text) if parse else None,
                    input_tokens=m.usage.input_tokens, output_tokens=m.usage.output_tokens,
                    latency_s=0.0, timestamp=_now(), model=m.model, temperature=API_DEFAULT_TEMPERATURE,
                    max_tokens=b["answer_max_tokens"], finish_reason=finish))
                got += 1
            b.update(status="collected", collected=_now(), logged=got, failed=failed, usage=usage)
            _save_state(args.results, args.run_id, state)
            print(json.dumps({"batch_id": b["batch_id"], "logged": got, "failed": failed, "usage": usage}))
        if not args.wait or all(b["status"] == "collected" for b in state["batches"]):
            break
        time.sleep(args.poll_s)


def status(args) -> None:
    state = _load_state(args.results, args.run_id)
    for b in state["batches"]:
        print(json.dumps({k: b.get(k) for k in ("batch_id", "status", "strategy", "submitted",
                                                 "logged", "failed", "usage")}))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m verifier.harness.claude_batch")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("submit")
    s.add_argument("--kind", choices=["verify", "generate", "corpus", "tasks"], required=True)
    s.add_argument("--tasks-file", help="JSON task list for --kind tasks")
    s.add_argument("--corpus", required=True)
    s.add_argument("--run-id", required=True)
    s.add_argument("--strategy", required=True)
    s.add_argument("--seeds", type=int, nargs="+", default=[0])
    s.add_argument("--limit-problems", type=int, help="first N problems only (smoke tests)")
    s.add_argument("--dry-run", action="store_true")
    c = sub.add_parser("collect")
    c.add_argument("--run-id", required=True)
    c.add_argument("--wait", action="store_true", help="poll until every batch is collected")
    c.add_argument("--poll-s", type=int, default=120)
    st = sub.add_parser("status")
    st.add_argument("--run-id", required=True)
    for p in (s, c, st):
        p.add_argument("--results", default="results")
    args = ap.parse_args(argv)
    {"submit": submit, "collect": collect, "status": status}[args.cmd](args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
