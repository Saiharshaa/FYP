# The examples in the problem statement as a check without a model (exploratory, planned before any number)

Reject a candidate that fails an example, accept all others. Seed 0. Cells: incorrect code accepted / correct code rejected / MCC.

| problems | problems without an example | candidates that pass | wrong among those | examples alone |
|---|---|---|---|---|
| 123 HumanEval+ held-out | 4 | 860 | 135 | 27% / 2% / 0.75 |
| 276 MBPP+ unused | 0 | 1985 | 363 | 32% / 0% / 0.74 |

| verifier, problems | reading prompt | reading | reference | examples, then reading | examples, then reference |
|---|---|---|---|---|---|
| 7B, HumanEval+ held-out | INCORRECT first | 47% / 6% / 0.53 | 16% / 8% / 0.76 | 18% / 8% / 0.75 | 8% / 9% / 0.82 |
| 7B, HumanEval+ held-out | CORRECT first | 74% / 1% / 0.40 | 16% / 8% / 0.76 | 25% / 2% / 0.77 | 8% / 9% / 0.82 |
| 7B, MBPP+ unused | INCORRECT first | 45% / 11% / 0.48 | 19% / 18% / 0.62 | 21% / 11% / 0.68 | 13% / 18% / 0.68 |
| 7B, MBPP+ unused | CORRECT first | 79% / 2% / 0.31 | 19% / 18% / 0.62 | 28% / 3% / 0.74 | 13% / 18% / 0.68 |
| 14B, HumanEval+ held-out | INCORRECT first | 14% / 17% / 0.69 | 15% / 10% / 0.74 | 9% / 18% / 0.72 | 10% / 12% / 0.77 |
| 14B, HumanEval+ held-out | CORRECT first | 40% / 4% / 0.63 | 15% / 10% / 0.74 | 17% / 6% / 0.79 | 10% / 12% / 0.77 |
| 14B, MBPP+ unused | INCORRECT first | 31% / 16% / 0.53 | 19% / 17% / 0.63 | 19% / 17% / 0.64 | 15% / 18% / 0.67 |
| 14B, MBPP+ unused | CORRECT first | 48% / 4% / 0.56 | 19% / 17% / 0.63 | 24% / 4% / 0.75 | 15% / 18% / 0.67 |
| DeepSeek, HumanEval+ held-out | INCORRECT first | 5% / 63% / 0.37 | 18% / 34% / 0.47 | 3% / 64% / 0.39 | 7% / 35% / 0.58 |
| DeepSeek, HumanEval+ held-out | CORRECT first | 49% / 14% / 0.40 | 18% / 34% / 0.47 | 15% / 15% / 0.69 | 7% / 35% / 0.58 |
| DeepSeek, MBPP+ unused | INCORRECT first | 3% / 85% / 0.18 | 19% / 30% / 0.50 | 2% / 85% / 0.21 | 12% / 30% / 0.57 |
| DeepSeek, MBPP+ unused | CORRECT first | 49% / 11% / 0.45 | 19% / 30% / 0.50 | 22% / 11% / 0.68 | 12% / 30% / 0.57 |
| Claude Haiku, HumanEval+ held-out | INCORRECT first | 5% / 6% / 0.89 | 7% / 6% / 0.86 | 5% / 7% / 0.88 | 5% / 8% / 0.86 |
| Claude Sonnet, HumanEval+ held-out | INCORRECT first | 7% / 2% / 0.92 | 6% / 2% / 0.93 | 7% / 3% / 0.90 | 4% / 3% / 0.92 |
| Claude Opus, HumanEval+ held-out | INCORRECT first | 6% / 1% / 0.93 | 7% / 1% / 0.93 | 6% / 3% / 0.91 | 5% / 2% / 0.93 |

Differences in MCC [95% CI]. Main question in the last column.

