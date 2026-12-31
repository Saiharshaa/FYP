"""Execution-based verification, strategies (c) selftest and (d) diffref.

  generate  model stage (safe anywhere): one artefact per (problem, seed),
            written from the problem only. Logs to results/<gen_run>/log.jsonl
            with candidate_id "*".
              python -m verifier.harness.exec_verify generate --corpus C \
                  --run-id G --strategy selftest --seeds 0 1 2
  execute   sandbox stage (Linux; network-namespace sandbox): runs every
            candidate of the problem against each artefact. Writes
            results/<gen_run>/exec_records.jsonl (LogRecord rows, resumable) and
            artefact_checks.jsonl (diagnostic only: each artefact run against
            the canonical solution; never used for verdicts).
              python -m verifier.harness.exec_verify execute --run-id G
  merge     appends the execution verdicts to an existing verification run, so
            analysis.report / analysis.selection show (a)-(e) side by side.
              python -m verifier.harness.exec_verify merge --run-id G --into V

Merged rows: response = "VERDICT: CORRECT|INCORRECT" (or "NO VERDICT") plus a
JSON details line, so parser v1 reproduces the execution verdict. Model cost
of the shared artefact is amortised over the problem's candidates (tokens and
latency / k); latency also includes the sandbox run.
"""
from __future__ import annotations

import argparse
import json
import secrets
import sys
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path

from verifier.config import load_config
from verifier.harness.runlog import LogRecord, RunLog, Task, _now, execute as run_tasks
from verifier.harness.verify import _record_meta, load_corpus
from verifier.strategies.exec_based import (EXEC_STRATEGIES, build_script, decide,
                                            extract_code, parse_result, problem_imports, with_contract)

ARTEFACT = "*"  # candidate_id of a problem-level artefact
SANDBOX_TIMEOUT_S = 300.0  # whole process; per-call limits inside the script


def generation_tasks(problems: dict[str, dict], problem_ids: list[str], strategy,
                     seeds: list[int]) -> list[Task]:
    return [Task(problem_id=p, candidate_id=ARTEFACT, strategy=strategy.name, seed=s,
                 prompt=strategy.build_prompt(problems[p]))
            for s in seeds for p in problem_ids]


def _details(d: dict) -> str:
    return json.dumps(d).replace("VERDICT", "verdict")


def _verdict_text(v: bool | None) -> str:
    return {True: "VERDICT: CORRECT", False: "VERDICT: INCORRECT", None: "NO VERDICT"}[v]


def execute_stage(results: str, gen_run: str, sandbox=None, memory_mb: int = 4096,
                  limit: int | None = None, strategies: list[str] | None = None,
                  suffix: str = "") -> dict:
    """strategies: exec strategy names to run (default: those with artefacts in
    the log, excluding aliases). A strategy with `source` runs that strategy's
    artefacts under its own name. Output: exec_records{suffix}.jsonl and
    artefact_checks{suffix}.jsonl."""
    from verifier.corpus.labelling import load_problems  # dataset only
    from verifier.sandbox import load_config as _lc, make_sandbox

    gdir = Path(results) / gen_run
    gmeta = json.loads((gdir / "verify_meta.json").read_text())
    rows, _ = load_corpus(results, gmeta["corpus_run"])
    problems = load_problems()
    sandbox = sandbox or make_sandbox(_lc()["sandbox"])
    by_problem: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_problem[r["problem_id"]].append(r)

    out_path = gdir / f"exec_records{suffix}.jsonl"
    chk_path = gdir / f"artefact_checks{suffix}.jsonl"
    done = set()
    if out_path.exists():
        for line in out_path.read_text().splitlines():
            if line.strip():
                d = json.loads(line)
                done.add((d["problem_id"], d["candidate_id"], d["strategy"], d["seed"]))
    checked = set()
    if chk_path.exists():
        for line in chk_path.read_text().splitlines():
            if line.strip():
                d = json.loads(line)
                checked.add((d["problem_id"], d["strategy"], d["seed"]))

    all_arts = [r for r in RunLog(gen_run, results).records() if r.candidate_id == ARTEFACT]
    if strategies is None:
        strategies = sorted({a.strategy for a in all_arts})
    jobs = [(EXEC_STRATEGIES[name], a) for name in strategies for a in all_arts
            if a.strategy == EXEC_STRATEGIES[name].artefact_strategy]
    if limit:
        jobs = jobs[:limit]
    n_run = 0
    with open(out_path, "a") as out, open(chk_path, "a") as chk:
        for strat, a in jobs:
            prob = problems[a.problem_id]
            code = extract_code(a.response)
            imports = problem_imports(prob["prompt"])
            official = prob["prompt"] + prob["canonical_solution"] if prob.get("canonical_solution") else None
            reference = with_contract(prob) if strat.harness == 7 else official
            cands = by_problem[a.problem_id]
            k = len(cands)

            def run(solution: str) -> tuple[dict | None, dict]:
                nonce = "@@" + secrets.token_hex(16) + "@@"
                script = build_script(strat.kind, solution, code, prob["entry_point"], nonce,
                                      harness=strat.harness, imports=imports, official=reference)
                res = sandbox.run(script, SANDBOX_TIMEOUT_S, memory_mb)
                return parse_result(res["stdout"], nonce), res

            if official and (a.problem_id, strat.name, a.seed) not in checked:
                parsed, res = run(official)
                chk.write(json.dumps({"problem_id": a.problem_id, "strategy": strat.name,
                                      "seed": a.seed, "canonical_accepted": decide(strat.kind, parsed),
                                      "result": parsed, "timed_out": res["timed_out"]}) + "\n")
                chk.flush()
            for c in cands:
                key = (a.problem_id, c["candidate_id"], strat.name, a.seed)
                if key in done:
                    continue
                parsed, res = run(c["solution"])
                v = decide(strat.kind, parsed)
                details = {"result": parsed, "timed_out": res["timed_out"],
                           "exit_code": res["exit_code"], "duration_s": round(res["duration_s"], 3)}
                rec = LogRecord(
                    run_id=gen_run, problem_id=a.problem_id, candidate_id=c["candidate_id"],
                    strategy=strat.name, seed=a.seed,
                    prompt=f"[artefact {gen_run} {a.strategy} {a.problem_id} seed {a.seed}; harness {strat.harness}]",
                    response=_verdict_text(v) + "\n" + _details(details), verdict=v,
                    input_tokens=round(a.input_tokens / k), output_tokens=round(a.output_tokens / k),
                    latency_s=round(a.latency_s / k + res["duration_s"], 6), timestamp=_now(),
                    model=a.model, temperature=a.temperature, max_tokens=a.max_tokens,
                    finish_reason=a.finish_reason)
                out.write(json.dumps(asdict(rec), ensure_ascii=False) + "\n")
                out.flush()
                n_run += 1
    return {"executed": n_run, "artefacts": len(jobs)}


