# The examples check the reference too (exploratory, planned before any number)

Cells: incorrect code accepted / correct code rejected / MCC. Seed 0. Main question in bold.

| verifier, problems | right references that pass the examples | wrong ones that pass | examples alone | examples, then reference | checked reference | with new attempts (references per problem) |
|---|---|---|---|---|---|---|
| 7B, HumanEval+ held-out | 97 of 100 | 6 of 19 | 27% / 2% / 0.75 | 8% / 9% / 0.82 | 11% / 5% / 0.84 | 10% / 5% / 0.85 (1.23) |
| 7B, MBPP+ unused | 171 of 172 | 65 of 104 | 32% / 0% / 0.74 | 13% / 18% / 0.68 | 16% / 9% / 0.75 | 16% / 10% / 0.75 (1.32) |
| 14B, HumanEval+ held-out | 95 of 97 | 13 of 22 | 27% / 2% / 0.75 | 10% / 12% / 0.77 | 12% / 9% / 0.79 | - |
| 14B, MBPP+ unused | 199 of 200 | 46 of 76 | 32% / 0% / 0.74 | 15% / 18% / 0.67 | 16% / 11% / 0.74 | - |
| DeepSeek, HumanEval+ held-out | 63 of 66 | 12 of 53 | 27% / 2% / 0.75 | 7% / 35% / 0.58 | 13% / 7% / 0.81 | 12% / 7% / 0.81 (1.63) |
| DeepSeek, MBPP+ unused | 160 of 160 | 54 of 116 | 32% / 0% / 0.74 | 12% / 30% / 0.57 | 22% / 8% / 0.71 | - |
| Claude Haiku, HumanEval+ held-out | 108 of 110 | 9 of 9 | 27% / 2% / 0.75 | 5% / 8% / 0.86 | 5% / 8% / 0.86 | 5% / 8% / 0.86 (1.03) |
| Claude Sonnet, HumanEval+ held-out | 110 of 112 | 7 of 7 | 27% / 2% / 0.75 | 4% / 3% / 0.92 | 4% / 3% / 0.92 | 4% / 3% / 0.92 (1.03) |
| Claude Opus, HumanEval+ held-out | 112 of 114 | 5 of 5 | 27% / 2% / 0.75 | 5% / 2% / 0.93 | 5% / 2% / 0.93 | 5% / 2% / 0.93 (1.03) |
| 7B, Haiku's code, held-out | 97 of 100 | 6 of 19 | 88% / 2% / 0.17 | 46% / 18% / 0.22 | 75% / 9% / 0.14 | 73% / 9% / 0.15 (1.23) |
| Claude Opus, Haiku's code, held-out | 112 of 114 | 5 of 5 | 88% / 2% / 0.17 | 69% / 2% / 0.37 | 69% / 2% / 0.37 | 69% / 2% / 0.37 (1.03) |

Differences in MCC [95% CI].

| verifier, problems | checked minus examples | with new attempts minus examples | checked minus unchecked | checked minus examples + reading, INCORRECT first | the same, CORRECT first |
|---|---|---|---|---|---|
| 7B, HumanEval+ held-out | **+0.09 [+0.02, +0.15]** | +0.09 [+0.03, +0.16] | +0.02 [-0.03, +0.07] | +0.09 [+0.01, +0.17] | +0.07 [+0.01, +0.15] |
| 7B, MBPP+ unused | **+0.00 [-0.06, +0.06]** | +0.01 [-0.05, +0.07] | +0.07 [+0.02, +0.11] | +0.06 [+0.00, +0.12] | +0.01 [-0.05, +0.07] |
| 14B, HumanEval+ held-out | +0.03 [-0.04, +0.11] | - | +0.01 [-0.02, +0.06] | +0.07 [-0.03, +0.17] | +0.00 [-0.08, +0.08] |
| 14B, MBPP+ unused | -0.00 [-0.07, +0.06] | - | +0.07 [+0.03, +0.11] | +0.10 [+0.03, +0.17] | -0.01 [-0.07, +0.04] |
| DeepSeek, HumanEval+ held-out | +0.05 [-0.02, +0.12] | +0.06 [-0.01, +0.13] | +0.23 [+0.14, +0.32] | +0.42 [+0.32, +0.52] | +0.12 [+0.02, +0.21] |
| DeepSeek, MBPP+ unused | -0.03 [-0.09, +0.02] | - | +0.14 [+0.08, +0.21] | +0.50 [+0.42, +0.59] | +0.03 [-0.03, +0.09] |
| Claude Haiku, HumanEval+ held-out | +0.11 [+0.03, +0.19] | +0.11 [+0.03, +0.19] | +0.00 [+0.00, +0.00] | -0.02 [-0.08, +0.04] | - |
| Claude Sonnet, HumanEval+ held-out | +0.17 [+0.11, +0.24] | +0.17 [+0.11, +0.24] | +0.00 [+0.00, +0.00] | +0.02 [-0.02, +0.06] | - |
| Claude Opus, HumanEval+ held-out | +0.17 [+0.12, +0.24] | +0.17 [+0.12, +0.24] | +0.00 [+0.00, +0.00] | +0.02 [-0.01, +0.05] | - |
| 7B, Haiku's code, held-out | -0.03 [-0.28, +0.26] | -0.02 [-0.27, +0.27] | -0.09 [-0.30, +0.10] | -0.03 [-0.26, +0.25] | - |
| Claude Opus, Haiku's code, held-out | +0.20 [+0.00, +0.53] | +0.20 [+0.00, +0.53] | +0.00 [+0.00, +0.00] | +0.09 [-0.12, +0.36] | - |

## Without the near-copies of the official solutions (added later)

| verifier, problems | left out | examples alone | checked reference | difference in MCC [95% CI] |
|---|---|---|---|---|
| 7B, HumanEval+ held-out | 24 | 29% / 2% / 0.73 | 12% / 6% / 0.82 | +0.09 [+0.02, +0.17] |
| 7B, MBPP+ unused | 85 | 33% / 0% / 0.71 | 18% / 13% / 0.69 | -0.02 [-0.09, +0.05] |
| 14B, HumanEval+ held-out | 18 | 26% / 2% / 0.76 | 11% / 9% / 0.80 | +0.04 [-0.04, +0.12] |
| 14B, MBPP+ unused | 87 | 35% / 0% / 0.70 | 18% / 15% / 0.67 | -0.02 [-0.10, +0.06] |
| DeepSeek, HumanEval+ held-out | 12 | 27% / 2% / 0.75 | 14% / 7% / 0.80 | +0.04 [-0.03, +0.12] |
| DeepSeek, MBPP+ unused | 78 | 33% / 0% / 0.71 | 24% / 11% / 0.66 | -0.04 [-0.11, +0.02] |

