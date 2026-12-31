"""OpenClaw pilot: run the diffref-v2 model stage through the OpenClaw agent runtime, once per (problem, seed).

Each call is one headless OpenClaw agent turn (`openclaw agent exec`, pinned openclaw@2026.12.11) configured by
openclaw/openclaw.json5 as a text-only agent (no tools at all) on the local llama.cpp server. The user message is the
frozen diffref-v2 prompt, so the only difference from the harness condition is OpenClaw's agent runtime and system
prompt. The reply is logged as a standard gen-run artefact (strategy "diffref-openclaw", candidate_id "*") for the CI
sandbox path (exec-verify.yml) to execute. Nothing is executed on this machine. Resumable.

    VERIFIER_CONFIG=configs/pilot_local.toml .venv/bin/python openclaw/run_diffref_pilot.py \
        --corpus pilot-mac-q15b --run-id gen-pilot-mac-x7b-openclaw --seeds 0 1 2
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

from verifier.corpus.labelling import load_problems
from verifier.harness.runlog import LogRecord, RunLog, _now
from verifier.harness.verify import load_corpus
from verifier.strategies.exec_based import DIFFREF_V2

HERE = Path(__file__).resolve().parent
CONFIG_TEMPLATE = HERE / "openclaw.json5"
WORKSPACE = HERE / "workspace"
OPENCLAW = Path.home() / "openclaw-fyp" / "node_modules" / ".bin" / "openclaw"
MODEL_REF = "fyp-llamacpp/qwen2.5-coder-7b-instruct-q4km"
MODEL = "qwen2.5-coder-7b-instruct-q4km"
STRATEGY, TEMPERATURE, MAX_TOKENS = "diffref-openclaw", 0.7, 1536
KEY_FILE = Path.home() / ".openclaw-fyp-key"


def skill_message(problem: dict) -> str:
    """Skill mode: only the function and its specification; the instructions come from the skill."""
    return (f"/diffref-oracle Function name: {problem['entry_point']}\n\nSpecification:\n```python\n"
            f"{problem['prompt'].strip()}\n```\n")


def key_env() -> dict:
    """Environment for the OpenClaw process with ANTHROPIC_API_KEY read from KEY_FILE (never printed)."""
    env = dict(os.environ)
    for line in KEY_FILE.read_text().splitlines():
        line = line.strip()
        if line.startswith("export ANTHROPIC_API_KEY="):
            env["ANTHROPIC_API_KEY"] = line.split("=", 1)[1].strip().strip("'\"")
    if not env.get("ANTHROPIC_API_KEY"):
        raise SystemExit(f"no ANTHROPIC_API_KEY in {KEY_FILE}")
    return env


def openclaw_version() -> str:
    out = subprocess.run([str(OPENCLAW), "--version"], capture_output=True, text=True, timeout=60)
    return out.stdout.strip()


def write_meta(results: str, run_id: str, corpus: str, corpus_meta: dict, seeds: list[int], config_text: str,
               strategy: str = STRATEGY, model: str = MODEL, mode: str = "message") -> None:
    path = Path(results) / run_id / "verify_meta.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "run_id": run_id, "corpus_run": corpus, "generator_models": corpus_meta.get("models", []),
        "verifier_model": model, "condition": "cross",
        "strategies": {strategy: {"mode": mode,
            "seeds": seeds, "temperature": TEMPERATURE, "max_tokens": MAX_TOKENS,
            "template_sha256": DIFFREF_V2.template_sha256 if hasattr(DIFFREF_V2, "template_sha256") else
            hashlib.sha256(DIFFREF_V2.template.encode()).hexdigest(),
            "openclaw_config_sha256": hashlib.sha256(config_text.encode()).hexdigest(),
            "runtime": openclaw_version()}}}, indent=2))


def run_turn(config_path: Path, message: str, seed: int, timeout_s: int, mode: str = "message") -> tuple[dict | None, str]:
    env = key_env() if mode == "skill" else None
    override = {} if mode == "skill" else {"agents": {"defaults": {"models": {MODEL_REF: {"params": {
        "temperature": TEMPERATURE, "maxTokens": MAX_TOKENS,
        "extra_body": {"seed": seed, "cache_prompt": False}}}}}}}
    return run_openclaw(config_path, override, message, timeout_s, env)


def run_openclaw(config_path: Path, override: dict, message: str, timeout_s: int, env: dict | None = None, workspace: Path = WORKSPACE) -> tuple[dict | None, str]:
    """One headless agent turn. Returns OpenClaw's JSON answer, or None, and the end of its error output."""
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
        f.write(message)
        msg_path = f.name
    try:
        proc = subprocess.run(
            [str(OPENCLAW), "agent", "exec", "--config", str(config_path), "--config-override", json.dumps(override),
             "--message-file", msg_path, "--cwd", str(workspace), "--timeout", str(timeout_s), "--json"],
            capture_output=True, text=True, timeout=timeout_s + 120, env=env)
    finally:
        os.unlink(msg_path)
    try:
        return json.loads(proc.stdout), proc.stderr[-400:]
    except ValueError:
        return None, (proc.stdout[-200:] + proc.stderr[-400:])