def merge(results: str, gen_run: str, into: str, records: str = "exec_records.jsonl") -> int:
    gdir, vdir = Path(results) / gen_run, Path(results) / into
    gmeta = json.loads((gdir / "verify_meta.json").read_text())
    vmeta = json.loads((vdir / "verify_meta.json").read_text())
    for f in ("corpus_run", "verifier_model"):
        if gmeta[f] != vmeta[f]:
            raise ValueError(f"{f} differs: {gen_run}={gmeta[f]!r} vs {into}={vmeta[f]!r}")
    log = RunLog(into, results)
    have = log.completed()
    n, names = 0, set()
    for line in (gdir / records).read_text().splitlines():
        if not line.strip():
            continue
        d = json.loads(line)
        d["run_id"] = into
        rec = LogRecord(**d)
        names.add(rec.strategy)
        if rec.key not in have:
            log.append(rec)
            have.add(rec.key)
            n += 1
    for name in sorted(names):
        strat = EXEC_STRATEGIES[name]
        vmeta["strategies"][name] = {**gmeta["strategies"][strat.artefact_strategy],
                                     "execution": "sandbox; problem-only artefact",
                                     "harness": strat.harness, "gen_run": gen_run,
                                     "artefact_strategy": strat.artefact_strategy}
    (vdir / "verify_meta.json").write_text(json.dumps(vmeta, indent=2))
    return n


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m verifier.harness.exec_verify")
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate", help="model stage: artefacts per problem (safe anywhere)")
    g.add_argument("--corpus", required=True)
    g.add_argument("--run-id", required=True)
    g.add_argument("--strategy", required=True, choices=sorted(EXEC_STRATEGIES))
    g.add_argument("--seeds", type=int, nargs="+")
    g.add_argument("--backend", choices=["openai", "anthropic", "mock"], default="openai")
    e = sub.add_parser("execute", help="sandbox stage (Linux only)")
    e.add_argument("--run-id", required=True)
    e.add_argument("--limit", type=int, help="first N artefacts only (dry runs)")
    e.add_argument("--strategies", nargs="+", choices=sorted(EXEC_STRATEGIES))
    e.add_argument("--suffix", default="", help="output file suffix, e.g. .v2")
    e.add_argument("--probe", action="store_true", help="run verifier.analysis.reference_probe on results/<run-id> instead")
    m = sub.add_parser("merge", help="append verdicts to a verification run")
    m.add_argument("--run-id", required=True)
    m.add_argument("--into", required=True)
    m.add_argument("--records", default="exec_records.jsonl")
    for p in (g, e, m):
        p.add_argument("--results", default="results")
    args = ap.parse_args(argv)
    cfg = load_config()

    if args.cmd == "generate":
        from verifier.corpus.labelling import load_problems  # dataset only
        from verifier.harness.client import MockClient, make_client

        rows, corpus_meta = load_corpus(args.results, args.corpus)
        problems = load_problems()
        pids = sorted({r["problem_id"] for r in rows}, key=lambda p: int(p.split("/")[1]))
        strat = EXEC_STRATEGIES[args.strategy]
        if strat.source:
            sys.exit(f"{strat.name} executes {strat.source}'s artefacts; nothing to generate")
        vcfg = cfg["verification"]
        client = (MockClient() if args.backend == "mock"
                  else make_client(args.backend, **(cfg.get("model", {}).get("openai", {}) if args.backend == "openai" else {})))
        log = RunLog(args.run_id, args.results)
        seeds = args.seeds or vcfg["seeds"]
        _record_meta(log, args.corpus, corpus_meta, client, strat, seeds, vcfg["temperature"])
        made = run_tasks(log, generation_tasks(problems, pids, strat, seeds), client,
                         temperature=vcfg["temperature"], max_tokens=strat.max_tokens)
        print(f"{made} model calls; log at {log.path}")
    elif args.cmd == "execute" and args.probe:
        from verifier.analysis.reference_probe import launch
        return launch(str(Path(args.results, args.run_id)))
    elif args.cmd == "execute":
        print(json.dumps(execute_stage(args.results, args.run_id,
                                       memory_mb=cfg["labelling"].get("memory_mb", 4096),
                                       limit=args.limit, strategies=args.strategies,
                                       suffix=args.suffix)))
    else:
        print(f"merged {merge(args.results, args.run_id, args.into, args.records)} records into {args.into}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