## When a false accept costs k times as much as a false reject (added later)

k from 0.25 to 32. Clearly: the 95% interval of the difference in cost lies below zero.

| verifier, problems | wrong among accepted: examples | checked | checked is cheaper than the examples for k | clearly | cheaper than the examples and both readings after them | clearly |
|---|---|---|---|---|---|---|
| 7B, HumanEval+ held-out | 15.7% | 7.4% | 0.31 to 32 | 0.75 to 32 | 0.31 to 32 | 0.89 to 32 |
| 7B, MBPP+ unused | 18.3% | 11.2% | 0.89 to 32 | 1.5 to 32 | 0.89 to 32 | 1.6 to 32 |
| 14B, HumanEval+ held-out | 15.7% | 8.1% | 0.71 to 32 | 1.5 to 32 | 1.1 to 4 | never |
| 14B, MBPP+ unused | 18.3% | 10.9% | 0.94 to 32 | 1.6 to 32 | 1.2 to 32 | 2.5 to 32 |
| DeepSeek, HumanEval+ held-out | 15.7% | 8.5% | 0.53 to 32 | 1.2 to 32 | 0.53 to 8 | 1.2 to 2.1 |
| DeepSeek, MBPP+ unused | 18.3% | 14.2% | 1.2 to 32 | 2.1 to 32 | 1.2 to 5.7 | never |
| Claude Haiku, HumanEval+ held-out | 15.7% | 3.7% | 0.4 to 32 | 0.89 to 32 | never | never |
| Claude Sonnet, HumanEval+ held-out | 15.7% | 2.7% | 0.25 to 32 | 0.26 to 32 | 0.25 to 32 | 7.1 to 32 |
| Claude Opus, HumanEval+ held-out | 15.7% | 3.3% | 0.25 to 32 | 0.25 to 32 | 0.25 to 32 | never |
| 7B, Haiku's code, held-out | 6.1% | 5.6% | 7.6 to 32 | never | never | never |
| Claude Opus, Haiku's code, held-out | 6.1% | 4.8% | 0.31 to 32 | 3.4 to 32 | 0.31 to 32 | never |

## Choosing one of ten candidates

Share of problems solved when one accepted candidate is picked at random, in %. In brackets: minus the examples alone, in points [95% CI].

