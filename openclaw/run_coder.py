"""The coder of the two-agent runs, as an OpenClaw agent of its own: no tools, its instructions in AGENTS.md (workspace-coder), one problem per message.

It gets the same message as the verifier agent (run_agent.py). The name of the run says which team, problems and round it is; verifier.harness.team knows
for which problems the coder is asked again. Temperature 0.8 and the limit of 1,024 tokens are those of the corpora. An answer is never run here.

    CTX=16384 FILE=qwen2.5-coder-1.5b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-1.5b-instruct-q4km scripts/serve_mac.sh start
    .venv/bin/python openclaw/run_coder.py skill --corpus heldout-mac-q15b --run-id team-a-he-r0
"""
import json
import os
import sys
from pathlib import Path

import run_local_skill as runner
from verifier.corpus.build import STRATEGY
from verifier.harness import team

COMMAND = "/diffref-oracle "
PORT = os.environ.get("PORT", "8080")


def message(problem: dict) -> str:
    """The function name and the specification, as the verifier agent gets them."""
    return runner.skill_message(problem).removeprefix(COMMAND)


def prepare(run_id: str, results: str = "results") -> None:
    """Sets the shared runner up for one round of one team."""
    who, key, r = team.parts(run_id)
    model = team.CODERS[who]
    ref = f"fyp-llamacpp/{model}"
    runner.CONFIG, runner.LOCAL_WORKSPACE = runner.HERE / "openclaw-coder.json5", runner.HERE / "workspace-coder"
    runner.STRATEGY, runner.MODEL, runner.TEMPERATURE, runner.MAX_TOKENS = {"skill": STRATEGY}, model, 0.8, 1024
    runner.settings = lambda seed: {"agents": {"defaults": {"model": {"primary": ref}, "models": {ref: {"params": {"temperature": runner.TEMPERATURE, "maxTokens": runner.MAX_TOKENS, "extra_body": {"seed": seed, "cache_prompt": True}}}}}},
                                    "models": {"providers": {"fyp-llamacpp": {"baseUrl": f"http://127.0.0.1:{PORT}/v1"}}}}
    runner.server_up.__defaults__ = (f"http://127.0.0.1:{PORT}/health",)
    runner.turns = lambda mode, rows, problems, seeds, limit=None: [(10 * r + s, p, f"s{s}", message(problems[p])) for p, s in team.todo(Path(results), who, key, r)][:limit]


if __name__ == "__main__":
    run = sys.argv[sys.argv.index("--run-id") + 1]
    prepare(run, sys.argv[sys.argv.index("--results") + 1] if "--results" in sys.argv else "results")
    runner.main()
    folder = Path(sys.argv[sys.argv.index("--results") + 1] if "--results" in sys.argv else "results") / run
    meta = json.loads((folder / "verify_meta.json").read_text())  # the runner's notes, under names that fit a coder
    (folder / "coder_meta.json").write_text(json.dumps({"run_id": run, "problems_of": meta["corpus_run"], "coder_model": runner.MODEL, **{k: v for k, v in meta["strategies"][STRATEGY].items() if k in ("temperature", "max_tokens", "openclaw_config_sha256", "runtime")}}, indent=2))
    (folder / "verify_meta.json").unlink()
