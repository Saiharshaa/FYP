# Are the references copies of the official solutions? (exploratory, planned before any number)

Similarity of programs in normal form. Near-copy: at least 0.8. Seed 0 unless said otherwise. Main number in bold.

| verifier, problems | right references | near-copies | of them right | near-copies with the original names | median similarity | official solution, tokens: near-copies / others |
|---|---|---|---|---|---|---|
| 7B, HumanEval+ held-out | 102 of 123 | 24 (20%) | 23 | 20 | 0.46 | 38 / 52 |
| 7B, MBPP+ unused | 172 of 276 | 85 (31%) | 74 | 47 | 0.48 | 18 / 30 |
| 14B, HumanEval+ held-out | 99 of 123 | 18 (15%) | 16 | 17 | 0.45 | 26 / 51 |
| 14B, MBPP+ unused | 200 of 276 | 87 (32%) | 81 | 48 | 0.47 | 18 / 29 |
| DeepSeek, HumanEval+ held-out | 69 of 123 | 12 (10%) | 11 | 11 | 0.45 | 52 / 49 |
| DeepSeek, MBPP+ unused | 160 of 276 | 78 (28%) | 65 | 35 | 0.45 | 18 / 28 |

## The gain without near-copies

MCC of the reference minus MCC of reading [95% CI], and the number of problems left. Columns: which similarity counts as a copy.

| verifier, problems | reading prompt | nothing left out | 0.9 or more | 0.8 or more | 0.7 or more | 0.6 or more | 0.5 or more |
|---|---|---|---|---|---|---|---|
| 7B, HumanEval+ held-out | INCORRECT first | +0.23 [+0.11, +0.35] (123) | +0.22 [+0.10, +0.34] (107) | **+0.20 [+0.08, +0.32] (99)** | +0.21 [+0.07, +0.34] (89) | +0.17 [+0.03, +0.31] (81) | +0.15 [+0.00, +0.30] (69) |
| 7B, HumanEval+ held-out | CORRECT first | +0.36 [+0.25, +0.47] (123) | +0.35 [+0.24, +0.46] (107) | +0.34 [+0.21, +0.46] (99) | +0.33 [+0.20, +0.45] (89) | +0.30 [+0.17, +0.43] (81) | +0.30 [+0.15, +0.44] (69) |
| 7B, HumanEval+ held-out | INCORRECT first, three seeds | +0.22 [+0.11, +0.33] (123) |  | +0.19 [+0.08, +0.30] (103) |  |  |  |
| 7B, MBPP+ unused | INCORRECT first | +0.13 [+0.06, +0.22] (276) | +0.13 [+0.03, +0.22] (208) | +0.10 [-0.00, +0.20] (191) | +0.10 [-0.00, +0.20] (183) | +0.07 [-0.03, +0.18] (168) | +0.07 [-0.05, +0.19] (146) |
| 7B, MBPP+ unused | CORRECT first | +0.31 [+0.22, +0.39] (276) | +0.30 [+0.20, +0.40] (208) | +0.26 [+0.16, +0.36] (191) | +0.26 [+0.16, +0.36] (183) | +0.25 [+0.14, +0.35] (168) | +0.26 [+0.14, +0.37] (146) |
| 7B, MBPP+ unused | INCORRECT first, three seeds | +0.09 [+0.02, +0.17] (276) |  | +0.04 [-0.04, +0.12] (218) |  |  |  |
| 14B, HumanEval+ held-out | INCORRECT first | +0.06 [-0.07, +0.19] (123) | +0.02 [-0.11, +0.15] (108) | +0.03 [-0.10, +0.16] (105) | +0.04 [-0.09, +0.18] (99) | +0.02 [-0.11, +0.15] (90) | +0.03 [-0.13, +0.18] (70) |
| 14B, HumanEval+ held-out | CORRECT first | +0.12 [+0.01, +0.22] (123) | +0.08 [-0.03, +0.19] (108) | +0.10 [-0.01, +0.21] (105) | +0.10 [-0.01, +0.21] (99) | +0.09 [-0.04, +0.21] (90) | +0.07 [-0.06, +0.20] (70) |
| 14B, MBPP+ unused | INCORRECT first | +0.10 [+0.02, +0.18] (276) | +0.08 [-0.02, +0.17] (204) | +0.05 [-0.06, +0.15] (189) | +0.05 [-0.05, +0.16] (181) | +0.01 [-0.10, +0.12] (165) | -0.01 [-0.13, +0.11] (147) |
| 14B, MBPP+ unused | CORRECT first | +0.06 [-0.01, +0.14] (276) | +0.01 [-0.08, +0.10] (204) | +0.00 [-0.09, +0.10] (189) | -0.00 [-0.10, +0.10] (181) | -0.04 [-0.14, +0.07] (165) | -0.05 [-0.16, +0.06] (147) |
| DeepSeek, HumanEval+ held-out | INCORRECT first | +0.11 [-0.05, +0.25] (123) | +0.06 [-0.10, +0.22] (115) | +0.07 [-0.09, +0.22] (111) | +0.04 [-0.13, +0.20] (105) | +0.01 [-0.16, +0.18] (98) | -0.05 [-0.24, +0.14] (83) |
| DeepSeek, HumanEval+ held-out | CORRECT first | +0.07 [-0.08, +0.23] (123) | +0.04 [-0.13, +0.20] (115) | +0.03 [-0.13, +0.19] (111) | +0.01 [-0.16, +0.18] (105) | -0.04 [-0.21, +0.13] (98) | -0.09 [-0.27, +0.10] (83) |
| DeepSeek, MBPP+ unused | INCORRECT first | +0.32 [+0.22, +0.42] (276) | +0.30 [+0.18, +0.43] (215) | +0.26 [+0.13, +0.40] (198) | +0.24 [+0.11, +0.38] (193) | +0.22 [+0.08, +0.36] (182) | +0.24 [+0.10, +0.39] (165) |
| DeepSeek, MBPP+ unused | CORRECT first | +0.06 [-0.04, +0.15] (276) | +0.04 [-0.08, +0.15] (215) | +0.02 [-0.10, +0.15] (198) | +0.00 [-0.12, +0.13] (193) | -0.01 [-0.14, +0.12] (182) | +0.02 [-0.11, +0.16] (165) |

