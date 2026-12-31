#!/usr/bin/env bash
# Two agents in OpenClaw (src/verifier/harness/team.py): a coder writes, the printed examples and the verifier's saved references check, and a rejected
# answer is asked again, at most twice. Team a: the 1.5B writes; team b: the 7B writes. While GitHub checks one team's answers, the other team writes.
#   team_chain.sh pilot    the rehearsal on the 40 pilot problems (references of openclaw_agent_pilot_chain.sh), about 1 h
#   team_chain.sh he       the 123 held-out problems (references of openclaw_agent_chain.sh, seeds 6 to 8), about 4 h
# Saved answers and finished GitHub runs are skipped, so it can be started again at any time. Model-written code runs in CI only.
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python
KEY=$1
case $KEY in
  pilot) C=pilot-mac-q15b; export VERIFIER_CONFIG=configs/pilot_local.toml ;;
  he) C=heldout-mac-q15b; export VERIFIER_CONFIG=configs/heldout_local.toml ;;
  *) echo "pilot or he" >&2; exit 2 ;;
esac
export PYTHONPATH=src CTX=16384
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
. scripts/chains/lib_push.sh
there() { git ls-remote --exit-code origin "refs/heads/$1" >/dev/null; }
serve() {  # serve FILE ALIAS
  export FILE=$1 ALIAS=$2
  if ! curl -fs http://127.0.0.1:8080/v1/models 2>/dev/null | grep -q "\"$ALIAS\""; then
    bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true; sleep 2
    bash scripts/serve_mac.sh start
  fi
}
coder() { if [ "$1" = a ]; then serve qwen2.5-coder-1.5b-instruct-q4_k_m.gguf qwen2.5-coder-1.5b-instruct-q4km; else serve qwen2.5-coder-7b-instruct-q4_k_m.gguf qwen2.5-coder-7b-instruct-q4km; fi; }
send() {  # send RUN CORPUS: saved references or examples against programs
  if [ ! -e "results/$1/exec_records.jsonl" ] && ! there "exec-team/$1"; then
    push_files "exec-team/$1" "Data: $1" "results/$1/log.jsonl" "results/$1/verify_meta.json" "results/$1/exec_args.txt" "results/$1/verifier_config.txt" "results/$2/corpus.jsonl"
  fi
}
fetch() {  # fetch RUN BRANCH ARTIFACT FILE ...: wait for a GitHub run and save its files, the last one being the sign that all are there
  local run=$1 br=$2 art=$3 last id tmp f; shift 3; last=${!#}
  if [ ! -e "results/$run/$last" ]; then
    id=$(ci_wait "$br"); say "CI run $id finished ($run)"
    tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "$art" -D "$tmp"
    for f in "$@"; do cp "$tmp/$f" "results/$run/"; done
  fi
}
write() {  # write TEAM ROUND: the coder's answers, sent to be labelled
  local run=team-$1-$KEY-r$2 g
  if [ ! -e "results/$run/corpus.jsonl" ] && ! there "data-team/$run"; then
    say "$run: $($PY -m verifier.harness.team todo "$run")"
    coder "$1"; $PY openclaw/run_coder.py skill --corpus "$C" --run-id "$run" --jobs 4
    if [ -s "results/$run/log.jsonl" ]; then
      echo "$VERIFIER_CONFIG" > "results/$run/verifier_config.txt"
      push_files "data-team/$run" "Data: $run (answers of the coder agent)" "results/$run/log.jsonl" "results/$run/verifier_config.txt"
    else  # nobody is asked again
      mkdir -p "results/$run"; touch "results/$run/corpus.jsonl"
      for g in "gen-examples-$run" "gen-$run-x7b"; do mkdir -p "results/$g"; touch "results/$g/exec_records.jsonl"; done
    fi
  fi
}
check() {  # check TEAM ROUND: labels, then the two steps
  local run=team-$1-$KEY-r$2 g
  fetch "$run" "data-team/$run" "corpus-$run" corpus_meta.json ground_truth_report.json corpus.jsonl
  if [ ! -e "results/gen-examples-$run/exec_records.jsonl" ] || [ ! -e "results/gen-$run-x7b/exec_records.jsonl" ]; then $PY -m verifier.harness.team checks "$run"; fi
  for g in "gen-examples-$run" "gen-$run-x7b"; do send "$g" "$run"; done
  for g in "gen-examples-$run" "gen-$run-x7b"; do fetch "$g" "exec-team/$g" "exec-$g" artefact_checks.jsonl exec_records.jsonl; done
}

if [ -s "reports/team/$KEY.json" ]; then say "finished before"; exit 0; fi
R=refs-team-$KEY
if [ "$KEY" = pilot ]; then  # its chain only sends the references to GitHub
  V=gen-pilot-mac-x7b-openclaw-agent; fetch "$V" "exec-ocskill/$V" "exec-$V" exec_records.jsonl artefact_checks.jsonl
fi
if [ ! -e "results/gen-examples-$R/exec_records.jsonl" ]; then $PY -m verifier.harness.team references "$KEY"; send "gen-examples-$R" "$R"; fi
write a 0; ( check a 0 ) & a=$!
write b 0; ( check b 0 ) & b=$!
fetch "gen-examples-$R" "exec-team/gen-examples-$R" "exec-gen-examples-$R" artefact_checks.jsonl exec_records.jsonl
for r in 1 2; do
  wait $a; write a $r; ( check a $r ) & a=$!
  wait $b; write b $r; ( check b $r ) & b=$!
done
coder b  # the 7B also reads every first answer, as a reviewer in such a system usually would (the harness's two prompts, seed 0)
for t in a b; do
  run=team-$t-$KEY-r0; say "the 7B reads $run"
  for how in direct-swapped direct; do VERIFIER_BASE_URL=http://127.0.0.1:8080/v1 VERIFIER_MODEL=$ALIAS $PY -m verifier.harness.verify --corpus "$run" --run-id "verify-$run-x7b" --strategy "$how" --seeds 0; done
done
bash scripts/serve_mac.sh stop || true
wait $a; wait $b
$PY -m verifier.analysis.team "$KEY" --out reports/team
say "TEAM RUN DONE ($KEY)"
