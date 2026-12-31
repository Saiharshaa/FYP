# Handover: state of the project and how to reproduce it

Last updated 2026-12-31. Read this first if you are picking the project up (a new machine, a new assistant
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
- Branch `mbpp-14b-reference` (PR #10, from 24 December) adds the 14B's reference on the 276 unused MBPP+ problems (M1, M2: both confirmed). With them the register had 36 entries.
- On 28 and 29 December the report was reviewed as an examiner would. Several claims became weaker (see the notebook entry "checks made after an examiner-style review"), new checks were added, and 23 more predictions were registered before their runs:
  DeepSeek on MBPP+ and the 14B on the held-out problems (X3, X4, M3, M4), what one number can predict (E1, E2), solved against unsolved problems (K1, K2), reading when the references do not settle it (N1-N3), the OpenClaw skill with the 7B (O3, O4; second version O5, O6; third version O7, O8; an agent of its own O11, O12), two OpenClaw agents that write and check (O9, O10), a repair pipeline with a weak coder (L5-L7), the 7B and the 14B against the other reading prompt (X5-X7), who writes and who checks (W1, W2), and the main questions again for Gemma, Ministral and Phi-4 (V1-V6, E3-E5). The register now has 74 entries. DeepSeek's run is finished: X3, K1 and N1 are confirmed, E1 held, and X4 is not confirmed, so the reference beats one of its two reading prompts. The repair pipeline is finished too (30 December): L5 and L6 are confirmed, L7 is not. So is the 14B on the held-out problems (30 December): M3 and M4 are not confirmed, K2 is, and E2 held. X5 is confirmed (30 December): the 7B's gain on MBPP+ holds against both reading prompts. X7 is confirmed, only just, and X6 is not (30 December): on each benchmark the 14B's reference beats one of its two reading prompts, not both. **Only the 7B's gain holds against both prompts on both benchmarks.** A plan outside the register asked whether reading at its best possible cut-off would do as well (`verifier.analysis.best_cutoff`, notebook 29 December, 03:22). For the 7B it would not on HumanEval+, for DeepSeek it would. The 14B's part is still to be run.
- `python scripts/recompute_reports.py` recomputes every report from the logs. On 29 December it ran on another computer from a copy without any text (`scripts/export_verdicts.py`), and every number about a verifier was the same. Only the scan for replies that name the benchmark needs the replies themselves. The copy is not published.
- Every result is logged in `notebook/LAB_NOTEBOOK.md` with its pre-registration, any deviation and the decision behind it.

### Headline results

7B verifier; MCC = Matthews correlation; paired bootstrap 95% CIs over problems.

| Setting | Finding | Report |
|---|---|---|
| Pilot (40 problems, 1.5B generator) | direct judging is degenerate (FAR ~100% for 1.5B; 84% for 7B); diffref-v2 best, MCC 0.64 | `reports/pilot-mac-*` |
| **Held-out (123 problems, pre-registered H1–H3)** | **all confirmed**. diffref-v2 vs direct-swapped: MCC +0.23 [0.11, 0.35]; FAR −31 pts [−41, −22]; selection gain 0.69 | `reports/heldout-mac-x7b/compare_H1H2.json` |
| 14B verifier (pilot) | same ranking; diffref-v2 MCC 0.73 (vote 0.79). Every difference to the 7B has an interval that includes zero | `reports/pilot-mac-x14b` |
| **14B on MBPP+ unused (276 problems, pre-registered M1-M2)** | **both confirmed**, one seed: MCC 0.63 vs 0.53, +0.10 [0.02, 0.18] (does not survive Holm's correction); false accepts -12 pts [-17, -8]; false rejects +1 pt [-5, 7]. **Against its other reading prompt, which reads at 0.56, the gain is not confirmed: +0.06 [-0.01, 0.14] (X6, 30 Dec)** | `reports/mbpp276-unseen-x14b` |
| **14B held-out (123 problems, pre-registered M3-M4, 30 Dec)** | **neither confirmed**, one seed: MCC 0.74 with a reference, 0.69 by reading (+0.06 [-0.07, 0.18]); false accepts +1 pt [-8, 10]. Against its other reading prompt, which reads at 0.63: +0.12 [0.004, 0.22] (X7, confirmed, but not after Holm's correction). The 14B reads much better than the 7B there (+0.16 [0.06, 0.25]), but its references are no better (-0.02 [-0.12, 0.08]). It needed 80% right references to match its reading and had 80%. On the problems it solved the total error is 0.11 against 0.31 (K2, confirmed). One-number rule: 0.251 predicted, 0.256 observed (E2, held). For choosing one of ten its reference still helped: 0.68 of the gain against 0.37 (+0.31 [0.04, 0.55], exploratory) | `reports/open-models/`, `reports/heldout-mac-x14b/`, `reports/late-checks/` |
| MBPP+ (100 problems) | false accepts clearly fall (-28 pts [-38, -18], three seeds). MCC gain not established: +0.16 [0.02, 0.30] on seed 0, +0.10 [-0.03, 0.22] over three seeds | `reports/mbpp100-mac-x7b` |
| MBPP+ unused (276 problems, pre-registered) | C1 MCC +0.13 [0.05, 0.22], C2 false accepts -25 pts [-31, -19] (seed 0); over three seeds +0.09 [0.02, 0.17] and -24 pts [-30, -19], seeds 1-2 alone +0.07 [-0.002, 0.15]; genuine subtle bugs vs obvious: 7B reading 71% vs 34%, 14B 64% vs 19%, 7B reference 44% vs 10% (fragile) | `reports/mbpp276-unseen` |
| LiveCodeBench post-cutoff (50) | the generator collapses (7.6% correct); planned comparison on its code: MCC +0.42 [0.17, 0.73], FAR 2.7% vs 11.5%, but this rests on 38 correct programs. No advantage once Haiku's correct code is added (see below) | `reports/lcb50-mac-x7b` |
| RQ3 by failure category (163) | timeouts are the blind spot: diffref-v2 FAR 46% on timeouts vs 3% on crashes. On the 276 unused MBPP+ problems crashes are not easier | `reports/humaneval163-x7b` |
| diffref-perf (pre-registered P1/P2) | P1 not confirmed (timeout FAR −14.7 pts, CI includes 0); P2 met on its point estimate (+2.8 pts [-0.8, +6.6]) | `reports/diffref-perf` |
| DeepSeek-Coder-V2-Lite (pre-registered X1/X2) | not confirmed. 73/369 references truncated at 1536 tokens; a 3072-token budget helps little (MCC 0.52 → 0.54) | `reports/heldout-mac-xds` |
| **DeepSeek on MBPP+ unused (276 problems, pre-registered X3-X4, 29 Dec)** | **X3 confirmed, X4 not**, one seed: MCC 0.50 with a reference, 0.18 by reading with INCORRECT first (+0.32 [0.21, 0.42]) and 0.45 with CORRECT first (+0.06 [-0.03, 0.16]). It needed 56% right references against the second prompt and had 58%. On the problems it solved the total error is 0.26 against 0.90 (K1, confirmed) and 0.63 with CORRECT first. One-number rule: 0.46 predicted, 0.49 observed (E1, held). Reading when the reference is unusable: +0.025 [0.001, 0.051] (N1, confirmed) | `reports/open-models/`, `reports/mbpp276-unseen-xds/` |
| Blind label check (20 candidates) | 20/20 agreement with EvalPlus; **the rater was an AI (Claude), disclosed** | `results/label_check/` |
| **Frontier verifier, Claude Opus 5.5 (pre-registered F1–F3)** | F1 not confirmed: Claude reads as well as diffref (MCC 0.93 vs 0.93, 0.00 [−0.05, 0.04]); F2 confirmed: Claude diffref FAR 6.7% vs 7B 16.0% (−9.3 pts [−15.7, −2.3]); shared errors 10% vs 53%. Cost ~$8.40 | `reports/heldout-claude/` |
| Claude scaling + replication (pre-registered S1–S3, R1–R2) | Haiku/Sonnet/Opus all read at MCC ≥ 0.89 and diffref adds nothing (S1 not confirmed, S2 as predicted); ρ = −0.60 across 5 verifiers; Claude diffref FAR below the 7B on held-out, MBPP+ and LCB. Total Claude cost ~$27 | `reports/verifier_strength/`, `reports/*-claude*` |
| OpenClaw integration (registered title) | diffref-oracle skill + text-only OpenClaw agent (openclaw@2026.12.11); skill invocation failed with the 7B, which writes its tool calls as text (since 29 Dec `openclaw/tool_adapter.py` turns them into real ones and starts the first call; it then loaded the skill in 40 of 40 pilot problems. **O3 is not confirmed** (30 Dec): 233 of 369 turns (63.1%) loaded it and gave a usable reference, because one of the three seeds hardly ever loads it. The second version, `openclaw/likeliest_call.py`: 81.0% [77.2, 84.6] of the turns usable where 80% were asked for, so O5 is met on its estimate only and not counted as confirmed, like P2. With seed 5, 50 of 123 references had the task's function name and could not be used. Right references per turn: first 36%, second 44%, third 64% (O7 confirmed, +21 points [14, 27]; without seed 5 +14 [7, 21]), agent of its own 76% (O11 confirmed, +11 [5, 18]), plain harness 81%. MCC minus the 7B asked for a verdict in OpenClaw (0.47): O4 -0.04 [-0.15, 0.07] not confirmed, O6 -0.01 [-0.13, 0.11] not confirmed, O8 +0.12 [-0.01, 0.23] not confirmed, O12 +0.25 [0.13, 0.36] confirmed); pilot with the prompt in the message: MCC 0.58 vs harness 0.64 (−0.06 [−0.19, 0.08]), 15/120 unusable | `openclaw/`, `reports/pilot-mac-x7b/compare_openclaw_vs_harness.json` |
| OpenClaw skill (Claude Haiku), stronger generator, repair loop (pre-registered O1–O2, G1–G3, L1–L4, 15 Dec) | Skill works with a tool-capable model (99.5% usable, MCC +0.04 vs harness); Haiku-written errors are accepted far more often (Opus reference FAR 3.6% → 61%); G1 by benchmark: the 7B's reference +0.13 [-0.07, 0.33] on HumanEval+ and -0.18 [-0.47, 0.07] on LiveCodeBench, neither clear; most of its HumanEval+ failures have contested labels, and all 29 candidates that every verifier accepted are contested by majority; repair loop: only 13 of 173 problems were fixable, so the ranking of verifiers there is not established. ~$5 | `reports/heldout-claude-haiku/`, `reports/haiku-generator/`, `reports/repair-loop/` |
| **Repair pipeline with a weak coder (pre-registered L5-L7, 30 Dec)** | the 1.5B writes the code for 399 problems, three starts each. Solved: 57.2% with no verifier, 58.5% with the 7B's reading, 59.6% with its reference (**L5 confirmed**, +1.1 points [0.1, 2.2], but not after Holm's correction), 54.4% if every answer is sent back (**L6 confirmed**, +5.2 [3.5, 6.9]), 59.1% if a failing call is told (**L7 not confirmed**), 61.4% with a perfect verifier. The coder is the limit: a repair fixes 6% of its wrong answers, and 58% come back as the same program. Asking the task again instead solves 66.2% with the reference, 62.4% by reading, **67.7% with the printed examples** and 68.3% with the checked reference (+0.6 points [-0.5, 1.8] over the examples: no clear gain; but runs that end with a wrong answer the check had accepted fall from 16.0% to 8.9%). From saved answers, exploratory | `reports/repair-pipeline/` |
| Reference vs output agreement (pre-registered A1, 22 Dec) | confirmed: the 7B's reference captures more selection gain than the largest group of identical outputs, +0.40 [0.24, 0.55] | `reports/agreement/` |
| What strong verifiers still get wrong (exploratory, 22 Dec) | subtle failures split into genuine, slow and contested labels. Contested labels are 12, 10 or 0 of Opus's 30 held-out false accepts, depending on the labelling rule. H1 holds under every rule. Labels of correct programs (30 Dec): checked with the original tests and on the verifiers' valid inputs, 7 of 1,009 on HumanEval+ and 34 of 2,201 on MBPP+ are wrong, among them four of Opus's seven false rejects with a reference (held-out) | `reports/subtle-review/`, `reports/label-agreement/`, `reports/original-tests/`, `reports/label-audit/` |
| Error model (exploratory, 23 and 29 Dec) | total error split into wrong references, shared mistakes and missed inputs. A reference pays off only if it is right often enough: roughly half to two thirds of cases for most open models, with wide intervals (7B held-out 53% [28, 67], had 81%; LiveCodeBench 41% [29, 52], had 35%), but 80% [67, 92] for the 14B held-out, which had 80%, and 89-99% for Claude. Official solutions in place of the references: 7B held-out 0.12 in total, against 0.54 by reading. This is an upper bound on what better references could bring, not a confirmed prediction: where the two could differ, the error was above the prediction in eleven of twelve runs | `reports/error-model/`, `reports/late-checks/` |
| Solved or not (exploratory, 29 Dec; confirmed for DeepSeek on MBPP+, K1, and for the 14B on the held-out problems, K2) | the reference wins on problems that the verifier solved (7B held-out: total error 0.11 against 0.58 by reading) and loses on the others (1.07 against 0.45). Claude: level on solved problems | `reports/error-model/solved_split.json` |
| **Reading at its best cut-off (planned before the run, outside the register, 29-30 Dec)** | the probabilities of both answers were saved, and reading got the order and cut-off that are best on the same problems. The 7B's reference still leads by +0.17 in MCC [0.04, 0.26] on the held-out problems, and by +0.08 [-0.01, 0.13] on the unused MBPP+ ones (+0.10 [0.02, 0.17] with both chosen on the first 100). DeepSeek's leads on neither (-0.02 [-0.14, 0.08], +0.01 [-0.09, 0.09]). Area under the ROC curve, 7B held-out: 0.93 with references, 0.86 by reading. This replaces the 0.75 of `reports/late-checks/threshold_free.md`, which came from three verdicts by reading | `reports/best-cutoff/best_cutoff.md` |
| **No model: the examples in the problem (planned before its numbers, outside the register, 30 Dec)** | reject a candidate that fails an example printed in the statement. MCC 0.75 on the held-out problems and 0.74 on the unused MBPP+ ones, so at least as good as every open verifier: the 7B's reference +0.01 [-0.10, 0.12] and -0.12 [-0.21, -0.04] against it. Only the Claude models beat it, on the held-out problems (by 0.11 to 0.18). On the first MBPP+ sample Opus by reading did not clearly do so (0.80 against 0.75, +0.06 [-0.03, 0.14]), with or without the contested labels. Most examples are also among the benchmark's own tests, but 1,108 of the 1,127 wrong programs that fail one also fail an extended test that is no example. Set every small verifier against this baseline | `reports/statement-examples/` |
| How many examples a problem needs (exploratory, 31 Dec) | nothing new was run: each held-out problem keeps k of its examples, every choice counted the same. Examples alone 0.61 / 0.70 / 0.73 / 0.75 for k = 1 / 2 / 3 / all, the 7B's checked reference 0.81 / 0.82 / 0.83 / 0.84. One is clearly worse than the 7B's plain reference (-0.16 [-0.26, -0.04]), two are level with it. With one, the checked reference of every verifier adds something clear | `python -m verifier.analysis.how_many_examples`, `reports/statement-examples/how_many.md` |
| **Reference checked by the examples (exploratory, 30 Dec)** | the examples are also run on the reference, and a reference that fails one is ignored. 7B: 0.84 held-out (+0.09 [0.02, 0.15] over the examples), 0.75 on MBPP+ (+0.00 [-0.06, 0.06]). With all three references per problem (added 31 Dec, `three_seeds.md`): 0.83 (+0.07 [0.01, 0.14]) and 0.72 (-0.02 [-0.07, 0.03]). With the references written inside OpenClaw (planned before the numbers, `reports/openclaw-skill/checked.md`) there is no gain over the examples: skill version 1 -0.01 [-0.06, 0.04], version 3 -0.01 [-0.08, 0.06]. Over all 539 older problems 31% -> 16% of wrong programs accepted and 1% -> 7% of right ones rejected, cheaper by 8.4 per 100 candidates [5.3, 11.6] if a missed bug costs twice a needless rejection. That rule was fixed before it was tried on the 140 pilot and first-sample problems, and it held (8.0 [3.0, 13.5]) | `reports/checked-reference/` |
| **Who writes and who checks (pre-registered W1, 30 Dec)** | five models, each with three saved references per held-out problem, used as programs and as checks. Of the wrong programs that pass the printed examples, the checked reference of the same model stops 10.8% [5.2, 18.2], that of another model 34.9% [25.5, 44.8]: **W1 confirmed**, -24.1 points [-32.1, -16.5]. The price: 3.6% instead of 1.3% of right programs rejected. Why: a model that got a problem wrong gets it wrong again in 84% of the cases, another model in 61%. Disputed labels do not explain it, nor do the 71 of the 226 wrong programs that are only too slow (the programs are the references themselves, written for clarity and not for speed): without them -26.4 [-35.6, -17.5]. For the 7B's programs DeepSeek is not clearly better than the 7B itself. W2 (7B and DeepSeek on MBPP+) waits for DeepSeek's seeds 1 and 2 | `reports/shared-mistakes/he.md` |
| **Two agents in OpenClaw that write and check (pre-registered O9, O10, 31 Dec)** | the 7B and DeepSeek both write and both check, 123 held-out problems, three starts each, at most three answers. Of the wrong first answers that pass the examples, the same model stops 26.8% [10.7, 44.2], the other one 40.7% [23.7, 56.8]: **O9 confirmed**, -13.9 points [-25.2, -3.4]. Starts that end with a wrong accepted answer: 10.0% with the examples alone, 6.8% with the other model as a checker: **O10 confirmed**, -3.3 points [-5.8, -1.2]. Right and accepted 80.8% and 74.3%, none accepted 9.2% and 19.0%. The first step was amended after the rehearsal and before a writer had answered (commit b740be0): a program has to pass the examples without added import lines (4 of the 7B's and 7 of DeepSeek's first answers passed only with them). By the rule as first registered: -9.4 [-19.4, 0.1] (O9 would just have missed) and -4.3 [-7.0, -2.0] | `reports/team/`, `src/verifier/harness/team.py`, `scripts/chains/team_chain.sh`, `team_as_it_stands_chain.sh` |
| Vote across different models (exploratory, planned before its numbers, 31 Dec) | the 7B, the 14B and DeepSeek vote, from saved verdicts (seed 0). With references: MCC 0.77 held-out and 0.62 on MBPP+, level with the 7B's alone (+0.01 [-0.06, 0.09], 0.00 [-0.05, 0.06]). By reading, no better than the 14B alone, and clearly worse with CORRECT first. The three Claude models voting do as well as Opus alone | `reports/model-vote/` |
| **Recounts that a fresh reader asked for (descriptive, 31 Dec)** | (1) Claude Haiku's 83 errors on the held-out problems come from 13 problems, so the shares are wide: the examples miss 88% [62, 100], the 7B's checked reference 75% [44, 100], its plain reference 46% [14, 78], Opus by reading 76% [50, 93]. No check helped to choose among Haiku's programs (only 7 of the 123 problems had both right and wrong ones). Never quote the results on the 1.5B's code as if they held for a strong writer. (2) Self-tests need not all pass: with the best bar on the pilot (80%) they reach MCC 0.50 instead of 0.43 held-out, still 0.25 [0.13, 0.36] below the reference, and 0.58 against 0.62 on the first MBPP+ sample. Reading is not clearly better than self-tests. (3) Three problems hold 75-86% of what Claude's references wrongly accept, one of them a disputed label and one the harness's rule that a list equals a tuple | `reports/reader-checks/`, `python -m verifier.analysis.reader_checks` |
| When to keep a reference that fails an example (exploratory, 31 Dec) | ignoring it is the cheaper rule while a missed bug costs less than 3.2 needless rejections [1.8, 6.0], over all 539 older problems | `reports/checked-reference/older_problems.md` |
| When each prediction was public (31 Dec) | GitHub's times of the push and of the deciding run for all 74 entries, and what is not covered: C1 and C2 (150 of 276 references ran before the push), X5 and X6 (no sandbox run) | `docs/REGISTRATION_TIMES.md`, made by `scripts/registration_times.py` |
| Near-copies of the official solutions (exploratory, 30 Dec) | names removed, 80% the same or more: 24 of the 7B's 123 held-out references, 85 of 276 on MBPP+. Without them its gain is +0.20 [0.08, 0.32] and +0.10 [-0.002, 0.20]. This cannot rule out that a model knows a problem without copying its solution | `reports/recall-similarity/` |
| Can the 7B recite the statements? (exploratory, 31 Dec) | ten exact words after a cut: 44 of 123 held-out problems, 4 of 274 on MBPP+, but also 13 of 50 on LiveCodeBench, so partly guessing. Without the recited problems the gain is +0.32 [0.19, 0.45] held-out and +0.15 [0.06, 0.23] on MBPP+ | `reports/recite/` |
| Reasoning with INCORRECT first (exploratory, planned before its numbers, 31 Dec) | the 7B on the 123 held-out problems, seed 0: MCC 0.30, against 0.53 for reading (-0.23 [-0.33, -0.13]) and 0.76 for its reference. After the examples it makes them worse (-0.13 [-0.21, -0.06]). It rejects right programs for errors they don't have, and accepts wrong ones after writing them down in a changed version | `reports/reasoning-order/` |
| Claude without hidden reasoning (exploratory, 30 Dec) | the logs show which verdicts used no reasoning tokens: 64% of Opus's on the held-out problems, with MCC 0.95 there against 0.69 for the 7B on the same programs. Earlier texts said that Claude reasons before every answer; that was wrong | `reports/silent-verdicts/` |
| **What a seed does (29 Dec)** | all requests of a local run share their seed, so a one-word verdict follows a fixed rule: seeds 1 and 2 give the likelier word and agree on more than 99.6% of candidates. Do not call seeds of reading independent. References are long replies and vary as chance would have it | `reports/best-cutoff/seed_draws.md` |
| The verifier's own program (exploratory, 29 Dec) | in eleven of twelve runs keeping the program that the verifier wrote was at least as good as picking a candidate with it, and one point worse in the other (DeepSeek, unused MBPP+) (7B held-out 82% against 75%). With a stronger model at hand, let it write the program; checking is for code that already exists | `reports/own-program/` |
| Reading when the references do not settle it (exploratory, 29 Dec; N1 confirmed the single-reference version for DeepSeek, N2 and N3 are open) | total error 0.06 [0.02, 0.11] below a vote for the 7B on the unused problems, 0.09 [-0.00, 0.18] for DeepSeek | `reports/fallback/` |
| Checks after an outside reading (exploratory, 23 Dec) | LiveCodeBench: with Haiku's code added, the 7B's reference has no advantage (+0.02 [-0.14, 0.18]). All 539 older problems: +0.13 [0.08, 0.18]. Of all 34 confirmed predictions, 23 survive Holm's correction (31 Dec). Rejecting every answer in the repair loop would solve about as many problems as the verifiers | `reports/late-checks/`, `reports/multiplicity/` |
| Older claims tested on the 276 unused problems (exploratory, 24 Dec) | hold: voting over references, the J of about 0.6 for half of the selection gain. Smaller: selection gain with a reference 0.49 against 0.31 by reading (0.69 against 0.25 held-out). Do not repeat: wrong references accepting more bugs (+3 points [-9, 14]), crashes being caught best (7B reading 53% of crashes, 42% of wrong outputs) | `reports/late-checks/` |
| Strict comparison (exploratory, 23 Dec) | a list no longer equals a tuple: catches HumanEval/148 for every verifier, rejects no further correct code, changes no conclusion | `reports/error-model/strict_compare.md` |
| Benchmark recall (exploratory, 23 Dec) | up to 13% of Claude's reference replies name the benchmark, which no prompt mentions. Without those problems the conclusions are the same | `reports/error-model/recall_scan.md` |
| Sources of diffref errors (exploratory) | 7B: ~half of false accepts are shared reference errors (+0.18 [0.03, 0.35] accept gap held-out, but only +0.03 [-0.09, 0.14] on the 276 unused problems); 14B: mostly input-coverage gaps on the pilot (only two problems with a wrong reference), but 56% [26, 85] shared errors on the held-out problems and 52% [35, 70] on the 276 unused MBPP+ ones, like the 7B (58%) and DeepSeek (52%) | `reports/*/oracle_errors.md`, `reports/late-checks/` |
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

LiveCodeBench problem text must stay **out of the public repository**. It is rebuilt on each host from the pinned HF revision
(`configs/lcb_local.toml`). Twelve data and execution branches held it in their logs until 30 December 2026, when they were
deleted. Do not push another LiveCodeBench run: the saved prompts and many candidates repeat the problem text.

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
- The OpenClaw skill with the 7B failed its registered test (O3). Every repair is a new version with new seeds and its own predictions. The first version stays in the report.
- The check on the printed examples runs the statement's import lines before the candidate, the labels do not. None of the 752 incorrect candidates that pass it lacks such a
  line, so no result changes. In the rehearsal of the two agents it hid four broken answers, so the first step of O9 and O10 was amended before a writer had answered (b740be0).

## 5. Open items

- Predictions N2, N3, W2, V1 to V6 and the forecasts E3 to E5: runs under way or queued. `scripts/chains/registered_runs.sh` does them one after the other and skips what is saved.
- Final report: a full draft exists outside the repository. The student rewrites it in their own voice, then adds acknowledgements and the NTU AI-use declaration.
- Oral presentation: the Verifier Lab demo is in `web/` (`python web/build_data.py > web/data.json`, then open
  `web/index.html`). Publishing it on GitHub Pages is approved; it contains HumanEval data only, never LCB text.
- NSCC 32B verifier: dropped (no supervisor response); not needed for the results.
