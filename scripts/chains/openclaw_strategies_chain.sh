#!/usr/bin/env bash
# The harness's strategies in OpenClaw with the 7B (exploratory; the first objective of the approved plan, notebook 2026-12-31): 40 pilot problems with 400
# candidates, the same as in the harness's saved run. Reading and reasoning with one seed, self-written tests with three. Two more readings, from which voting is counted, are a step of their own.
# The references are those of openclaw_agent_pilot_chain.sh. Saved turns are skipped. Model-written code runs in CI only.
#   openclaw_strategies_chain.sh skill [fetch]    each strategy loaded as a skill (openclaw/given_call.py)
#   openclaw_strategies_chain.sh agent [fetch]    each strategy as an agent of its own, without tools
#   openclaw_strategies_chain.sh skill|agent votes    the two more readings
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python; WAY=$1; WHAT=${2:-}
export PYTHONPATH=src VERIFIER_CONFIG=configs/pilot_local.toml FILE=qwen2.5-coder-7b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-7b-instruct-q4km
SLOTS=$(cat results/slots/x7b 2>/dev/null || echo 4); export SLOTS CTX=$((SLOTS * 8192))  # slots_chain.sh
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
. scripts/chains/lib_push.sh
. scripts/chains/lib_sleep.sh
C=pilot-mac-q15b; V=verify-pilot-mac-x7b-openclaw-$WAY; G=gen-pilot-mac-x7b-openclaw-$WAY-tests; T=selftest-openclaw-$WAY
count() { grep -c "\"strategy\": \"$2\"" "results/$1/log.jsonl" 2>/dev/null || true; }
turns() { local s=$1 run=$2; shift 2; ask "$run" $PY openclaw/run_strategies.py "$s" --as "$WAY" --corpus "$C" --run-id "$run" --jobs $SLOTS --timeout 1200 --seeds "$@"; }
READINGS=400; [ "$WHAT" = votes ] && READINGS=1200
if [ "$(count "$V" "direct-swapped-openclaw-$WAY")" -lt $READINGS ] || [ "$(count "$V" "reason-openclaw-$WAY")" != 400 ] || [ "$(count "$G" "$T")" != 120 ]; then
  bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true; sleep 2
  bash scripts/serve_mac.sh start
  trap 'bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true' EXIT
  mkdir -p "results/$V" "results/$G"
  if [ "$WAY" = skill ]; then
    $PY openclaw/given_call.py --log "results/$V/adapter.jsonl" & ADAPTER=$!
    trap 'kill $ADAPTER 2>/dev/null || true; bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true' EXIT
    sleep 2
  fi
  say "self-written tests"; turns selftest "$G" 0 1 2
  say "reading"; turns reading "$V" 0
  say "reasoning"; turns reasoning "$V" 0
  if [ "$WHAT" = votes ]; then say "two more readings"; turns reading "$V" 1 2; fi
fi
if [ ! -s "results/$G/exec_records.jsonl" ] && ! git ls-remote --exit-code origin "refs/heads/exec-ocskill/$G" >/dev/null; then
  echo "--strategies $T" > "results/$G/exec_args.txt"; echo "$VERIFIER_CONFIG" > "results/$G/verifier_config.txt"
  push_files "exec-ocskill/$G" "Data: $G tests" "results/$G/log.jsonl" "results/$G/verify_meta.json" "results/$G/exec_args.txt" "results/$G/verifier_config.txt" "results/$C/corpus.jsonl"
fi
if [ "$WHAT" = fetch ]; then
  if [ ! -s "results/$G/exec_records.jsonl" ]; then
    id=$(ci_wait "exec-ocskill/$G"); say "CI run $id finished"
    tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$G" -D "$tmp"
    cp "$tmp"/exec_records.jsonl "$tmp"/artefact_checks.jsonl "results/$G/"
  fi
  $PY -m verifier.harness.exec_verify merge --run-id "$G" --into "$V"
fi
say "OPENCLAW STRATEGIES DONE ($WAY)"
