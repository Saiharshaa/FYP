#!/usr/bin/env bash
# Reasoning with INCORRECT listed first, 7B, 123 held-out problems, seed 0 (plan of 2026-12-30 in the notebook, exploratory): 1,230 answers. One at a time they would
# take about 7.5 h, so since 2026-12-31 the server answers four at once (about 2.5 h): a repeat is then not always the same word for word.
# Model calls only, no code is executed. Saved answers are skipped, so it can be started again at any time.
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
export VERIFIER_BASE_URL=http://127.0.0.1:8080/v1 VERIFIER_CONFIG=configs/heldout_local.toml
export FILE=qwen2.5-coder-7b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-7b-instruct-q4km
export VERIFIER_MODEL=$ALIAS CTX=16384 SLOTS=4
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
run=verify-heldout-mac-x7b-reason
have=$(grep -c '"strategy": "reason-swapped"' "results/$run/log.jsonl" 2>/dev/null || true)
if [ "${have:-0}" -lt 1230 ]; then
  bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true; sleep 2
  bash scripts/serve_mac.sh start
  say "$run"
  .venv/bin/python -m verifier.harness.verify --corpus heldout-mac-q15b --run-id "$run" --strategy reason-swapped --seeds 0 --jobs $SLOTS
  bash scripts/serve_mac.sh stop || true
fi
say "REASON SWAPPED ALL DONE"
