# Checks that a reader asked for

Added after all results, descriptive.

## Self-tests with a lower bar (7B)

Cells: incorrect accepted / correct rejected / MCC. On the pilot (three seeds), by the share of tests that has to pass: 0.5 57% / 15% / 0.30; 0.6 49% / 20% / 0.32; 0.7 31% / 24% / 0.44; 0.8 18% / 32% / 0.46; 0.9 11% / 51% / 0.37; 1.0 6% / 56% / 0.38. Best: 0.8.

| problems | all have to pass | best bar of the pilot | reference | reading | reference minus best bar, MCC | reading minus best bar | reading minus all have to pass |
|---|---|---|---|---|---|---|---|
| HumanEval+ held-out, seed 0 | 3% / 63% / 0.40 | 18% / 40% / 0.42 | 16% / 8% / 0.76 | 47% / 6% / 0.53 | +0.34 [+0.20, +0.48] | +0.11 [-0.04, +0.25] | +0.13 [-0.01, +0.27] |
| HumanEval+ held-out, three seeds | 3% / 58% / 0.43 | 18% / 31% / 0.50 | 16% / 9% / 0.75 | 49% / 5% / 0.53 | +0.25 [+0.13, +0.36] | +0.03 [-0.10, +0.15] | +0.09 [-0.03, +0.22] |
| MBPP+ first 100, seed 0 | 7% / 48% / 0.47 | 17% / 22% / 0.60 | 18% / 15% / 0.66 | 46% / 9% / 0.50 | +0.07 [-0.10, +0.23] | -0.09 [-0.25, +0.06] | +0.03 [-0.13, +0.19] |
| MBPP+ first 100, three seeds | 6% / 50% / 0.47 | 17% / 24% / 0.58 | 20% / 18% / 0.62 | 47% / 7% / 0.52 | +0.04 [-0.10, +0.18] | -0.06 [-0.19, +0.06] | +0.05 [-0.08, +0.18] |

## Errors of Claude Haiku's code on the held-out problems

| check | missed | share [95% CI over problems] | problems with errors | where some are caught |
|---|---|---|---|---|
| the examples | 73 of 83 | 88% [62%, 100%] | 13 | 1 |
| 7B, checked reference | 62 of 83 | 75% [44%, 100%] | 13 | 3 |
| 7B, reading | 62 of 83 | 75% [57%, 90%] | 13 | 6 |
| 7B, reference | 38 of 83 | 46% [14%, 78%] | 13 | 7 |
| Claude Opus, reading | 63 of 83 | 76% [50%, 93%] | 13 | 8 |
| Claude Opus, reference | 57 of 83 | 69% [38%, 94%] | 13 | 7 |

## What Claude's references accept (code of the 1.5B, held-out, three seeds)

| verifier | false accepts | on problems | the most | share of the first three |
|---|---|---|---|---|
| Claude Haiku | 90 | 7 | HumanEval/22 30, HumanEval/148 27, HumanEval/55 18, HumanEval/122 7, HumanEval/78 3, HumanEval/154 3 | 83% |
| Claude Sonnet | 100 | 7 | HumanEval/22 30, HumanEval/148 27, HumanEval/55 18, HumanEval/122 10, HumanEval/76 6, HumanEval/124 6 | 75% |
| Claude Opus | 98 | 9 | HumanEval/22 30, HumanEval/44 27, HumanEval/148 27, HumanEval/76 4, HumanEval/124 3, HumanEval/78 3 | 86% |