| verifier, problems | random | best possible | rule | solved | share of the possible gain [95% CI] |
|---|---|---|---|---|---|
| 7B, HumanEval+ held-out | 60.1 | 81.3 | examples | 72.9 | 0.60 [0.46, 0.74] |
| 7B, HumanEval+ held-out | 60.1 | 81.3 | reference | 74.7 (+1.8 [-1.9, +5.5]) | 0.69 [0.52, 0.83] |
| 7B, HumanEval+ held-out | 60.1 | 81.3 | examples, then reference | 76.0 (+3.1 [-0.0, +6.5]) | 0.75 [0.59, 0.88] |
| 7B, HumanEval+ held-out | 60.1 | 81.3 | checked | 76.0 (+3.1 [-0.0, +6.5]) | 0.75 [0.59, 0.88] |
| 7B, HumanEval+ held-out | 60.1 | 81.3 | reading, INCORRECT first | 65.3 (-7.6 [-11.8, -3.8]) | 0.25 [0.12, 0.38] |
| 7B, HumanEval+ held-out | 60.1 | 81.3 | examples, then reading, INCORRECT first | 73.4 (+0.5 [-1.3, +1.9]) | 0.63 [0.47, 0.77] |
| 7B, HumanEval+ held-out | 60.1 | 81.3 | reading, CORRECT first | 63.4 (-9.5 [-13.7, -5.7]) | 0.16 [0.09, 0.24] |
| 7B, HumanEval+ held-out | 60.1 | 81.3 | examples, then reading, CORRECT first | 73.5 (+0.6 [-0.1, +1.7]) | 0.63 [0.49, 0.77] |
| 7B, HumanEval+ held-out | 60.1 | 81.3 | checked, new attempts | 76.2 (+3.3 [+0.1, +6.6]) | 0.76 [0.60, 0.89] |
| 7B, MBPP+ unused | 58.9 | 76.1 | examples | 70.4 | 0.67 [0.57, 0.76] |
| 7B, MBPP+ unused | 58.9 | 76.1 | reference | 67.3 (-3.1 [-5.8, -0.5]) | 0.49 [0.37, 0.61] |
| 7B, MBPP+ unused | 58.9 | 76.1 | examples, then reference | 72.5 (+2.1 [+0.8, +3.6]) | 0.79 [0.70, 0.88] |
| 7B, MBPP+ unused | 58.9 | 76.1 | checked | 72.5 (+2.1 [+0.8, +3.6]) | 0.79 [0.70, 0.88] |
| 7B, MBPP+ unused | 58.9 | 76.1 | reading, INCORRECT first | 63.9 (-6.5 [-9.3, -3.9]) | 0.29 [0.18, 0.40] |
| 7B, MBPP+ unused | 58.9 | 76.1 | examples, then reading, INCORRECT first | 71.5 (+1.1 [-0.2, +2.5]) | 0.73 [0.62, 0.84] |
| 7B, MBPP+ unused | 58.9 | 76.1 | reading, CORRECT first | 60.9 (-9.5 [-12.2, -7.0]) | 0.12 [0.06, 0.17] |
| 7B, MBPP+ unused | 58.9 | 76.1 | examples, then reading, CORRECT first | 70.7 (+0.3 [-0.3, +1.1]) | 0.69 [0.59, 0.78] |
| 7B, MBPP+ unused | 58.9 | 76.1 | checked, new attempts | 72.5 (+2.1 [+0.8, +3.6]) | 0.79 [0.70, 0.88] |
| 14B, HumanEval+ held-out | 60.1 | 81.3 | examples | 72.9 | 0.60 [0.46, 0.74] |
| 14B, HumanEval+ held-out | 60.1 | 81.3 | reference | 74.4 (+1.5 [-1.8, +5.0]) | 0.68 [0.49, 0.83] |
| 14B, HumanEval+ held-out | 60.1 | 81.3 | examples, then reference | 75.0 (+2.1 [-1.1, +5.6]) | 0.71 [0.53, 0.86] |
| 14B, HumanEval+ held-out | 60.1 | 81.3 | checked | 75.0 (+2.1 [-1.1, +5.6]) | 0.71 [0.53, 0.86] |
| 14B, HumanEval+ held-out | 60.1 | 81.3 | reading, INCORRECT first | 67.9 (-5.0 [-9.5, -1.0]) | 0.37 [0.23, 0.52] |
| 14B, HumanEval+ held-out | 60.1 | 81.3 | examples, then reading, INCORRECT first | 74.7 (+1.8 [+0.2, +3.7]) | 0.69 [0.55, 0.82] |
| 14B, HumanEval+ held-out | 60.1 | 81.3 | reading, CORRECT first | 68.5 (-4.4 [-7.6, -1.4]) | 0.40 [0.27, 0.54] |
| 14B, HumanEval+ held-out | 60.1 | 81.3 | examples, then reading, CORRECT first | 74.1 (+1.2 [-0.2, +2.8]) | 0.66 [0.51, 0.80] |
| 14B, MBPP+ unused | 58.9 | 76.1 | examples | 70.4 | 0.67 [0.57, 0.76] |
| 14B, MBPP+ unused | 58.9 | 76.1 | reference | 68.4 (-2.0 [-4.4, +0.3]) | 0.55 [0.42, 0.68] |
| 14B, MBPP+ unused | 58.9 | 76.1 | examples, then reference | 72.2 (+1.8 [+0.3, +3.5]) | 0.78 [0.67, 0.88] |
| 14B, MBPP+ unused | 58.9 | 76.1 | checked | 72.2 (+1.8 [+0.3, +3.5]) | 0.78 [0.67, 0.88] |
| 14B, MBPP+ unused | 58.9 | 76.1 | reading, INCORRECT first | 66.6 (-3.8 [-6.3, -1.4]) | 0.45 [0.33, 0.57] |
| 14B, MBPP+ unused | 58.9 | 76.1 | examples, then reading, INCORRECT first | 71.9 (+1.5 [+0.4, +2.8]) | 0.76 [0.66, 0.85] |
| 14B, MBPP+ unused | 58.9 | 76.1 | reading, CORRECT first | 65.6 (-4.8 [-6.9, -2.8]) | 0.39 [0.29, 0.49] |
| 14B, MBPP+ unused | 58.9 | 76.1 | examples, then reading, CORRECT first | 71.7 (+1.3 [+0.2, +2.4]) | 0.74 [0.64, 0.84] |
| DeepSeek, HumanEval+ held-out | 60.1 | 81.3 | examples | 72.9 | 0.60 [0.46, 0.74] |
| DeepSeek, HumanEval+ held-out | 60.1 | 81.3 | reference | 67.4 (-5.5 [-10.6, -0.5]) | 0.35 [0.18, 0.52] |
| DeepSeek, HumanEval+ held-out | 60.1 | 81.3 | examples, then reference | 75.2 (+2.3 [-0.5, +5.5]) | 0.71 [0.56, 0.85] |
| DeepSeek, HumanEval+ held-out | 60.1 | 81.3 | checked | 75.2 (+2.3 [-0.5, +5.5]) | 0.71 [0.56, 0.85] |
| DeepSeek, HumanEval+ held-out | 60.1 | 81.3 | reading, INCORRECT first | 61.9 (-11.0 [-15.7, -6.6]) | 0.09 [-0.03, 0.21] |
| DeepSeek, HumanEval+ held-out | 60.1 | 81.3 | examples, then reading, INCORRECT first | 73.3 (+0.4 [-1.3, +2.3]) | 0.62 [0.47, 0.77] |
| DeepSeek, HumanEval+ held-out | 60.1 | 81.3 | reading, CORRECT first | 65.5 (-7.4 [-11.6, -3.5]) | 0.26 [0.16, 0.37] |
| DeepSeek, HumanEval+ held-out | 60.1 | 81.3 | examples, then reading, CORRECT first | 74.1 (+1.1 [-0.2, +2.8]) | 0.66 [0.52, 0.79] |
| DeepSeek, HumanEval+ held-out | 60.1 | 81.3 | checked, new attempts | 75.7 (+2.8 [-0.1, +6.0]) | 0.74 [0.58, 0.87] |
| DeepSeek, MBPP+ unused | 58.9 | 76.1 | examples | 70.4 | 0.67 [0.57, 0.76] |
| DeepSeek, MBPP+ unused | 58.9 | 76.1 | reference | 65.8 (-4.6 [-6.9, -2.4]) | 0.40 [0.27, 0.53] |
| DeepSeek, MBPP+ unused | 58.9 | 76.1 | examples, then reference | 71.1 (+0.7 [-0.4, +1.8]) | 0.71 [0.60, 0.81] |
| DeepSeek, MBPP+ unused | 58.9 | 76.1 | checked | 71.1 (+0.7 [-0.4, +1.8]) | 0.71 [0.60, 0.81] |
| DeepSeek, MBPP+ unused | 58.9 | 76.1 | reading, INCORRECT first | 60.2 (-10.2 [-13.0, -7.6]) | 0.07 [-0.00, 0.15] |
| DeepSeek, MBPP+ unused | 58.9 | 76.1 | examples, then reading, INCORRECT first | 70.7 (+0.3 [-0.1, +1.0]) | 0.69 [0.59, 0.78] |
| DeepSeek, MBPP+ unused | 58.9 | 76.1 | reading, CORRECT first | 63.7 (-6.7 [-9.3, -4.2]) | 0.28 [0.19, 0.38] |
| DeepSeek, MBPP+ unused | 58.9 | 76.1 | examples, then reading, CORRECT first | 71.8 (+1.4 [+0.2, +2.8]) | 0.75 [0.64, 0.85] |
| Claude Haiku, HumanEval+ held-out | 60.1 | 81.3 | examples | 72.9 | 0.60 [0.46, 0.74] |
| Claude Haiku, HumanEval+ held-out | 60.1 | 81.3 | reference | 78.2 (+5.2 [+2.4, +8.6]) | 0.85 [0.74, 0.95] |
| Claude Haiku, HumanEval+ held-out | 60.1 | 81.3 | examples, then reference | 78.4 (+5.5 [+2.7, +8.9]) | 0.86 [0.76, 0.95] |
| Claude Haiku, HumanEval+ held-out | 60.1 | 81.3 | checked | 78.4 (+5.5 [+2.7, +8.9]) | 0.86 [0.76, 0.95] |
| Claude Haiku, HumanEval+ held-out | 60.1 | 81.3 | reading, INCORRECT first | 78.1 (+5.2 [+1.8, +8.8]) | 0.85 [0.73, 0.94] |
| Claude Haiku, HumanEval+ held-out | 60.1 | 81.3 | examples, then reading, INCORRECT first | 79.2 (+6.3 [+3.5, +9.6]) | 0.90 [0.81, 0.97] |
| Claude Haiku, HumanEval+ held-out | 60.1 | 81.3 | checked, new attempts | 78.4 (+5.5 [+2.7, +8.9]) | 0.86 [0.76, 0.95] |
| Claude Sonnet, HumanEval+ held-out | 60.1 | 81.3 | examples | 72.9 | 0.60 [0.46, 0.74] |
| Claude Sonnet, HumanEval+ held-out | 60.1 | 81.3 | reference | 80.1 (+7.2 [+4.0, +11.0]) | 0.94 [0.86, 1.00] |
| Claude Sonnet, HumanEval+ held-out | 60.1 | 81.3 | examples, then reference | 80.2 (+7.3 [+4.1, +11.1]) | 0.95 [0.88, 1.00] |
| Claude Sonnet, HumanEval+ held-out | 60.1 | 81.3 | checked | 80.2 (+7.3 [+4.1, +11.1]) | 0.95 [0.88, 1.00] |
| Claude Sonnet, HumanEval+ held-out | 60.1 | 81.3 | reading, INCORRECT first | 78.7 (+5.8 [+3.0, +9.0]) | 0.88 [0.77, 0.96] |
| Claude Sonnet, HumanEval+ held-out | 60.1 | 81.3 | examples, then reading, INCORRECT first | 78.9 (+6.0 [+3.2, +9.2]) | 0.89 [0.78, 0.97] |
| Claude Sonnet, HumanEval+ held-out | 60.1 | 81.3 | checked, new attempts | 80.2 (+7.3 [+4.1, +11.1]) | 0.95 [0.88, 1.00] |
| Claude Opus, HumanEval+ held-out | 60.1 | 81.3 | examples | 72.9 | 0.60 [0.46, 0.74] |
| Claude Opus, HumanEval+ held-out | 60.1 | 81.3 | reference | 79.4 (+6.5 [+3.5, +9.8]) | 0.91 [0.81, 1.00] |
| Claude Opus, HumanEval+ held-out | 60.1 | 81.3 | examples, then reference | 79.5 (+6.6 [+3.7, +9.9]) | 0.91 [0.82, 1.00] |
| Claude Opus, HumanEval+ held-out | 60.1 | 81.3 | checked | 79.5 (+6.6 [+3.7, +9.9]) | 0.91 [0.82, 1.00] |
| Claude Opus, HumanEval+ held-out | 60.1 | 81.3 | reading, INCORRECT first | 79.1 (+6.2 [+3.2, +9.7]) | 0.90 [0.79, 0.98] |
| Claude Opus, HumanEval+ held-out | 60.1 | 81.3 | examples, then reading, INCORRECT first | 79.3 (+6.4 [+3.4, +9.8]) | 0.90 [0.80, 0.98] |
| Claude Opus, HumanEval+ held-out | 60.1 | 81.3 | checked, new attempts | 79.5 (+6.6 [+3.7, +9.9]) | 0.91 [0.82, 1.00] |
| 7B, Haiku's code, held-out | 93.3 | 95.1 | examples | 93.3 | 0.00 [nan, nan] |
| 7B, Haiku's code, held-out | 93.3 | 95.1 | reference | 93.3 (+0.1 [+0.0, +0.2]) | 0.04 [nan, nan] |
| 7B, Haiku's code, held-out | 93.3 | 95.1 | examples, then reference | 93.3 (+0.1 [+0.0, +0.2]) | 0.04 [nan, nan] |
| 7B, Haiku's code, held-out | 93.3 | 95.1 | checked | 93.3 (+0.1 [+0.0, +0.2]) | 0.04 [nan, nan] |
| 7B, Haiku's code, held-out | 93.3 | 95.1 | reading, INCORRECT first | 93.2 (-0.1 [-1.1, +0.6]) | -0.04 [nan, nan] |
| 7B, Haiku's code, held-out | 93.3 | 95.1 | examples, then reading, INCORRECT first | 93.2 (-0.1 [-1.1, +0.6]) | -0.04 [nan, nan] |
| 7B, Haiku's code, held-out | 93.3 | 95.1 | checked, new attempts | 93.4 (+0.2 [+0.0, +0.4]) | 0.09 [nan, nan] |
| Claude Opus, Haiku's code, held-out | 93.3 | 95.1 | examples | 93.3 | 0.00 [nan, nan] |
| Claude Opus, Haiku's code, held-out | 93.3 | 95.1 | reference | 93.3 (-0.0 [-1.1, +0.7]) | -0.00 [nan, nan] |
| Claude Opus, Haiku's code, held-out | 93.3 | 95.1 | examples, then reference | 93.3 (-0.0 [-1.1, +0.7]) | -0.00 [nan, nan] |
| Claude Opus, Haiku's code, held-out | 93.3 | 95.1 | checked | 93.3 (-0.0 [-1.1, +0.7]) | -0.00 [nan, nan] |
| Claude Opus, Haiku's code, held-out | 93.3 | 95.1 | reading, INCORRECT first | 93.3 (+0.1 [-1.0, +0.8]) | 0.04 [nan, nan] |
| Claude Opus, Haiku's code, held-out | 93.3 | 95.1 | examples, then reading, INCORRECT first | 93.3 (+0.1 [-1.0, +0.8]) | 0.04 [nan, nan] |
| Claude Opus, Haiku's code, held-out | 93.3 | 95.1 | checked, new attempts | 93.3 (-0.0 [-1.1, +0.7]) | -0.00 [nan, nan] |

