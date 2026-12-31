# Experiment chains (as run, Nov–Dec 2026)

These are the exact driver scripts that produced every result in `reports/`.
They are kept for provenance and as templates. They hard-code the original worktree path
(`/Users/saiharshav/FYP/.claude/worktrees/mac-7b-verifier`); change the `cd` line before reuse.

Every chain follows the same pattern:

1. **Mac (model calls only):** `scripts/serve_mac.sh start` (llama.cpp, Metal) → `verifier.corpus.build generate`,
   `verifier.harness.verify` or `verifier.harness.exec_verify generate`. Logs go to `results/<run_id>/log.jsonl`
   (resumable).
2. **Push data for execution:** `push_files` builds a commit from a temporary index (`git commit-tree`, no checkout,
   no force) and pushes it to a data branch. The push is retried and checked with `git ls-remote`.
   - `data/<run>` or `data-r2/<run>` → `.github/workflows/label.yml` (labels candidates against EvalPlus / LCB tests)
   - `exec*/<gen_run>` → `.github/workflows/exec-verify.yml` (runs verifier-written tests or references in the
     network-isolated Linux sandbox; reads `exec_args.txt` and `verifier_config.txt`)
3. **CI wait:** poll `gh run view --json status,conclusion` (do not use `gh run watch`; it exits early on long jobs).
4. **Merge and report:** `gh run download`, then `exec_verify merge` → `analysis.report` / `analysis.compare` /
   `analysis.selection`.

Candidate code never runs on the Mac (the sandbox refuses on macOS).

