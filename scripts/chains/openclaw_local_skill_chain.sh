#!/usr/bin/env bash
# The OpenClaw skill with the model that gains from a reference (O3 and O4 in the notebook): the local 7B loads diffref-oracle through
# openclaw/tool_adapter.py. Held-out problems: the skill with seeds 0-2, and the same agent asked for a verdict without the skill, seed 0.
# Saved turns are skipped, so it can be started again at any time. Model-written code runs in CI only.
# The turns with the skill were made with one request at a time (CTX=16384, two turns side by side, 300 s); those without it with several at once (slots_chain.sh).
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python
export VERIFIER_CONFIG=configs/heldout_local.toml FILE=qwen2.5-coder-7b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-7b-instruct-q4km
SLOTS=$(cat results/slots/x7b 2>/dev/null || echo 4); export SLOTS CTX=$((SLOTS * 8192))  # slots_chain.sh
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
. scripts/chains/lib_push.sh
. scripts/chains/lib_sleep.sh
C=heldout-mac-q15b; G=gen-heldout-mac-x7b-openclaw-skill; V=verify-heldout-mac-x7b-openclaw
turns() { if [ -s "results/$1/log.jsonl" ]; then grep -c "\"strategy\": \"$2\"" "results/$1/log.jsonl" || true; else echo 0; fi; }
mkdir -p "results/$G"
lost "$V" >/dev/null
if [ "$(turns "$G" diffref-openclaw-skill)" -lt 369 ] || [ "$(turns "$V" direct-openclaw)" -lt 1230 ]; then
  bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true; sleep 2
  bash scripts/serve_mac.sh start
  $PY openclaw/tool_adapter.py --log "results/$G/adapter.jsonl" & ADAPTER=$!
  trap 'kill $ADAPTER 2>/dev/null || true' EXIT
  sleep 2
  say "the skill, seeds 0-2"; $PY openclaw/run_local_skill.py skill --corpus "$C" --run-id "$G" --seeds 0 1 2
fi
if [ ! -s "results/$G/exec_records.jsonl" ] && ! git ls-remote --exit-code origin "refs/heads/exec-ocskill/$G" >/dev/null; then
  echo "--strategies diffref-openclaw-skill" > "results/$G/exec_args.txt"; echo "$VERIFIER_CONFIG" > "results/$G/verifier_config.txt"
  push_files "exec-ocskill/$G" "Data: $G references" "results/$G/log.jsonl" "results/$G/verify_meta.json" "results/$G/exec_args.txt" "results/$G/verifier_config.txt" "results/$C/corpus.jsonl"
fi
if [ "$(turns "$V" direct-openclaw)" -lt 1230 ]; then
  say "the same agent without the skill, seed 0"; ask "$V" $PY openclaw/run_local_skill.py reading --corpus "$C" --run-id "$V" --seeds 0 --jobs $SLOTS --timeout 1200
fi
bash scripts/serve_mac.sh stop || true
if [ ! -s "results/$G/exec_records.jsonl" ]; then
  id=$(ci_wait "exec-ocskill/$G"); say "CI run $id finished"
  tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$G" -D "$tmp"
  cp "$tmp"/exec_records.jsonl "$tmp"/artefact_checks.jsonl "results/$G/"
fi
$PY -m verifier.harness.exec_verify merge --run-id "$G" --into "$V"
say "OPENCLAW LOCAL SKILL ALL DONE"
bash scripts/chains/openclaw_agent_chain.sh  # O11 and O12 use the turns without the skill from above, so this run follows directly
