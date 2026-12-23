#!/usr/bin/env bash
# Extension of B1g/B2g/B4g to the 126 remaining MBPP+ problems (registered 2026-12-22). Waits for subtle_chain.sh.
# Prints no verdicts: labels are screened by hand before any result is read.
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python
CFG=configs/mbpp_rest.toml
export VERIFIER_BASE_URL=http://127.0.0.1:8080/v1 VERIFIER_CONFIG=$CFG
C=mbpp126-rest-q15b; V7=verify-mbpp126-rest-x7b; G7=gen-mbpp126-rest-x7b; V14=verify-mbpp126-rest-x14b; R=reports/mbpp126-rest
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
. scripts/chains/lib_push.sh
serve() {
  export FILE=qwen2.5-coder-$1-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-$1-instruct-q4km
  export VERIFIER_MODEL=$ALIAS
  if ! curl -fs http://127.0.0.1:8080/v1/models 2>/dev/null | grep -q "\"$ALIAS\""; then
    bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true; sleep 2
    bash scripts/serve_mac.sh start
  fi
}
until grep -q "SUBTLE ALL DONE" results/subtle_chain.out; do
  pgrep -f scripts/chains/subtle_chain.sh >/dev/null || { say "subtle_chain stopped early"; exit 1; }; sleep 60
done
if [ ! -s "results/$C/corpus.jsonl" ]; then
  serve 1.5b
  say "generate $C (126 remaining MBPP+ problems)"
  $PY -m verifier.corpus.build generate --run-id "$C" --backend openai --sample 126
  $PY -c "
import json,sys
new=set(json.load(open('results/$C/problems.json'))); used=set(json.load(open('results/mbpp100-mac-q15b/problems.json')))|set(json.load(open('results/mbpp150-unseen-q15b/problems.json')))
assert len(new)==126 and not new & used, 'OVERLAP WITH USED PROBLEMS'"
  echo "$CFG" > "results/$C/verifier_config.txt"
  push_files "data/$C" "Data: $C generation log" "results/$C/log.jsonl" "results/$C/problems.json" "results/$C/verifier_config.txt"
  id=$(ci_wait "data/$C"); say "label run $id ok"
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
serve 7b
say "7B direct-swapped s0"; $PY -m verifier.harness.verify --corpus "$C" --run-id "$V7" --strategy direct-swapped --seeds 0
say "7B diffref-v2 s0 artefacts"; $PY -m verifier.harness.exec_verify generate --corpus "$C" --run-id "$G7" --strategy diffref-v2 --seeds 0
if [ ! -s "results/$G7/exec_records.jsonl" ]; then
  echo "--strategies diffref-v2" > "results/$G7/exec_args.txt"; echo "$CFG" > "results/$G7/verifier_config.txt"
  push_files "exec/$G7" "Data: $G7 artefacts" "results/$G7/log.jsonl" "results/$G7/verify_meta.json" \
    "results/$G7/exec_args.txt" "results/$G7/verifier_config.txt" "results/$C/corpus.jsonl"
fi
serve 14b
say "14B direct-swapped s0 (CI executes the references meanwhile)"
$PY -m verifier.harness.verify --corpus "$C" --run-id "$V14" --strategy direct-swapped --seeds 0
bash scripts/serve_mac.sh stop || true
if [ ! -s "results/$G7/exec_records.jsonl" ]; then
  id=$(ci_wait "exec/$G7"); say "exec run $id ok"
  tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$G7" -D "$tmp"
  cp "$tmp"/exec_records.jsonl "$tmp"/artefact_checks.jsonl "results/$G7/"
fi
$PY -m verifier.harness.exec_verify merge --run-id "$G7" --into "$V7"
$PY -m verifier.analysis.report --run-id "$V7" --out "$R/x7b" >/dev/null
$PY -m verifier.analysis.report --run-id "$V14" --out "$R/x14b" >/dev/null
say "EXTENSION ALL DONE"
