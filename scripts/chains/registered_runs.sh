#!/usr/bin/env bash
# The runs registered on 28 and 29 December, one after the other, the most informative first (about 21 h of model time in all).
# Every part skips what is saved, so this can be started again at any time. A part that fails does not hold up the others.
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier || exit 1
failed=""
for part in ${*:-repair_chain open_models_chain plain_prompt_chain openclaw_local_skill_chain ds_seeds_chain}; do
  echo "=== $(date '+%m-%d %H:%M:%S') $part"
  bash "scripts/chains/$part.sh" || failed="$failed $part"
done
bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true
if [ -n "$failed" ]; then echo "not finished:$failed"; exit 1; fi
echo "REGISTERED RUNS ALL DONE"
