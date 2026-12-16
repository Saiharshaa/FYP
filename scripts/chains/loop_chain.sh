#!/usr/bin/env bash
# Experiment 3 (pre-registered be48b38, L1-L4): generate-verify-repair loop, coder Claude Haiku, up to 2 repairs.
# Starts after experiment 2 (gen_haiku_chain.sh) has produced round-0 labels and verdicts.
set -uo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python
export GH_TOKEN=$(gh auth token --user Saiharshaa)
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

reuse() {  # reuse <src gen run> <new gen run> <corpus> <config> <verify run>
  local SRC=$1 G=$2 C=$3 CFG=$4 V=$5
  mkdir -p "results/$G"
  $PY - "$SRC" "$G" "$C" <<'PYEOF'
import json, sys
src, g, c = sys.argv[1:]
with open(f"results/{g}/log.jsonl", "w") as out:
    for line in open(f"results/{src}/log.jsonl"):
        r = json.loads(line)
        if r["strategy"] == "diffref-v2":
            r["run_id"] = g
            out.write(json.dumps(r) + "\n")
meta = json.load(open(f"results/{src}/verify_meta.json"))
meta.update(run_id=g, corpus_run=c, reused_from=src)
meta["strategies"] = {"diffref-v2": meta["strategies"]["diffref-v2"]}
json.dump(meta, open(f"results/{g}/verify_meta.json", "w"), indent=2)
PYEOF
  echo "--strategies diffref-v2" > "results/$G/exec_args.txt"
  echo "$CFG" > "results/$G/verifier_config.txt"
  push_files "exec-haiku/$G" "Data: $G (existing references on Haiku candidates)" "results/$G/log.jsonl" "results/$G/verify_meta.json" \
    "results/$G/exec_args.txt" "results/$G/verifier_config.txt" "results/$C/corpus.jsonl"
  local id; id=$(ci_wait "exec-haiku/$G") || exit 1; say "exec run $id ok ($G)"
  local tmp; tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$G" -D "$tmp"
  cp "$tmp"/exec_records.jsonl "results/$G/"
  [ -f "$tmp/artefact_checks.jsonl" ] && cp "$tmp/artefact_checks.jsonl" "results/$G/" || true
  VERIFIER_CONFIG=$CFG $PY -m verifier.harness.exec_verify merge --run-id "$G" --into "$V"
}

while pgrep -f "scripts/chains/gen_haiku_chain.sh" >/dev/null; do sleep 60; done
grep -q "HAIKU GEN ALL DONE" results/gen_haiku_chain.out || { say "experiment 2 did not finish; stopping"; exit 1; }
$PY scripts/loop/loop.py init
# key | base corpus | config | existing 7B refs | existing Opus refs
KEYS=("heldout|heldout-haiku-gen|configs/heldout_local.toml|gen-heldout-mac-x7b|gen-heldout-claude"
      "lcb|lcb50-haiku-gen|configs/lcb_local.toml|gen-lcb50-mac-x7b|gen-lcb50-claude")
for ROUND in 1 2; do
  $PY scripts/loop/loop.py make-repairs --round $ROUND
  ACTIVE=()
  for k in "${KEYS[@]}"; do
    IFS='|' read -r K BASE CFG G7 GO <<< "$k"
    T=results/loop/tasks-r$ROUND-$K.json
    n=$($PY -c "import json; print(len(json.load(open('$T'))))")
    [ "$n" -eq 0 ] && continue
    ACTIVE+=("$k")
    VERIFIER_MODEL=claude-haiku-5-5 VERIFIER_CONFIG=$CFG $PY -m verifier.harness.claude_batch submit --kind tasks \
      --tasks-file "$T" --corpus "$BASE" --run-id "loop-r$ROUND-$K" --strategy gen
  done
  for k in "${ACTIVE[@]}"; do
    IFS='|' read -r K BASE CFG G7 GO <<< "$k"; C=loop-r$ROUND-$K; export VERIFIER_CONFIG=$CFG
    $PY -m verifier.harness.claude_batch collect --run-id "$C" --wait --poll-s 30 || exit 1
    echo "$CFG" > "results/$C/verifier_config.txt"
    push_files "data-loop/$C" "Data: $C (repair candidates)" "results/$C/log.jsonl" "results/$C/problems.json" "results/$C/verifier_config.txt"
    id=$(ci_wait "data-loop/$C") || exit 1; say "label run $id ok ($C)"
    tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "corpus-$C" -D "$tmp"
    for f in corpus.jsonl corpus_meta.json ground_truth_report.json label_host.txt; do cp "$tmp/$f" "results/$C/" 2>/dev/null; done
    VERIFIER_MODEL=claude-opus-5-5 $PY -m verifier.harness.claude_batch submit --kind verify --corpus "$C" --run-id "verify-$C-xopus" --strategy direct-swapped --seeds 0
  done
  bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true
  export FILE=qwen2.5-coder-7b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-7b-instruct-q4km
  bash scripts/serve_mac.sh start
  . scripts/mac7b_env.sh
  for k in "${ACTIVE[@]}"; do
    IFS='|' read -r K BASE CFG G7 GO <<< "$k"; C=loop-r$ROUND-$K
    VERIFIER_CONFIG=$CFG $PY -m verifier.harness.verify --corpus "$C" --run-id "verify-$C-x7b" --strategy direct-swapped --seeds 0 || exit 1
  done
  bash scripts/serve_mac.sh stop || true
  for k in "${ACTIVE[@]}"; do
    IFS='|' read -r K BASE CFG G7 GO <<< "$k"; C=loop-r$ROUND-$K
    VERIFIER_CONFIG=$CFG $PY -m verifier.harness.claude_batch collect --run-id "verify-$C-xopus" --wait --poll-s 30 || exit 1
    reuse "$G7" "gen-$C-x7b" "$C" "$CFG" "verify-$C-x7b"
    reuse "$GO" "gen-$C-xopus" "$C" "$CFG" "verify-$C-xopus"
  done
  $PY scripts/loop/loop.py update --round $ROUND
done
$PY scripts/loop/loop.py report
say "LOOP ALL DONE"