## Both parts (INCORRECT first, similarity of at least 0.8)

| verifier, problems | part | problems | MCC reading | MCC reference | difference [95% CI] |
|---|---|---|---|---|---|
| 7B, HumanEval+ held-out | without near-copies | 99 | 0.55 | 0.75 | +0.20 [+0.08, +0.32] |
| 7B, HumanEval+ held-out | near-copies only | 24 | 0.35 | 0.80 | +0.45 [+0.06, +0.83] |
| 7B, MBPP+ unused | without near-copies | 191 | 0.46 | 0.56 | +0.10 [-0.00, +0.20] |
| 7B, MBPP+ unused | near-copies only | 85 | 0.45 | 0.69 | +0.24 [+0.05, +0.43] |
| 14B, HumanEval+ held-out | without near-copies | 105 | 0.71 | 0.75 | +0.03 [-0.10, +0.16] |
| 14B, HumanEval+ held-out | near-copies only | 18 | 0.47 | 0.69 | +0.23 [-0.21, +0.69] |
| 14B, MBPP+ unused | without near-copies | 189 | 0.49 | 0.54 | +0.05 [-0.06, +0.15] |
| 14B, MBPP+ unused | near-copies only | 87 | 0.59 | 0.82 | +0.23 [+0.10, +0.38] |
| DeepSeek, HumanEval+ held-out | without near-copies | 111 | 0.38 | 0.45 | +0.07 [-0.09, +0.22] |
| DeepSeek, HumanEval+ held-out | near-copies only | 12 | 0.25 | 0.68 | +0.42 [-0.03, +0.89] |
| DeepSeek, MBPP+ unused | without near-copies | 198 | 0.15 | 0.41 | +0.26 [+0.13, +0.40] |
| DeepSeek, MBPP+ unused | near-copies only | 78 | 0.19 | 0.61 | +0.43 [+0.27, +0.58] |

## How alike are programs written independently?

Right references of seed 0. Mean similarity with the official solution and with other right programs for the same problem.

| verifier, problems | compared with | problems | official solution | the others | official minus others [95% CI] |
|---|---|---|---|---|---|
| 7B, HumanEval+ held-out | Claude's right references | 101 | 0.56 | 0.51 | +0.050 [-0.013, +0.112] |
| 7B, HumanEval+ held-out | correct candidates of the 1.5B | 89 | 0.57 | 0.70 | -0.132 [-0.186, -0.079] |
| 7B, MBPP+ unused | correct candidates of the 1.5B | 154 | 0.69 | 0.76 | -0.077 [-0.115, -0.040] |
| 14B, HumanEval+ held-out | Claude's right references | 98 | 0.53 | 0.48 | +0.047 [-0.013, +0.107] |
| 14B, HumanEval+ held-out | correct candidates of the 1.5B | 87 | 0.54 | 0.68 | -0.137 [-0.188, -0.084] |
| 14B, MBPP+ unused | correct candidates of the 1.5B | 169 | 0.66 | 0.74 | -0.076 [-0.115, -0.039] |
| DeepSeek, HumanEval+ held-out | Claude's right references | 68 | 0.53 | 0.51 | +0.022 [-0.044, +0.087] |
| DeepSeek, HumanEval+ held-out | correct candidates of the 1.5B | 60 | 0.55 | 0.64 | -0.095 [-0.156, -0.036] |
| DeepSeek, MBPP+ unused | correct candidates of the 1.5B | 136 | 0.66 | 0.75 | -0.083 [-0.123, -0.044] |

## How often are right programs near-copies? (added after the first numbers)

Mean per problem over the right programs of seed 0; the last column uses the problems that both solved.

| problems | right programs of | problems | near-copies [95% CI] | 7B minus this model [95% CI] |
|---|---|---|---|---|
| HumanEval+ held-out | Claude Haiku | 113 | 1% [0, 3] | 23% [15, 33] (95) |
| HumanEval+ held-out | Claude Sonnet | 116 | 5% [2, 9] | 17% [9, 26] (98) |
| HumanEval+ held-out | Claude Opus | 118 | 8% [3, 13] | 14% [5, 23] (100) |
| HumanEval+ held-out | 1.5B's correct candidates | 100 | 23% [16, 31] | -0% [-8, 7] (89) |
| HumanEval+ held-out | 7B | 102 | 23% [15, 30] | - |
| HumanEval+ held-out | 14B | 99 | 16% [9, 23] | 6% [-1, 12] (89) |
| HumanEval+ held-out | DeepSeek | 69 | 16% [7, 25] | 8% [-3, 19] (64) |
| MBPP+ unused | 1.5B's correct candidates | 210 | 39% [34, 45] | -0% [-6, 6] (154) |
| MBPP+ unused | 7B | 172 | 43% [35, 51] | - |
| MBPP+ unused | 14B | 200 | 40% [34, 47] | 1% [-5, 6] (152) |
| MBPP+ unused | DeepSeek | 160 | 41% [33, 48] | -6% [-12, 1] (125) |
