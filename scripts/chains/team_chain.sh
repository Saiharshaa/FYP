#!/usr/bin/env bash
# Agents that write and agents that check in OpenClaw (O9; src/verifier/harness/team.py). The 7B and DeepSeek write, the printed examples and the saved
# references of both check, and a rejected answer is asked again, at most twice. While GitHub checks one writer's answers, the other one writes.
#   team_chain.sh pilot    the rehearsal: 40 pilot problems, one start (the 7B's references come from openclaw_agent_pilot_chain.sh)
#   team_chain.sh he       the 123 held-out problems, three starts (the 7B's references come from openclaw_steps_chain.sh)
# DeepSeek's chat format has no place for tools, so openclaw/no_tools_adapter.py loads the skill for it. Needs 12 GB for DeepSeek. Saved answers and finished GitHub runs are skipped, so it can be started again at any time. Model-written code runs in CI only.
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python
KEY=$1
case $KEY in
  pilot) S=pilot; export VERIFIER_CONFIG=configs/pilot_local.toml ;;
  he) S=heldout; export VERIFIER_CONFIG=configs/heldout_local.toml ;;
  *) echo "pilot or he" >&2; exit 2 ;;
esac
export PYTHONPATH=src
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
. scripts/chains/lib_push.sh
. scripts/chains/lib_sleep.sh
there() { git ls-remote --exit-code origin "refs/heads/$1" >/dev/null; }
# DeepSeek often fills its reply with long lists of inputs. With ngram-simple the server guesses text that repeats, and the model confirms or replaces every
# word of the guess, so it still writes each word itself (notebook, 2026-12-31).
serve() {  # serve MODEL, with as many turns at once as slots_chain.sh found best (DeepSeek at most two: a turn's context takes five times as much memory)
  case $1 in
    x7b) unset LLAMA_ARG_SPEC_TYPE; export FILE=qwen2.5-coder-7b-instruct-q4_k_m.gguf ALIAS=qwen2.5-coder-7b-instruct-q4km SLOTS=$(cat results/slots/x7b 2>/dev/null || echo 4); CTX=$((SLOTS * 8192)) JOBS=$SLOTS ;;
    xds) export LLAMA_ARG_SPEC_TYPE=ngram-simple FILE=DeepSeek-Coder-V2-Lite-Instruct-Q4_K_M.gguf ALIAS=deepseek-coder-v2-lite-instruct-q4km SLOTS=$(cat results/slots/xds 2>/dev/null || echo 1); CTX=$((SLOTS * 7168)) JOBS=$((SLOTS + 1)) ;;
  esac
  export SLOTS CTX
  if ! curl -fs http://127.0.0.1:8080/v1/models 2>/dev/null | grep -q "\"$ALIAS\""; then
    bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true; sleep 2
    bash scripts/serve_mac.sh start
  fi
}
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
write() {  # write MODEL ROUND: a writer's answers, sent to be labelled
  local run=team-$1-$KEY-r$2 g
  if [ ! -e "results/$run/corpus.jsonl" ] && ! there "data-team/$run"; then
    say "$run: $($PY -m verifier.harness.team todo "$run")"
    serve "$1"; ask "$run" $PY openclaw/run_team.py "$run" --jobs $JOBS --timeout 1200
    if [ -s "results/$run/log.jsonl" ]; then
      echo "$VERIFIER_CONFIG" > "results/$run/verifier_config.txt"
      push_files "data-team/$run" "Data: $run (answers of a writer agent)" "results/$run/log.jsonl" "results/$run/verifier_config.txt"
    else  # nobody is asked again
      mkdir -p "results/$run"; touch "results/$run/corpus.jsonl"
      for g in "gen-examples-$run" "gen-$run-x7b" "gen-$run-xds"; do mkdir -p "results/$g"; touch "results/$g/exec_records.jsonl"; done
    fi
  fi
}
check() {  # check MODEL ROUND: labels, then the two steps with both checkers
  local run=team-$1-$KEY-r$2 g
  fetch "$run" "data-team/$run" "corpus-$run" corpus_meta.json ground_truth_report.json corpus.jsonl
  for g in "gen-examples-$run" "gen-$run-x7b" "gen-$run-xds"; do
    if [ ! -e "results/$g/exec_records.jsonl" ]; then $PY -m verifier.harness.team checks "$run" >/dev/null; break; fi
  done
  for g in "gen-examples-$run" "gen-$run-x7b" "gen-$run-xds"; do send "$g" "$run"; done
  for g in "gen-examples-$run" "gen-$run-x7b" "gen-$run-xds"; do fetch "$g" "exec-team/$g" "exec-$g" artefact_checks.jsonl exec_records.jsonl; done
}

if [ -s "reports/team/$KEY.json" ]; then say "finished before"; exit 0; fi
if [ "$KEY" = he ] && ! grep -q '"O9"' src/verifier/analysis/multiplicity.py; then say "O9 is not registered yet, so this run does not start"; exit 1; fi
R=refs-team-$KEY; DS=gen-$S-mac-xds-openclaw-steps
trap 'kill ${ADAPTER:-} 2>/dev/null || true; bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true' EXIT
if ! $PY -m verifier.harness.team references "$KEY" >/dev/null 2>&1; then
  say "DeepSeek's references"; serve xds; mkdir -p "results/$DS"
  $PY openclaw/no_tools_adapter.py --log "results/$DS/adapter.jsonl" & ADAPTER=$!
  sleep 2
  ask "$DS" $PY openclaw/run_team.py "$DS" --jobs $JOBS --timeout 1200
  kill $ADAPTER 2>/dev/null || true
  $PY -m verifier.harness.team references "$KEY"  # stops here if a reference is missing, the 7B's included
fi
send "gen-examples-$R" "$R"
write xds 0; ( check xds 0 ) & a=$!
write x7b 0; ( check x7b 0 ) & b=$!
fetch "gen-examples-$R" "exec-team/gen-examples-$R" "exec-gen-examples-$R" artefact_checks.jsonl exec_records.jsonl
for r in 1 2; do
  wait $a; write xds $r; ( check xds $r ) & a=$!
  wait $b; write x7b $r; ( check x7b $r ) & b=$!
done
bash scripts/serve_mac.sh stop || true
# The last checks run on GitHub for about 25 minutes. A process of its own waits for them and writes the report, so that the next chain can use the Mac.
( while kill -0 "$a" 2>/dev/null || kill -0 "$b" 2>/dev/null; do sleep 10; done
  if $PY -m verifier.analysis.team "$KEY" --out reports/team; then say "TEAM RUN DONE ($KEY)"; else say "TEAM RUN NOT FINISHED ($KEY)"; fi ) &
say "all answers are written; the last checks and the report follow in the background"
