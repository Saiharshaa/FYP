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
| `build_label_check.py`, `label_check_template.html` | blind label-check page (`results/label_check/`) |
| `save_export.py` | decodes a Claude Docs export (base64 JSON) to a file |

Never edit a bash chain while it is running: bash reads the script as it goes.
