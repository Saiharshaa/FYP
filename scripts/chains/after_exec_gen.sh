#!/usr/bin/env bash
# After (c)/(d) generation: push exec/<gen_run> branches (built with a temp index,
# no checkout), wait for CI, download, merge, rebuild reports + selection.
set -euo pipefail
WT=/Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
cd "$WT"
until grep -q "all done" results/exec_gen.out; do
  pgrep -f "bash -c run_model" >/dev/null || { echo "GENERATION STOPPED EARLY"; tail -5 results/exec_gen.out; exit 1; }
  sleep 30
done
echo "generation done $(date +%H:%M)"

push_exec() {  # push_exec <gen_run>
  local g=$1 idx
  idx=$(mktemp)
  GIT_INDEX_FILE=$idx git read-tree HEAD
  GIT_INDEX_FILE=$idx git update-index --add results/$g/log.jsonl results/$g/verify_meta.json results/pilot-mac-q15b/corpus.jsonl
  local tree commit
  tree=$(GIT_INDEX_FILE=$idx git write-tree)
  commit=$(git commit-tree "$tree" -p HEAD -m "Data: $g artefacts for sandboxed execution")
  git push -q -f origin "$commit:refs/heads/exec/$g"
  rm -f "$idx"
  echo "pushed exec/$g ($commit)"
}

wait_run() {  # wait_run <branch> -> echoes run id
  local id=""
  for _ in $(seq 60); do
    id=$(gh run list -R Saiharshaa/FYP -b "$1" -L 1 --json databaseId -q '.[0].databaseId')
    [ -n "$id" ] && break; sleep 5
  done
  echo "$id"
}

into() { echo "verify-${1#gen-}"; }   # gen-pilot-mac-x7b -> verify-pilot-mac-x7b
rep() { echo "${1#gen-}"; }            # -> pilot-mac-x7b
for g in gen-pilot-mac-x7b gen-pilot-mac-q15b; do push_exec "$g"; done
for g in gen-pilot-mac-x7b gen-pilot-mac-q15b; do
  id=$(wait_run "exec/$g")
  echo "$g run $id"
  if ! gh run watch "$id" -R Saiharshaa/FYP --exit-status --interval 30 >/dev/null 2>&1; then
    echo "EXEC RUN FAILED for $g"; gh run view "$id" -R Saiharshaa/FYP --log-failed 2>&1 | tail -30; exit 1
  fi
  tmp=$(mktemp -d)
  gh run download "$id" -R Saiharshaa/FYP -n "exec-$g" -D "$tmp"
  cp "$tmp"/exec_records.jsonl "$tmp"/artefact_checks.jsonl "results/$g/"
  .venv/bin/python -m verifier.harness.exec_verify merge --run-id "$g" --into "$(into "$g")"
  .venv/bin/python -m verifier.analysis.report --run-id "$(into "$g")" --out "reports/$(rep "$g")" >/dev/null
  .venv/bin/python -m verifier.analysis.selection --run-id "$(into "$g")" --out "reports/$(rep "$g")" >/dev/null
  .venv/bin/python -m verifier.analysis.selection --run-id "$(into "$g")" --parser v2 --out "reports/$(rep "$g")" >/dev/null
  echo "merged + reports for $g"
done
echo "ALL DONE $(date +%H:%M)"