def main(a: argparse.Namespace) -> None:
    rows, corpus_meta = load_corpus(a.results, a.corpus)
    problems = load_problems()
    pids = list(dict.fromkeys(r["problem_id"] for r in rows))[: a.limit or None]
    config_text = Path(a.config).read_text().replace("WORKSPACE_DIR", str(WORKSPACE))
    cfg_dir = Path(tempfile.mkdtemp(prefix="openclaw-cfg-"))
    config_path = cfg_dir / "openclaw.json5"
    config_path.write_text(config_text)
    write_meta(a.results, a.run_id, a.corpus, corpus_meta, a.seeds, config_text, a.strategy, a.model, a.mode)
    log = RunLog(a.run_id, a.results)
    done = log.completed()
    for seed in a.seeds:
        for pid in pids:
            if (pid, "*", a.strategy, seed) in done:
                continue
            prompt = skill_message(problems[pid]) if a.mode == "skill" else DIFFREF_V2.build_prompt(problems[pid])
            t0 = time.perf_counter()
            env, diag = run_turn(config_path, prompt, seed, a.timeout, a.mode)
            if env and env.get("ok"):
                text, finish = env.get("final") or "", "openclaw-ok"
                usage = env.get("usage") or {}
                tin, tout = int(usage.get("input") or 0), int(usage.get("output") or 0)
            else:
                err = (env or {}).get("error") or {}
                text = f"OPENCLAW ERROR: {err.get('kind', '?')}: {str(err.get('message', diag))[:300]}"
                finish, tin, tout = "openclaw-error", 0, 0
            log.append(LogRecord(
                run_id=a.run_id, problem_id=pid, candidate_id="*", strategy=a.strategy, seed=seed,
                prompt=prompt, response=text, verdict=None, input_tokens=tin, output_tokens=tout,
                latency_s=round(time.perf_counter() - t0, 6), timestamp=_now(), model=a.model,
                temperature=TEMPERATURE, max_tokens=MAX_TOKENS, finish_reason=finish))
            print(json.dumps({"problem": pid, "seed": seed, "finish": finish, "out_tokens": tout,
                              "seconds": round(time.perf_counter() - t0, 1)}), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--limit", type=int, help="first N problems only (smoke tests)")
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--results", default="results")
    ap.add_argument("--mode", choices=["message", "skill"], default="message",
                    help="message: diffref-v2 prompt as the user message (7B pilot); skill: /diffref-oracle + spec only")
    ap.add_argument("--config", default=str(CONFIG_TEMPLATE))
    ap.add_argument("--strategy", default=STRATEGY)
    ap.add_argument("--model", default=MODEL, help="model name recorded in the log")
    main(ap.parse_args())
