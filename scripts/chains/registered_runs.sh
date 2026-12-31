#!/usr/bin/env bash
# The runs planned on 28 and 29 December, one after the other, the most informative first (about 26 h of model time in all).
# Every part skips what is saved, so this can be started again at any time. A part that fails does not hold up the others.
# A part is the name of a chain, with its arguments after colons.
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier || exit 1
export VERIFIER_PAUSE_BELOW=25   # without a charger the run waits at 25% battery (src/verifier/harness/power.py); the OpenClaw parts do not look at this
failed=""
for part in ${*:-verdict_odds_chain:x7b:xds repair_chain open_models_chain plain_prompt_chain openclaw_local_skill_chain verdict_odds_chain:x14b ds_seeds_chain}; do
  echo "=== $(date '+%m-%d %H:%M:%S') $part"
  IFS=: read -r name args <<<"$part"
  bash "scripts/chains/$name.sh" ${args//:/ } || failed="$failed $part"
done
bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true
if [ -n "$failed" ]; then echo "not finished:$failed"; exit 1; fi
echo "REGISTERED RUNS ALL DONE"
