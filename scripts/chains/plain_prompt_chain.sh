#!/usr/bin/env bash
# Reading with CORRECT listed first for the 7B and the 14B where it was missing (pre-registered 2026-12-29: X5, X6, X7), seed 0.
# The 7B and the 14B on the 276 unused MBPP+ problems, the 14B on the 123 held-out HumanEval+ problems: about 3.7 h. Saved answers are skipped.
# Reading only: no code is executed. X7 also needs the 14B's held-out references from open_models_chain.sh.
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python
export VERIFIER_BASE_URL=http://127.0.0.1:8080/v1
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
TODO=(  # model file, alias, short name, corpus, configuration, answers
  "qwen2.5-coder-7b-instruct-q4_k_m.gguf qwen2.5-coder-7b-instruct-q4km x7b mbpp150-unseen mbpp_unseen 1500"
  "qwen2.5-coder-7b-instruct-q4_k_m.gguf qwen2.5-coder-7b-instruct-q4km x7b mbpp126-rest mbpp_rest 1260"
  "qwen2.5-coder-14b-instruct-q4_k_m.gguf qwen2.5-coder-14b-instruct-q4km x14b heldout-mac heldout_local 1230"
  "qwen2.5-coder-14b-instruct-q4_k_m.gguf qwen2.5-coder-14b-instruct-q4km x14b mbpp150-unseen mbpp_unseen 1500"
  "qwen2.5-coder-14b-instruct-q4_k_m.gguf qwen2.5-coder-14b-instruct-q4km x14b mbpp126-rest mbpp_rest 1260"
)
for line in "${TODO[@]}"; do
  read -r FILE ALIAS short corpus config n <<<"$line"
  run="verify-$corpus-$short"
  have=$(grep -c '"strategy": "direct",' "results/$run/log.jsonl" 2>/dev/null || true)
  if [ "${have:-0}" -ge "$n" ]; then echo "$run: $have answers saved, nothing to do"; continue; fi
  export FILE ALIAS VERIFIER_MODEL=$ALIAS VERIFIER_CONFIG=configs/$config.toml
  if ! curl -fs http://127.0.0.1:8080/v1/models 2>/dev/null | grep -q "\"$ALIAS\""; then
    bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true; sleep 2
    bash scripts/serve_mac.sh start
  fi
  say "$run: direct, seed 0"
  $PY -m verifier.harness.verify --corpus "$corpus-q15b" --run-id "$run" --strategy direct --seeds 0
done
bash scripts/serve_mac.sh stop || true
$PY -m verifier.analysis.open_models --out reports/open-models
say "PLAIN PROMPT ALL DONE"
