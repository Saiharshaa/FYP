# Handover: state of the project and how to reproduce it

Last updated 2026-12-24. Read this first if you are picking the project up (a new machine, a new assistant
session, or the examiner). The dated research log is `notebook/LAB_NOTEBOOK.md`, and the original plan is
`docs/project_plan.md`. The root `README.md` is the short overview; this file describes the Mac + CI setup that
produced every final result.

## 1. Where things stand

- **The core experiments are finished and frozen** at tag `v-experiments-frozen`. Later work is merged into `main` through PRs.
- PR #8 (merged 23 December) added the 22 December work: what the remaining errors are, two blind second raters, a test against
  output agreement (A1), and pre-registered tests on 276 unused MBPP+ problems (B1-B4, C1-C2: all confirmed, B2g fragile). A planned three-seed check (D1-D4) holds, with a smaller MCC gain.
- PR #9 (merged 23 December) corrected a fault in the harness: verifier code with an emoji could not run and was counted as unusable. 35 logged replies were
  executed again, no model was called, and every report was recomputed. No false accept and no registered outcome changed, but Claude's reference is now level with reading instead of slightly behind.
  `reports/emoji-fix/before_after.md` has both values. It also added the error model, the strict comparison and the benchmark-recall scan (`reports/error-model/`).
- Branch `mbpp-14b-reference` (24 December) adds the last registered test: the 14B's reference against its reading on the 276 unused MBPP+ problems (M1, M2: both confirmed). The register now has 36 entries.
- `python scripts/recompute_reports.py` recomputes every report from the logs. On 24 December 178 of its 184 files came out identical. The other six name the run in a newer format or include seeds and strategies that were run later (`cost.md` of Haiku, `selection_v2` of the pilot).
- Every result is logged in `notebook/LAB_NOTEBOOK.md` with its pre-registration, any deviation and the decision behind it.

### Headline results

7B verifier; MCC = Matthews correlation; paired bootstrap 95% CIs over problems.