| verifier, problems | reading prompt | reading minus examples | reference minus examples | examples + reading minus examples | examples + reference minus examples | reference minus reading, no examples | the same after the examples |
|---|---|---|---|---|---|---|---|
| 7B, HumanEval+ held-out | INCORRECT first | -0.22 [-0.34, -0.11] | +0.01 [-0.10, +0.12] | +0.00 [-0.06, +0.06] | +0.07 [-0.01, +0.15] | +0.23 [+0.11, +0.35] | +0.07 [-0.02, +0.16] |
| 7B, HumanEval+ held-out | CORRECT first | -0.35 [-0.44, -0.25] | +0.01 [-0.10, +0.12] | +0.01 [-0.01, +0.03] | +0.07 [-0.01, +0.15] | +0.36 [+0.25, +0.47] | +0.06 [-0.03, +0.14] |
| 7B, MBPP+ unused | INCORRECT first | -0.26 [-0.33, -0.19] | -0.12 [-0.21, -0.04] | -0.06 [-0.11, -0.01] | -0.06 [-0.13, +0.01] | +0.13 [+0.05, +0.22] | -0.00 [-0.07, +0.07] |
| 7B, MBPP+ unused | CORRECT first | -0.43 [-0.50, -0.36] | -0.12 [-0.21, -0.04] | -0.00 [-0.03, +0.02] | -0.06 [-0.13, +0.01] | +0.31 [+0.22, +0.39] | -0.06 [-0.13, +0.01] |
| 14B, HumanEval+ held-out | INCORRECT first | -0.07 [-0.17, +0.04] | -0.01 [-0.12, +0.10] | -0.03 [-0.11, +0.05] | +0.02 [-0.07, +0.10] | +0.06 [-0.07, +0.19] | +0.05 [-0.05, +0.16] |
| 14B, HumanEval+ held-out | CORRECT first | -0.13 [-0.23, -0.03] | -0.01 [-0.12, +0.10] | +0.03 [-0.02, +0.08] | +0.02 [-0.07, +0.10] | +0.12 [+0.01, +0.22] | -0.01 [-0.10, +0.07] |
| 14B, MBPP+ unused | INCORRECT first | -0.21 [-0.28, -0.14] | -0.11 [-0.19, -0.04] | -0.10 [-0.16, -0.05] | -0.07 [-0.14, -0.01] | +0.10 [+0.02, +0.18] | +0.03 [-0.04, +0.10] |
| 14B, MBPP+ unused | CORRECT first | -0.18 [-0.24, -0.12] | -0.11 [-0.19, -0.04] | +0.01 [-0.02, +0.04] | -0.07 [-0.14, -0.01] | +0.06 [-0.01, +0.14] | -0.09 [-0.15, -0.02] |
| DeepSeek, HumanEval+ held-out | INCORRECT first | -0.39 [-0.50, -0.27] | -0.28 [-0.43, -0.13] | -0.37 [-0.47, -0.26] | -0.18 [-0.28, -0.07] | +0.11 [-0.05, +0.25] | +0.19 [+0.07, +0.31] |
| DeepSeek, HumanEval+ held-out | CORRECT first | -0.36 [-0.50, -0.21] | -0.28 [-0.43, -0.13] | -0.06 [-0.15, +0.01] | -0.18 [-0.28, -0.07] | +0.07 [-0.08, +0.23] | -0.11 [-0.24, +0.01] |
| DeepSeek, MBPP+ unused | INCORRECT first | -0.56 [-0.63, -0.48] | -0.24 [-0.32, -0.15] | -0.53 [-0.60, -0.46] | -0.18 [-0.25, -0.10] | +0.32 [+0.22, +0.42] | +0.36 [+0.27, +0.45] |
| DeepSeek, MBPP+ unused | CORRECT first | -0.30 [-0.37, -0.22] | -0.24 [-0.32, -0.15] | -0.06 [-0.11, -0.02] | -0.18 [-0.25, -0.10] | +0.06 [-0.04, +0.15] | -0.11 [-0.19, -0.04] |
| Claude Haiku, HumanEval+ held-out | INCORRECT first | +0.14 [+0.05, +0.22] | +0.11 [+0.01, +0.20] | +0.12 [+0.05, +0.20] | +0.11 [+0.03, +0.19] | -0.03 [-0.10, +0.04] | -0.02 [-0.08, +0.04] |
| Claude Sonnet, HumanEval+ held-out | INCORRECT first | +0.17 [+0.10, +0.24] | +0.17 [+0.09, +0.26] | +0.15 [+0.09, +0.21] | +0.17 [+0.11, +0.24] | +0.00 [-0.05, +0.05] | +0.02 [-0.02, +0.06] |
| Claude Opus, HumanEval+ held-out | INCORRECT first | +0.18 [+0.11, +0.25] | +0.18 [+0.10, +0.26] | +0.16 [+0.10, +0.22] | +0.17 [+0.12, +0.24] | +0.00 [-0.04, +0.04] | +0.02 [-0.01, +0.05] |

