#!/usr/bin/env bash
# Who writes, who checks (W1, W2; src/verifier/analysis/shared_mistakes.py): saved references of each model against saved programs of all models.
#   shared_mistakes_chain.sh he      five models on the 123 held-out problems
#   shared_mistakes_chain.sh mbpp    the 7B and DeepSeek on the 276 unused MBPP+ problems (needs own-mbpp276-xds with seeds 0 to 2)
# No model calls. The programs run on GitHub only, one job per checker. Finished jobs are skipped.
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python; KEY=$1; C=writers-$KEY
export PYTHONPATH=src
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
. scripts/chains/lib_push.sh
RUNS=$($PY -m verifier.analysis.shared_mistakes prepare "$KEY")
for g in $RUNS; do
  if [ ! -s "results/$g/exec_records.jsonl" ] && ! git ls-remote --exit-code origin "refs/heads/exec-writers/$g" >/dev/null; then
    push_files "exec-writers/$g" "Data: $g" "results/$g/log.jsonl" "results/$g/verify_meta.json" "results/$g/exec_args.txt" "results/$g/verifier_config.txt" "results/$C/corpus.jsonl"
  fi
done
for g in $RUNS; do
  if [ ! -s "results/$g/exec_records.jsonl" ]; then
    id=$(ci_wait "exec-writers/$g"); say "CI run $id finished ($g)"
    tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$g" -D "$tmp"
    cp "$tmp"/artefact_checks.jsonl "$tmp"/exec_records.jsonl "results/$g/"
  fi
done
$PY -m verifier.analysis.shared_mistakes score "$KEY" --out reports/shared-mistakes
say "WRITERS AND CHECKERS DONE ($KEY)"
