#!/usr/bin/env bash
# The 14B's own references on the 276 unused MBPP+ problems (pre-registered 2026-12-23, M1-M2). Its reading verdicts there already exist.
# About 4 hours of model time. Saved answers are skipped, so it can be restarted.
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python
export VERIFIER_BASE_URL=http://127.0.0.1:8080/v1
export FILE=qwen2.5-coder-14b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-14b-instruct-q4km
export VERIFIER_MODEL=$ALIAS
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
. scripts/chains/lib_push.sh
SETS="mbpp150-unseen:mbpp_unseen mbpp126-rest:mbpp_rest"
todo=0
for x in $SETS; do [ -s "results/gen-${x%%:*}-x14b/exec_records.jsonl" ] || todo=1; done
if [ $todo = 1 ]; then
  if ! curl -fs http://127.0.0.1:8080/v1/models 2>/dev/null | grep -q "\"$ALIAS\""; then bash scripts/serve_mac.sh start; fi
  for x in $SETS; do
    n=${x%%:*}; CFG=configs/${x#*:}.toml; export VERIFIER_CONFIG=$CFG; C=$n-q15b; G=gen-$n-x14b
    say "$n: 14B references, seed 0"; $PY -m verifier.harness.exec_verify generate --corpus "$C" --run-id "$G" --strategy diffref-v2 --seeds 0
    if [ ! -s "results/$G/exec_records.jsonl" ] && ! git ls-remote --exit-code origin "refs/heads/exec/$G" >/dev/null; then
      echo "--strategies diffref-v2" > "results/$G/exec_args.txt"; echo "$CFG" > "results/$G/verifier_config.txt"
      push_files "exec/$G" "Data: $G references" "results/$G/log.jsonl" "results/$G/verify_meta.json" "results/$G/exec_args.txt" "results/$G/verifier_config.txt" "results/$C/corpus.jsonl"
    fi
  done
  bash scripts/serve_mac.sh stop || true
fi
for x in $SETS; do
  n=${x%%:*}; G=gen-$n-x14b
  if [ ! -s "results/$G/exec_records.jsonl" ]; then
    id=$(ci_wait "exec/$G"); say "CI run $id finished"
    tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$G" -D "$tmp"
    cp "$tmp"/exec_records.jsonl "$tmp"/artefact_checks.jsonl "results/$G/"
  fi
  $PY -m verifier.harness.exec_verify merge --run-id "$G" --into "verify-$n-x14b"
done
$PY -m verifier.analysis.mbpp_confirm --runs verify-mbpp150-unseen-x14b verify-mbpp126-rest-x14b --labels reports/mbpp150-unseen/labels.json reports/mbpp126-rest/labels.json --out reports/mbpp276-unseen-x14b
say "14B ALL DONE"
