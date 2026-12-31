"""The verifier as an OpenClaw agent of its own: no tools, its instructions in AGENTS.md (workspace-agent), one problem per message.

The third set-up for the 7B. As a skill, the instructions reach the model through a tool call that the 7B seldom writes by itself, and after it the 7B
writes shorter and worse references (packaging_probe.py). OpenClaw puts the AGENTS.md of an agent's workspace into every request, so here nothing has to
be loaded, tool_adapter.py is not needed, and the agent cannot do anything but answer. The instructions are the skill's, word for word.
Everything else is run_local_skill.py: the same turns, log and handling of errors.

    CTX=16384 scripts/serve_mac.sh start
    .venv/bin/python openclaw/run_agent.py skill --corpus heldout-mac-q15b --run-id gen-heldout-mac-x7b-openclaw-agent --seeds 6 7 8
"""
import run_local_skill as runner

COMMAND = "/diffref-oracle "
runner.CONFIG = runner.HERE / "openclaw.json5"  # the text-only agent of the first pilot: every tool denied, the model server asked directly
runner.LOCAL_WORKSPACE = runner.HERE / "workspace-agent"
runner.STRATEGY = {"skill": "diffref-openclaw-agent"}
runner.NAMED_SKILL = ""
runner.server_up.__defaults__ = ("http://127.0.0.1:8080/health",)
with_command = runner.skill_message
runner.skill_message = lambda problem: with_command(problem).removeprefix(COMMAND)  # the function name and the specification

if __name__ == "__main__":
    runner.main()
