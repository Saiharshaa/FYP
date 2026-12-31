"""The agents that write and check together (verifier.harness.team), each an OpenClaw agent of its own.

The name of the run says who works on what:

    team-x7b-he-r0                          the 7B writes programs, round 0 (workspace-coder); team.todo knows which problems are asked again
    gen-heldout-mac-xds-openclaw-steps      DeepSeek writes references to check with (workspace-steps)

A writer has no tools, and its instructions stand in its AGENTS.md. A checker loads the verifier skill in its third version, the one that won the pilot check
(notebook, 2026-12-31). The 7B's references come from run_steps.py, with the same skill. Every agent gets the same problem: the function name and the
specification, for a checker with the command that names the skill. DeepSeek's chat format has no place for tools, so no_tools_adapter.py loads the skill for it.
Writers have temperature 0.8 and 1,024 tokens, as for the corpora. Checkers have 0.7; DeepSeek gets 3,072 tokens instead of 1,536, because in the harness a fifth
of its replies were cut off. The turns, the log and the handling of errors are those of run_local_skill.py. An answer is never run here.

    CTX=7168 FILE=... ALIAS=... scripts/serve_mac.sh start
    .venv/bin/python openclaw/run_team.py team-xds-he-r0 --jobs 2
    .venv/bin/python openclaw/no_tools_adapter.py --log results/<run>/adapter.jsonl &      # for DeepSeek as a checker
    .venv/bin/python openclaw/run_team.py gen-heldout-mac-xds-openclaw-steps --jobs 2
"""
import argparse
import json
import sys
from pathlib import Path

import run_local_skill as runner
from verifier.corpus.build import STRATEGY
from verifier.harness import team

SET_UP = {"writer": ("openclaw-team.json5", "workspace-coder", 8080), "checker": ("openclaw-team-checker.json5", "workspace-steps", 8081)}  # configuration, workspace, port


def message(problem: dict) -> str:
    """What a writer gets: the function name and the specification. A checker gets the same after the words that name the skill."""
    return runner.skill_message(problem).removeprefix("/diffref-oracle ")


def prepare(run: str, results: str = "results", port: int | None = None) -> tuple[str, list[str]]:
    """Sets the shared runner up for one agent. Returns its role and the arguments for the runner."""
    checks = {v["references"].format(m): (m, key) for key, v in team.SETS.items() for m in team.MODELS}
    if run in checks:
        role, (model, key) = "checker", checks[run]
        seeds, limits, strategy = team.SETS[key]["seeds"], (0.7, 3072), team.REFERENCE
        turns = lambda problems: [(seeds[s], p, "*", runner.NAMED_SKILL + runner.skill_message(problems[p])) for p, s in team.todo(Path(results), model, key, 0)]
    else:
        role, (model, key, r) = "writer", team.parts(run)
        seeds, limits, strategy = [0], (0.8, 1024), STRATEGY
        turns = lambda problems: [(10 * r + s, p, f"s{s}", message(problems[p])) for p, s in team.todo(Path(results), model, key, r)]
    ref = f"fyp-llamacpp/{team.MODELS[model]}"
    config, workspace, usual = SET_UP[role]
    port = port or usual
    runner.CONFIG, runner.LOCAL_WORKSPACE = runner.HERE / config, runner.HERE / workspace
    runner.STRATEGY, runner.MODEL, (runner.TEMPERATURE, runner.MAX_TOKENS) = {"skill": strategy}, team.MODELS[model], limits
    runner.settings = lambda seed: {"agents": {"defaults": {"model": {"primary": ref}, "models": {ref: {"params": {"temperature": limits[0], "maxTokens": limits[1], "extra_body": {"seed": seed, "cache_prompt": True}}}}}},
                                    "models": {"providers": {"fyp-llamacpp": {"baseUrl": f"http://127.0.0.1:{port}/v1"}}}}
    runner.server_up.__defaults__ = (f"http://127.0.0.1:{port}/health",)
    runner.turns = lambda mode, rows, problems, seeds, limit=None: turns(problems)[:limit]
    return role, ["skill", "--corpus", team.SETS[key]["corpus"], "--run-id", run, "--results", results, "--seeds", *map(str, seeds)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--results", default="results")
    ap.add_argument("--port", type=int, help="8080 (the model server) for a writer, 8081 (the adapter) for a checker")
    ap.add_argument("--limit", type=int, help="first N turns only (smoke tests)")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--timeout", type=int, default=600)
    a = ap.parse_args()
    role, args = prepare(a.run, a.results, a.port)
    sys.argv = [sys.argv[0], *args, "--jobs", str(a.jobs), "--timeout", str(a.timeout), *(["--limit", str(a.limit)] if a.limit else [])]
    runner.main()
    if role == "writer":  # the runner's notes, under names that fit a writer
        folder = Path(a.results) / a.run
        meta = json.loads((folder / "verify_meta.json").read_text())
        (folder / "writer_meta.json").write_text(json.dumps({"run_id": a.run, "problems_of": meta["corpus_run"], "model": runner.MODEL, **{k: v for k, v in meta["strategies"][STRATEGY].items() if k in ("temperature", "max_tokens", "openclaw_config_sha256", "runtime")}}, indent=2))
        (folder / "verify_meta.json").unlink()


if __name__ == "__main__":
    main()
