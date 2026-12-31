# Agents that write and agents that check in OpenClaw (O9: confirmed, O10: confirmed)

Held-out HumanEval+: 123 problems, at most 3 answers per start. 95% bootstrap over problems.

References: 7B 65% of 369 right, 97% usable, 4 cut off by the limit and 4 of these closed; DeepSeek 68% of 369 right, 97% usable, 78 cut off by the limit and 78 of these closed.

## First answers: wrong programs that pass the printed examples as they stand, share stopped by the checked reference

Every first answer meets all saved references of each checker (3 per problem).

| writer | such programs, on problems | checked by 7B | checked by DeepSeek |
|---|---|---|---|
| 7B | 32, 17 | 28% | 34% |
| DeepSeek | 34, 20 | 47% | 25% |

| | same model | other model | same minus other, points |
|---|---|---|---|
| stopped | 26.8% [10.7, 44.2] | 40.7% [23.7, 56.8] | -13.9 [-25.2, -3.4] |
| right but rejected | 9.3% [5.6, 13.8] | 9.4% [5.5, 13.9] | -0.1 [-1.4, 1.3] |
| handed over wrong | 6.5% [3.8, 9.7] | 5.3% [3.0, 8.1] | +1.3 [0.3, 2.5] |

Why (exploratory): of the same wrong first answers,

| | same model | other model | same minus other, points |
|---|---|---|---|
| the checker's reference is right | 52.5% [34.5, 68.6] | 58.2% [40.1, 74.4] | -5.7 [-13.6, 0.5] |
| stopped by a right reference | 21.2% [4.9, 39.8] | 27.2% [10.0, 46.0] | -6.0 [-14.3, 0.0] |
| stopped by a wrong one | 5.6% [1.0, 11.6] | 13.5% [3.5, 24.7] | -7.9 [-18.1, 0.6] |

## What the user is handed, both writers together

| what checks the answers | right and accepted | wrong but accepted | none accepted | last answer right, accepted or not | answers per start |
|---|---|---|---|---|---|
| writer alone | 77.6% [72.0, 83.1] | 22.4% [16.9, 28.0] | 0.0% [0.0, 0.0] | 77.6% [72.0, 83.1] | 1.00 |
| examples | 80.8% [74.7, 86.3] | 10.0% [6.2, 14.4] | 9.2% [5.3, 13.8] | 82.4% [76.7, 87.7] | 1.26 |
| same model checks | 74.3% [67.6, 80.4] | 7.7% [4.6, 11.4] | 18.0% [12.9, 23.7] | 82.1% [76.4, 87.3] | 1.45 |
| other model checks | 74.3% [67.6, 80.4] | 6.8% [3.9, 10.0] | 19.0% [13.8, 24.7] | 82.0% [76.3, 87.1] | 1.47 |
| perfect check | 84.8% [79.3, 90.0] | 0.0% [0.0, 0.0] | 15.2% [10.0, 20.7] | 84.8% [79.3, 90.0] | 1.40 |

| difference, points | right and accepted | wrong but accepted | none accepted | last answer right, accepted or not |
|---|---|---|---|---|
| other model checks minus same model checks | +0.0 [-0.9, 0.9] | -0.9 [-2.3, 0.3] | +0.9 [-0.5, 2.6] | -0.1 [-0.9, 0.7] |
| same model checks minus examples | -6.5 [-10.2, -3.5] | -2.3 [-4.6, -0.7] | +8.8 [5.3, 12.7] | -0.3 [-1.2, 0.5] |
| other model checks minus examples | -6.5 [-10.2, -3.5] | -3.3 [-5.8, -1.2] | +9.8 [6.1, 14.0] | -0.4 [-1.5, 0.5] |
| perfect check minus other model checks | +10.6 [6.8, 14.9] | -6.8 [-10.0, -3.9] | -3.8 [-8.9, 1.1] | +2.8 [1.6, 4.3] |

