#!/usr/bin/env bash
# Re-label mbpp100 with the Mbpp/255,392 exclusion (b4c9685) on data-r2/, then resume chains.
set -euo pipefail
WT=/Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
cd "$WT"
M=mbpp100-mac-q15b
BR="data-r2/$M"
idx=$(mktemp)
GIT_INDEX_FILE=$idx git read-tree HEAD
GIT_INDEX_FILE=$idx git update-index --add "results/$M/log.jsonl" "results/$M/problems.json" "results/$M/verifier_config.txt"
tree=$(GIT_INDEX_FILE=$idx git write-tree)
commit=$(git commit-tree "$tree" -p HEAD -m "Data: $M generation log (re-label with MBPP exclusions)")
rm -f "$idx"
git push -q origin "$commit:refs/heads/$BR" 2>&1 | grep -v "^remote:" || true
echo "pushed $BR ($commit) $(date +%H:%M)"
id=""
for _ in $(seq 60); do
  id=$(gh run list -R Saiharshaa/FYP -b "$BR" -L 1 --json databaseId -q '.[0].databaseId'); [ -n "$id" ] && break; sleep 5
done
echo "label run $id"
if ! gh run watch "$id" -R Saiharshaa/FYP --exit-status --interval 30 >/dev/null 2>&1; then
  echo "MBPP RELABEL FAILED"; gh run view "$id" -R Saiharshaa/FYP --log-failed 2>&1 | tail -30; exit 1
fi
tmp=$(mktemp -d)
gh run download "$id" -R Saiharshaa/FYP -n "corpus-$M" -D "$tmp"
for f in corpus.jsonl corpus_meta.json ground_truth_report.json label_host.txt; do cp "$tmp/$f" "results/$M/"; done
.venv/bin/python -c "import json; m=json.load(open('results/$M/corpus_meta.json')); print('corpus', m['n_correct'], '/', m['n_candidates'], m['failure_categories'])"
nohup caffeinate -i bash /Users/saiharshav/.claude/jobs/b5c085ef/tmp/queue_chain.sh > results/queue_chain.out 2>&1 &
sleep 5
nohup caffeinate -i bash /Users/saiharshav/.claude/jobs/b5c085ef/tmp/lcb_chain.sh > results/lcb_chain.out 2>&1 &
echo "queue + lcb chains restarted $(date +%H:%M)"
