#!/usr/bin/env bash
# The turns of the pilot check (openclaw_agent_pilot_chain.sh) that were broken off when the Mac slept on 30 December, asked again. The first run stays
# as it is, with those turns counted as unusable. This one, "-awake", has the same other turns. Notebook 2026-12-30.
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python
export PYTHONPATH=src VERIFIER_CONFIG=configs/pilot_local.toml CTX=32768 SLOTS=4 FILE=qwen2.5-coder-7b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-7b-instruct-q4km
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
. scripts/chains/lib_push.sh
. scripts/chains/lib_sleep.sh
C=pilot-mac-q15b; S=diffref-openclaw-agent; A=gen-pilot-mac-x7b-openclaw-agent; N=$A-awake
if ! git ls-remote --exit-code origin "refs/heads/exec-ocskill/$N" >/dev/null; then
  [ -s "results/$N/log.jsonl" ] || say "$($PY openclaw/lost_turns.py "$A" --into "$N") turns to ask again"
  curl -fs http://127.0.0.1:8080/health >/dev/null 2>&1 || bash scripts/serve_mac.sh start
  ask "$N" $PY openclaw/run_agent.py skill --corpus "$C" --run-id "$N" --seeds 0 1 2 --jobs $SLOTS --timeout 600
  [ "$(grep -c "\"strategy\": \"$S\"" "results/$N/log.jsonl")" = 120 ]
  echo "--strategies $S" > "results/$N/exec_args.txt"; echo "$VERIFIER_CONFIG" > "results/$N/verifier_config.txt"
  push_files "exec-ocskill/$N" "Data: $N references" "results/$N/log.jsonl" "results/$N/verify_meta.json" "results/$N/exec_args.txt" "results/$N/verifier_config.txt" "results/$C/corpus.jsonl"
fi
say "OPENCLAW AGENT PILOT AGAIN DONE"
