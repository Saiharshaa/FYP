#!/usr/bin/env bash
# Generate, verify, repair with the small coder (L5 to L7 in the notebook). About 3.5 h with the 1.5B and the 7B, one after the other.
# Saved answers and finished GitHub runs are skipped, so it can be started again at any time. Model-written code runs in CI only.
#   repair_chain.sh first    before the night: the 7B's saved references against the first answers (CI only, no model)
#   repair_chain.sh          everything else
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python
export VERIFIER_BASE_URL=http://127.0.0.1:8080/v1
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
. scripts/chains/lib_push.sh
KEYS="he mb"
there() { git ls-remote --exit-code origin "refs/heads/$1" >/dev/null; }
serve() {  # serve FILE ALIAS
  export FILE=$1 ALIAS=$2 VERIFIER_MODEL=$2
  if ! curl -fs http://127.0.0.1:8080/v1/models 2>/dev/null | grep -q "\"$ALIAS\""; then
    bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true; sleep 2
    bash scripts/serve_mac.sh start
  fi
}
coder() { serve qwen2.5-coder-1.5b-instruct-q4_k_m.gguf qwen2.5-coder-1.5b-instruct-q4km; }
write() { say "the coder: $1"; $PY -m verifier.harness.repair_chain write "$1" $KEYS; for k in $KEYS; do push_label "pipe-$1-$k"; done; }
push_label() {  # send answers to be labelled
  if [ ! -s "results/$1/corpus.jsonl" ] && ! there "data-pipe/$1"; then push_files "data-pipe/$1" "Data: $1 (answers of the small coder)" "results/$1/log.jsonl" "results/$1/verifier_config.txt"; fi
}
labelled() {  # wait for the labels of one step
  for k in $KEYS; do
    r=pipe-$1-$k
    if [ ! -s "results/$r/corpus.jsonl" ]; then
      id=$(ci_wait "data-pipe/$r"); say "CI run $id finished ($r)"
      tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "corpus-$r" -D "$tmp"
      cp "$tmp"/corpus.jsonl "$tmp"/corpus_meta.json "$tmp"/ground_truth_report.json "results/$r/"
    fi
  done
}
judge() {  # the 7B's saved references against the answers of one step
  $PY -m verifier.harness.repair_chain references "$1" $KEYS
  for k in $KEYS; do
    g=gen-pipe-$1-$k-x7b
    if [ ! -s "results/$g/exec_records.jsonl" ] && ! there "exec-pipe/$g"; then
      push_files "exec-pipe/$g" "Data: $g (saved references against new answers)" "results/$g/log.jsonl" "results/$g/verify_meta.json" "results/$g/exec_args.txt" "results/$g/verifier_config.txt" "results/pipe-$1-$k/corpus.jsonl"
    fi
  done
}
judged() {  # wait for their verdicts
  for k in $KEYS; do
    g=gen-pipe-$1-$k-x7b
    if [ ! -s "results/$g/exec_records.jsonl" ]; then
      id=$(ci_wait "exec-pipe/$g"); say "CI run $id finished ($g)"
      tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$g" -D "$tmp"
      cp "$tmp"/exec_records.jsonl "$tmp"/artefact_checks.jsonl "results/$g/"
    fi
  done
}

if [ "${1:-}" = first ]; then
  $PY -m verifier.harness.repair_chain first $KEYS; judge first; say "FIRST ANSWERS SENT"; exit 0
fi
if [ -s reports/repair-pipeline/repair_pipeline.json ]; then say "finished before"; exit 0; fi
judged first
coder
write again1; write again2; write told1
( labelled told1; judge told1 ) & told=$!
labelled again1; judge again1
serve qwen2.5-coder-7b-instruct-q4_k_m.gguf qwen2.5-coder-7b-instruct-q4km
for k in $KEYS; do
  say "the 7B reads pipe-again1-$k"
  VERIFIER_CONFIG=$(cat "results/pipe-again1-$k/verifier_config.txt") $PY -m verifier.harness.verify --corpus "pipe-again1-$k" --run-id "verify-pipe-again1-$k-x7b" --strategy direct-swapped --seeds 0
done
wait $told; judged told1
coder; write told2
bash scripts/serve_mac.sh stop || true
labelled again2; labelled told2; judged again1
$PY -m verifier.analysis.repair_pipeline --out reports/repair-pipeline
say "REPAIR CHAIN ALL DONE"
