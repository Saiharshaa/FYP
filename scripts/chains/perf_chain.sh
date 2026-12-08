#!/usr/bin/env bash
# After the LCB verification frees the GPU (user decisions 2026-12-05):
#   1. diffref-perf (pre-registered 2dcd5da) on pilot, held-out, MBPP+ (7B, seeds 0-2)
#   2. execute on CI, merge into the existing verify runs
#   3. #7: direct + direct-swapped seeds 1-2 on the same three runs
#   4. reports, selection, RQ3, hybrids, pre-registered P1/P2 comparisons
# Resumable; pushes via temp index (no checkout, no force); CI is polled.
set -euo pipefail
WT=/Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
cd "$WT"
PY=.venv/bin/python
export VERIFIER_BASE_URL=http://127.0.0.1:8080/v1
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }

until ! pgrep -f "tmp/lcb_verify.sh" >/dev/null; do sleep 60; done
say "GPU free (LCB verification finished or stopped); starting perf chain"

export FILE=qwen2.5-coder-7b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-7b-instruct-q4km VERIFIER_MODEL=qwen2.5-coder-7b-instruct-q4km
if ! curl -fs http://127.0.0.1:8080/v1/models 2>/dev/null | grep -q "\"$ALIAS\""; then
  bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true
  bash scripts/serve_mac.sh start
fi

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
ci_wait() {  # ci_wait <branch>; prints run id on success, exits on failure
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

# name | config | corpus | verify run | gen run | report dir
RUNS="pilot|configs/pilot_local.toml|pilot-mac-q15b|verify-pilot-mac-x7b|gen-pilot-mac-x7b-perf|pilot-mac-x7b
heldout|configs/heldout_local.toml|heldout-mac-q15b|verify-heldout-mac-x7b|gen-heldout-mac-x7b-perf|heldout-mac-x7b
mbpp|configs/mbpp_local.toml|mbpp100-mac-q15b|verify-mbpp100-mac-x7b|gen-mbpp100-mac-x7b-perf|mbpp100-mac-x7b"

# 1. generate diffref-perf artefacts
echo "$RUNS" | while IFS='|' read -r n cfg C V G R; do
  say "generate diffref-perf $G"
  VERIFIER_CONFIG=$cfg $PY -m verifier.harness.exec_verify generate --corpus "$C" --run-id "$G" --strategy diffref-perf --seeds 0 1 2
done

# 2. execute on CI (all three pushed, then waited), merge
echo "$RUNS" | while IFS='|' read -r n cfg C V G R; do
  if [ ! -s "results/$G/exec_records.jsonl" ]; then
    echo "--strategies diffref-perf" > "results/$G/exec_args.txt"
    echo "$cfg" > "results/$G/verifier_config.txt"
    push_files "exec/$G" "Data: $G artefacts (diffref-perf)" "results/$G/log.jsonl" "results/$G/verify_meta.json" \
      "results/$G/exec_args.txt" "results/$G/verifier_config.txt" "results/$C/corpus.jsonl"
  fi
done
echo "$RUNS" | while IFS='|' read -r n cfg C V G R; do
  if [ ! -s "results/$G/exec_records.jsonl" ]; then
    id=$(ci_wait "exec/$G"); say "exec run $id ok ($G)"
    tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$G" -D "$tmp"
    cp "$tmp"/exec_records.jsonl "results/$G/"
    [ -f "$tmp/artefact_checks.jsonl" ] && cp "$tmp/artefact_checks.jsonl" "results/$G/" || true
  fi
  VERIFIER_CONFIG=$cfg $PY -m verifier.harness.exec_verify merge --run-id "$G" --into "$V"
done

# 3. #7 extra seeds for the reading strategies
echo "$RUNS" | while IFS='|' read -r n cfg C V G R; do
  for s in direct direct-swapped; do
    say "verify $V $s seeds 0-2"
    VERIFIER_CONFIG=$cfg $PY -m verifier.harness.verify --corpus "$C" --run-id "$V" --strategy "$s" --seeds 0 1 2
  done
done
bash scripts/serve_mac.sh stop || true

# 4. reports and pre-registered comparisons
echo "$RUNS" | while IFS='|' read -r n cfg C V G R; do
  VERIFIER_CONFIG=$cfg $PY -m verifier.analysis.report --run-id "$V" --out "reports/$R" >/dev/null
  VERIFIER_CONFIG=$cfg $PY -m verifier.analysis.selection --run-id "$V" --out "reports/$R" >/dev/null
  VERIFIER_CONFIG=$cfg $PY -m verifier.analysis.hybrid --run-id "$V" --out "reports/$R" >/dev/null
done
$PY -m verifier.analysis.by_category --runs verify-pilot-mac-x7b verify-heldout-mac-x7b --out reports/humaneval163-x7b >/dev/null
ALL="verify-pilot-mac-x7b verify-heldout-mac-x7b verify-mbpp100-mac-x7b"
mkdir -p reports/diffref-perf
$PY -m verifier.analysis.compare --run-id $ALL --a diffref-perf --b diffref-v2 --seeds 0 1 2 --category timeout --out reports/diffref-perf/P1_timeout_far.json >/dev/null
$PY -m verifier.analysis.compare --run-id $ALL --a diffref-perf --b diffref-v2 --seeds 0 1 2 --out reports/diffref-perf/P2_all.json >/dev/null
$PY -m verifier.analysis.compare --run-id $ALL --a diffref-v2 --b direct-swapped --seeds 0 1 2 --out reports/diffref-perf/diffref_vs_swapped_3seeds.json >/dev/null
say "PERF ALL DONE"
