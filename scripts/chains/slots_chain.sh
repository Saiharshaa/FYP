#!/usr/bin/env bash
# Measures how many requests at once pay on this Mac (scripts/slots.py), for the OpenClaw runs of both models, and keeps the two numbers in results/slots/.
# The chains read them; without them they use four for the 7B and one for DeepSeek. On 31 December: eight for the 7B, one for DeepSeek (no memory for two). About two minutes. Nothing else may use the GPU meanwhile.
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
mkdir -p results/slots
one() {  # one NAME FILE ALIAS CONTEXT-PER-SLOT SLOTS TOKENS WIDTH ...
  local name=$1 file=$2 alias=$3 ctx=$4 slots=$5 tokens=$6; shift 6
  [ -s "results/slots/$name" ] && return 0
  bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true; sleep 2
  FILE=$file ALIAS=$alias CTX=$((ctx * slots)) SLOTS=$slots bash scripts/serve_mac.sh start
  .venv/bin/python scripts/slots.py "$alias" "$tokens" "$@" 2> "results/slots/$name.txt" > "results/slots/$name.new"; cat "results/slots/$name.txt"
  grep -qx '[0-9][0-9]*' "results/slots/$name.new"  # one number and nothing else, because the chains count with it
  mv "results/slots/$name.new" "results/slots/$name"; echo "$name: $(cat "results/slots/$name") at once"
}
trap 'bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true' EXIT
one x7b qwen2.5-coder-7b-instruct-q4_k_m.gguf qwen2.5-coder-7b-instruct-q4km 8192 8 90 4 6 8
if ~/mem-watch/memwatch.sh room 15 | grep -q YES; then one xds DeepSeek-Coder-V2-Lite-Instruct-Q4_K_M.gguf deepseek-coder-v2-lite-instruct-q4km 7168 2 150 1 2; else echo "no room for two slots of DeepSeek"; fi
