#!/usr/bin/env bash
# Third version of the OpenClaw skill with the 7B (O7 and O8 in the notebook, 2026-12-31): one more sentence in the skill asks for plain steps
# (openclaw/run_steps.py), and the skill is loaded as in the second version. Held-out problems, new seeds 6-8. The agent without the skill is the one of
# openclaw_local_skill_chain.sh. It does not start before O7 is in the register's code.
# Saved turns are skipped, so it can be started again at any time. Model-written code runs in CI only.
#   scripts/chains/openclaw_steps_chain.sh          the turns, then the push to the sandbox
#   scripts/chains/openclaw_steps_chain.sh fetch    the same, then wait for the sandbox and merge the verdicts
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python
export VERIFIER_CONFIG=configs/heldout_local.toml FILE=qwen2.5-coder-7b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-7b-instruct-q4km
SLOTS=$(cat results/slots/x7b 2>/dev/null || echo 4); export SLOTS CTX=$((SLOTS * 8192))  # slots_chain.sh
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
. scripts/chains/lib_push.sh
. scripts/chains/lib_sleep.sh
S=diffref-openclaw-skill; C=heldout-mac-q15b; G=gen-heldout-mac-x7b-openclaw-steps; V=verify-heldout-mac-x7b-openclaw3
grep -q '"O7"' src/verifier/analysis/multiplicity.py || { say "O7 is not registered yet, so this run does not start"; exit 1; }
git ls-remote --exit-code origin "refs/heads/exec-ocskill/$G" >/dev/null || lost "$G" >/dev/null  # before the push only
have=$(grep -c "\"strategy\": \"$S\"" "results/$G/log.jsonl" 2>/dev/null || true)
mkdir -p "results/$G" "results/$V"
if [ "${have:-0}" -lt 369 ]; then
  bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true; sleep 2
  bash scripts/serve_mac.sh start
  $PY openclaw/likeliest_call.py --log "results/$G/adapter.jsonl" & ADAPTER=$!
  trap 'kill $ADAPTER 2>/dev/null || true; bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true' EXIT
  sleep 2
  shasum -a 256 openclaw/run_steps.py openclaw/likeliest_call.py openclaw/openclaw-local-skill.json5 openclaw/workspace-steps/AGENTS.md openclaw/workspace-steps/skills/diffref-oracle/SKILL.md > "results/$G/adapter_version.txt"
  say "the skill, third version, seeds 6-8"; ask "$G" $PY openclaw/run_steps.py skill --corpus "$C" --run-id "$G" --seeds 6 7 8 --jobs $SLOTS --timeout 1200
fi
if [ ! -s "results/$G/exec_records.jsonl" ] && ! git ls-remote --exit-code origin "refs/heads/exec-ocskill/$G" >/dev/null; then
  echo "--strategies $S" > "results/$G/exec_args.txt"; echo "$VERIFIER_CONFIG" > "results/$G/verifier_config.txt"
  push_files "exec-ocskill/$G" "Data: $G references" "results/$G/log.jsonl" "results/$G/verify_meta.json" "results/$G/exec_args.txt" "results/$G/verifier_config.txt" "results/$C/corpus.jsonl"
fi
if [ "${1:-}" = fetch ]; then
  if [ ! -s "results/$G/exec_records.jsonl" ]; then
    id=$(ci_wait "exec-ocskill/$G"); say "CI run $id finished"
    tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$G" -D "$tmp"
    cp "$tmp"/exec_records.jsonl "$tmp"/artefact_checks.jsonl "results/$G/"
  fi
  [ -s "results/$V/verify_meta.json" ] || $PY -c 'import json, sys; m = json.load(open(sys.argv[1])); json.dump({**m, "run_id": sys.argv[3], "strategies": {}}, open(sys.argv[2], "w"), indent=2)' "results/$G/verify_meta.json" "results/$V/verify_meta.json" "$V"
  $PY -m verifier.harness.exec_verify merge --run-id "$G" --into "$V"
fi
say "OPENCLAW SKILL V3 ALL DONE"
