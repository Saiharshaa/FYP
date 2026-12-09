#!/usr/bin/env bash
# Held-out confirmation run (pre-registered b45a55b). Resumable: every stage
# resumes from its log; pushes use a temp index (no checkout, no force).
set -euo pipefail
WT=/Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
cd "$WT"
export VERIFIER_CONFIG=configs/heldout_local.toml VERIFIER_BASE_URL=http://127.0.0.1:8080/v1
PY=.venv/bin/python
C=heldout-mac-q15b; V=verify-heldout-mac-x7b; G=gen-heldout-mac-x7b
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }

serve() {
  if [ "$1" = 1.5b ]; then export FILE=qwen2.5-coder-1.5b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-1.5b-instruct-q4km
  else export FILE=qwen2.5-coder-7b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-7b-instruct-q4km; fi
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
ci_wait() {  # ci_wait <branch> -> run id after success
  local id=""
  for _ in $(seq 60); do
    id=$(gh run list -R Saiharshaa/FYP -b "$1" -L 1 --json databaseId -q '.[0].databaseId'); [ -n "$id" ] && break; sleep 5
  done
  gh run watch "$id" -R Saiharshaa/FYP --exit-status --interval 30 >/dev/null 2>&1 || {
    say "CI FAILED $1 ($id)"; gh run view "$id" -R Saiharshaa/FYP --log-failed 2>&1 | tail -30; exit 1; }
  echo "$id"
}

# ---- A: corpus generation (1.5B) ----
if [ ! -s "results/$C/corpus.jsonl" ]; then
  serve 1.5b
  say "A: generate $C"
  $PY -m verifier.corpus.build generate --run-id "$C" --backend openai
  # ---- B: label on CI ----
  push_files "data/$C" "Data: $C generation log" "results/$C/log.jsonl" "results/$C/problems.json"
  id=$(ci_wait "data/$C"); say "B: label run $id ok"
  tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "corpus-$C" -D "$tmp"
  for f in corpus.jsonl corpus_meta.json ground_truth_report.json label_host.txt; do cp "$tmp/$f" "results/$C/"; done
fi
$PY - "$C" <<'EOF'
import json, sys
m = json.load(open(f"results/{sys.argv[1]}/corpus_meta.json"))
rate = m["n_correct"] / m["n_candidates"]
print(f"corpus: {m['n_correct']}/{m['n_candidates']} correct ({rate:.1%}); failures {m['failure_categories']}")
if not 0.10 <= rate <= 0.90:
    sys.exit("CLASS BALANCE OUTSIDE 10-90%: stopping")
EOF

# ---- C: 7B verification + artefacts ----
serve 7b
for s in direct direct-swapped; do say "C: verify $s s0"; $PY -m verifier.harness.verify --corpus "$C" --run-id "$V" --strategy "$s" --seeds 0; done
$PY -m verifier.analysis.report --run-id "$V" --out "reports/heldout-mac-x7b" >/dev/null; say "interim report (direct, direct-swapped)"
for s in selftest diffref-v2; do say "C: generate $s s0-2"; $PY -m verifier.harness.exec_verify generate --corpus "$C" --run-id "$G" --strategy "$s" --seeds 0 1 2; done
bash scripts/serve_mac.sh stop || true

# ---- D: execute on CI, merge, report ----
if [ ! -s "results/$G/exec_records.jsonl" ]; then
  echo "--strategies selftest-v2 diffref-v2" > "results/$G/exec_args.txt"
  push_files "exec/$G" "Data: $G artefacts" "results/$G/log.jsonl" "results/$G/verify_meta.json" \
    "results/$G/exec_args.txt" "results/$C/corpus.jsonl"
  id=$(ci_wait "exec/$G"); say "D: exec run $id ok"
  tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$G" -D "$tmp"
  cp "$tmp"/exec_records.jsonl "$tmp"/artefact_checks.jsonl "results/$G/"
fi
$PY -m verifier.harness.exec_verify merge --run-id "$G" --into "$V"
$PY -m verifier.analysis.report --run-id "$V" --out "reports/heldout-mac-x7b" >/dev/null
$PY -m verifier.analysis.selection --run-id "$V" --out "reports/heldout-mac-x7b" >/dev/null
$PY -m verifier.analysis.compare --run-id "$V" --a diffref-v2 --b direct-swapped --seed 0 --out reports/heldout-mac-x7b/compare_H1H2.json >/dev/null
say "ALL DONE"
