# The rule on the older problems (second plan)

Main question: is the 7B's checked reference cheaper than the examples alone on the 140 older problems, at k = 2? Cost: 2 * false accepts + false rejects for each 100 candidates.

## 7B, 140 older problems

140 problems, 555 incorrect candidates. References that pass the examples: 102 of 103 right ones, 18 of 37 wrong ones. Clearly cheaper than the examples for k = 1.1 to 32.

| rule | incorrect accepted / correct rejected / MCC | cost, checked minus this rule [95% CI] | MCC, checked minus this rule |
|---|---|---|---|
| examples | 33% / 1% / 0.73 | -8.0 [-13.5, -3.0] | +0.05 [-0.01, +0.11] |
| reference | 20% / 13% / 0.67 | -5.4 [-11.0, -0.3] | +0.11 [+0.03, +0.20] |
| examples, then reference | 16% / 14% / 0.69 | -2.7 [-6.9, +1.4] | +0.08 [+0.02, +0.16] |
| checked | 20% / 5% / 0.78 | - | - |
| reading, INCORRECT first | 50% / 7% / 0.49 | -25.4 [-34.1, -17.1] | +0.28 [+0.18, +0.39] |
| examples, then reading, INCORRECT first | 27% / 7% / 0.68 | -7.1 [-12.3, -2.2] | +0.09 [+0.02, +0.17] |
| reading, CORRECT first | 75% / 0% / 0.40 | -41.2 [-52.0, -31.0] | +0.38 [+0.28, +0.47] |
| examples, then reading, CORRECT first | 30% / 2% / 0.74 | -6.5 [-11.7, -1.7] | +0.04 [-0.02, +0.10] |

Ignoring a reference that fails an example is cheaper than keeping it while a missed bug costs less than 3.7 needless rejections [1.4, 11.0].

## 14B, 40 pilot problems

40 problems, 130 incorrect candidates. References that pass the examples: 35 of 36 right ones, 4 of 4 wrong ones. Clearly cheaper than the examples for k = 2.7 to 32.

| rule | incorrect accepted / correct rejected / MCC | cost, checked minus this rule [95% CI] | MCC, checked minus this rule |
|---|---|---|---|
| examples | 38% / 3% / 0.66 | -10.0 [-23.5, +2.0] | +0.07 [-0.10, +0.24] |
| reference | 14% / 7% / 0.78 | +2.8 [+0.0, +8.2] | -0.05 [-0.16, +0.00] |
| examples, then reference | 14% / 11% / 0.74 | +0.5 [+0.0, +1.5] | -0.01 [-0.02, +0.00] |
| checked | 15% / 11% / 0.73 | - | - |
| reading, INCORRECT first | 25% / 18% / 0.55 | -11.8 [-25.8, +0.8] | +0.18 [-0.02, +0.39] |
| examples, then reading, INCORRECT first | 21% / 18% / 0.59 | -8.8 [-21.8, +3.5] | +0.14 [-0.06, +0.34] |
| reading, CORRECT first | 65% / 10% / 0.31 | -32.2 [-52.0, -13.8] | +0.43 [+0.20, +0.63] |
| examples, then reading, CORRECT first | 33% / 10% / 0.60 | -11.2 [-24.8, +1.0] | +0.14 [-0.05, +0.33] |

## 7B, all 539 problems

539 problems, 2180 incorrect candidates. References that pass the examples: 370 of 375 right ones, 89 of 160 wrong ones. Clearly cheaper than the examples for k = 0.94 to 32.

| rule | incorrect accepted / correct rejected / MCC | cost, checked minus this rule [95% CI] | MCC, checked minus this rule |
|---|---|---|---|
| examples | 31% / 1% / 0.74 | -8.4 [-11.6, -5.3] | +0.03 [-0.00, +0.07] |
| reference | 19% / 15% / 0.66 | -6.7 [-9.8, -3.7] | +0.11 [+0.07, +0.16] |
| examples, then reference | 12% / 15% / 0.71 | -1.8 [-3.9, +0.3] | +0.06 [+0.03, +0.09] |
| checked | 16% / 7% / 0.77 | - | - |
| reading, INCORRECT first | 47% / 9% / 0.50 | -25.6 [-30.2, -21.2] | +0.28 [+0.22, +0.33] |
| examples, then reading, INCORRECT first | 22% / 9% / 0.70 | -6.0 [-8.7, -3.2] | +0.08 [+0.03, +0.12] |
| reading, CORRECT first | 77% / 1% / 0.35 | -45.6 [-51.4, -39.9] | +0.42 [+0.37, +0.47] |
| examples, then reading, CORRECT first | 28% / 2% / 0.74 | -6.7 [-9.7, -3.8] | +0.03 [-0.01, +0.07] |

Ignoring a reference that fails an example is cheaper than keeping it while a missed bug costs less than 3.2 needless rejections [1.8, 6.0].

# Without the examples that the official solution fails

## 7B, 140 older problems

140 problems, 555 incorrect candidates. References that pass the examples: 102 of 102 right ones, 18 of 37 wrong ones. Clearly cheaper than the examples for k = 1.1 to 32.

