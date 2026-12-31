#!/usr/bin/env bash
# Label the verifiers' own programs with the benchmark's tests, in CI (label.yml). Written by verifier.corpus.own_programs.
#   own_chain.sh push NAME ...    start the CI runs (branches data-own/NAME)
#   own_chain.sh fetch NAME ...   wait for them and save corpus.jsonl
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
. scripts/chains/lib_push.sh
mode=$1; shift
for n in "$@"; do
  br=data-own/$n
  if [ "$mode" = push ]; then
    if git ls-remote --exit-code origin "refs/heads/$br" >/dev/null; then say "$br is already there"; continue; fi
    push_files "$br" "Data: $n, the verifier's own programs" "results/$n/log.jsonl" "results/$n/verifier_config.txt"
  elif [ ! -s "results/$n/corpus.jsonl" ]; then
    id=$(ci_wait "$br"); say "CI run $id finished ($n)"
    tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "corpus-$n" -D "$tmp"
    cp "$tmp"/corpus.jsonl "$tmp"/corpus_meta.json "$tmp"/ground_truth_report.json "results/$n/"
  fi
done
say "OWN $mode DONE"
