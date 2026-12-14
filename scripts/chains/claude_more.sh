#!/usr/bin/env bash
# Pre-registered 4809cb6: Claude Haiku/Sonnet on held-out (S1-S3), Opus on MBPP+ (R1) and LCB (R2).
# Submits every batch first (they process in parallel), then runs claude_chain.sh for each job.
set -uo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
JOBS=(
  "heldout-claude-haiku|claude-haiku-5-5|heldout-mac-q15b|configs/heldout_local.toml|verify-heldout-mac-x7b|0 1 2"
  "heldout-claude-sonnet|claude-sonnet-5-5|heldout-mac-q15b|configs/heldout_local.toml|verify-heldout-mac-x7b|0 1 2"
  "mbpp100-claude|claude-opus-5-5|mbpp100-mac-q15b|configs/mbpp_local.toml|verify-mbpp100-mac-x7b|0 1 2"
  "lcb50-claude|claude-opus-5-5|lcb50-mac-q15b|configs/lcb_local.toml|verify-lcb50-mac-x7b|0"
)
for j in "${JOBS[@]}"; do
  IFS='|' read -r tag model corpus cfg x7 x7s <<< "$j"
  export VERIFIER_MODEL=$model VERIFIER_CONFIG=$cfg
  $PY -m verifier.harness.claude_batch submit --kind generate --corpus "$corpus" --run-id "gen-$tag" --strategy diffref-v2 --seeds 0 1 2 || say "SUBMIT FAILED gen-$tag"
  $PY -m verifier.harness.claude_batch submit --kind verify --corpus "$corpus" --run-id "verify-$tag" --strategy direct-swapped --seeds 0 1 2 || say "SUBMIT FAILED verify-$tag"
done
for j in "${JOBS[@]}"; do
  IFS='|' read -r tag model corpus cfg x7 x7s <<< "$j"
  export VERIFIER_MODEL=$model
  bash scripts/chains/claude_chain.sh "$tag" "$corpus" "$cfg" "$x7" "$x7s" || say "CHAIN FAILED $tag"
done
say "CLAUDE MORE ALL DONE"
