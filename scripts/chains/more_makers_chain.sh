#!/usr/bin/env bash
# Three more open verifiers, from Google, Mistral and Microsoft, on the 123 held-out problems (V1-V6 and E3-E5, registered on 2026-12-31;
# src/verifier/analysis/more_makers.py). About 5 to 7 hours of model time for each. Same prompts and settings as the earlier open verifiers.
#   more_makers_chain.sh [xgemma xministral xphi]    a short format test on five practice problems, then reading in both orders (seed 0) and references (seeds 0, 1)
#   more_makers_chain.sh fetch                       no model: wait for the sandbox, grade the references as programs, run the examples on them, score
# Saved answers are skipped, so it can be started again at any time. Model-written code runs in CI only.
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python; C=heldout-mac-q15b; ALL="xgemma xministral xphi"
export PYTHONPATH=src VERIFIER_BASE_URL=http://127.0.0.1:8080/v1
export VERIFIER_PAUSE_BELOW=25   # without a charger the run waits at 25% battery (src/verifier/harness/power.py)
export LLAMA_ARG_REASONING=off   # Gemma can reason before it answers. The earlier open verifiers cannot, so it is switched off. The other two have no such mode.
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
. scripts/chains/lib_push.sh

format_test() {  # format_test MODEL: 20 programs in both orders and five references, all from the pilot. Writes the reason to LEFT_OUT if the replies cannot be used
  $PY - <<'EOF'
import json
from pathlib import Path
rows = [json.loads(x) for x in open("results/pilot-mac-q15b/corpus.jsonl")]
first = sorted({r["problem_id"] for r in rows}, key=lambda p: int(p.split("/")[1]))[:5]
d = Path("results/format-test-makers"); d.mkdir(exist_ok=True)
(d / "corpus.jsonl").write_text("".join(json.dumps(r) + "\n" for p in first for r in [r for r in rows if r["problem_id"] == p][:4]))
(d / "corpus_meta.json").write_text(Path("results/pilot-mac-q15b/corpus_meta.json").read_text())
EOF
  export VERIFIER_CONFIG=configs/pilot_local.toml
  for s in direct-swapped direct; do $PY -m verifier.harness.verify --corpus format-test-makers --run-id "format-test-$1" --strategy $s --seeds 0; done
  $PY -m verifier.harness.exec_verify generate --corpus format-test-makers --run-id "gen-format-test-$1" --strategy diffref-v2 --seeds 0
  $PY - "$1" <<'EOF'
import ast, json, sys
from pathlib import Path
from verifier.harness.runlog import RunLog
from verifier.strategies import parse_verdict
from verifier.strategies.exec_based import extract_code
x = sys.argv[1]
said = [parse_verdict(r.response) for r in RunLog(f"format-test-{x}", "results").records()]
def fits(text):
    try:
        return {"reference", "gen_inputs"} <= {n.name for n in ast.parse(extract_code(text)).body if isinstance(n, ast.FunctionDef)}
    except SyntaxError:
        return False
refs = [fits(r.response) for r in RunLog(f"gen-format-test-{x}", "results").records()]
print(f"format test {x}: {said.count(None)} of {len(said)} answers without a verdict, {sum(refs)} of {len(refs)} references in the asked form")
if said.count(None) > 0.2 * len(said) or sum(refs) < 3:
    Path(f"results/gen-heldout-mac-{x}").mkdir(exist_ok=True)
    Path(f"results/gen-heldout-mac-{x}/LEFT_OUT").write_text(f"format test: {said.count(None)} of {len(said)} answers without a verdict, {sum(refs)} of {len(refs)} references in the asked form\n")
EOF
  export VERIFIER_CONFIG=configs/heldout_local.toml
}
stop_rule() {  # the rule of 2026-12-05: more than 20% of the reading answers without a verdict
  $PY - "$1" <<'EOF'
import sys
from pathlib import Path
from verifier.harness.runlog import RunLog
from verifier.strategies import parse_verdict
said = [parse_verdict(r.response) for r in RunLog(f"verify-heldout-mac-{sys.argv[1]}", "results").records() if r.strategy in ("direct", "direct-swapped")]
print(f"{len(said)} reading answers, {said.count(None)} without a verdict")
if said.count(None) > 0.2 * len(said):
    Path(f"results/gen-heldout-mac-{sys.argv[1]}/LEFT_OUT").write_text(f"{said.count(None)} of {len(said)} reading answers without a verdict\n")
EOF
}
lines() { grep -c "\"strategy\": \"$2\"" "results/$1/log.jsonl" 2>/dev/null || true; }

