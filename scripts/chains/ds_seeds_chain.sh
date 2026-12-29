#!/usr/bin/env bash
# DeepSeek, seeds 1 and 2 (planned 2026-12-28, descriptive): reading on the held-out HumanEval+ problems, where only seed 0 exists, and reading and
# references on the 276 unused MBPP+ problems. With them DeepSeek has three seeds of both strategies on both benchmarks, like the 7B.
# The new answers go into runs of their own (-s12), so no registered result changes. Saved answers are skipped. Model-written code runs in CI only.
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python
export VERIFIER_BASE_URL=http://127.0.0.1:8080/v1 FILE=DeepSeek-Coder-V2-Lite-Instruct-Q4_K_M.gguf ALIAS=deepseek-coder-v2-lite-instruct-q4km
export VERIFIER_MODEL=$ALIAS
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
. scripts/chains/lib_push.sh
SETS="mbpp150-unseen:mbpp_unseen mbpp126-rest:mbpp_rest"
if [ ! -s results/gen-mbpp126-rest-xds-s12/exec_records.jsonl ] || [ ! -s results/gen-mbpp150-unseen-xds-s12/exec_records.jsonl ]; then
  if ! curl -fs http://127.0.0.1:8080/v1/models 2>/dev/null | grep -q "\"$ALIAS\""; then
    bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true; sleep 2
    bash scripts/serve_mac.sh start
  fi
  export VERIFIER_CONFIG=configs/heldout_local.toml
  say "held-out: reading, seeds 1-2"; $PY -m verifier.harness.verify --corpus heldout-mac-q15b --run-id verify-heldout-mac-xds-s12 --strategy direct-swapped --seeds 1 2
  for x in $SETS; do
    n=${x%%:*}; export VERIFIER_CONFIG=configs/${x#*:}.toml
    say "$n: reading, seeds 1-2"; $PY -m verifier.harness.verify --corpus "$n-q15b" --run-id "verify-$n-xds-s12" --strategy direct-swapped --seeds 1 2
  done
  for x in $SETS; do
    n=${x%%:*}; export VERIFIER_CONFIG=configs/${x#*:}.toml; G=gen-$n-xds-s12
    say "$n: references, seeds 1-2"; $PY -m verifier.harness.exec_verify generate --corpus "$n-q15b" --run-id "$G" --strategy diffref-v2 --seeds 1 2
    if [ ! -s "results/$G/exec_records.jsonl" ] && ! git ls-remote --exit-code origin "refs/heads/exec/$G" >/dev/null; then
      echo "--strategies diffref-v2" > "results/$G/exec_args.txt"; echo "$VERIFIER_CONFIG" > "results/$G/verifier_config.txt"
      push_files "exec/$G" "Data: $G references" "results/$G/log.jsonl" "results/$G/verify_meta.json" "results/$G/exec_args.txt" "results/$G/verifier_config.txt" "results/$n-q15b/corpus.jsonl"
    fi
  done
fi
bash scripts/serve_mac.sh stop || true
for x in $SETS; do
  n=${x%%:*}; export VERIFIER_CONFIG=configs/${x#*:}.toml; G=gen-$n-xds-s12
  if [ ! -s "results/$G/exec_records.jsonl" ]; then
    id=$(ci_wait "exec/$G"); say "CI run $id finished"
    tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$G" -D "$tmp"
    cp "$tmp"/exec_records.jsonl "$tmp"/artefact_checks.jsonl "results/$G/"
  fi
  $PY -m verifier.harness.exec_verify merge --run-id "$G" --into "verify-$n-xds-s12"
done
say "DEEPSEEK SEEDS ALL DONE"
