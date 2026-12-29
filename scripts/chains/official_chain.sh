#!/usr/bin/env bash
# The benchmark's official solutions in place of a verifier's references, on the verifier's own inputs. CI only, no model calls.
#   official_chain.sh push GEN:CORPUS ...   start the CI runs (branches exec-official/GEN)
#   official_chain.sh fetch GEN ...         wait for them and save exec_records.official.jsonl and artefact_checks.official.jsonl
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
. scripts/chains/lib_push.sh
mode=$1; shift
for x in "$@"; do
  g=${x%%:*}; c=${x#*:}; br=exec-official/$g
  if [ "$mode" = push ]; then
    if git ls-remote --exit-code origin "refs/heads/$br" >/dev/null; then say "$br is already there"; continue; fi
    blob=$(echo "--strategies diffref-v2-official --suffix .official" | git hash-object -w --stdin)
    idx=$(mktemp)
    GIT_INDEX_FILE=$idx git read-tree HEAD
    GIT_INDEX_FILE=$idx git update-index --add "results/$g/log.jsonl" "results/$g/verify_meta.json" "results/$g/verifier_config.txt" "results/$c/corpus.jsonl"
    GIT_INDEX_FILE=$idx git update-index --add --cacheinfo "100644,$blob,results/$g/exec_args.txt"
    tree=$(GIT_INDEX_FILE=$idx git write-tree)
    commit=$(git commit-tree "$tree" -p HEAD -m "Data: $g, official solutions as references"); rm -f "$idx"
    git push -q origin "${commit}:refs/heads/$br" && say "pushed $br"
  elif [ ! -s "results/$g/exec_records.official.jsonl" ]; then
    id=$(ci_wait "$br"); say "CI run $id finished ($g)"
    tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$g" -D "$tmp"
    cp "$tmp"/exec_records.official.jsonl "$tmp"/artefact_checks.official.jsonl "results/$g/"
  fi
done
say "OFFICIAL $mode DONE"
