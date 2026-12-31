#!/usr/bin/env bash
# A check of the labels: the benchmark's official solution with its validity rule, on the inputs that the verifiers wrote. CI only, no model calls.
#   contract_chain.sh push GEN:CORPUS ...   start the CI runs (branches exec-contract2/GEN; exec-contract/ is a first start that compared results too strictly)
#   contract_chain.sh fetch GEN:CORPUS ...  wait for them and save exec_records.contract.jsonl and artefact_checks.contract.jsonl
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
. scripts/chains/lib_push.sh
mode=$1; shift
for x in "$@"; do
  g=${x%%:*}; c=${x#*:}; br=exec-contract2/$g
  if [ "$mode" = push ]; then
    if git ls-remote --exit-code origin "refs/heads/$br" >/dev/null; then say "$br is already there"; continue; fi
    [ -s "results/$g/verifier_config.txt" ] || echo "configs/pilot_local.toml" > "results/$g/verifier_config.txt"
    blob=$(echo "--strategies diffref-v2-contract --suffix .contract" | git hash-object -w --stdin)
    idx=$(mktemp)
    GIT_INDEX_FILE=$idx git read-tree HEAD
    GIT_INDEX_FILE=$idx git update-index --add "results/$g/log.jsonl" "results/$g/verify_meta.json" "results/$g/verifier_config.txt" "results/$c/corpus.jsonl"
    GIT_INDEX_FILE=$idx git update-index --add --cacheinfo "100644,$blob,results/$g/exec_args.txt"
    tree=$(GIT_INDEX_FILE=$idx git write-tree)
    commit=$(git commit-tree "$tree" -p HEAD -m "Data: $g, official solutions with their validity rules"); rm -f "$idx"
    git push -q origin "${commit}:refs/heads/$br" && say "pushed $br"
  elif [ ! -s "results/$g/exec_records.contract.jsonl" ]; then
    id=$(ci_wait "$br"); say "CI run $id finished ($g)"
    tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$g" -D "$tmp"
    a=$(wc -l < "$tmp/exec_records.contract.jsonl"); b=$(wc -l < "results/$c/corpus.jsonl")
    if [ "$a" -lt "$b" ]; then say "$g: only $a records for $b candidates"; exit 1; fi
    cp "$tmp"/exec_records.contract.jsonl "$tmp"/artefact_checks.contract.jsonl "results/$g/"
  fi
done
say "CONTRACT $mode DONE"
