#!/usr/bin/env bash
# Queue after the held-out run (user decisions 2026-11-30):
#   1. Qwen2.5-Coder-14B as a third verifier on the 40-problem pilot corpus
#   2. MBPP+ second benchmark: 100-problem sample (seed 2026), 1.5B generator, 7B verifier
# Resumable; pushes use a temp index (no checkout, no force).
set -euo pipefail
WT=/Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
cd "$WT"
PY=.venv/bin/python
export VERIFIER_BASE_URL=http://127.0.0.1:8080/v1
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }

# wait for the held-out chain to finish (it ends with ALL DONE or exits)
until grep -q "ALL DONE" results/heldout_chain.out 2>/dev/null || ! pgrep -f heldout_chain.sh >/dev/null; do sleep 60; done
grep -q "ALL DONE" results/heldout_chain.out || { say "held-out chain stopped without ALL DONE; not starting queue"; exit 1; }
say "held-out done; starting queue"

serve() {
  case "$1" in
    1.5b) export FILE=qwen2.5-coder-1.5b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-1.5b-instruct-q4km ;;
    7b)   export FILE=qwen2.5-coder-7b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-7b-instruct-q4km ;;
    14b)  export FILE=qwen2.5-coder-14b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-14b-instruct-q4km ;;
  esac
  export VERIFIER_MODEL=$ALIAS
  if ! curl -fs http://127.0.0.1:8080/v1/models 2>/dev/null | grep -q "\"$ALIAS\""; then
    bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true
    bash scripts/serve_mac.sh start
  fi
}
push_files() {  # push_files <branch> <msg> <files...>
  local br=$1 msg=$2 idx tree commit; shift 2
  idx=$(mktemp)
  GIT_INDEX_FILE=$idx git read-tree HEAD
  GIT_INDEX_FILE=$idx git update-index --add "$@"
  tree=$(GIT_INDEX_FILE=$idx git write-tree)
  commit=$(git commit-tree "$tree" -p HEAD -m "$msg")
  git push -q origin "$commit:refs/heads/$br" 2>&1 | grep -v "^remote:" || true
  rm -f "$idx"; say "pushed $br ($commit)"
}
ci_wait() {
  local id=""
  for _ in $(seq 60); do
    id=$(gh run list -R Saiharshaa/FYP -b "$1" -L 1 --json databaseId -q '.[0].databaseId'); [ -n "$id" ] && break; sleep 5
  done
  gh run watch "$id" -R Saiharshaa/FYP --exit-status --interval 30 >/dev/null 2>&1 || {
    say "CI FAILED $1 ($id)" >&2; gh run view "$id" -R Saiharshaa/FYP --log-failed 2>&1 | tail -30 >&2; exit 1; }
  echo "$id"
}
verify_and_exec() {  # verify_and_exec <model> <corpus> <V> <G> <report dir> <config>
  local model=$1 C=$2 V=$3 G=$4 R=$5 cfg=$6
  export VERIFIER_CONFIG=$cfg
  serve "$model"
  for s in direct direct-swapped; do say "verify $V $s s0"; $PY -m verifier.harness.verify --corpus "$C" --run-id "$V" --strategy "$s" --seeds 0; done
  $PY -m verifier.analysis.report --run-id "$V" --out "reports/$R" >/dev/null
  for s in selftest diffref-v2; do say "generate $G $s s0-2"; $PY -m verifier.harness.exec_verify generate --corpus "$C" --run-id "$G" --strategy "$s" --seeds 0 1 2; done
  if [ ! -s "results/$G/exec_records.jsonl" ]; then
    echo "--strategies selftest-v2 diffref-v2" > "results/$G/exec_args.txt"
    echo "$cfg" > "results/$G/verifier_config.txt"
    push_files "exec/$G" "Data: $G artefacts" "results/$G/log.jsonl" "results/$G/verify_meta.json" \
      "results/$G/exec_args.txt" "results/$G/verifier_config.txt" "results/$C/corpus.jsonl"
    local id; id=$(ci_wait "exec/$G"); say "exec run $id ok"
    local tmp; tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$G" -D "$tmp"
    cp "$tmp"/exec_records.jsonl "$tmp"/artefact_checks.jsonl "results/$G/"
  fi
  $PY -m verifier.harness.exec_verify merge --run-id "$G" --into "$V"
  $PY -m verifier.analysis.report --run-id "$V" --out "reports/$R" >/dev/null
  $PY -m verifier.analysis.selection --run-id "$V" --out "reports/$R" >/dev/null
  $PY -m verifier.analysis.compare --run-id "$V" --a diffref-v2 --b direct-swapped --seed 0 --out "reports/$R/compare_diffref_vs_swapped.json" >/dev/null
  say "done $V"
}

# ---- 1. 14B verifier on the pilot corpus ----
verify_and_exec 14b pilot-mac-q15b verify-pilot-mac-x14b gen-pilot-mac-x14b pilot-mac-x14b configs/pilot_local.toml

# ---- 2. MBPP+ 100-problem sample ----
M=mbpp100-mac-q15b
export VERIFIER_CONFIG=configs/mbpp_local.toml
if [ ! -s "results/$M/corpus.jsonl" ]; then
  serve 1.5b
  say "generate $M (MBPP+, 100 problems, seed 2026)"
  $PY -m verifier.corpus.build generate --run-id "$M" --backend openai --sample 100
  echo "configs/mbpp_local.toml" > "results/$M/verifier_config.txt"
  push_files "data/$M" "Data: $M generation log" "results/$M/log.jsonl" "results/$M/problems.json" "results/$M/verifier_config.txt"
  id=$(ci_wait "data/$M"); say "label run $id ok"
  tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "corpus-$M" -D "$tmp"
  for f in corpus.jsonl corpus_meta.json ground_truth_report.json label_host.txt; do cp "$tmp/$f" "results/$M/"; done
fi
$PY - "$M" <<'EOF'
import json, sys
m = json.load(open(f"results/{sys.argv[1]}/corpus_meta.json"))
rate = m["n_correct"] / m["n_candidates"]
print(f"corpus: {m['n_correct']}/{m['n_candidates']} correct ({rate:.1%}); failures {m['failure_categories']}")
if not 0.10 <= rate <= 0.90:
    sys.exit("CLASS BALANCE OUTSIDE 10-90%: stopping")
EOF
verify_and_exec 7b "$M" verify-mbpp100-mac-x7b gen-mbpp100-mac-x7b mbpp100-mac-x7b configs/mbpp_local.toml
bash scripts/serve_mac.sh stop || true
say "QUEUE ALL DONE"
