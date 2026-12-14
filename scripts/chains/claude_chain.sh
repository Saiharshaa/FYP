#!/usr/bin/env bash
# Frontier cross-family verifier (pre-registered 459a1da): collect Claude batches, execute the
# diffref-v2 references in the CI sandbox, merge, then the F1/F2/F3 analyses.
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python
export VERIFIER_CONFIG=configs/heldout_local.toml
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
C=heldout-mac-q15b; V=verify-heldout-claude; G=gen-heldout-claude; R=reports/heldout-claude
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
export GH_TOKEN=$(gh auth token --user Saiharshaa)

say "collecting references"
$PY -m verifier.harness.claude_batch collect --run-id "$G" --wait --poll-s 60
echo "--strategies diffref-v2" > "results/$G/exec_args.txt"
echo "configs/heldout_local.toml" > "results/$G/verifier_config.txt"
push_files "exec-claude/$G" "Data: $G Claude Opus 5.5 references" "results/$G/log.jsonl" "results/$G/verify_meta.json" \
  "results/$G/exec_args.txt" "results/$G/verifier_config.txt" "results/$C/corpus.jsonl"
id=$(ci_wait "exec-claude/$G"); say "exec run $id ok"
tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$G" -D "$tmp"
cp "$tmp"/exec_records.jsonl "results/$G/"
[ -f "$tmp/artefact_checks.jsonl" ] && cp "$tmp/artefact_checks.jsonl" "results/$G/" || true

say "collecting judgements"
$PY -m verifier.harness.claude_batch collect --run-id "$V" --wait --poll-s 60
$PY -m verifier.harness.exec_verify merge --run-id "$G" --into "$V"

mkdir -p "$R"
$PY -m verifier.analysis.report --run-id "$V" --out "$R" >/dev/null
$PY -m verifier.analysis.selection --run-id "$V" --out "$R" >/dev/null
$PY -m verifier.analysis.compare --run-id "$V" --a diffref-v2 --b direct-swapped --seed 0 --out "$R/compare_F1.json" >/dev/null
$PY -m verifier.analysis.compare --run-id "$V" --a diffref-v2 --b direct-swapped --seeds 0 1 2 --out "$R/compare_F1_3seeds.json" >/dev/null
$PY -m verifier.analysis.compare --run-id "$V" --a diffref-v2 --b diffref-v2 --run-id-b verify-heldout-mac-x7b --seeds 0 1 2 --out "$R/compare_F2.json" >/dev/null
$PY -m verifier.analysis.compare --run-id "$V" --a direct-swapped --b direct-swapped --run-id-b verify-heldout-mac-x7b --seeds 0 1 2 --out "$R/compare_swapped_claude_vs_7b.json" >/dev/null
$PY -m verifier.analysis.oracle_errors --verify "$V" --gen "$G" --corpus "$C" --out "$R/oracle_errors" >/dev/null
$PY -m verifier.analysis.cost --verify "$V" --gen "$G" --out "$R/cost" >/dev/null
say "CLAUDE ALL DONE"
