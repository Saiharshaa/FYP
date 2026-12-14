#!/usr/bin/env bash
# Resume experiment 1 after generation (the first chain stopped before CI: helper functions were missing).
set -uo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python
export GH_TOKEN=$(gh auth token --user Saiharshaa)
export VERIFIER_CONFIG=configs/heldout_local.toml
C=heldout-mac-q15b; V=verify-heldout-claude-haiku; G=gen-heldout-haiku-openclaw-skill; R=heldout-claude-haiku
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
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

echo "--strategies diffref-openclaw-skill" > "results/$G/exec_args.txt"
echo "configs/heldout_local.toml" > "results/$G/verifier_config.txt"
push_files "exec-ocskill/$G" "Data: $G OpenClaw skill artefacts" "results/$G/log.jsonl" "results/$G/verify_meta.json" \
  "results/$G/exec_args.txt" "results/$G/verifier_config.txt" "results/$C/corpus.jsonl"
id=$(ci_wait "exec-ocskill/$G"); say "exec run $id ok"
tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$G" -D "$tmp"
cp "$tmp"/exec_records.jsonl "results/$G/"
[ -f "$tmp/artefact_checks.jsonl" ] && cp "$tmp/artefact_checks.jsonl" "results/$G/" || true
$PY -m verifier.harness.exec_verify merge --run-id "$G" --into "$V"
$PY -m verifier.analysis.report --run-id "$V" --out "reports/$R" >/dev/null
$PY -m verifier.analysis.selection --run-id "$V" --out "reports/$R" >/dev/null
$PY -m verifier.analysis.compare --run-id "$V" --a diffref-openclaw-skill --b diffref-v2 --seeds 0 1 2 --out "reports/$R/compare_O2_openclaw_skill.json" >/dev/null
say "OPENCLAW SKILL ALL DONE"
