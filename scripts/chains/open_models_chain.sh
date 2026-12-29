#!/usr/bin/env bash
# The two missing pairs of open verifier and older benchmark (pre-registered 2026-12-28: X3, X4, M3, M4), seed 0.
# DeepSeek on the 276 unused MBPP+ problems (about 3 h), then the 14B on the 123 held-out HumanEval+ problems (about 3 h).
# Saved answers are skipped, so it can be restarted. Model-written code runs in CI only.
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python
export VERIFIER_BASE_URL=http://127.0.0.1:8080/v1
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
. scripts/chains/lib_push.sh

serve() {  # serve FILE ALIAS
  export FILE=$1 ALIAS=$2 VERIFIER_MODEL=$2
  if ! curl -fs http://127.0.0.1:8080/v1/models 2>/dev/null | grep -q "\"$ALIAS\""; then
    bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true; sleep 2
    bash scripts/serve_mac.sh start
  fi
}
read_code() {  # read_code CORPUS VERIFY_RUN PROMPT
  say "$2: $3, seed 0"; $PY -m verifier.harness.verify --corpus "$1" --run-id "$2" --strategy "$3" --seeds 0
}
references() {  # references CORPUS GEN_RUN: write them here, start their execution in CI
  say "$2: references, seed 0"; $PY -m verifier.harness.exec_verify generate --corpus "$1" --run-id "$2" --strategy diffref-v2 --seeds 0
  if [ ! -s "results/$2/exec_records.jsonl" ] && ! git ls-remote --exit-code origin "refs/heads/exec/$2" >/dev/null; then
    echo "--strategies diffref-v2" > "results/$2/exec_args.txt"; echo "$VERIFIER_CONFIG" > "results/$2/verifier_config.txt"
    push_files "exec/$2" "Data: $2 references" "results/$2/log.jsonl" "results/$2/verify_meta.json" "results/$2/exec_args.txt" "results/$2/verifier_config.txt" "results/$1/corpus.jsonl"
  fi
}
merge() {  # merge GEN_RUN VERIFY_RUN: fetch the executed references from CI
  if [ ! -s "results/$1/exec_records.jsonl" ]; then
    id=$(ci_wait "exec/$1"); say "CI run $id finished"
    tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$1" -D "$tmp"
    cp "$tmp"/exec_records.jsonl "$tmp"/artefact_checks.jsonl "results/$1/"
  fi
  $PY -m verifier.harness.exec_verify merge --run-id "$1" --into "$2"
}
stop_rule() {  # the rule of 2026-12-05: more than 20% of the reading answers without a verdict
  $PY - "$@" <<'EOF'
import sys
from verifier.harness.runlog import RunLog
from verifier.strategies import parse_verdict
recs = [r for run in sys.argv[1:] for r in RunLog(run, "results").records() if r.strategy in ("direct", "direct-swapped")]
nv = sum(parse_verdict(r.response) is None for r in recs) / len(recs)
print(f"{len(recs)} reading answers, {nv:.1%} without a verdict")
if nv > 0.20:
    sys.exit("STOP RULE: more than 20% without a verdict")
EOF
}

SETS="mbpp150-unseen:mbpp_unseen mbpp126-rest:mbpp_rest"
plain=$(cat results/verify-mbpp150-unseen-xds/log.jsonl results/verify-mbpp126-rest-xds/log.jsonl 2>/dev/null | grep -c '"strategy": "direct",' || true)  # the last part of the block below
if [ "$plain" -lt 2760 ] || [ ! -s results/gen-mbpp126-rest-xds/exec_records.jsonl ] || [ ! -s results/gen-mbpp150-unseen-xds/exec_records.jsonl ]; then
  serve DeepSeek-Coder-V2-Lite-Instruct-Q4_K_M.gguf deepseek-coder-v2-lite-instruct-q4km
  bash scripts/serve_mac.sh smoke || { say "SMOKE TEST FAILED (stop rule)"; exit 1; }
  for x in $SETS; do n=${x%%:*}; export VERIFIER_CONFIG=configs/${x#*:}.toml; read_code "$n-q15b" "verify-$n-xds" direct-swapped; done
  stop_rule verify-mbpp150-unseen-xds verify-mbpp126-rest-xds
  for x in $SETS; do n=${x%%:*}; export VERIFIER_CONFIG=configs/${x#*:}.toml; references "$n-q15b" "gen-$n-xds"; done
  for x in $SETS; do n=${x%%:*}; export VERIFIER_CONFIG=configs/${x#*:}.toml; read_code "$n-q15b" "verify-$n-xds" direct; done
fi
export VERIFIER_CONFIG=configs/heldout_local.toml
if [ ! -s results/gen-heldout-mac-x14b/exec_records.jsonl ]; then
  serve qwen2.5-coder-14b-instruct-q4_k_m.gguf qwen2.5-coder-14b-instruct-q4km
  read_code heldout-mac-q15b verify-heldout-mac-x14b direct-swapped
  references heldout-mac-q15b gen-heldout-mac-x14b
fi
bash scripts/serve_mac.sh stop || true
for x in $SETS; do n=${x%%:*}; export VERIFIER_CONFIG=configs/${x#*:}.toml; merge "gen-$n-xds" "verify-$n-xds"; done
export VERIFIER_CONFIG=configs/heldout_local.toml; merge gen-heldout-mac-x14b verify-heldout-mac-x14b
$PY -m verifier.analysis.open_models --out reports/open-models
say "OPEN MODELS ALL DONE"
