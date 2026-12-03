#!/usr/bin/env bash
# Self- vs cross-verification on one Mac-generated corpus (decision 2026-11-29):
# the 1.5B generator verifies its own code, then Qwen2.5-Coder-7B verifies the
# same 400 candidates, with identical prompts, parser and sampling settings.
# Same strategy set as pilot phase 2: direct seed 0 (seeds 1-2 skipped),
# direct-swapped seed 0 (answer-order control), reason seeds 0-2 (vote).
# Order puts seed 0 of everything first so a full comparison exists early.
# Resumable (every stage resumes from its log); keeps the Mac awake:
#   bash scripts/run_mac_crossverify.sh
set -euo pipefail
cd "$(dirname "$0")/.."
CORPUS=pilot-mac-q15b
SELF=verify-pilot-mac-q15b
CROSS=verify-pilot-mac-x7b
test -s "results/$CORPUS/corpus.jsonl" || { echo "no labelled corpus: results/$CORPUS/corpus.jsonl" >&2; exit 1; }
export VERIFIER_CONFIG=configs/pilot_local.toml VERIFIER_BASE_URL=http://127.0.0.1:8080/v1
PY=.venv/bin/python
say() { echo "[$(date '+%H:%M:%S')] $*"; }

serve() {  # serve 1.5b|7b
  if [ "$1" = 1.5b ]; then
    export FILE=qwen2.5-coder-1.5b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-1.5b-instruct-q4km
  else
    export FILE=qwen2.5-coder-7b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-7b-instruct-q4km
  fi
  export VERIFIER_MODEL=$ALIAS
  # restart unless the right model is already being served
  if ! curl -fs http://127.0.0.1:8080/v1/models 2>/dev/null | grep -q "\"$ALIAS\""; then
    bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true
    bash scripts/serve_mac.sh start
  fi
}
verify() { local run=$1; shift; say "verify $run $*"; $PY -m verifier.harness.verify --corpus "$CORPUS" --run-id "$run" "$@"; }
report() { $PY -m verifier.analysis.report --run-id "$1" --out "reports/$2" >/dev/null; say "report: reports/$2/report.md"; }

run_all() {
  serve 1.5b
  verify "$SELF" --strategy direct --seeds 0
  verify "$SELF" --strategy direct-swapped --seeds 0
  verify "$SELF" --strategy reason --seeds 0
  report "$SELF" pilot-mac-q15b

  serve 7b
  verify "$CROSS" --strategy direct --seeds 0
  verify "$CROSS" --strategy direct-swapped --seeds 0
  verify "$CROSS" --strategy reason --seeds 0
  report "$CROSS" pilot-mac-x7b
  verify "$CROSS" --strategy reason --seeds 0 1 2
  report "$CROSS" pilot-mac-x7b

  serve 1.5b
  verify "$SELF" --strategy reason --seeds 0 1 2
  report "$SELF" pilot-mac-q15b
  say "all done"
}

# caffeinate -i: no idle sleep while this runs (lid closed still sleeps on battery)
export -f run_all serve verify report say
export CORPUS SELF CROSS PY
exec caffeinate -i bash -c run_all