# Without the examples that the official solution fails (mistakes in the statements; added before any candidate was run)

Reject a candidate that fails an example, accept all others. Seed 0. Cells: incorrect code accepted / correct code rejected / MCC.

| problems | problems without an example | candidates that pass | wrong among those | examples alone |
|---|---|---|---|---|
| 123 HumanEval+ held-out | 4 | 871 | 136 | 28% / 1% / 0.77 |
| 276 MBPP+ unused | 0 | 1985 | 363 | 32% / 0% / 0.74 |

| verifier, problems | reading prompt | reading | reference | examples, then reading | examples, then reference |
|---|---|---|---|---|---|
| 7B, HumanEval+ held-out | INCORRECT first | 47% / 6% / 0.53 | 16% / 8% / 0.76 | 18% / 6% / 0.77 | 8% / 8% / 0.84 |
| 7B, HumanEval+ held-out | CORRECT first | 74% / 1% / 0.40 | 16% / 8% / 0.76 | 25% / 1% / 0.78 | 8% / 8% / 0.84 |
| 7B, MBPP+ unused | INCORRECT first | 45% / 11% / 0.48 | 19% / 18% / 0.62 | 21% / 11% / 0.68 | 13% / 18% / 0.68 |
| 7B, MBPP+ unused | CORRECT first | 79% / 2% / 0.31 | 19% / 18% / 0.62 | 28% / 3% / 0.74 | 13% / 18% / 0.68 |
| 14B, HumanEval+ held-out | INCORRECT first | 14% / 17% / 0.69 | 15% / 10% / 0.74 | 9% / 17% / 0.73 | 10% / 10% / 0.79 |
| 14B, HumanEval+ held-out | CORRECT first | 40% / 4% / 0.63 | 15% / 10% / 0.74 | 17% / 4% / 0.80 | 10% / 10% / 0.79 |
| 14B, MBPP+ unused | INCORRECT first | 31% / 16% / 0.53 | 19% / 17% / 0.63 | 19% / 17% / 0.64 | 15% / 18% / 0.67 |
| 14B, MBPP+ unused | CORRECT first | 48% / 4% / 0.56 | 19% / 17% / 0.63 | 24% / 4% / 0.75 | 15% / 18% / 0.67 |
| DeepSeek, HumanEval+ held-out | INCORRECT first | 5% / 63% / 0.37 | 18% / 34% / 0.47 | 3% / 63% / 0.40 | 7% / 34% / 0.59 |
| DeepSeek, HumanEval+ held-out | CORRECT first | 49% / 14% / 0.40 | 18% / 34% / 0.47 | 15% / 14% / 0.70 | 7% / 34% / 0.59 |
| DeepSeek, MBPP+ unused | INCORRECT first | 3% / 85% / 0.18 | 19% / 30% / 0.50 | 2% / 85% / 0.21 | 12% / 30% / 0.57 |
| DeepSeek, MBPP+ unused | CORRECT first | 49% / 11% / 0.45 | 19% / 30% / 0.50 | 22% / 11% / 0.68 | 12% / 30% / 0.57 |
| Claude Haiku, HumanEval+ held-out | INCORRECT first | 5% / 6% / 0.89 | 7% / 6% / 0.86 | 5% / 6% / 0.89 | 5% / 6% / 0.88 |
| Claude Sonnet, HumanEval+ held-out | INCORRECT first | 7% / 2% / 0.92 | 6% / 2% / 0.93 | 7% / 2% / 0.92 | 4% / 2% / 0.94 |
| Claude Opus, HumanEval+ held-out | INCORRECT first | 6% / 1% / 0.93 | 7% / 1% / 0.93 | 6% / 1% / 0.93 | 5% / 1% / 0.95 |

Differences in MCC [95% CI]. Main question in the last column.

