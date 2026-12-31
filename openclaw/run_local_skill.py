"""The diffref-oracle skill with the local 7B in OpenClaw, and the same agent asked for a verdict without the skill.

Both conditions use one OpenClaw configuration (openclaw-local-skill.json5: two tools, `read` and `skills_read`, limited to the workspace) and reach
the model through tool_adapter.py, because the 7B writes its tool calls as text. Only the user message differs:

    skill     "/diffref-oracle", the function name and the specification     one turn per problem and seed      a reference and inputs for the CI sandbox
    reading   the harness's direct-swapped prompt, INCORRECT first           one turn per candidate and seed    a verdict

Nothing the model writes is run on this machine. Saved turns are skipped, so the script can be stopped and started again. Starting OpenClaw takes a
few seconds without the model, so two turns run side by side; every request carries its own seed and the server answers one at a time.
A turn that ends in an error is saved as a failure of the agent, but only while the model server still answers. If it does not, the script stops.

    CTX=16384 scripts/serve_mac.sh start; .venv/bin/python openclaw/tool_adapter.py --log results/<run>/adapter.jsonl &
    .venv/bin/python openclaw/run_local_skill.py skill --corpus heldout-mac-q15b --run-id gen-heldout-mac-x7b-openclaw-skill --seeds 0 1 2
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import tempfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from run_diffref_pilot import DIFFREF_V2, HERE, MODEL, MODEL_REF, openclaw_version, run_openclaw, skill_message
from verifier.corpus.labelling import load_problems
from verifier.harness.runlog import LogRecord, RunLog, _now
from verifier.harness.verify import load_corpus
from verifier.strategies.judge import DIRECT_SWAPPED, parse_verdict

CONFIG = HERE / "openclaw-local-skill.json5"
LOCAL_WORKSPACE = HERE / "workspace-local"  # the same skill, and an AGENTS.md about the runtime note
# What OpenClaw 2026.12.11 itself puts before a message that starts with a skill's command (expandExplicitSkillReferences). It does so for chat turns
# but not for `openclaw agent exec`, so it is added here.
NAMED_SKILL = "Use the following explicitly referenced skills for this request. Read each skill's SKILL.md before acting:\n- diffref-oracle\n\nUser request:\n"
STRATEGY = {"skill": "diffref-openclaw-skill", "reading": "direct-openclaw"}
TEMPERATURE, MAX_TOKENS = 0.7, 1536


def settings(seed: int) -> dict:
    """What is set per turn: the seed. The server may reuse the prompt's unchanged start (about 2,300 tokens), unlike in the harness: OpenClaw writes the
    time and a new session number into every message, so a turn could not be repeated exactly without the cache either."""
    return {"agents": {"defaults": {"models": {MODEL_REF: {"params": {"temperature": TEMPERATURE, "maxTokens": MAX_TOKENS, "extra_body": {"seed": seed, "cache_prompt": True}}}}}}}


def turns(mode: str, rows: list[dict], problems: dict, seeds: list[int], limit: int | None = None) -> list[tuple[int, str, str, str]]:
    """(seed, problem, candidate, message) for every turn, one seed after the other."""
    pids = list(dict.fromkeys(r["problem_id"] for r in rows))[:limit]
    if mode == "skill":
        return [(s, p, "*", NAMED_SKILL + skill_message(problems[p])) for s in seeds for p in pids]
    return [(s, r["problem_id"], r["candidate_id"], DIRECT_SWAPPED.build_prompt(problems[r["problem_id"]], r["solution"])) for s in seeds for r in rows if r["problem_id"] in pids]


def server_up(url: str = "http://127.0.0.1:8081/health") -> bool:
    """Whether llama-server answers, asked through the adapter."""
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return r.status == 200
    except OSError:
        return False


def record(mode: str, run_id: str, seed: int, pid: str, cid: str, message: str, out: dict | None, diag: str, seconds: float) -> LogRecord:
    if out and out.get("ok"):
        text, finish, usage = out.get("final") or "", "openclaw-ok", out.get("usage") or {}
    else:
        err = (out or {}).get("error") or {}
        text, finish, usage = f"OPENCLAW ERROR: {err.get('kind', '?')}: {str(err.get('message', diag))[:300]}", "openclaw-error", {}
    return LogRecord(run_id=run_id, problem_id=pid, candidate_id=cid, strategy=STRATEGY[mode], seed=seed, prompt=message, response=text,
                     verdict=parse_verdict(text) if mode == "reading" and finish == "openclaw-ok" else None, input_tokens=int(usage.get("input") or 0), output_tokens=int(usage.get("output") or 0),
                     latency_s=round(seconds, 6), timestamp=_now(), model=MODEL, temperature=TEMPERATURE, max_tokens=MAX_TOKENS, finish_reason=finish)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=sorted(STRATEGY))
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--limit", type=int, help="first N problems only (smoke tests)")
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--jobs", type=int, default=2, help="turns started side by side")
    ap.add_argument("--results", default="results")
    a = ap.parse_args()
    rows, corpus_meta = load_corpus(a.results, a.corpus)
    config_text = CONFIG.read_text().replace("WORKSPACE_DIR", str(LOCAL_WORKSPACE))
    config = Path(tempfile.mkdtemp(prefix="openclaw-cfg-")) / "openclaw.json5"
    config.write_text(config_text)
    folder = Path(a.results) / a.run_id
    folder.mkdir(parents=True, exist_ok=True)
    template = DIFFREF_V2.template if a.mode == "skill" else DIRECT_SWAPPED.template
    meta_path = folder / "verify_meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {"run_id": a.run_id, "corpus_run": a.corpus, "generator_models": corpus_meta.get("models", []), "verifier_model": MODEL, "condition": "cross", "strategies": {}}
    meta["strategies"][STRATEGY[a.mode]] = {"mode": a.mode, "seeds": sorted(a.seeds), "temperature": TEMPERATURE, "max_tokens": MAX_TOKENS, "template_sha256": hashlib.sha256(template.encode()).hexdigest(),
                                            "openclaw_config_sha256": hashlib.sha256(CONFIG.read_text().encode()).hexdigest(), "adapter_sha256": hashlib.sha256((HERE / "tool_adapter.py").read_bytes()).hexdigest(),
                                            "runtime": openclaw_version()}
    meta_path.write_text(json.dumps(meta, indent=2))
    log = RunLog(a.run_id, a.results)
    done = log.completed()
    todo = [x for x in turns(a.mode, rows, load_problems(), a.seeds, a.limit) if (x[1], x[2], STRATEGY[a.mode], x[0]) not in done]

    def run(turn: tuple[int, str, str, str]) -> tuple[LogRecord, dict | None]:
        seed, pid, cid, message = turn
        t0 = time.perf_counter()
        try:
            out, diag = run_openclaw(config, settings(seed), message, a.timeout, workspace=LOCAL_WORKSPACE)
        except subprocess.TimeoutExpired:
            out, diag = None, "no answer in time"
        return record(a.mode, a.run_id, seed, pid, cid, message, out, diag, time.perf_counter() - t0), out

    with ThreadPoolExecutor(a.jobs) as pool:
        for f in as_completed([pool.submit(run, x) for x in todo]):  # only this thread writes the log
            r, out = f.result()
            if r.finish_reason != "openclaw-ok" and not server_up():
                pool.shutdown(cancel_futures=True)
                raise SystemExit("the model server does not answer: stopped, nothing logged for this turn")
            log.append(r)
            with open(folder / "turns.jsonl", "a") as g:  # which tools were called, and how many replies the turn took
                g.write(json.dumps({"problem_id": r.problem_id, "candidate_id": r.candidate_id, "seed": r.seed, "finish": r.finish_reason, "tools": (out or {}).get("toolSummary"), "replies": (out or {}).get("assistantTurns")}) + "\n")
            print(json.dumps({"problem": r.problem_id, "candidate": r.candidate_id, "seed": r.seed, "finish": r.finish_reason, "out_tokens": r.output_tokens, "seconds": round(r.latency_s, 1)}), flush=True)


if __name__ == "__main__":
    main()