| rule | incorrect accepted / correct rejected / MCC | cost, checked minus this rule [95% CI] | MCC, checked minus this rule |
|---|---|---|---|
| examples | 33% / 0% / 0.74 | -8.1 [-13.6, -3.2] | +0.05 [-0.01, +0.11] |
| reference | 20% / 13% / 0.67 | -6.2 [-11.6, -1.4] | +0.13 [+0.05, +0.21] |
| examples, then reference | 16% / 13% / 0.70 | -2.9 [-7.0, +1.3] | +0.09 [+0.02, +0.16] |
| checked | 20% / 4% / 0.79 | - | - |
| reading, INCORRECT first | 50% / 7% / 0.49 | -26.2 [-34.8, -17.8] | +0.30 [+0.20, +0.40] |
| examples, then reading, INCORRECT first | 27% / 7% / 0.69 | -7.6 [-12.9, -2.6] | +0.10 [+0.02, +0.18] |
| reading, CORRECT first | 75% / 0% / 0.40 | -42.0 [-52.6, -32.0] | +0.39 [+0.31, +0.48] |
| examples, then reading, CORRECT first | 30% / 0% / 0.75 | -6.6 [-11.9, -1.9] | +0.04 [-0.03, +0.10] |

Ignoring a reference that fails an example is cheaper than keeping it while a missed bug costs less than 3.9 needless rejections [1.4, 12.4].

## 14B, 40 pilot problems

40 problems, 130 incorrect candidates. References that pass the examples: 35 of 35 right ones, 4 of 4 wrong ones. Clearly cheaper than the examples for k = 2.4 to 32.

| rule | incorrect accepted / correct rejected / MCC | cost, checked minus this rule [95% CI] | MCC, checked minus this rule |
|---|---|---|---|
| examples | 38% / 0% / 0.73 | -10.5 [-24.0, +1.5] | +0.06 [-0.11, +0.22] |
| reference | 14% / 7% / 0.78 | +0.0 [+0.0, +0.0] | +0.00 [+0.00, +0.00] |
| examples, then reference | 14% / 7% / 0.78 | +0.0 [+0.0, +0.0] | +0.00 [+0.00, +0.00] |
| checked | 14% / 7% / 0.78 | - | - |
| reading, INCORRECT first | 25% / 18% / 0.55 | -14.5 [-28.8, -1.2] | +0.23 [+0.01, +0.46] |
| examples, then reading, INCORRECT first | 21% / 18% / 0.59 | -11.5 [-25.0, +1.0] | +0.19 [-0.02, +0.41] |
| reading, CORRECT first | 65% / 10% / 0.31 | -35.0 [-54.5, -16.2] | +0.48 [+0.23, +0.71] |
| examples, then reading, CORRECT first | 33% / 10% / 0.60 | -14.0 [-28.0, -1.2] | +0.19 [-0.02, +0.40] |

## 7B, all 539 problems

539 problems, 2180 incorrect candidates. References that pass the examples: 372 of 374 right ones, 89 of 160 wrong ones. Clearly cheaper than the examples for k = 0.94 to 32.

| rule | incorrect accepted / correct rejected / MCC | cost, checked minus this rule [95% CI] | MCC, checked minus this rule |
|---|---|---|---|
| examples | 31% / 0% / 0.75 | -8.4 [-11.7, -5.3] | +0.03 [-0.01, +0.07] |
| reference | 19% / 15% / 0.66 | -7.1 [-10.1, -4.1] | +0.12 [+0.08, +0.16] |
| examples, then reference | 12% / 15% / 0.72 | -1.8 [-3.9, +0.3] | +0.06 [+0.03, +0.09] |
| checked | 16% / 7% / 0.78 | - | - |
| reading, INCORRECT first | 47% / 9% / 0.50 | -26.0 [-30.5, -21.5] | +0.29 [+0.23, +0.34] |
| examples, then reading, INCORRECT first | 22% / 9% / 0.70 | -6.1 [-8.9, -3.4] | +0.08 [+0.04, +0.12] |
| reading, CORRECT first | 77% / 1% / 0.35 | -46.0 [-51.7, -40.3] | +0.43 [+0.38, +0.48] |
| examples, then reading, CORRECT first | 28% / 2% / 0.75 | -6.8 [-9.8, -3.9] | +0.03 [-0.01, +0.07] |

Ignoring a reference that fails an example is cheaper than keeping it while a missed bug costs less than 3.2 needless rejections [1.9, 6.1].

# The first MBPP+ sample, 100 problems, with Claude Opus (added last)

Incorrect accepted / correct rejected / MCC, differences in MCC, and costs for each 100 candidates at k = 2.

| | |
|---|---|
| examples | 31% / 0% / 0.75 |
| 7B, checked | 19% / 4% / 0.79 |
| Opus, reading | 15% / 6% / 0.80 |
| 7B, checked, minus examples | +0.04 [-0.03, +0.11] |
| Opus, reading, minus 7B, checked | +0.02 [-0.08, +0.10] |
| cost, Opus, reading, minus examples | -10.50 [-18.30, -3.40] |
| cost, 7B, checked, minus examples | -7.80 [-14.80, -1.90] |