# Without the examples that the official solution fails

Cells: incorrect code accepted / correct code rejected / MCC. Seed 0. Main question in bold.

| verifier, problems | right references that pass the examples | wrong ones that pass | examples alone | examples, then reference | checked reference | with new attempts (references per problem) |
|---|---|---|---|---|---|---|
| 7B, HumanEval+ held-out | 99 of 100 | 6 of 19 | 28% / 1% / 0.77 | 8% / 8% / 0.84 | 12% / 4% / 0.86 | 11% / 4% / 0.86 (1.20) |
| 7B, MBPP+ unused | 171 of 172 | 65 of 104 | 32% / 0% / 0.74 | 13% / 18% / 0.68 | 16% / 9% / 0.75 | 16% / 10% / 0.75 (1.32) |
| 14B, HumanEval+ held-out | 97 of 97 | 13 of 22 | 28% / 1% / 0.77 | 10% / 10% / 0.79 | 12% / 8% / 0.80 | - |
| 14B, MBPP+ unused | 199 of 200 | 46 of 76 | 32% / 0% / 0.74 | 15% / 18% / 0.67 | 16% / 11% / 0.74 | - |
| DeepSeek, HumanEval+ held-out | 65 of 66 | 12 of 53 | 28% / 1% / 0.77 | 7% / 34% / 0.59 | 13% / 5% / 0.82 | 12% / 6% / 0.83 (1.59) |
| DeepSeek, MBPP+ unused | 160 of 160 | 54 of 116 | 32% / 0% / 0.74 | 12% / 30% / 0.57 | 22% / 8% / 0.71 | - |
| Claude Haiku, HumanEval+ held-out | 110 of 110 | 9 of 9 | 28% / 1% / 0.77 | 5% / 6% / 0.88 | 5% / 6% / 0.88 | 5% / 6% / 0.88 (1.00) |
| Claude Sonnet, HumanEval+ held-out | 112 of 112 | 7 of 7 | 28% / 1% / 0.77 | 4% / 2% / 0.94 | 4% / 2% / 0.94 | 4% / 2% / 0.94 (1.00) |
| Claude Opus, HumanEval+ held-out | 114 of 114 | 5 of 5 | 28% / 1% / 0.77 | 5% / 1% / 0.95 | 5% / 1% / 0.95 | 5% / 1% / 0.95 (1.00) |
| 7B, Haiku's code, held-out | 99 of 100 | 6 of 19 | 88% / 0% / 0.34 | 46% / 16% / 0.24 | 75% / 7% / 0.16 | 73% / 7% / 0.17 (1.20) |
| Claude Opus, Haiku's code, held-out | 114 of 114 | 5 of 5 | 88% / 0% / 0.34 | 69% / 0% / 0.49 | 69% / 0% / 0.49 | 69% / 0% / 0.49 (1.00) |

