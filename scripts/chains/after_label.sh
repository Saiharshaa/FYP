#!/usr/bin/env bash
# Wait for the labelling run, download the corpus, guard class balance, start verification.
set -euo pipefail
WT=/Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
RUN=46183260923
cd "$WT"
gh run watch "$RUN" -R Saiharshaa/FYP --exit-status --interval 30 >/dev/null 2>&1 || {
  echo "LABEL RUN FAILED"; gh run view "$RUN" -R Saiharshaa/FYP --log-failed 2>&1 | tail -40; exit 1; }
echo "label run ok"
tmp=$(mktemp -d)
gh run download "$RUN" -R Saiharshaa/FYP -n corpus-pilot-mac-q15b -D "$tmp"
for f in corpus.jsonl corpus_meta.json ground_truth_report.json label_host.txt; do
  [ -f "$tmp/$f" ] && cp "$tmp/$f" results/pilot-mac-q15b/
done
ls -la results/pilot-mac-q15b
.venv/bin/python - <<'EOF'
import json, sys
m = json.load(open("results/pilot-mac-q15b/corpus_meta.json"))
rate = m["n_correct"] / m["n_candidates"]
print(f"corpus: {m['n_correct']}/{m['n_candidates']} correct ({rate:.1%}); failures {m['failure_categories']}")
if not 0.10 <= rate <= 0.90:
    sys.exit("CLASS BALANCE OUTSIDE 10-90%: not starting verification")
EOF
cat results/pilot-mac-q15b/label_host.txt 2>/dev/null || true
nohup bash scripts/run_mac_crossverify.sh > results/crossverify.out 2>&1 &
echo "verification started (pid $!), log results/crossverify.out"
