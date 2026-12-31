# A vote across different models (exploratory)

Cells: incorrect code accepted / correct code rejected / MCC. Seed 0. Differences in MCC with 95% intervals over problems. The best member is picked on the same problems, which favours it.

## open models, HumanEval+ held-out

The examples alone: 27% / 2% / 0.75.

| way of checking | 7B | 14B | DeepSeek | vote | minus 7B | minus the best member | minus the examples |
|---|---|---|---|---|---|---|---|
| reading, INCORRECT first | 47% / 6% / 0.53 | 14% / 17% / 0.69 | 5% / 63% / 0.37 | 14% / 14% / 0.71 | +0.18 [+0.09, +0.26] | +0.02 [-0.02, +0.07] (14B) | -0.04 [-0.15, +0.06] |
| reading, CORRECT first | 74% / 1% / 0.40 | 40% / 4% / 0.63 | 49% / 14% / 0.40 | 54% / 1% / 0.56 | +0.16 [+0.10, +0.22] | -0.07 [-0.12, -0.01] (14B) | -0.19 [-0.29, -0.10] |
| reference | 16% / 8% / 0.76 | 15% / 10% / 0.74 | 18% / 34% / 0.47 | 13% / 9% / 0.77 | +0.01 [-0.06, +0.09] | +0.01 [-0.06, +0.09] (7B) | +0.02 [-0.08, +0.13] |
| checked reference | 11% / 5% / 0.84 | 12% / 9% / 0.79 | 13% / 7% / 0.81 | 12% / 5% / 0.83 | -0.01 [-0.04, +0.02] | -0.01 [-0.04, +0.02] (7B) | +0.08 [+0.01, +0.14] |

The 7B's own references, voting over three seeds: 15% / 6% / 0.80. Three models minus three seeds: -0.03 [-0.11, +0.05].

## open models, MBPP+ unused

The examples alone: 32% / 0% / 0.74.

| way of checking | 7B | 14B | DeepSeek | vote | minus 7B | minus the best member | minus the examples |
|---|---|---|---|---|---|---|---|
| reading, INCORRECT first | 45% / 11% / 0.48 | 31% / 16% / 0.53 | 3% / 85% / 0.18 | 28% / 20% / 0.52 | +0.04 [-0.01, +0.09] | -0.01 [-0.04, +0.02] (14B) | -0.22 [-0.29, -0.15] |
| reading, CORRECT first | 79% / 2% / 0.31 | 48% / 4% / 0.56 | 49% / 11% / 0.45 | 59% / 3% / 0.48 | +0.17 [+0.13, +0.22] | -0.08 [-0.11, -0.05] (14B) | -0.26 [-0.32, -0.20] |
| reference | 19% / 18% / 0.62 | 19% / 17% / 0.63 | 19% / 30% / 0.50 | 18% / 19% / 0.62 | +0.00 [-0.05, +0.06] | -0.01 [-0.06, +0.04] (14B) | -0.12 [-0.20, -0.05] |
| checked reference | 16% / 9% / 0.75 | 16% / 11% / 0.74 | 22% / 8% / 0.71 | 16% / 8% / 0.76 | +0.02 [-0.02, +0.06] | +0.02 [-0.02, +0.06] (7B) | +0.02 [-0.04, +0.08] |

The 7B's own references, voting over three seeds: 19% / 18% / 0.62. Three models minus three seeds: -0.00 [-0.06, +0.06].

## Claude models, HumanEval+ held-out

The examples alone: 27% / 2% / 0.75.

| way of checking | Claude Haiku | Claude Sonnet | Claude Opus | vote | minus Claude Haiku | minus the best member | minus the examples |
|---|---|---|---|---|---|---|---|
| reading, INCORRECT first | 5% / 6% / 0.89 | 7% / 2% / 0.92 | 6% / 1% / 0.93 | 6% / 1% / 0.93 | +0.04 [-0.01, +0.09] | +0.00 [-0.01, +0.01] (Claude Opus) | +0.18 [+0.11, +0.25] |
| reference | 7% / 6% / 0.86 | 6% / 2% / 0.93 | 7% / 1% / 0.93 | 6% / 1% / 0.93 | +0.07 [+0.02, +0.13] | +0.00 [-0.03, +0.04] (Claude Opus) | +0.18 [+0.10, +0.26] |
| checked reference | 5% / 8% / 0.86 | 4% / 3% / 0.92 | 5% / 2% / 0.93 | 4% / 3% / 0.93 | +0.07 [+0.02, +0.13] | +0.00 [-0.03, +0.04] (Claude Opus) | +0.18 [+0.12, +0.24] |
