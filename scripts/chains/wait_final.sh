#!/usr/bin/env bash
# Wait until the DeepSeek long-budget run and the NemoIR pilot have both finished (or failed).
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
while :; do
  if grep -q -E "NEMOIR ALL DONE|FAILED|NO CI RUN|PUSH FAILED" results/nemoir_chain.out 2>/dev/null; then break; fi
  if ! pgrep -f "tmp/nemoir_chain.sh" >/dev/null && ! pgrep -f "tmp/ds_long.sh" >/dev/null; then break; fi
  sleep 120
done
echo "--- ds_long"; tail -3 results/ds_long.out
echo "--- nemoir"; tail -3 results/nemoir_chain.out