Differences in MCC [95% CI].

| verifier, problems | checked minus examples | with new attempts minus examples | checked minus unchecked | checked minus examples + reading, INCORRECT first | the same, CORRECT first |
|---|---|---|---|---|---|
| 7B, HumanEval+ held-out | **+0.08 [+0.02, +0.15]** | +0.09 [+0.03, +0.16] | +0.02 [-0.03, +0.07] | +0.09 [+0.01, +0.17] | +0.07 [+0.01, +0.14] |
| 7B, MBPP+ unused | **+0.00 [-0.06, +0.06]** | +0.01 [-0.05, +0.07] | +0.07 [+0.02, +0.11] | +0.06 [+0.00, +0.12] | +0.01 [-0.05, +0.07] |
| 14B, HumanEval+ held-out | +0.03 [-0.05, +0.10] | - | +0.01 [-0.02, +0.06] | +0.07 [-0.03, +0.17] | -0.00 [-0.08, +0.08] |
| 14B, MBPP+ unused | -0.00 [-0.07, +0.06] | - | +0.07 [+0.03, +0.11] | +0.10 [+0.03, +0.17] | -0.01 [-0.07, +0.04] |
| DeepSeek, HumanEval+ held-out | +0.05 [-0.02, +0.12] | +0.06 [-0.01, +0.13] | +0.23 [+0.15, +0.32] | +0.43 [+0.33, +0.52] | +0.12 [+0.02, +0.22] |
| DeepSeek, MBPP+ unused | -0.03 [-0.09, +0.02] | - | +0.14 [+0.08, +0.21] | +0.50 [+0.42, +0.59] | +0.03 [-0.03, +0.09] |
| Claude Haiku, HumanEval+ held-out | +0.10 [+0.02, +0.18] | +0.10 [+0.02, +0.18] | +0.00 [+0.00, +0.00] | -0.01 [-0.08, +0.05] | - |
| Claude Sonnet, HumanEval+ held-out | +0.17 [+0.11, +0.23] | +0.17 [+0.11, +0.23] | +0.00 [+0.00, +0.00] | +0.02 [-0.02, +0.06] | - |
| Claude Opus, HumanEval+ held-out | +0.17 [+0.12, +0.23] | +0.17 [+0.12, +0.23] | +0.00 [+0.00, +0.00] | +0.02 [-0.01, +0.05] | - |
| 7B, Haiku's code, held-out | -0.17 [-0.37, +0.26] | -0.16 [-0.36, +0.27] | -0.08 [-0.31, +0.12] | -0.02 [-0.28, +0.28] | - |
| Claude Opus, Haiku's code, held-out | +0.16 [-0.05, +0.63] | +0.16 [-0.05, +0.63] | +0.00 [+0.00, +0.00] | +0.11 [-0.12, +0.40] | - |

## Without the near-copies of the official solutions (added later)

| verifier, problems | left out | examples alone | checked reference | difference in MCC [95% CI] |
|---|---|---|---|---|
| 7B, HumanEval+ held-out | 24 | 29% / 1% / 0.76 | 12% / 4% / 0.84 | +0.09 [+0.01, +0.17] |
| 7B, MBPP+ unused | 85 | 33% / 0% / 0.71 | 18% / 13% / 0.69 | -0.02 [-0.09, +0.05] |
| 14B, HumanEval+ held-out | 18 | 26% / 1% / 0.78 | 12% / 7% / 0.81 | +0.04 [-0.05, +0.12] |
| 14B, MBPP+ unused | 87 | 35% / 0% / 0.70 | 18% / 15% / 0.67 | -0.02 [-0.10, +0.06] |
| DeepSeek, HumanEval+ held-out | 12 | 27% / 1% / 0.78 | 14% / 5% / 0.82 | +0.04 [-0.04, +0.11] |
| DeepSeek, MBPP+ unused | 78 | 33% / 0% / 0.71 | 24% / 11% / 0.66 | -0.04 [-0.11, +0.02] |

