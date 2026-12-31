#!/usr/bin/env bash
# Can the open models recite the problem statements? (plan of 2026-12-30 in the notebook, exploratory). Up to 1,347 short continuations per model,
# about 20 minutes for the 7B. Model calls only, no code is executed. Saved answers are skipped, so it can be started again at any time.
#   scripts/chains/recite_chain.sh x7b          # or x14b, xds
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python
export VERIFIER_BASE_URL=http://127.0.0.1:8080/v1 VERIFIER_CONFIG=configs/heldout_local.toml
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
for x in "$@"; do
  case $x in
    x7b) FILE=qwen2.5-coder-7b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-7b-instruct-q4km ;;
    x14b) FILE=qwen2.5-coder-14b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-14b-instruct-q4km ;;
    xds) FILE=DeepSeek-Coder-V2-Lite-Instruct-Q4_K_M.gguf ALIAS=deepseek-coder-v2-lite-instruct-q4km ;;
    *) echo "unknown model: $x" >&2; exit 2 ;;
  esac
  have=$(grep -c '"benchmark"' "results/recite-$x/recite.jsonl" 2>/dev/null || true)
  if [ "${have:-0}" -ge 449 ]; then echo "recite-$x: $have saved, nothing to do"; continue; fi
  export FILE ALIAS VERIFIER_MODEL=$ALIAS
  if ! curl -fs http://127.0.0.1:8080/v1/models 2>/dev/null | grep -q "\"$ALIAS\""; then
    bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true; sleep 2
    bash scripts/serve_mac.sh start
  fi
  say "recite-$x"
  $PY -m verifier.harness.recite --run-id "recite-$x"
done
bash scripts/serve_mac.sh stop || true
say "RECITE ALL DONE"