| Setting | Finding | Report |
|---|---|---|
| Pilot (40 problems, 1.5B generator) | direct judging is degenerate (FAR ~100% for 1.5B; 84% for 7B); diffref-v2 best, MCC 0.64 | `reports/pilot-mac-*` |
| **Held-out (123 problems, pre-registered H1–H3)** | **all confirmed**. diffref-v2 vs direct-swapped: MCC +0.23 [0.11, 0.35]; FAR −31 pts [−41, −22]; selection gain 0.69 | `reports/heldout-mac-x7b/compare_H1H2.json` |
| 14B verifier (pilot) | same ranking; diffref-v2 MCC 0.73 (vote 0.79) | `reports/pilot-mac-x14b` |
| **14B on MBPP+ unused (276 problems, pre-registered M1-M2)** | **both confirmed**, one seed: MCC 0.63 vs 0.53, +0.10 [0.02, 0.18] (does not survive Holm's correction); false accepts -12 pts [-17, -8]; false rejects +1 pt [-5, 7]. Not clearly better than the 7B there | `reports/mbpp276-unseen-x14b` |
| MBPP+ (100 problems) | false accepts clearly fall (-28 pts [-38, -18], three seeds). MCC gain not established: +0.16 [0.02, 0.30] on seed 0, +0.10 [-0.03, 0.22] over three seeds | `reports/mbpp100-mac-x7b` |
| MBPP+ unused (276 problems, pre-registered) | C1 MCC +0.13 [0.05, 0.22], C2 false accepts -25 pts [-31, -19] (seed 0); over three seeds +0.09 [0.02, 0.17] and -24 pts [-30, -19], seeds 1-2 alone +0.07 [-0.002, 0.15]; genuine subtle bugs vs obvious: 7B reading 71% vs 34%, 14B 64% vs 19%, 7B reference 44% vs 10% (fragile) | `reports/mbpp276-unseen` |
| LiveCodeBench post-cutoff (50) | the generator collapses (7.6% correct); diffref-v2 FAR 2.7% vs 11.5% on its code, but no advantage once Haiku's correct code is added (see below) | `reports/lcb50-mac-x7b` |
| RQ3 by failure category (163) | timeouts are the blind spot: diffref-v2 FAR 46% on timeouts vs 3% on crashes. On the 276 unused MBPP+ problems crashes are not easier | `reports/humaneval163-x7b` |
| diffref-perf (pre-registered P1/P2) | P1 not confirmed (timeout FAR −14.7 pts, CI includes 0); P2 met on its point estimate (+2.8 pts [-0.8, +6.6]) | `reports/diffref-perf` |
| DeepSeek-Coder-V2-Lite (pre-registered X1/X2) | not confirmed. 73/369 references truncated at 1536 tokens; a 3072-token budget helps little (MCC 0.52 → 0.54) | `reports/heldout-mac-xds` |
| Blind label check (20 candidates) | 20/20 agreement with EvalPlus; **the rater was an AI (Claude), disclosed** | `results/label_check/` |
| **Frontier verifier, Claude Opus 5.5 (pre-registered F1–F3)** | F1 not confirmed: Claude reads as well as diffref (MCC 0.93 vs 0.93, 0.00 [−0.05, 0.04]); F2 confirmed: Claude diffref FAR 6.7% vs 7B 16.0% (−9.3 pts [−15.7, −2.3]); shared errors 10% vs 53%. Cost ~$8.40 | `reports/heldout-claude/` |
| Claude scaling + replication (pre-registered S1–S3, R1–R2) | Haiku/Sonnet/Opus all read at MCC ≥ 0.89 and diffref adds nothing (S1 not confirmed, S2 as predicted); ρ = −0.60 across 5 verifiers; Claude diffref FAR below the 7B on held-out, MBPP+ and LCB. Total Claude cost ~$27 | `reports/verifier_strength/`, `reports/*-claude*` |
| OpenClaw integration (registered title) | diffref-oracle skill + text-only OpenClaw agent (openclaw@2026.12.11); skill invocation failed with the 7B (needs native tool calls); pilot with the prompt in the message: MCC 0.58 vs harness 0.64 (−0.06 [−0.19, 0.08]), 15/120 unusable | `openclaw/`, `reports/pilot-mac-x7b/compare_openclaw_vs_harness.json` |
| OpenClaw skill (Claude Haiku), stronger generator, repair loop (pre-registered O1–O2, G1–G3, L1–L4, 15 Dec) | Skill works with a tool-capable model (99.5% usable, MCC +0.04 vs harness); Haiku-written errors are accepted far more often (Opus reference FAR 3.6% → 61%), but most of its HumanEval+ failures have contested labels, and all 29 candidates that every verifier accepted are contested by majority; repair loop: only 13 of 173 problems were fixable, so the ranking of verifiers there is not established. ~$5 | `reports/heldout-claude-haiku/`, `reports/haiku-generator/`, `reports/repair-loop/` |
| Reference vs output agreement (pre-registered A1, 22 Dec) | confirmed: the 7B's reference captures more selection gain than the largest group of identical outputs, +0.40 [0.24, 0.55] | `reports/agreement/` |
| What strong verifiers still get wrong (exploratory, 22 Dec) | subtle failures split into genuine, slow and contested labels. Contested labels are 12, 10 or 0 of Opus's 30 held-out false accepts, depending on the labelling rule. H1 holds under every rule | `reports/subtle-review/`, `reports/label-agreement/` |
| Error model (exploratory, 23 Dec) | total error split into wrong references, shared mistakes and missed inputs. A reference pays off only if it is right often enough: 43-68% of cases for the open models, 89-99% for Claude. Prediction for never-wrong references, committed first and tested with the official solutions: 7B held-out 0.11 predicted, 0.12 observed, 0.54 by reading; for Claude at most 0.02 better than reading on the held-out problems (0.03 with the strict rule, clear for Opus only) and 0.07-0.09 for Opus on MBPP+ | `reports/error-model/error_model.md`, `official_check.md`, `reports/late-checks/` |
| Checks after an outside reading (exploratory, 23 Dec) | LiveCodeBench: with Haiku's code added, the 7B's reference has no advantage (+0.02 [-0.14, 0.18]). All 539 older problems: +0.13 [0.08, 0.18]. With M1 and M2 (24 Dec), 14 of 20 confirmations survive Holm's correction. Rejecting every answer in the repair loop would solve about as many problems as the verifiers | `reports/late-checks/`, `reports/multiplicity/` |
| Older claims tested on the 276 unused problems (exploratory, 24 Dec) | hold: voting over references, the J of about 0.6 for half of the selection gain. Smaller: selection gain with a reference 0.49 against 0.31 by reading (0.69 against 0.25 held-out). Do not repeat: wrong references accepting more bugs (+3 points [-9, 14]), crashes being caught best (7B reading 53% of crashes, 42% of wrong outputs) | `reports/late-checks/` |
| Strict comparison (exploratory, 23 Dec) | a list no longer equals a tuple: catches HumanEval/148 for every verifier, rejects no further correct code, changes no conclusion | `reports/error-model/strict_compare.md` |
| Benchmark recall (exploratory, 23 Dec) | up to 13% of Claude's reference replies name the benchmark, which no prompt mentions. Without those problems the conclusions are the same | `reports/error-model/recall_scan.md` |
| Sources of diffref errors (exploratory) | 7B: ~half of false accepts are shared reference errors (+0.18 [0.03, 0.35] accept gap held-out, but only +0.03 [-0.09, 0.14] on the 276 unused problems); 14B: mostly input-coverage gaps on the pilot (only two problems with a wrong reference), but 52% [35, 70] shared errors on the 276 unused MBPP+ problems, like the 7B (58%) and DeepSeek (52%) | `reports/*/oracle_errors.md`, `reports/late-checks/` |
| Cost per decision | diffref-v2 0.1 calls / ~78 tokens per candidate (amortised over 10) vs direct 1 call / ~442 tokens | `reports/*/cost.md` |
| Case studies | 11 held-out candidates explained | `reports/case_studies.md` |
| NemoIR pilot (separate condition) | NemoIR-wrapped diffref matches the harness: MCC 0.63 vs 0.64, −0.02 [−0.11, 0.07]; FAR −5.9 pts; 7.5% artefacts unusable | `nemoir/` |

## 2. Setup on a new Mac

```bash
git clone https://github.com/Saiharshaa/FYP.git && cd FYP
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/pip install -e ".[dev]" --no-deps
brew install llama.cpp gh && gh auth login           # gh needs the `workflow` scope to push data branches
FILE=qwen2.5-coder-7b-instruct-q4_k_m.gguf bash scripts/serve_mac.sh download   # SHA-checked, into ~/models
bash scripts/serve_mac.sh start && bash scripts/serve_mac.sh smoke
. scripts/mac7b_env.sh
```

Models used, all in `~/models`, all q4_k_m GGUF:

- Qwen2.5-Coder 1.5B, 7B and 14B Instruct;
- DeepSeek-Coder-V2-Lite-Instruct (Q4_K_M).

`serve_mac.sh` takes `REPO` / `FILE` / `ALIAS` overrides.

Speed: ~20 s per call for the 7B on AC power, ~70 s on battery or in Low Power Mode. Keep the Mac plugged in and
run long jobs under `caffeinate`.

NemoIR (optional): `bash scripts/get_nemo.sh` (compiler v0.1.10, SHA-checked); then make a separate venv
`nemoir/.venv` with `nemoir-runtime[trace]==0.11.1`. See `nemoir/README.md`.

LiveCodeBench problem text is **never committed**. It is rebuilt on each host from the pinned HF revision
(`configs/lcb_local.toml`).

## 3. How a result is produced (the pipeline)

Model calls run on the Mac. **Candidate code runs only in GitHub Actions**, in a network-namespace sandbox on Linux.

| Step | Command (Mac) | Executes code? |
|---|---|---|
| generate candidates | `python -m verifier.corpus.build generate --run-id <corpus>` | no |
| label | push `results/<corpus>/log.jsonl` to branch `data/<corpus>` → `label.yml` → download artifact `corpus-<corpus>` | CI |
| judge (direct, reason, swapped, vote) | `python -m verifier.harness.verify --corpus <corpus> --run-id <verify> --strategy … --seeds 0 1 2` | no |
| exec strategies: write tests or reference | `python -m verifier.harness.exec_verify generate --corpus <corpus> --run-id <gen> --strategy diffref-v2 --seeds 0 1 2` (once per strategy) | no |
| exec strategies: run | push to `exec*/<gen>` → `exec-verify.yml` → download `exec-<gen>` | CI |
| merge | `python -m verifier.harness.exec_verify merge --run-id <gen> --into <verify>` | no |
| report | `python -m verifier.analysis.report --run-id <verify> --out reports/<name>` | no |
| paired comparison | `python -m verifier.analysis.compare --run-id <verify> --a diffref-v2 --b direct-swapped --seeds 0 1 2 [--category timeout]` | no |
| RQ4 selection | `python -m verifier.analysis.selection --run-id <verify>` | no |

Every chain that ran these steps is kept in `scripts/chains/` (see its README). The configs are in `configs/`:

- `pilot_local.toml`
- `heldout_local.toml`
- `mbpp_local.toml` (excludes Mbpp/255 and Mbpp/392)
- `lcb_local.toml`

Git rules used throughout:

- no force-pushes;
- data branches are pushed with a temporary index (`git commit-tree`), never a checkout;
- nothing is merged by the assistant: the student merges PRs.

## 4. Decisions and deviations

All are dated in the notebook; this list is the index.

- HumanEval/32 excluded (the canonical solution fails some plus tests). EvalPlus pinned at commit 6eb1e19.
- Strategies (c) selftest and (d) diffref use problem-only artefacts. v1 had setup bugs, so v2 was fixed and is
  reported alongside v1 (post hoc, logged).
- Held-out confirmation was pre-registered before any held-out data existed (b45a55b).
- MBPP: Mbpp/255 and Mbpp/392 excluded (their canonical solutions are reproducibly slow on CI).
- LCB: the 10–90% correctness-balance guard was overridden (7.6% correct). FAR is the primary LCB metric.
- diffref-perf (2dcd5da) and DeepSeek (efd56cc) were pre-registered; both are reported as not confirmed.
- diffref-v2-long (3072 tokens) and the hybrid verifiers are labelled **exploratory**.
- NemoIR-wrapped prompts (JSON output) are a **separate condition**, not a replication of diffref-v2.

## 5. Open items

- Final report: the student rewrites it in their own voice, then adds acknowledgements and the NTU AI-use declaration.
- Oral presentation: the Verifier Lab demo is in `web/` (`python web/build_data.py > web/data.json`, then open
  `web/index.html`). Publishing it on GitHub Pages is approved; it contains HumanEval data only, never LCB text.
- NSCC 32B verifier: dropped (no supervisor response); not needed for the results.
