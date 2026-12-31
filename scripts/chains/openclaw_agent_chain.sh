#!/usr/bin/env bash
# Third set-up for the 7B in OpenClaw (O7 and O8 in the notebook, 2026-12-30): a verifier agent of its own, without tools, whose AGENTS.md holds the skill's
# instructions (openclaw/run_agent.py). Held-out problems, new seeds 6-8. The agent without instructions is the one of openclaw_local_skill_chain.sh.
# Saved turns are skipped, so it can be started again at any time. Model-written code runs in CI only.
#   scripts/chains/openclaw_agent_chain.sh          the turns, then the push to the sandbox
#   scripts/chains/openclaw_agent_chain.sh fetch    the same, then wait for the sandbox and merge the verdicts
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python
export VERIFIER_CONFIG=configs/heldout_local.toml FILE=qwen2.5-coder-7b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-7b-instruct-q4km
SLOTS=$(cat results/slots/x7b 2>/dev/null || echo 4); export SLOTS CTX=$((SLOTS * 8192))  # slots_chain.sh
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
. scripts/chains/lib_push.sh
. scripts/chains/lib_sleep.sh
S=diffref-openclaw-agent; C=heldout-mac-q15b; G=gen-heldout-mac-x7b-openclaw-agent; V=verify-heldout-mac-x7b-openclaw3
git ls-remote --exit-code origin "refs/heads/exec-ocskill/$G" >/dev/null || lost "$G" >/dev/null  # before the push only
have=$(grep -c "\"strategy\": \"$S\"" "results/$G/log.jsonl" 2>/dev/null || true)
mkdir -p "results/$G" "results/$V"
if [ "${have:-0}" -lt 369 ]; then
  bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true; sleep 2
  bash scripts/serve_mac.sh start
  trap 'bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true' EXIT
  shasum -a 256 openclaw/run_agent.py openclaw/openclaw.json5 openclaw/workspace-agent/AGENTS.md > "results/$G/agent_version.txt"
  say "the agent of its own, seeds 6-8"; ask "$G" $PY openclaw/run_agent.py skill --corpus "$C" --run-id "$G" --seeds 6 7 8 --jobs $SLOTS --timeout 1200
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
say "OPENCLAW AGENT ALL DONE"
