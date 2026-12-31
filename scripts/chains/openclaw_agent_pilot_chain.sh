#!/usr/bin/env bash
# Pilot check before the third set-up for the 7B in OpenClaw (exploratory, notebook 2026-12-30): are the references right more often, not only longer?
# 40 pilot problems, seeds 0-2: the verifier agent of its own, end to end in OpenClaw (openclaw/run_agent.py), and two requests of openclaw/packaging_probe.py:
# H, the loaded skill with a sentence that asks for plain steps, and A, the loaded skill as it is. Saved replies are skipped. Model-written code runs in CI only.
# Four requests at once since 23:50 on 30 December: K, H and the first 25 replies of A were made one at a time.
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python
export PYTHONPATH=src VERIFIER_CONFIG=configs/pilot_local.toml CTX=32768 SLOTS=4 FILE=qwen2.5-coder-7b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-7b-instruct-q4km
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
. scripts/chains/lib_push.sh
C=pilot-mac-q15b
count() { grep -c "\"strategy\": \"$2\"" "results/$1/log.jsonl" 2>/dev/null || true; }
push() {  # run, strategy
  git ls-remote --exit-code origin "refs/heads/exec-ocskill/$1" >/dev/null && return
  echo "--strategies $2" > "results/$1/exec_args.txt"; echo "$VERIFIER_CONFIG" > "results/$1/verifier_config.txt"
  push_files "exec-ocskill/$1" "Data: $1 references" "results/$1/log.jsonl" "results/$1/verify_meta.json" "results/$1/exec_args.txt" "results/$1/verifier_config.txt" "results/$C/corpus.jsonl"
}
AGENT=gen-pilot-mac-x7b-openclaw-agent; STEPS=gen-pilot-mac-x7b-openclaw-steps; LOADED=gen-pilot-mac-x7b-openclaw-loaded
if [ "$(count $AGENT diffref-openclaw-agent)" != 120 ] || [ "$(count $STEPS diffref-openclaw-skill)" != 120 ] || [ "$(count $LOADED diffref-openclaw-skill)" != 120 ]; then
  curl -fs http://127.0.0.1:8080/health >/dev/null 2>&1 || bash scripts/serve_mac.sh start
  say "the agent of its own"; $PY openclaw/run_agent.py skill --corpus "$C" --run-id "$AGENT" --seeds 0 1 2 --jobs $SLOTS; push "$AGENT" diffref-openclaw-agent
  say "H, the loaded skill that asks for plain steps"; $PY openclaw/packaging_probe.py H --seeds 0 1 2 --full "$STEPS" --jobs $SLOTS; push "$STEPS" diffref-openclaw-skill
  say "A, the loaded skill as it is"; $PY openclaw/packaging_probe.py A --seeds 0 1 2 --full "$LOADED" --jobs $SLOTS; push "$LOADED" diffref-openclaw-skill
fi
push "$AGENT" diffref-openclaw-agent; push "$STEPS" diffref-openclaw-skill; push "$LOADED" diffref-openclaw-skill
say "OPENCLAW AGENT PILOT DONE"