## When a false accept costs k times as much as a false reject (added later)

k from 0.25 to 32. Clearly: the 95% interval of the difference in cost lies below zero.

| verifier, problems | wrong among accepted: examples | checked | checked is cheaper than the examples for k | clearly | cheaper than the examples and both readings after them | clearly |
|---|---|---|---|---|---|---|
| 7B, HumanEval+ held-out | 15.6% | 7.4% | 0.31 to 32 | 0.75 to 32 | 0.31 to 32 | 0.89 to 32 |
| 7B, MBPP+ unused | 18.3% | 11.2% | 0.89 to 32 | 1.5 to 32 | 0.89 to 32 | 1.6 to 32 |
| 14B, HumanEval+ held-out | 15.6% | 8.1% | 0.71 to 32 | 1.5 to 32 | 1.1 to 3.8 | never |
| 14B, MBPP+ unused | 18.3% | 10.9% | 0.94 to 32 | 1.6 to 32 | 1.2 to 32 | 2.5 to 32 |
| DeepSeek, HumanEval+ held-out | 15.6% | 8.5% | 0.53 to 32 | 1.2 to 32 | 0.53 to 8 | 1.2 to 2.1 |
| DeepSeek, MBPP+ unused | 18.3% | 14.2% | 1.2 to 32 | 2.1 to 32 | 1.2 to 5.7 | never |
| Claude Haiku, HumanEval+ held-out | 15.6% | 3.6% | 0.4 to 32 | 0.89 to 32 | never | never |
| Claude Sonnet, HumanEval+ held-out | 15.6% | 2.7% | 0.25 to 32 | 0.26 to 32 | 0.25 to 32 | 7.1 to 32 |
| Claude Opus, HumanEval+ held-out | 15.6% | 3.3% | 0.25 to 32 | 0.25 to 32 | 0.25 to 32 | never |
| 7B, Haiku's code, held-out | 6.0% | 5.5% | 7.6 to 32 | never | never | never |
| Claude Opus, Haiku's code, held-out | 6.0% | 4.8% | 0.31 to 32 | 3.4 to 32 | 0.31 to 32 | never |

## Choosing one of ten candidates

Share of problems solved when one accepted candidate is picked at random, in %. In brackets: minus the examples alone, in points [95% CI].

