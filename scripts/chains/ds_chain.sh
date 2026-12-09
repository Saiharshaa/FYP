#!/usr/bin/env bash
# Cross-family verifier (pre-registered efd56cc): DeepSeek-Coder-V2-Lite on the held-out corpus.
# Starts after perf_chain.sh frees the GPU and the model download is verified.
set -euo pipefail
WT=/Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
cd "$WT"
PY=.venv/bin/python
export VERIFIER_BASE_URL=http://127.0.0.1:8080/v1 VERIFIER_CONFIG=configs/heldout_local.toml
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
C=heldout-mac-q15b; V=verify-heldout-mac-xds; G=gen-heldout-mac-xds; R=heldout-mac-xds

until [ -f ~/models/DeepSeek-Coder-V2-Lite-Instruct-Q4_K_M.gguf ]; do sleep 60; done
until ! pgrep -f "tmp/perf_chain.sh" >/dev/null && ! pgrep -f "tmp/lcb_verify.sh" >/dev/null; do sleep 60; done
say "GPU free and model present; starting DeepSeek run"

export FILE=DeepSeek-Coder-V2-Lite-Instruct-Q4_K_M.gguf ALIAS=deepseek-coder-v2-lite-instruct-q4km VERIFIER_MODEL=deepseek-coder-v2-lite-instruct-q4km
bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true
bash scripts/serve_mac.sh start
if ! bash scripts/serve_mac.sh smoke; then say "SMOKE TEST FAILED: stopping (pre-registered stop rule)"; bash scripts/serve_mac.sh stop; exit 1; fi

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

say "verify $V direct s0"
$PY -m verifier.harness.verify --corpus "$C" --run-id "$V" --strategy direct --seeds 0
# pre-registered stop rule: >20% of direct answers with no verdict
$PY - "$V" <<'PYEOF'
import json, sys
from verifier.harness.runlog import RunLog
from verifier.strategies import parse_verdict
recs = [r for r in RunLog(sys.argv[1], "results").records() if r.strategy == "direct"]
nv = sum(parse_verdict(r.response) is None for r in recs) / len(recs)
print(f"direct no-verdict rate: {nv:.1%}")
if nv > 0.20:
    sys.exit("NO-VERDICT RATE ABOVE 20%: stopping (pre-registered stop rule)")
PYEOF
say "verify $V direct-swapped s0"
$PY -m verifier.harness.verify --corpus "$C" --run-id "$V" --strategy direct-swapped --seeds 0
for s in selftest diffref-v2; do say "generate $G $s s0-2"; $PY -m verifier.harness.exec_verify generate --corpus "$C" --run-id "$G" --strategy "$s" --seeds 0 1 2; done
bash scripts/serve_mac.sh stop || true

if [ ! -s "results/$G/exec_records.jsonl" ]; then
  echo "--strategies selftest-v2 diffref-v2" > "results/$G/exec_args.txt"
  echo "configs/heldout_local.toml" > "results/$G/verifier_config.txt"
  push_files "exec/$G" "Data: $G artefacts (DeepSeek cross-family)" "results/$G/log.jsonl" "results/$G/verify_meta.json" \
    "results/$G/exec_args.txt" "results/$G/verifier_config.txt" "results/$C/corpus.jsonl"
  id=$(ci_wait "exec/$G"); say "exec run $id ok"
  tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$G" -D "$tmp"
  cp "$tmp"/exec_records.jsonl "results/$G/"
  [ -f "$tmp/artefact_checks.jsonl" ] && cp "$tmp/artefact_checks.jsonl" "results/$G/" || true
fi
$PY -m verifier.harness.exec_verify merge --run-id "$G" --into "$V"
$PY -m verifier.analysis.report --run-id "$V" --out "reports/$R" >/dev/null
$PY -m verifier.analysis.selection --run-id "$V" --out "reports/$R" >/dev/null
$PY -m verifier.analysis.compare --run-id "$V" --a diffref-v2 --b direct-swapped --seed 0 --out "reports/$R/compare_X1X2.json" >/dev/null
say "DS ALL DONE"
