# Generate, verify, repair with a small coder

Coder: Qwen2.5-Coder 1.5B. 399 problems, 3 starts each, at most two repairs, the last answer counts.

| Pipeline | solved, all | solved, HumanEval+ held-out | solved, MBPP+ unused | coder calls per problem | repairs that fixed | that broke |
|---|---|---|---|---|---|---|
| no verifier | 57.2% [53.1, 61.3] | 56.1% [48.2, 64.0] | 57.7% [52.5, 62.7] | 1.00 | 0 | 0 |
| every answer rejected | 54.4% [50.2, 58.5] | 56.9% [49.9, 64.5] | 53.3% [48.2, 58.3] | 3.00 | 60 | 94 |
| 7B, reading | 58.5% [54.3, 62.7] | 58.0% [50.7, 65.9] | 58.7% [53.4, 63.9] | 1.53 | 26 | 11 |
| 7B, reference | 59.6% [55.5, 63.7] | 60.4% [53.1, 68.0] | 59.2% [53.9, 64.3] | 1.86 | 43 | 15 |
| 7B, reference or else reading | 59.7% [55.6, 63.8] | 60.4% [53.1, 68.0] | 59.4% [54.1, 64.6] | 1.77 | 40 | 10 |
| 7B, reference, failing call told | 59.1% [55.1, 63.3] | 59.9% [52.6, 67.8] | 58.8% [53.6, 64.0] | 1.86 | 40 | 17 |
| perfect verifier | 61.4% [57.3, 65.4] | 62.3% [55.3, 69.6] | 61.0% [55.9, 66.2] | 1.83 | 50 | 0 |
| 7B, reading, asked afresh | 62.4% [58.2, 66.4] | 62.4% [55.2, 70.2] | 62.4% [57.0, 67.3] | 1.46 | - | - |
| 7B, reference, asked afresh | 66.2% [61.8, 70.3] | 67.9% [60.4, 75.4] | 65.5% [60.1, 70.6] | 1.79 | - | - |

For comparison, the 7B's own program (its seed-0 reference) solves 74.4% (all), 82.9% (HumanEval+ held-out), 70.7% (MBPP+ unused).

## Registered

- L5 (confirmed): 7B, reference minus 7B, reading: +1.1 [+0.1, +2.2] points; HumanEval+ held-out +2.4 [+0.5, +4.9]; MBPP+ unused +0.5 [-0.6, +1.6].
- L6 (confirmed): 7B, reference minus every answer rejected: +5.2 [+3.5, +6.9] points; HumanEval+ held-out +3.5 [+0.8, +6.5]; MBPP+ unused +5.9 [+3.9, +8.0].
- L7 (not confirmed): 7B, reference, failing call told minus 7B, reference: -0.4 [-1.5, +0.8] points; HumanEval+ held-out -0.5 [-2.7, +1.6]; MBPP+ unused -0.4 [-1.7, +0.8].

## Other differences (descriptive)

| | all | HumanEval+ held-out | MBPP+ unused |
|---|---|---|---|
| 7B, reading minus no verifier | +1.3 [+0.2, +2.3] | +1.9 [-0.3, +4.3] | +1.0 [-0.1, +2.1] |
| 7B, reference minus no verifier | +2.3 [+1.1, +3.6] | +4.3 [+2.2, +6.8] | +1.4 [-0.0, +2.9] |
| every answer rejected minus no verifier | -2.8 [-4.8, -0.8] | +0.8 [-3.0, +4.9] | -4.5 [-6.8, -2.2] |
| 7B, reading minus every answer rejected | +4.1 [+2.4, +5.8] | +1.1 [-1.9, +4.1] | +5.4 [+3.5, +7.5] |
| perfect verifier minus 7B, reference | +1.8 [+1.1, +2.8] | +1.9 [+0.5, +3.5] | +1.8 [+1.0, +3.0] |
| 7B, reference or else reading minus 7B, reference | +0.2 [-0.3, +0.7] | +0.0 [+0.0, +0.0] | +0.2 [-0.4, +1.0] |
| 7B, reference minus 7B, reference, asked afresh | -6.7 [-8.7, -4.7] | -7.5 [-11.7, -3.5] | -6.3 [-8.6, -4.1] |
| 7B, reference, failing call told minus 7B, reference, asked afresh | -7.1 [-9.1, -5.1] | -8.0 [-11.8, -4.2] | -6.7 [-9.1, -4.5] |
| 7B, reading minus 7B, reading, asked afresh | -3.9 [-5.4, -2.4] | -4.4 [-7.7, -1.4] | -3.7 [-5.4, -2.0] |
| 7B, reference, asked afresh minus 7B, reading, asked afresh | +3.9 [+2.2, +5.6] | +5.5 [+2.2, +8.7] | +3.2 [+1.4, +5.1] |
| 7B, reading, asked afresh minus no verifier | +5.1 [+3.7, +6.7] | +6.3 [+3.7, +9.2] | +4.6 [+2.7, +6.5] |
| 7B, reference, asked afresh minus no verifier | +9.0 [+7.1, +11.1] | +11.8 [+8.0, +15.9] | +7.8 [+5.6, +10.1] |

## What one repair does (descriptive)

| | share [95% CI] | of |
|---|---|---|
| wrong answers that the repair fixes | 6.1% [3.8, 8.7] | 512 |
| the coder's other answers to these problems that are right | 23.4% [19.8, 27.5] | 512 |
| repair minus fresh answer | -17.4% [-21.2, -13.7] | 512 |
| right answers that stay right | 93.1% [91.0, 95.1] | 685 |
| fixed with a failing call told | 5.0% [2.9, 7.6] | 422 |
| fixed with the plain sentence, same answers | 5.7% [3.5, 8.4] | 422 |
| told minus plain | -0.7% [-2.4, 0.9] | 422 |
| wrong answers that come back as the same program | 58.4% [53.2, 63.2] | 512 |
| changed programs that are right | 14.6% [9.3, 20.3] | 213 |
| with a failing call told, the same program | 60.7% [55.5, 65.9] | 422 |