| Script | Produced |
|---|---|
| `after_label.sh`, `after_exec_gen.sh`, `after_exec_v2.sh` | pilot 1.5B/7B, (c)/(d) v1 and v2 (`reports/pilot-mac-*`) |
| `make_heldout.py`, `heldout_chain.sh` | held-out confirmation H1–H3 (`reports/heldout-mac-x7b`) |
| `queue_chain.sh`, `resume_mbpp2.sh` | 14B pilot, MBPP+ 100 (`reports/pilot-mac-x14b`, `reports/mbpp100-mac-x7b`) |
| `lcb_chain.sh`, `lcb_verify.sh`, `lcb_finish.sh` | LiveCodeBench contamination check (`reports/lcb50-mac-x7b`) |
| `perf_chain.sh` | diffref-perf P1/P2 + extra seeds (`reports/diffref-perf`) |
| `ds_chain.sh`, `ds_long.sh`, `check_dedent.py` | DeepSeek X1/X2, truncation diagnosis, diffref-v2-long (`reports/heldout-mac-xds`) |
| `nemoir_chain.sh`, `wait_final.sh` | NemoIR pilot (`reports/pilot-mac-x7b/compare_nemoir_vs_harness.json`) |
| `openclaw_chain.sh`, `openclaw_skill_chain.sh`, `openclaw_skill_finish.sh` | OpenClaw pilot with the 7B, skill with Claude Haiku O1–O2 (`reports/heldout-claude-haiku`) |
| `openclaw_local_skill_chain.sh` | the OpenClaw skill with the 7B through `openclaw/tool_adapter.py`, O3–O4 (`reports/openclaw-skill`) |
| `openclaw_skill_v2_chain.sh` | its second version, in which the call that loads the skill is not sampled (`openclaw/likeliest_call.py`), O5–O6 |
| `openclaw_agent_pilot_chain.sh`, `openclaw_agent_pilot_again_chain.sh` | Pilot check of two repairs of the skill, whole replies on the 40 pilot problems, seeds 0-2; then again the turns that were broken off when the Mac slept |
| `lib_sleep.sh` | `ask`: repeats the turns that `openclaw/lost_turns.py` finds broken off by the Mac's sleep, by its power log |
| `openclaw_steps_chain.sh` | Third version of the skill with the 7B in OpenClaw: one more sentence asks for plain steps. Held-out problems, new seeds 6-8 (O7, O8). Starts only once O7 is registered |
| `openclaw_agent_chain.sh` | The reference strategy as an OpenClaw agent of its own with the 7B: its instructions stand in `AGENTS.md`, and the function name of the task is accepted. Held-out problems, new seeds 9-11 (O11, O12). Called at the end of `openclaw_local_skill_chain.sh`, starts only once O11 is registered |
| `team_as_it_stands_chain.sh pilot`, `he` | After `team_chain.sh`: the printed examples once more on the writers' answers, without the problem's import lines. This amended first step decides O9 and O10. GitHub only |
| `team_chain.sh pilot`, `he` | Agents that write and agents that check in OpenClaw (O9): the 7B and DeepSeek write, the printed examples and both models' references check, and a rejected answer is asked again at most twice |
| `openclaw_strategies_chain.sh skill`, `agent` | The harness's other strategies in OpenClaw with the 7B, as skills or as agents of their own, on the 40 pilot problems (exploratory) |
| `slots_chain.sh` | Two minutes before the OpenClaw runs: how many requests at once pay on this Mac, for each of the two models |
| `shared_mistakes_chain.sh he`, `mbpp` | Who writes, who checks (W1, W2): each model's saved references against the saved programs of all models. GitHub only, no model calls |
| `claude_chain.sh`, `claude_more.sh` | Claude as verifier F1–F3, S1–S3, R1–R2 (`reports/heldout-claude*`, `reports/mbpp100-claude`, `reports/lcb50-claude`) |
| `gen_haiku_chain.sh`, `loop_chain.sh` | code by Claude Haiku G1–G3, repair loop L1–L4 (`reports/haiku-generator`, `reports/repair-loop`) |
| `agree_chain.sh` | output agreement A1 (`reports/agreement`) |
| `subtle_chain.sh`, `subtle_ext_chain.sh`, `seeds_chain.sh`, `x14b_chain.sh` | 276 unused MBPP+ problems: B1–B4, C1–C2, D1–D4, M1–M2 (`reports/mbpp276-unseen*`) |
| `open_models_chain.sh`, `ds_seeds_chain.sh` | DeepSeek on MBPP+ and the 14B on the held-out problems X3, X4, M3, M4 (`reports/open-models`); DeepSeek's seeds 1–2 |
| `more_makers_chain.sh` | three more open verifiers, Gemma 4 12B, Ministral 3 14B and Phi-4, on the held-out problems, V1–V6 and E3–E5 (`reports/more-makers`) |
| `plain_prompt_chain.sh` | the 7B and the 14B asked with CORRECT first where that was missing, X5–X7 (`reports/open-models`) |
| `verdict_odds_chain.sh` | the probabilities of the two verdicts, for reading at its best cut-off (`reports/best-cutoff`) |
| `repair_chain.sh` | generate, verify, repair with the 1.5B as the coder, L5–L7 (`reports/repair-pipeline`) |
| `examples_chain.sh` | the examples in the statements, on every candidate and on the saved references; sandbox only (`reports/statement-examples`, `reports/checked-reference`) |
| `recite_chain.sh` | can the open models recite the problem statements? (`reports/recite`) |
| `reason_swapped_chain.sh` | reasoning with INCORRECT listed first, 7B, held-out problems (`reports/reasoning-order`) |
| `registered_runs.sh` | the runs of 28 and 29 December in one job, the most informative first |
| `official_chain.sh` | official solutions in place of the references (`reports/error-model/official_check.md`) |
| `original_chain.sh` | the benchmarks' original tests on every candidate, as a check of the labels (`reports/original-tests`) |
| `contract_chain.sh` | official solutions with the benchmark's validity rules on the verifiers' inputs, as a check of the "correct" labels (`reports/label-audit`) |
| `own_chain.sh` | labels for the verifiers' own programs (`reports/own-program`) |
| `emoji_fix.py` | the 35 replies that were run again after the emoji fault (`reports/emoji-fix`) |
| `build_failure_types.py` | page for sorting 40 bugs by kind (`reports/failure-types`) |
| `build_label_check.py`, `label_check_template.html` | blind label-check page (`results/label_check/`) |
| `save_export.py` | decodes a Claude Docs export (base64 JSON) to a file |

Never edit a bash chain while it is running: bash reads the script as it goes.
