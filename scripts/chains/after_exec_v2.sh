#!/usr/bin/env bash
# After diffref-v2 generation: push exec-v2/<gen_run> (temp index, no checkout,
# no force), wait for CI, download v2 files, merge, rebuild reports + selection.
set -euo pipefail
WT=/Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
cd "$WT"
until grep -q "all done" results/exec_gen_v2.out; do
  pgrep -f "bash -c run_model" >/dev/null || { echo "GENERATION STOPPED EARLY"; tail -5 results/exec_gen_v2.out; exit 1; }
  sleep 30
done
echo "generation done $(date +%H:%M)"

into() { echo "verify-${1#gen-}"; }
rep() { echo "${1#gen-}"; }

push_exec() {
  local g=$1 idx tree commit
  echo "--strategies selftest-v2 diffref-v2 --suffix .v2" > "results/$g/exec_args.txt"
  idx=$(mktemp)
  GIT_INDEX_FILE=$idx git read-tree HEAD
  GIT_INDEX_FILE=$idx git update-index --add results/$g/log.jsonl results/$g/verify_meta.json \
    results/$g/exec_args.txt results/pilot-mac-q15b/corpus.jsonl
  tree=$(GIT_INDEX_FILE=$idx git write-tree)
  commit=$(git commit-tree "$tree" -p HEAD -m "Data: $g artefacts for v2 sandboxed execution")
  git push -q origin "$commit:refs/heads/exec-v2/$g"
  rm -f "$idx"
  echo "pushed exec-v2/$g ($commit)"
}

wait_run() {
  local id=""
  for _ in $(seq 60); do
    id=$(gh run list -R Saiharshaa/FYP -b "$1" -L 1 --json databaseId -q '.[0].databaseId')
    [ -n "$id" ] && break; sleep 5
  done
  echo "$id"
}

for g in gen-pilot-mac-x7b gen-pilot-mac-q15b; do push_exec "$g"; done
for g in gen-pilot-mac-x7b gen-pilot-mac-q15b; do
  id=$(wait_run "exec-v2/$g")
  echo "$g run $id"
  if ! gh run watch "$id" -R Saiharshaa/FYP --exit-status --interval 30 >/dev/null 2>&1; then
    echo "EXEC RUN FAILED for $g"; gh run view "$id" -R Saiharshaa/FYP --log-failed 2>&1 | tail -30; exit 1
  fi
  tmp=$(mktemp -d)
  gh run download "$id" -R Saiharshaa/FYP -n "exec-$g" -D "$tmp"
  cp "$tmp"/exec_records.v2.jsonl "$tmp"/artefact_checks.v2.jsonl "results/$g/"
  .venv/bin/python -m verifier.harness.exec_verify merge --run-id "$g" --into "$(into "$g")" --records exec_records.v2.jsonl
  .venv/bin/python -m verifier.analysis.report --run-id "$(into "$g")" --out "reports/$(rep "$g")" >/dev/null
  .venv/bin/python -m verifier.analysis.selection --run-id "$(into "$g")" --out "reports/$(rep "$g")" >/dev/null
  .venv/bin/python -m verifier.analysis.selection --run-id "$(into "$g")" --parser v2 --out "reports/$(rep "$g")" >/dev/null
  echo "merged + reports for $g"
done
echo "ALL DONE $(date +%H:%M)"