More runs without an accepted answer for every wrong answer that is no longer accepted, against the examples alone (exploratory): same model checks 3.8 [2.1, 11.8], other model checks 3.0 [1.8, 6.8].

## 7B writes

369 starts. Answers asked for by round: 369, 120, 101. First answers that are right: 82.4% [76.4, 87.8].

| what checks the answers | right and accepted | wrong but accepted | none accepted | last answer right, accepted or not | answers per start |
|---|---|---|---|---|---|
| writer alone | 82.4% [76.4, 87.8] | 17.6% [12.2, 23.6] | 0.0% [0.0, 0.0] | 82.4% [76.4, 87.8] | 1.00 |
| examples | 84.6% [78.3, 90.2] | 8.7% [4.6, 13.3] | 6.8% [2.7, 11.4] | 86.2% [80.2, 91.6] | 1.20 |
| same model checks | 77.0% [70.2, 83.2] | 6.8% [3.5, 10.6] | 16.3% [10.8, 22.5] | 86.2% [80.5, 91.3] | 1.41 |
| other model checks | 77.5% [70.5, 84.0] | 6.2% [3.3, 9.8] | 16.3% [10.8, 22.5] | 86.2% [80.5, 91.6] | 1.41 |
| perfect check | 88.6% [82.9, 93.8] | 0.0% [0.0, 0.0] | 11.4% [6.2, 17.1] | 88.6% [82.9, 93.8] | 1.31 |

| the first answers only | incorrect accepted | correct rejected | MCC |
|---|---|---|---|
| examples | 49.2% | 2.6% | 0.58 |
| same model checks | 33.8% | 13.2% | 0.48 |
| other model checks | 32.3% | 12.8% | 0.50 |

MCC minus the examples alone: same model checks -0.10 [-0.23, 0.04], other model checks -0.08 [-0.22, 0.07] (exploratory).

## DeepSeek writes

369 starts. Answers asked for by round: 369, 138, 117. First answers that are right: 72.9% [65.9, 79.7].

| what checks the answers | right and accepted | wrong but accepted | none accepted | last answer right, accepted or not | answers per start |
|---|---|---|---|---|---|
| writer alone | 72.9% [65.9, 79.7] | 27.1% [20.3, 34.1] | 0.0% [0.0, 0.0] | 72.9% [65.9, 79.7] | 1.00 |
| examples | 77.0% [70.2, 83.5] | 11.4% [7.0, 16.3] | 11.7% [6.8, 17.1] | 78.6% [71.8, 84.8] | 1.33 |
| same model checks | 71.5% [64.0, 78.6] | 8.7% [4.9, 13.0] | 19.8% [13.8, 26.3] | 78.0% [71.3, 84.6] | 1.48 |
| other model checks | 71.0% [63.7, 77.8] | 7.3% [4.1, 11.1] | 21.7% [15.7, 28.2] | 77.8% [71.0, 84.3] | 1.53 |
| perfect check | 81.0% [74.5, 87.3] | 0.0% [0.0, 0.0] | 19.0% [12.7, 25.5] | 81.0% [74.5, 87.3] | 1.48 |

| the first answers only | incorrect accepted | correct rejected | MCC |
|---|---|---|---|
| examples | 34.0% | 1.9% | 0.72 |
| same model checks | 26.0% | 9.3% | 0.65 |
| other model checks | 18.0% | 10.8% | 0.69 |

MCC minus the examples alone: same model checks -0.07 [-0.16, 0.02], other model checks -0.03 [-0.14, 0.08] (exploratory).

## As first registered

Step 1 gave every program the problem's import lines. Answers that pass the examples only with them, by round: 7B 4, 6, 2; DeepSeek 7, 4, 3.

| points | amended before the run | as first registered |
|---|---|---|
| stopped, same minus other model (O9) | -13.9 [-25.2, -3.4], confirmed | -9.4 [-19.4, 0.1], not confirmed |
| wrong but accepted, other model as well minus examples alone (O10) | -3.3 [-5.8, -1.2], confirmed | -4.3 [-7.0, -2.0], confirmed |
