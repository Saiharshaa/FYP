#!/usr/bin/env bash
# Exploratory: DeepSeek diffref-v2-long (3072 tokens) on held-out, seeds 0-2 (notebook 2026-12-08).
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python
export VERIFIER_BASE_URL=http://127.0.0.1:8080/v1 VERIFIER_CONFIG=configs/heldout_local.toml
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
C=heldout-mac-q15b; V=verify-heldout-mac-xds; G=gen-heldout-mac-xds; R=heldout-mac-xds
export FILE=DeepSeek-Coder-V2-Lite-Instruct-Q4_K_M.gguf ALIAS=deepseek-coder-v2-lite-instruct-q4km VERIFIER_MODEL=deepseek-coder-v2-lite-instruct-q4km
bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true
bash scripts/serve_mac.sh start
push_files() {
  local br=$1 msg=$2 idx tree commit; shift 2
  idx=$(mktemp)
  GIT_INDEX_FILE=$idx git read-tree HEAD
  GIT_INDEX_FILE=$idx git update-index --add "$@"
  tree=$(GIT_INDEX_FILE=$idx git write-tree)
  commit=$(git commit-tree "$tree" -p HEAD -m "$msg")
  rm -f "$idx"
  local tries=0
  until git push -q origin "$commit:refs/heads/$br" 2>/dev/null \
        && [ "$(git ls-remote origin "refs/heads/$br" 2>/dev/null | cut -f1)" = "$commit" ]; do
    tries=$((tries + 1))
    if [ "$tries" -ge 20 ]; then say "PUSH FAILED $br after $tries tries" >&2; exit 1; fi
    say "push of $br failed (attempt $tries); retrying in 60 s" >&2; sleep 60
  done
  say "pushed $br ($commit), verified on remote"
}
ci_wait() {
  local id="" st=""
  for _ in $(seq 120); do
    id=$(gh run list -R Saiharshaa/FYP -b "$1" -L 1 --json databaseId -q '.[0].databaseId' 2>/dev/null || true)
    [ -n "$id" ] && break; sleep 10
  done
  if [ -z "$id" ]; then say "NO CI RUN found for $1" >&2; exit 1; fi
  while :; do
    st=$(gh run view "$id" -R Saiharshaa/FYP --json status,conclusion -q '"\(.status) \(.conclusion)"' 2>/dev/null || echo "unknown ")
    case "$st" in "completed success") break ;; completed*) say "CI FAILED $1 ($id): $st" >&2; exit 1 ;; esac
    sleep 30
  done
  echo "$id"
}


say "generate $G diffref-v2-long s0-2"
$PY -m verifier.harness.exec_verify generate --corpus "$C" --run-id "$G" --strategy diffref-v2-long --seeds 0 1 2
bash scripts/serve_mac.sh stop || true
echo "--strategies diffref-v2-long --suffix .long" > "results/$G/exec_args.txt"
echo "configs/heldout_local.toml" > "results/$G/verifier_config.txt"
push_files "exec-long/$G" "Data: $G diffref-v2-long artefacts" "results/$G/log.jsonl" "results/$G/verify_meta.json" \
  "results/$G/exec_args.txt" "results/$G/verifier_config.txt" "results/$C/corpus.jsonl"
id=$(ci_wait "exec-long/$G"); say "exec run $id ok"
tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$G" -D "$tmp"
cp "$tmp"/exec_records.long.jsonl "results/$G/"
[ -f "$tmp/artefact_checks.long.jsonl" ] && cp "$tmp/artefact_checks.long.jsonl" "results/$G/" || true
$PY -m verifier.harness.exec_verify merge --run-id "$G" --into "$V" --records exec_records.long.jsonl
$PY -m verifier.analysis.report --run-id "$V" --out "reports/$R" >/dev/null
$PY -m verifier.analysis.selection --run-id "$V" --out "reports/$R" >/dev/null
$PY -m verifier.analysis.compare --run-id "$V" --a diffref-v2-long --b direct-swapped --seed 0 --out "reports/$R/compare_long_vs_swapped.json" >/dev/null
$PY -m verifier.analysis.compare --run-id "$V" --a diffref-v2-long --b direct --seed 0 --out "reports/$R/compare_long_vs_direct.json" >/dev/null
say "DSLONG ALL DONE"
