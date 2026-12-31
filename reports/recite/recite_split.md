# Can the verifier recite the problems, and does its reference win only there? (exploratory, planned before any number)

Recited: at least 10 words in a row exactly right after at least one of three cuts, at temperature 0.

| model | HumanEval+ held-out | MBPP+ unused | LiveCodeBench |
|---|---|---|---|
| 7B | 44 of 123 (36%) | 4 of 274 (1%) | 13 of 50 (26%) |

MCC of reading and of the reference, seed 0. Main number in bold.

| model, problems | reading prompt | problems | number | MCC reading | MCC reference | difference [95% CI] |
|---|---|---|---|---|---|---|
| 7B, HumanEval+ held-out | INCORRECT first | all | 123 | 0.53 | 0.76 | +0.23 [+0.11, +0.35] |
| 7B, HumanEval+ held-out | INCORRECT first | **not recited** | 79 | 0.50 | 0.82 | +0.32 [+0.19, +0.45] |
| 7B, HumanEval+ held-out | INCORRECT first | recited only | 44 | 0.58 | 0.67 | +0.10 [-0.10, +0.31] |
| 7B, HumanEval+ held-out | INCORRECT first | neither recited nor a near-copy | 59 | 0.52 | 0.83 | +0.31 [+0.18, +0.43] |
| 7B, HumanEval+ held-out | CORRECT first | all | 123 | 0.40 | 0.76 | +0.36 [+0.25, +0.47] |
| 7B, HumanEval+ held-out | CORRECT first | not recited | 79 | 0.41 | 0.82 | +0.41 [+0.30, +0.53] |
| 7B, HumanEval+ held-out | CORRECT first | recited only | 44 | 0.38 | 0.67 | +0.30 [+0.10, +0.49] |
| 7B, HumanEval+ held-out | CORRECT first | neither recited nor a near-copy | 59 | 0.42 | 0.83 | +0.41 [+0.30, +0.53] |
| 7B, MBPP+ unused | INCORRECT first | all | 276 | 0.48 | 0.62 | +0.13 [+0.06, +0.22] |
| 7B, MBPP+ unused | INCORRECT first | not recited | 270 | 0.48 | 0.63 | +0.15 [+0.06, +0.23] |
| 7B, MBPP+ unused | INCORRECT first | recited only | 4 | 0.56 | -0.17 | -0.73 [-1.15, +0.00] |
| 7B, MBPP+ unused | INCORRECT first | neither recited nor a near-copy | 188 | 0.46 | 0.57 | +0.11 [+0.01, +0.21] |
| 7B, MBPP+ unused | CORRECT first | all | 276 | 0.31 | 0.62 | +0.31 [+0.22, +0.39] |
| 7B, MBPP+ unused | CORRECT first | not recited | 270 | 0.31 | 0.63 | +0.32 [+0.23, +0.40] |
| 7B, MBPP+ unused | CORRECT first | recited only | 4 | 0.38 | -0.17 | -0.55 [-1.07, +0.01] |
| 7B, MBPP+ unused | CORRECT first | neither recited nor a near-copy | 188 | 0.30 | 0.57 | +0.27 [+0.17, +0.37] |

| model, problems | share of | recited problems | others | difference [95% CI] |
|---|---|---|---|---|
| 7B, HumanEval+ held-out | near-copies | 9% | 25% | -16 points [-29, -3] |
| 7B, HumanEval+ held-out | right references | 75% | 87% | -12 points [-27, +2] |
| 7B, MBPP+ unused | near-copies | 25% | 30% | -5 points [-34, +45] |
| 7B, MBPP+ unused | right references | 50% | 62% | -12 points [-63, +39] |
