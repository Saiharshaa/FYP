#!/usr/bin/env bash
# The examples in the problem statements on every candidate. CI only, no model calls.
#   python -m verifier.analysis.statement_examples prepare   writes results/gen-examples-<corpus>/
#   examples_chain.sh push CORPUS ...                         start the CI runs (branches exec-examples/gen-examples-<corpus>)
#   examples_chain.sh fetch CORPUS ...                        wait for them and save exec_records.jsonl and artefact_checks.jsonl
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
. scripts/chains/lib_push.sh
mode=$1; shift
for c in "$@"; do
  g=gen-examples-$c; br=exec-examples/$g
  if [ "$mode" = push ]; then
    if git ls-remote --exit-code origin "refs/heads/$br" >/dev/null; then say "$br is already there"; continue; fi
    push_files "$br" "Data: the examples in the statements for $c" "results/$g/log.jsonl" "results/$g/verify_meta.json" "results/$g/verifier_config.txt" "results/$g/exec_args.txt" "results/$c/corpus.jsonl"
  elif [ ! -s "results/$g/exec_records.jsonl" ]; then
    id=$(ci_wait "$br"); say "CI run $id finished ($g)"
    tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$g" -D "$tmp"
    a=$(wc -l < "$tmp/exec_records.jsonl")
    b=$(python3 -c 'import json,sys; have={json.loads(l)["problem_id"] for l in open(sys.argv[1])}; print(sum(json.loads(l)["problem_id"] in have for l in open(sys.argv[2])))' "results/$g/log.jsonl" "results/$c/corpus.jsonl")
    if [ "$a" -ne "$b" ]; then say "$g: $a records for $b candidates of problems with examples"; exit 1; fi
    cp "$tmp"/exec_records.jsonl "$tmp"/artefact_checks.jsonl "results/$g/"
  fi
done
say "EXAMPLES $mode DONE"