| verifier, problems | random | best possible | rule | solved | share of the possible gain [95% CI] |
|---|---|---|---|---|---|
| 7B, HumanEval+ held-out | 60.1 | 81.3 | examples | 72.9 | 0.60 [0.46, 0.74] |
| 7B, HumanEval+ held-out | 60.1 | 81.3 | reference | 74.7 (+1.8 [-1.9, +5.5]) | 0.69 [0.52, 0.83] |
| 7B, HumanEval+ held-out | 60.1 | 81.3 | examples, then reference | 76.0 (+3.1 [-0.0, +6.5]) | 0.75 [0.59, 0.88] |
| 7B, HumanEval+ held-out | 60.1 | 81.3 | checked | 76.0 (+3.1 [-0.0, +6.5]) | 0.75 [0.59, 0.88] |
| 7B, HumanEval+ held-out | 60.1 | 81.3 | reading, INCORRECT first | 65.3 (-7.6 [-11.8, -3.8]) | 0.25 [0.12, 0.38] |
| 7B, HumanEval+ held-out | 60.1 | 81.3 | examples, then reading, INCORRECT first | 73.4 (+0.5 [-1.3, +1.9]) | 0.63 [0.47, 0.77] |
| 7B, HumanEval+ held-out | 60.1 | 81.3 | reading, CORRECT first | 63.4 (-9.5 [-13.7, -5.7]) | 0.16 [0.09, 0.24] |
| 7B, HumanEval+ held-out | 60.1 | 81.3 | examples, then reading, CORRECT first | 73.5 (+0.6 [-0.1, +1.7]) | 0.63 [0.49, 0.77] |
| 7B, HumanEval+ held-out | 60.1 | 81.3 | checked, new attempts | 76.2 (+3.3 [+0.1, +6.6]) | 0.76 [0.60, 0.89] |
| 7B, MBPP+ unused | 58.9 | 76.1 | examples | 70.4 | 0.67 [0.57, 0.76] |
| 7B, MBPP+ unused | 58.9 | 76.1 | reference | 67.3 (-3.1 [-5.8, -0.5]) | 0.49 [0.37, 0.61] |
| 7B, MBPP+ unused | 58.9 | 76.1 | examples, then reference | 72.5 (+2.1 [+0.8, +3.6]) | 0.79 [0.70, 0.88] |
| 7B, MBPP+ unused | 58.9 | 76.1 | checked | 72.5 (+2.1 [+0.8, +3.6]) | 0.79 [0.70, 0.88] |
| 7B, MBPP+ unused | 58.9 | 76.1 | reading, INCORRECT first | 63.9 (-6.5 [-9.3, -3.9]) | 0.29 [0.18, 0.40] |
| 7B, MBPP+ unused | 58.9 | 76.1 | examples, then reading, INCORRECT first | 71.5 (+1.1 [-0.2, +2.5]) | 0.73 [0.62, 0.84] |
| 7B, MBPP+ unused | 58.9 | 76.1 | reading, CORRECT first | 60.9 (-9.5 [-12.2, -7.0]) | 0.12 [0.06, 0.17] |
| 7B, MBPP+ unused | 58.9 | 76.1 | examples, then reading, CORRECT first | 70.7 (+0.3 [-0.3, +1.1]) | 0.69 [0.59, 0.78] |
| 7B, MBPP+ unused | 58.9 | 76.1 | checked, new attempts | 72.5 (+2.1 [+0.8, +3.6]) | 0.79 [0.70, 0.88] |
| 14B, HumanEval+ held-out | 60.1 | 81.3 | examples | 72.9 | 0.60 [0.46, 0.74] |
| 14B, HumanEval+ held-out | 60.1 | 81.3 | reference | 74.4 (+1.5 [-1.8, +5.0]) | 0.68 [0.49, 0.83] |
| 14B, HumanEval+ held-out | 60.1 | 81.3 | examples, then reference | 75.0 (+2.1 [-1.1, +5.6]) | 0.71 [0.53, 0.86] |
| 14B, HumanEval+ held-out | 60.1 | 81.3 | checked | 75.0 (+2.1 [-1.1, +5.6]) | 0.71 [0.53, 0.86] |
| 14B, HumanEval+ held-out | 60.1 | 81.3 | reading, INCORRECT first | 67.9 (-5.0 [-9.5, -1.0]) | 0.37 [0.23, 0.52] |
| 14B, HumanEval+ held-out | 60.1 | 81.3 | examples, then reading, INCORRECT first | 74.7 (+1.8 [+0.2, +3.7]) | 0.69 [0.55, 0.82] |
| 14B, HumanEval+ held-out | 60.1 | 81.3 | reading, CORRECT first | 68.5 (-4.4 [-7.6, -1.4]) | 0.40 [0.27, 0.54] |
| 14B, HumanEval+ held-out | 60.1 | 81.3 | examples, then reading, CORRECT first | 74.1 (+1.2 [-0.2, +2.8]) | 0.66 [0.51, 0.80] |
| 14B, MBPP+ unused | 58.9 | 76.1 | examples | 70.4 | 0.67 [0.57, 0.76] |
| 14B, MBPP+ unused | 58.9 | 76.1 | reference | 68.4 (-2.0 [-4.4, +0.3]) | 0.55 [0.42, 0.68] |
| 14B, MBPP+ unused | 58.9 | 76.1 | examples, then reference | 72.2 (+1.8 [+0.3, +3.5]) | 0.78 [0.67, 0.88] |
| 14B, MBPP+ unused | 58.9 | 76.1 | checked | 72.2 (+1.8 [+0.3, +3.5]) | 0.78 [0.67, 0.88] |
| 14B, MBPP+ unused | 58.9 | 76.1 | reading, INCORRECT first | 66.6 (-3.8 [-6.3, -1.4]) | 0.45 [0.33, 0.57] |
| 14B, MBPP+ unused | 58.9 | 76.1 | examples, then reading, INCORRECT first | 71.9 (+1.5 [+0.4, +2.8]) | 0.76 [0.66, 0.85] |
| 14B, MBPP+ unused | 58.9 | 76.1 | reading, CORRECT first | 65.6 (-4.8 [-6.9, -2.8]) | 0.39 [0.29, 0.49] |
| 14B, MBPP+ unused | 58.9 | 76.1 | examples, then reading, CORRECT first | 71.7 (+1.3 [+0.2, +2.4]) | 0.74 [0.64, 0.84] |
| DeepSeek, HumanEval+ held-out | 60.1 | 81.3 | examples | 72.9 | 0.60 [0.46, 0.74] |
| DeepSeek, HumanEval+ held-out | 60.1 | 81.3 | reference | 67.4 (-5.5 [-10.6, -0.5]) | 0.35 [0.18, 0.52] |
| DeepSeek, HumanEval+ held-out | 60.1 | 81.3 | examples, then reference | 75.2 (+2.3 [-0.5, +5.5]) | 0.71 [0.56, 0.85] |
| DeepSeek, HumanEval+ held-out | 60.1 | 81.3 | checked | 75.2 (+2.3 [-0.5, +5.5]) | 0.71 [0.56, 0.85] |
| DeepSeek, HumanEval+ held-out | 60.1 | 81.3 | reading, INCORRECT first | 61.9 (-11.0 [-15.7, -6.6]) | 0.09 [-0.03, 0.21] |
| DeepSeek, HumanEval+ held-out | 60.1 | 81.3 | examples, then reading, INCORRECT first | 73.3 (+0.4 [-1.3, +2.3]) | 0.62 [0.47, 0.77] |
| DeepSeek, HumanEval+ held-out | 60.1 | 81.3 | reading, CORRECT first | 65.5 (-7.4 [-11.6, -3.5]) | 0.26 [0.16, 0.37] |
| DeepSeek, HumanEval+ held-out | 60.1 | 81.3 | examples, then reading, CORRECT first | 74.1 (+1.1 [-0.2, +2.8]) | 0.66 [0.52, 0.79] |
| DeepSeek, HumanEval+ held-out | 60.1 | 81.3 | checked, new attempts | 75.7 (+2.8 [-0.1, +6.0]) | 0.74 [0.58, 0.87] |
| DeepSeek, MBPP+ unused | 58.9 | 76.1 | examples | 70.4 | 0.67 [0.57, 0.76] |
| DeepSeek, MBPP+ unused | 58.9 | 76.1 | reference | 65.8 (-4.6 [-6.9, -2.4]) | 0.40 [0.27, 0.53] |
| DeepSeek, MBPP+ unused | 58.9 | 76.1 | examples, then reference | 71.1 (+0.7 [-0.4, +1.8]) | 0.71 [0.60, 0.81] |
| DeepSeek, MBPP+ unused | 58.9 | 76.1 | checked | 71.1 (+0.7 [-0.4, +1.8]) | 0.71 [0.60, 0.81] |
| DeepSeek, MBPP+ unused | 58.9 | 76.1 | reading, INCORRECT first | 60.2 (-10.2 [-13.0, -7.6]) | 0.07 [-0.00, 0.15] |
| DeepSeek, MBPP+ unused | 58.9 | 76.1 | examples, then reading, INCORRECT first | 70.7 (+0.3 [-0.1, +1.0]) | 0.69 [0.59, 0.78] |
| DeepSeek, MBPP+ unused | 58.9 | 76.1 | reading, CORRECT first | 63.7 (-6.7 [-9.3, -4.2]) | 0.28 [0.19, 0.38] |
| DeepSeek, MBPP+ unused | 58.9 | 76.1 | examples, then reading, CORRECT first | 71.8 (+1.4 [+0.2, +2.8]) | 0.75 [0.64, 0.85] |
| Claude Haiku, HumanEval+ held-out | 60.1 | 81.3 | examples | 72.9 | 0.60 [0.46, 0.74] |
| Claude Haiku, HumanEval+ held-out | 60.1 | 81.3 | reference | 78.2 (+5.2 [+2.4, +8.6]) | 0.85 [0.74, 0.95] |
| Claude Haiku, HumanEval+ held-out | 60.1 | 81.3 | examples, then reference | 78.4 (+5.5 [+2.7, +8.9]) | 0.86 [0.76, 0.95] |
| Claude Haiku, HumanEval+ held-out | 60.1 | 81.3 | checked | 78.4 (+5.5 [+2.7, +8.9]) | 0.86 [0.76, 0.95] |
| Claude Haiku, HumanEval+ held-out | 60.1 | 81.3 | reading, INCORRECT first | 78.1 (+5.2 [+1.8, +8.8]) | 0.85 [0.73, 0.94] |
| Claude Haiku, HumanEval+ held-out | 60.1 | 81.3 | examples, then reading, INCORRECT first | 79.2 (+6.3 [+3.5, +9.6]) | 0.90 [0.81, 0.97] |
| Claude Haiku, HumanEval+ held-out | 60.1 | 81.3 | checked, new attempts | 78.4 (+5.5 [+2.7, +8.9]) | 0.86 [0.76, 0.95] |
| Claude Sonnet, HumanEval+ held-out | 60.1 | 81.3 | examples | 72.9 | 0.60 [0.46, 0.74] |
| Claude Sonnet, HumanEval+ held-out | 60.1 | 81.3 | reference | 80.1 (+7.2 [+4.0, +11.0]) | 0.94 [0.86, 1.00] |
| Claude Sonnet, HumanEval+ held-out | 60.1 | 81.3 | examples, then reference | 80.2 (+7.3 [+4.1, +11.1]) | 0.95 [0.88, 1.00] |
| Claude Sonnet, HumanEval+ held-out | 60.1 | 81.3 | checked | 80.2 (+7.3 [+4.1, +11.1]) | 0.95 [0.88, 1.00] |
| Claude Sonnet, HumanEval+ held-out | 60.1 | 81.3 | reading, INCORRECT first | 78.7 (+5.8 [+3.0, +9.0]) | 0.88 [0.77, 0.96] |
| Claude Sonnet, HumanEval+ held-out | 60.1 | 81.3 | examples, then reading, INCORRECT first | 78.9 (+6.0 [+3.2, +9.2]) | 0.89 [0.78, 0.97] |
| Claude Sonnet, HumanEval+ held-out | 60.1 | 81.3 | checked, new attempts | 80.2 (+7.3 [+4.1, +11.1]) | 0.95 [0.88, 1.00] |
| Claude Opus, HumanEval+ held-out | 60.1 | 81.3 | examples | 72.9 | 0.60 [0.46, 0.74] |
| Claude Opus, HumanEval+ held-out | 60.1 | 81.3 | reference | 79.4 (+6.5 [+3.5, +9.8]) | 0.91 [0.81, 1.00] |
| Claude Opus, HumanEval+ held-out | 60.1 | 81.3 | examples, then reference | 79.5 (+6.6 [+3.7, +9.9]) | 0.91 [0.82, 1.00] |
| Claude Opus, HumanEval+ held-out | 60.1 | 81.3 | checked | 79.5 (+6.6 [+3.7, +9.9]) | 0.91 [0.82, 1.00] |
| Claude Opus, HumanEval+ held-out | 60.1 | 81.3 | reading, INCORRECT first | 79.1 (+6.2 [+3.2, +9.7]) | 0.90 [0.79, 0.98] |
| Claude Opus, HumanEval+ held-out | 60.1 | 81.3 | examples, then reading, INCORRECT first | 79.3 (+6.4 [+3.4, +9.8]) | 0.90 [0.80, 0.98] |
| Claude Opus, HumanEval+ held-out | 60.1 | 81.3 | checked, new attempts | 79.5 (+6.6 [+3.7, +9.9]) | 0.91 [0.82, 1.00] |
| 7B, Haiku's code, held-out | 93.3 | 95.1 | examples | 93.3 | 0.00 [nan, nan] |
| 7B, Haiku's code, held-out | 93.3 | 95.1 | reference | 93.3 (+0.1 [+0.0, +0.2]) | 0.04 [nan, nan] |
| 7B, Haiku's code, held-out | 93.3 | 95.1 | examples, then reference | 93.3 (+0.1 [+0.0, +0.2]) | 0.04 [nan, nan] |
| 7B, Haiku's code, held-out | 93.3 | 95.1 | checked | 93.3 (+0.1 [+0.0, +0.2]) | 0.04 [nan, nan] |
| 7B, Haiku's code, held-out | 93.3 | 95.1 | reading, INCORRECT first | 93.2 (-0.1 [-1.1, +0.6]) | -0.04 [nan, nan] |
| 7B, Haiku's code, held-out | 93.3 | 95.1 | examples, then reading, INCORRECT first | 93.2 (-0.1 [-1.1, +0.6]) | -0.04 [nan, nan] |
| 7B, Haiku's code, held-out | 93.3 | 95.1 | checked, new attempts | 93.4 (+0.2 [+0.0, +0.4]) | 0.09 [nan, nan] |
| Claude Opus, Haiku's code, held-out | 93.3 | 95.1 | examples | 93.3 | 0.00 [nan, nan] |
| Claude Opus, Haiku's code, held-out | 93.3 | 95.1 | reference | 93.3 (-0.0 [-1.1, +0.7]) | -0.00 [nan, nan] |
| Claude Opus, Haiku's code, held-out | 93.3 | 95.1 | examples, then reference | 93.3 (-0.0 [-1.1, +0.7]) | -0.00 [nan, nan] |
| Claude Opus, Haiku's code, held-out | 93.3 | 95.1 | checked | 93.3 (-0.0 [-1.1, +0.7]) | -0.00 [nan, nan] |
| Claude Opus, Haiku's code, held-out | 93.3 | 95.1 | reading, INCORRECT first | 93.3 (+0.1 [-1.0, +0.8]) | 0.04 [nan, nan] |
| Claude Opus, Haiku's code, held-out | 93.3 | 95.1 | examples, then reading, INCORRECT first | 93.3 (+0.1 [-1.0, +0.8]) | 0.04 [nan, nan] |
| Claude Opus, Haiku's code, held-out | 93.3 | 95.1 | checked, new attempts | 93.3 (-0.0 [-1.1, +0.7]) | -0.00 [nan, nan] |