| verifier, problems | reading prompt | reading minus examples | reference minus examples | examples + reading minus examples | examples + reference minus examples | reference minus reading, no examples | the same after the examples |
|---|---|---|---|---|---|---|---|
| 7B, HumanEval+ held-out | INCORRECT first | -0.24 [-0.35, -0.14] | -0.01 [-0.11, +0.09] | -0.00 [-0.06, +0.05] | +0.06 [-0.02, +0.14] | +0.23 [+0.11, +0.35] | +0.07 [-0.02, +0.16] |
| 7B, HumanEval+ held-out | CORRECT first | -0.37 [-0.45, -0.28] | -0.01 [-0.11, +0.09] | +0.01 [-0.01, +0.03] | +0.06 [-0.02, +0.14] | +0.36 [+0.25, +0.47] | +0.05 [-0.03, +0.14] |
| 7B, MBPP+ unused | INCORRECT first | -0.26 [-0.33, -0.19] | -0.12 [-0.21, -0.04] | -0.06 [-0.11, -0.01] | -0.06 [-0.13, +0.01] | +0.13 [+0.05, +0.22] | -0.00 [-0.07, +0.07] |
| 7B, MBPP+ unused | CORRECT first | -0.43 [-0.50, -0.36] | -0.12 [-0.21, -0.04] | -0.00 [-0.03, +0.02] | -0.06 [-0.13, +0.01] | +0.31 [+0.22, +0.39] | -0.06 [-0.13, +0.01] |
| 14B, HumanEval+ held-out | INCORRECT first | -0.09 [-0.18, +0.01] | -0.03 [-0.13, +0.07] | -0.04 [-0.12, +0.04] | +0.01 [-0.07, +0.10] | +0.06 [-0.07, +0.19] | +0.05 [-0.05, +0.16] |
| 14B, HumanEval+ held-out | CORRECT first | -0.15 [-0.24, -0.06] | -0.03 [-0.13, +0.07] | +0.03 [-0.02, +0.07] | +0.01 [-0.07, +0.10] | +0.12 [+0.01, +0.22] | -0.02 [-0.10, +0.07] |
| 14B, MBPP+ unused | INCORRECT first | -0.21 [-0.28, -0.14] | -0.11 [-0.19, -0.04] | -0.10 [-0.16, -0.05] | -0.07 [-0.14, -0.01] | +0.10 [+0.02, +0.18] | +0.03 [-0.04, +0.10] |
| 14B, MBPP+ unused | CORRECT first | -0.18 [-0.24, -0.12] | -0.11 [-0.19, -0.04] | +0.01 [-0.02, +0.04] | -0.07 [-0.14, -0.01] | +0.06 [-0.01, +0.14] | -0.09 [-0.15, -0.02] |
| DeepSeek, HumanEval+ held-out | INCORRECT first | -0.41 [-0.51, -0.30] | -0.30 [-0.44, -0.16] | -0.38 [-0.47, -0.28] | -0.19 [-0.29, -0.08] | +0.11 [-0.05, +0.25] | +0.19 [+0.07, +0.31] |
| DeepSeek, HumanEval+ held-out | CORRECT first | -0.37 [-0.51, -0.24] | -0.30 [-0.44, -0.16] | -0.07 [-0.15, +0.01] | -0.19 [-0.29, -0.08] | +0.07 [-0.08, +0.23] | -0.12 [-0.24, +0.01] |
| DeepSeek, MBPP+ unused | INCORRECT first | -0.56 [-0.63, -0.48] | -0.24 [-0.32, -0.15] | -0.53 [-0.60, -0.46] | -0.18 [-0.25, -0.10] | +0.32 [+0.22, +0.42] | +0.36 [+0.27, +0.45] |
| DeepSeek, MBPP+ unused | CORRECT first | -0.30 [-0.37, -0.22] | -0.24 [-0.32, -0.15] | -0.06 [-0.11, -0.02] | -0.18 [-0.25, -0.10] | +0.06 [-0.04, +0.15] | -0.11 [-0.19, -0.04] |
| Claude Haiku, HumanEval+ held-out | INCORRECT first | +0.12 [+0.04, +0.19] | +0.09 [+0.00, +0.17] | +0.12 [+0.04, +0.19] | +0.10 [+0.02, +0.18] | -0.03 [-0.10, +0.04] | -0.01 [-0.08, +0.05] |
| Claude Sonnet, HumanEval+ held-out | INCORRECT first | +0.15 [+0.09, +0.21] | +0.15 [+0.08, +0.22] | +0.15 [+0.09, +0.21] | +0.17 [+0.11, +0.23] | +0.00 [-0.05, +0.05] | +0.02 [-0.02, +0.06] |
| Claude Opus, HumanEval+ held-out | INCORRECT first | +0.16 [+0.10, +0.22] | +0.16 [+0.10, +0.22] | +0.16 [+0.10, +0.22] | +0.17 [+0.12, +0.23] | +0.00 [-0.04, +0.04] | +0.02 [-0.01, +0.05] |