ask() {  # ask MODEL
  case $1 in
    xgemma) FILE=gemma-4-12b-it-qat-q4_0.gguf ALIAS=gemma-4-12b-it-qat-q4_0 ;;
    xministral) FILE=Ministral-3-14B-Instruct-2512-Q4_K_M.gguf ALIAS=ministral-3-14b-instruct-2512-q4km ;;
    xphi) FILE=phi-4-Q4_K.gguf ALIAS=phi-4-q4k ;;
    *) echo "unknown model: $1" >&2; exit 2 ;;
  esac
  export FILE ALIAS VERIFIER_MODEL=$ALIAS VERIFIER_CONFIG=configs/heldout_local.toml
  local G=gen-heldout-mac-$1 V=verify-heldout-mac-$1 r d w
  r=$(lines "$G" diffref-v2); d=$(lines "$V" direct); w=$(lines "$V" direct-swapped)
  if [ -s "results/$G/LEFT_OUT" ]; then say "$1 is left out: $(cat "results/$G/LEFT_OUT")"; return 0; fi
  if [ "${r:-0}" -lt 246 ] || [ "${d:-0}" -lt 1230 ] || [ "${w:-0}" -lt 1230 ]; then
    if ! curl -fs http://127.0.0.1:8080/v1/models 2>/dev/null | grep -q "\"$ALIAS\""; then
      bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true; sleep 2
      bash scripts/serve_mac.sh start
    fi
    bash scripts/serve_mac.sh smoke || say "$1: the same seed did not give the same text twice (noted, no reason to stop)"
    if [ ! -s "results/gen-format-test-$1/log.jsonl" ]; then format_test "$1"; fi
    if [ -s "results/$G/LEFT_OUT" ]; then say "$1 is left out: $(cat "results/$G/LEFT_OUT")"; return 0; fi
    mkdir -p "results/$G"
    curl -fs http://127.0.0.1:8080/props > "results/$G/server_props.json"
    curl -fs http://127.0.0.1:8080/apply-template -H 'Content-Type: application/json' -d '{"messages": [{"role": "user", "content": "PROMPT"}]}' > "results/$G/template_example.json"
    say "$1: reading, INCORRECT first"; $PY -m verifier.harness.verify --corpus "$C" --run-id "$V" --strategy direct-swapped --seeds 0
    stop_rule "$1"
    if [ -s "results/$G/LEFT_OUT" ]; then say "$1 is left out: $(cat "results/$G/LEFT_OUT")"; return 0; fi
    say "$1: references, seed 0"; $PY -m verifier.harness.exec_verify generate --corpus "$C" --run-id "$G" --strategy diffref-v2 --seeds 0
    say "$1: reading, CORRECT first"; $PY -m verifier.harness.verify --corpus "$C" --run-id "$V" --strategy direct --seeds 0
    say "$1: references, seed 1"; $PY -m verifier.harness.exec_verify generate --corpus "$C" --run-id "$G" --strategy diffref-v2 --seeds 0 1
    bash scripts/serve_mac.sh stop || true
  fi
  r=$(lines "$G" diffref-v2)
  if [ "$r" -ne 246 ]; then echo "$1: $r references instead of 246, nothing is pushed" >&2; exit 1; fi
  if [ ! -s "results/$G/exec_records.jsonl" ] && ! git ls-remote --exit-code origin "refs/heads/exec/$G" >/dev/null; then
    echo "--strategies diffref-v2" > "results/$G/exec_args.txt"; echo "$VERIFIER_CONFIG" > "results/$G/verifier_config.txt"
    push_files "exec/$G" "Data: $G references" "results/$G/log.jsonl" "results/$G/verify_meta.json" "results/$G/exec_args.txt" "results/$G/verifier_config.txt" "results/$C/corpus.jsonl"
  fi
  say "$1 is done"
}

if [ "${1:-}" = one ]; then ask "$2"; exit 0; fi
if [ "${1:-}" != fetch ]; then
  failed=""
  for x in ${*:-$ALL}; do bash "$0" one "$x" || failed="$failed $x"; done   # a process of its own: one that fails stops at once and does not hold up the others
  bash scripts/serve_mac.sh stop >/dev/null 2>&1 || true
  if [ -n "$failed" ]; then say "not finished:$failed"; exit 1; fi
  say "MORE MAKERS: ALL TURNS DONE"; exit 0
fi

export VERIFIER_CONFIG=configs/heldout_local.toml
use=""; for x in $ALL; do if [ ! -s "results/gen-heldout-mac-$x/LEFT_OUT" ]; then use="$use $x"; fi; done
for x in $use; do
  G=gen-heldout-mac-$x
  if [ ! -s "results/$G/exec_records.jsonl" ]; then
    id=$(ci_wait "exec/$G"); say "CI run $id finished ($x)"
    tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$G" -D "$tmp"
    cp "$tmp"/exec_records.jsonl "$tmp"/artefact_checks.jsonl "results/$G/"
  fi
  $PY -m verifier.harness.exec_verify merge --run-id "$G" --into "verify-heldout-mac-$x"
done
own=$(for x in $use; do echo "own-heldout-$x"; done)
for o in $own; do if [ ! -s "results/$o/log.jsonl" ]; then $PY -m verifier.corpus.own_programs --only "$o"; fi; done
bash scripts/chains/own_chain.sh push $own
if [ ! -s results/gen-examples-refs-makers-he/log.jsonl ]; then $PY -m verifier.analysis.checked_reference prepare refs-makers-he; fi
bash scripts/chains/examples_chain.sh push refs-makers-he
bash scripts/chains/own_chain.sh fetch $own
bash scripts/chains/examples_chain.sh fetch refs-makers-he
if [ "$(echo $use | wc -w)" -eq 3 ]; then bash scripts/chains/shared_mistakes_chain.sh makers; fi
$PY -m verifier.analysis.more_makers --out reports/more-makers
say "MORE MAKERS ALL DONE"
