#!/usr/bin/env bash
# Pre-registered 2026-12-22: A1 (agreement baseline). CI only, no model calls.
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
. scripts/chains/lib_push.sh
one() {  # one <gen run> <corpus> <config>
  local G=$1 C=$2 CFG=$3 B="exec-agree/$1" id tmp
  if [ -s "results/$G/exec_records.agree.jsonl" ]; then return; fi
  local had; had=$(cat "results/$G/exec_args.txt" 2>/dev/null || true)
  echo "--strategies agree-v2 --suffix .agree" > "results/$G/exec_args.txt"; echo "$CFG" > "results/$G/verifier_config.txt"
  push_files "$B" "Data: $G outputs for the agreement baseline" "results/$G/log.jsonl" "results/$G/verify_meta.json" \
    "results/$G/exec_args.txt" "results/$G/verifier_config.txt" "results/$C/corpus.jsonl"
  echo "$had" > "results/$G/exec_args.txt"
  id=$(ci_wait "$B"); say "exec run $id ok"
  tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$G" -D "$tmp"
  cp "$tmp/exec_records.agree.jsonl" "$tmp/artefact_checks.agree.jsonl" "results/$G/"
}
one gen-heldout-mac-x7b heldout-mac-q15b configs/heldout_local.toml & a=$!
one gen-mbpp100-mac-x7b mbpp100-mac-q15b configs/mbpp_local.toml & b=$!
wait $a; wait $b
$PY -m verifier.analysis.agreement --pairs gen-heldout-mac-x7b:verify-heldout-mac-x7b gen-mbpp100-mac-x7b:verify-mbpp100-mac-x7b
say "AGREE ALL DONE"