# LiveCodeBench, 50 problems (from the labels, added later)

| code by | correct | incorrect | incorrect that pass the examples | accepted / rejected / MCC |
|---|---|---|---|---|
| 1.5B's code | 38 | 462 | 23 | 5% / 0% / 0.77 |
| Claude Haiku's code | 470 | 30 | 19 | 63% / 0% / 0.59 |

# All 163 HumanEval+ problems (added later)

Examples alone: 30% / 2% / 0.73 [0.66, 0.81]

# Are the examples among the benchmark's own tests, and do the labels hang on that? (added later)

| problems | examples | also an original test | also an extended test | incorrect programs that fail an example | of these, also fail an extended test that is no example | not known |
|---|---|---|---|---|---|---|
| HumanEval+ held-out | 329 | 240 | 19 | 356 | 345 | 11 |
| MBPP+ unused | 276 | 274 | 0 | 771 | 763 | 0 |

# The first MBPP+ sample, 100 problems, with Claude Opus (added last)

Examples alone: all labels: 31% / 0% / 0.75 (0 candidates left out); first rater: 18% / 0% / 0.86 (69 candidates left out); Claude's references: 24% / 0% / 0.80 (38 candidates left out).

| verifier, strategy, seed, labels | accepted / rejected / MCC | MCC minus the examples [95% CI] |
|---|---|---|
| 7B, reading, INCORRECT first, seed 0, all labels | 46% / 9% / 0.50 | -0.24 [-0.35, -0.15] |
| 7B, reading, INCORRECT first, seed 0, first rater | 37% / 9% / 0.59 | -0.27 [-0.39, -0.17] |
| 7B, reading, INCORRECT first, seed 0, Claude's references | 41% / 9% / 0.54 | -0.26 [-0.37, -0.16] |
| 7B, reading, INCORRECT first, seed 1, all labels | 48% / 6% / 0.53 | -0.22 [-0.32, -0.13] |
| 7B, reading, INCORRECT first, seed 1, first rater | 39% / 6% / 0.61 | -0.25 [-0.36, -0.15] |
| 7B, reading, INCORRECT first, seed 1, Claude's references | 43% / 6% / 0.57 | -0.24 [-0.35, -0.14] |
| 7B, reading, INCORRECT first, seed 2, all labels | 48% / 6% / 0.53 | -0.22 [-0.32, -0.13] |
| 7B, reading, INCORRECT first, seed 2, first rater | 38% / 6% / 0.61 | -0.25 [-0.35, -0.15] |
| 7B, reading, INCORRECT first, seed 2, Claude's references | 43% / 6% / 0.57 | -0.23 [-0.34, -0.14] |
| 7B, reading, CORRECT first, seed 0, all labels | 72% / 0% / 0.41 | -0.33 [-0.42, -0.25] |
| 7B, reading, CORRECT first, seed 0, first rater | 67% / 0% / 0.47 | -0.39 [-0.47, -0.30] |
| 7B, reading, CORRECT first, seed 0, Claude's references | 70% / 0% / 0.45 | -0.36 [-0.45, -0.27] |
| 7B, reading, CORRECT first, seed 1, all labels | 73% / 0% / 0.41 | -0.33 [-0.42, -0.26] |
| 7B, reading, CORRECT first, seed 1, first rater | 68% / 0% / 0.47 | -0.39 [-0.47, -0.31] |
| 7B, reading, CORRECT first, seed 1, Claude's references | 71% / 0% / 0.44 | -0.36 [-0.45, -0.28] |
| 7B, reading, CORRECT first, seed 2, all labels | 73% / 0% / 0.41 | -0.34 [-0.42, -0.26] |
| 7B, reading, CORRECT first, seed 2, first rater | 68% / 0% / 0.47 | -0.39 [-0.48, -0.31] |
| 7B, reading, CORRECT first, seed 2, Claude's references | 71% / 0% / 0.44 | -0.37 [-0.45, -0.28] |
| 7B, reference, seed 0, all labels | 18% / 15% / 0.66 | -0.08 [-0.20, +0.03] |
| 7B, reference, seed 0, first rater | 12% / 15% / 0.71 | -0.15 [-0.26, -0.04] |
| 7B, reference, seed 0, Claude's references | 12% / 15% / 0.72 | -0.08 [-0.20, +0.03] |
| 7B, reference, seed 1, all labels | 20% / 20% / 0.60 | -0.15 [-0.28, -0.02] |
| 7B, reference, seed 1, first rater | 13% / 20% / 0.66 | -0.20 [-0.33, -0.07] |
| 7B, reference, seed 1, Claude's references | 14% / 20% / 0.66 | -0.15 [-0.28, -0.02] |
| 7B, reference, seed 2, all labels | 20% / 19% / 0.60 | -0.15 [-0.26, -0.03] |
| 7B, reference, seed 2, first rater | 13% / 19% / 0.66 | -0.20 [-0.31, -0.09] |
| 7B, reference, seed 2, Claude's references | 14% / 19% / 0.66 | -0.15 [-0.27, -0.03] |
| Claude Opus, reading, INCORRECT first, seed 0, all labels | 15% / 6% / 0.80 | +0.06 [-0.03, +0.14] |
| Claude Opus, reading, INCORRECT first, seed 0, first rater | 8% / 6% / 0.87 | +0.01 [-0.07, +0.08] |
| Claude Opus, reading, INCORRECT first, seed 0, Claude's references | 8% / 6% / 0.86 | +0.06 [-0.03, +0.14] |
| Claude Opus, reading, INCORRECT first, seed 1, all labels | 16% / 6% / 0.79 | +0.04 [-0.05, +0.13] |
| Claude Opus, reading, INCORRECT first, seed 1, first rater | 9% / 6% / 0.85 | -0.01 [-0.09, +0.07] |
| Claude Opus, reading, INCORRECT first, seed 1, Claude's references | 10% / 6% / 0.85 | +0.04 [-0.05, +0.13] |
| Claude Opus, reading, INCORRECT first, seed 2, all labels | 15% / 6% / 0.80 | +0.05 [-0.04, +0.14] |
| Claude Opus, reading, INCORRECT first, seed 2, first rater | 8% / 6% / 0.86 | -0.00 [-0.09, +0.07] |
| Claude Opus, reading, INCORRECT first, seed 2, Claude's references | 9% / 6% / 0.85 | +0.05 [-0.05, +0.13] |
| Claude Opus, reference, seed 0, all labels | 13% / 3% / 0.84 | +0.10 [+0.02, +0.18] |
| Claude Opus, reference, seed 0, first rater | 6% / 3% / 0.91 | +0.05 [-0.02, +0.11] |
| Claude Opus, reference, seed 0, Claude's references | 6% / 3% / 0.90 | +0.10 [+0.02, +0.18] |
| Claude Opus, reference, seed 1, all labels | 13% / 5% / 0.82 | +0.07 [-0.02, +0.16] |
| Claude Opus, reference, seed 1, first rater | 6% / 5% / 0.88 | +0.02 [-0.06, +0.10] |
| Claude Opus, reference, seed 1, Claude's references | 6% / 5% / 0.88 | +0.08 [-0.02, +0.17] |
| Claude Opus, reference, seed 2, all labels | 16% / 5% / 0.80 | +0.05 [-0.04, +0.13] |
| Claude Opus, reference, seed 2, first rater | 8% / 5% / 0.86 | +0.01 [-0.08, +0.08] |
| Claude Opus, reference, seed 2, Claude's references | 8% / 5% / 0.86 | +0.06 [-0.03, +0.15] |

Incorrect candidates let through (reading, INCORRECT first, seed 0): 7B 195, the examples 132, both 111, contested, first rater 65 and 69, contested, Claude's references 35 and 38; Claude Opus 64, the examples 132, both 64, contested, first rater 37 and 69, contested, Claude's references 32 and 38.
