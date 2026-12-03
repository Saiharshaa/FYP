#!/usr/bin/env bash
# Model stage of strategies (c) selftest and (d) diffref on the Mac corpus,
# problem-only artefacts (decision 2026-11-29): 7B first, then 1.5B; seeds 0-2.
# Resumable; keeps the Mac awake. Execution happens on CI (exec-verify.yml).
#   bash scripts/run_mac_exec_gen.sh
set -euo pipefail
cd "$(dirname "$0")/.."
export VERIFIER_CONFIG=configs/pilot_local.toml VERIFIER_BASE_URL=http://127.0.0.1:8080/v1
CORPUS=pilot-mac-q15b

run_model() {  # run_model 7b|1.5b <gen_run>
  if [ "$1" = 1.5b ]; then
    export FILE=qwen2.5-coder-1.5b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-1.5b-instruct-q4km
  else
    export FILE=qwen2.5-coder-7b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-7b-instruct-q4km
  fi
  export VERIFIER_MODEL=$ALIAS
  if ! curl -fs http://127.0.0.1:8080/v1/models 2>/dev/null | grep -q "\"$ALIAS\""; then
    bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true
    bash scripts/serve_mac.sh start
  fi
  for s in ${STRATS:-selftest diffref}; do
    echo "[$(date '+%H:%M:%S')] $2 $s"
    .venv/bin/python -m verifier.harness.exec_verify generate --corpus "$CORPUS" --run-id "$2" --strategy "$s" --seeds 0 1 2
  done
}
export -f run_model
export CORPUS STRATS
exec caffeinate -i bash -c 'run_model 7b gen-pilot-mac-x7b && run_model 1.5b gen-pilot-mac-q15b && bash scripts/serve_mac.sh stop && echo "[$(date +%H:%M:%S)] all done"'
