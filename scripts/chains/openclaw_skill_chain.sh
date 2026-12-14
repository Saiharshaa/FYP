#!/usr/bin/env bash
# Experiment 1 (pre-registered 4dc5744, O1-O2): Claude Haiku in OpenClaw loads the diffref-oracle skill itself.
set -euo pipefail
cd /Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier
PY=.venv/bin/python
export VERIFIER_CONFIG=configs/heldout_local.toml
export GH_TOKEN=$(gh auth token --user Saiharshaa)
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
C=heldout-mac-q15b; V=verify-heldout-claude-haiku; G=gen-heldout-haiku-openclaw-skill; R=heldout-claude-haiku
say "starting OpenClaw skill run (Claude Haiku)"
$PY openclaw/run_diffref_pilot.py --mode skill --config openclaw/openclaw-claude.json5 --strategy diffref-openclaw-skill \
  --model claude-haiku-5-5 --corpus "$C" --run-id "$G" --seeds 0 1 2 --timeout 300
echo "--strategies diffref-openclaw-skill" > "results/$G/exec_args.txt"
echo "configs/heldout_local.toml" > "results/$G/verifier_config.txt"
push_files "exec-ocskill/$G" "Data: $G OpenClaw skill artefacts" "results/$G/log.jsonl" "results/$G/verify_meta.json" \
  "results/$G/exec_args.txt" "results/$G/verifier_config.txt" "results/$C/corpus.jsonl"
id=$(ci_wait "exec-ocskill/$G"); say "exec run $id ok"
tmp=$(mktemp -d); gh run download "$id" -R Saiharshaa/FYP -n "exec-$G" -D "$tmp"
cp "$tmp"/exec_records.jsonl "results/$G/"
[ -f "$tmp/artefact_checks.jsonl" ] && cp "$tmp/artefact_checks.jsonl" "results/$G/" || true
$PY -m verifier.harness.exec_verify merge --run-id "$G" --into "$V"
$PY -m verifier.analysis.report --run-id "$V" --out "reports/$R" >/dev/null
$PY -m verifier.analysis.selection --run-id "$V" --out "reports/$R" >/dev/null
$PY -m verifier.analysis.compare --run-id "$V" --a diffref-openclaw-skill --b diffref-v2 --seeds 0 1 2 --out "reports/$R/compare_O2_openclaw_skill.json" >/dev/null
say "OPENCLAW SKILL ALL DONE"
