#!/usr/bin/env bash
# The amended first step of O9 and O10 (notebook, 2026-12-31, 04:07): the printed examples once more on the writers' answers, without the problem's import lines.
# GitHub only, no model calls. Run it after team_chain.sh with the same argument (pilot | he). Finished parts are skipped.
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python
KEY=$1
export PYTHONPATH=src
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
. scripts/chains/lib_push.sh
RUNS=$($PY -m verifier.analysis.team_as_it_stands prepare "$KEY")
for run in $RUNS; do
  g=gen-examples-asis-$run
  if [ ! -e "results/$g/exec_records.jsonl" ] && ! git ls-remote --exit-code origin "refs/heads/exec-team/$g" >/dev/null; then
    push_files "exec-team/$g" "Data: $g" "results/$g/log.jsonl" "results/$g/verify_meta.json" "results/$g/exec_args.txt" "results/$g/verifier_config.txt" "results/$run/corpus.jsonl"
  fi
done
for run in $RUNS; do
  g=gen-examples-asis-$run
  if [ ! -e "results/$g/exec_records.jsonl" ]; then
    id=$(ci_wait "exec-team/$g"); say "CI run $id finished ($g)"
    tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$g" -D "$tmp"
    cp "$tmp/artefact_checks.jsonl" "$tmp/exec_records.jsonl" "results/$g/"
  fi
done
if [ "$KEY" = he ]; then
  $PY -m verifier.analysis.team_as_it_stands "$KEY" --out reports/team
  $PY -m verifier.analysis.team_example "$KEY" --out reports/team >/dev/null  # the worked example, picked by the rule in the notebook
  $PY -m verifier.analysis.team_cost "$KEY" --out reports/team
  $PY -m verifier.analysis.team_robust "$KEY" --out reports/team  # without disputed labels, and without any single problem
fi
say "AMENDED STEP DONE ($KEY)"
