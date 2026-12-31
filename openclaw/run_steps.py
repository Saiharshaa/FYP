"""The skill's third version for the 7B: one more sentence in SKILL.md asks for plain steps (workspace-steps).

After the skill was loaded, the 7B often wrote its reference as a single expression, and such references were right less often. On the pilot problems this
sentence raised the share of turns with a right reference from 62% to 73% (reports/openclaw-skill/reference_style.md), and by the rule written before that
result it became the third version (O7 and O8 in the notebook, 2026-12-31). The call that loads the skill is the model's likeliest one, as in the second
version (likeliest_call.py). Everything else is run_local_skill.py: the same configuration, turns, log and handling of errors.

    CTX=16384 scripts/serve_mac.sh start; .venv/bin/python openclaw/likeliest_call.py --log results/<run>/adapter.jsonl &
    .venv/bin/python openclaw/run_steps.py skill --corpus heldout-mac-q15b --run-id gen-heldout-mac-x7b-openclaw-steps --seeds 6 7 8
"""
import run_local_skill as runner

runner.LOCAL_WORKSPACE = runner.HERE / "workspace-steps"

if __name__ == "__main__":
    runner.main()
