# Verification strategies as NemoIR workflows

The FYP's verifier strategies expressed in [NemoIR](https://github.com/hkalexling/nemoir)
(the supervisor's group's agent-workflow compiler; MIT), the project plan's stretch goal.

- `workflows/*.nemo`: `direct_verdict` (one model stage, no capabilities) and
  `diffref_verdict` (the model writes a reference and inputs from the spec only; a
  deterministic `exec:` stage sends them to the sandbox; a deny policy limits
  `http.fetch` to the sandbox endpoint). `diffref_verdict_repair` adds a repair loop.
- Pinned toolchain: compiler v0.1.10 (`scripts/get_nemo.sh`, SHA256-checked) and
  `nemoir-runtime[trace]==0.11.1`, in a separate venv (`nemoir/.venv`) so the
  frozen experiment environment is untouched.
- Build: `nemoir/bin/nemo compile nemoir/workflows/direct_verdict.nemo --target python --output nemoir/build`
  then `uv pip install -p nemoir/.venv/bin/python -e nemoir/build`.
- Smoke test: `nemoir/.venv/bin/python nemoir/smoke_direct.py --n 3` (local llama.cpp; model calls only).

Note: the NemoIR runtime wraps each stage in its own system message and asks for JSON
matching the stage schema, so NemoIR runs are a separate condition ("NemoIR-wrapped"),
not a re-run of the harness prompts.
