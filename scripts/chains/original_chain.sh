#!/usr/bin/env bash
# The benchmarks' original tests on every candidate, as a second check of the labels. CI only, no model calls.
#   python -m verifier.analysis.original_tests prepare        writes results/gen-orig-<corpus>/
#   original_chain.sh push CORPUS ...                         start the CI runs (branches exec-original2/gen-orig-<corpus>)
#   original_chain.sh fetch CORPUS ...                        wait for them and save exec_records.jsonl and artefact_checks.jsonl
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
. scripts/chains/lib_push.sh
mode=$1; shift
for c in "$@"; do
  g=gen-orig-$c; br=exec-original2/$g
  if [ "$mode" = push ]; then
    if git ls-remote --exit-code origin "refs/heads/$br" >/dev/null; then say "$br is already there"; continue; fi
    push_files "$br" "Data: the original tests for $c" "results/$g/log.jsonl" "results/$g/verify_meta.json" "results/$g/verifier_config.txt" "results/$g/exec_args.txt" "results/$c/corpus.jsonl"
  elif [ ! -s "results/$g/exec_records.jsonl" ]; then
    id=$(ci_wait "$br"); say "CI run $id finished ($g)"
    tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$g" -D "$tmp"
    a=$(wc -l < "$tmp/exec_records.jsonl"); b=$(wc -l < "results/$c/corpus.jsonl")
    if [ "$a" -ne "$b" ]; then say "$g: $a records for $b candidates"; exit 1; fi
    cp "$tmp"/exec_records.jsonl "$tmp"/artefact_checks.jsonl "results/$g/"
  fi
done
say "ORIGINAL $mode DONE"
