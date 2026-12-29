#!/usr/bin/env bash
# How strongly the open verifiers lean towards CORRECT (plan of 2026-12-29 in the notebook, exploratory): the probabilities of the two verdicts
# for every candidate, in both orders of the answers. About 85 minutes for the 7B, 45 for DeepSeek and 2.5 hours for the 14B.
# Model calls only, no code is executed. Saved answers are skipped, so it can be started again at any time.
#   scripts/chains/verdict_odds_chain.sh x7b xds     # or x14b; without arguments all three
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python
export VERIFIER_BASE_URL=http://127.0.0.1:8080/v1
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
SETS=(  # corpus, configuration, answers
  "pilot-mac pilot_local 800"
  "heldout-mac heldout_local 2460"
  "mbpp100-mac mbpp_local 2000"
  "mbpp150-unseen mbpp_unseen 3000"
  "mbpp126-rest mbpp_rest 2520"
)
for x in ${*:-x7b xds x14b}; do
  case $x in
    x7b) FILE=qwen2.5-coder-7b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-7b-instruct-q4km ;;
    x14b) FILE=qwen2.5-coder-14b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-14b-instruct-q4km ;;
    xds) FILE=DeepSeek-Coder-V2-Lite-Instruct-Q4_K_M.gguf ALIAS=deepseek-coder-v2-lite-instruct-q4km ;;
    *) echo "unknown verifier: $x" >&2; exit 2 ;;
  esac
  export FILE ALIAS VERIFIER_MODEL=$ALIAS
  for line in "${SETS[@]}"; do
    read -r corpus config n <<<"$line"
    run="odds-$corpus-$x"
    have=$(grep -c '"strategy"' "results/$run/odds.jsonl" 2>/dev/null || true)
    if [ "${have:-0}" -ge "$n" ]; then echo "$run: $have saved, nothing to do"; continue; fi
    export VERIFIER_CONFIG=configs/$config.toml
    if ! curl -fs http://127.0.0.1:8080/v1/models 2>/dev/null | grep -q "\"$ALIAS\""; then
      bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true; sleep 2
      bash scripts/serve_mac.sh start
    fi
    say "$run"
    $PY -m verifier.harness.verdict_odds --corpus "$corpus-q15b" --run-id "$run"
  done
done
bash scripts/serve_mac.sh stop || true
$PY -m verifier.analysis.best_cutoff --out reports/best-cutoff
say "VERDICT ODDS ALL DONE"
