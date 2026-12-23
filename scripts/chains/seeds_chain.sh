#!/usr/bin/env bash
# Seeds 1-2 of the 7B's reading and reference on the 276 unused MBPP+ problems (plan of 2026-12-22, D1-D4).
# New run ids, so the registered seed-0 runs are never touched. Saved answers are skipped, so it can be restarted.
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python
export VERIFIER_BASE_URL=http://127.0.0.1:8080/v1
export FILE=qwen2.5-coder-7b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-7b-instruct-q4km
export VERIFIER_MODEL=$ALIAS
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
. scripts/chains/lib_push.sh
if ! curl -fs http://127.0.0.1:8080/v1/models 2>/dev/null | grep -q "\"$ALIAS\""; then bash scripts/serve_mac.sh start; fi
for x in "mbpp150-unseen mbpp_unseen" "mbpp126-rest mbpp_rest"; do
  n=${x% *}; CFG=configs/${x#* }.toml; export VERIFIER_CONFIG=$CFG
  C=$n-q15b; G=gen-$n-x7b-s12
  say "$n: 7B diffref-v2 s1-2 artefacts"; $PY -m verifier.harness.exec_verify generate --corpus "$C" --run-id "$G" --strategy diffref-v2 --seeds 1 2
  if [ ! -s "results/$G/exec_records.jsonl" ]; then
    echo "--strategies diffref-v2" > "results/$G/exec_args.txt"; echo "$CFG" > "results/$G/verifier_config.txt"
    push_files "exec/$G" "Data: $G artefacts" "results/$G/log.jsonl" "results/$G/verify_meta.json" \
      "results/$G/exec_args.txt" "results/$G/verifier_config.txt" "results/$C/corpus.jsonl"
  fi
done
for x in "mbpp150-unseen mbpp_unseen" "mbpp126-rest mbpp_rest"; do
  n=${x% *}; export VERIFIER_CONFIG=configs/${x#* }.toml
  say "$n: 7B direct-swapped s1-2"; $PY -m verifier.harness.verify --corpus "$n-q15b" --run-id "verify-$n-x7b-s12" --strategy direct-swapped --seeds 1 2
done
bash scripts/serve_mac.sh stop || true
for n in mbpp150-unseen mbpp126-rest; do
  G=gen-$n-x7b-s12
  if [ ! -s "results/$G/exec_records.jsonl" ]; then
    id=$(ci_wait "exec/$G"); say "exec run $id ok"
    tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$G" -D "$tmp"
    cp "$tmp"/exec_records.jsonl "$tmp"/artefact_checks.jsonl "results/$G/"
  fi
  $PY -m verifier.harness.exec_verify merge --run-id "$G" --into "verify-$n-x7b-s12"
done
say "SEEDS ALL DONE"
