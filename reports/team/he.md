# Agents that write and agents that check in OpenClaw (O9: not confirmed, O10: confirmed)

Held-out HumanEval+: 123 problems, at most 3 answers per start. 95% bootstrap over problems.

References: 7B 65% of 369 right, 97% usable, 4 cut off by the limit and 4 of these closed; DeepSeek 68% of 369 right, 97% usable, 78 cut off by the limit and 78 of these closed.

## First answers: wrong programs that pass the printed examples, share stopped by the checked reference

Every first answer meets all saved references of each checker (3 per problem).

| writer | such programs, on problems | checked by 7B | checked by DeepSeek |
|---|---|---|---|
| 7B | 36, 21 | 35% | 36% |
| DeepSeek | 41, 23 | 56% | 38% |

| | same model | other model | same minus other, points |
|---|---|---|---|
| stopped | 36.7% [22.4, 52.3] | 46.1% [31.5, 60.2] | -9.4 [-19.4, 0.1] |
| right but rejected | 9.3% [5.6, 13.8] | 9.4% [5.5, 13.9] | -0.1 [-1.4, 1.3] |
| handed over wrong | 6.6% [3.9, 9.7] | 5.6% [3.3, 8.4] | +1.0 [0.0, 2.3] |

Why (exploratory): of the same wrong first answers,

| | same model | other model | same minus other, points |
|---|---|---|---|
| the checker's reference is right | 56.2% [40.2, 70.7] | 60.6% [44.5, 75.1] | -4.4 [-13.7, 3.5] |
| stopped by a right reference | 29.4% [15.0, 45.8] | 33.8% [17.8, 50.8] | -4.4 [-13.0, 3.6] |
| stopped by a wrong one | 7.2% [1.5, 14.4] | 12.3% [3.9, 21.9] | -5.0 [-14.9, 4.6] |

## What the user is handed, both writers together

| what checks the answers | right and accepted | wrong but accepted | none accepted | last answer right, accepted or not | answers per start |
|---|---|---|---|---|---|
| writer alone | 77.6% [72.0, 83.1] | 22.4% [16.9, 28.0] | 0.0% [0.0, 0.0] | 77.6% [72.0, 83.1] | 1.00 |
| examples | 79.7% [73.7, 85.2] | 11.4% [7.5, 15.7] | 8.9% [5.0, 13.6] | 81.3% [75.6, 86.6] | 1.24 |
| same model checks | 74.1% [67.5, 80.2] | 7.9% [4.7, 11.5] | 18.0% [12.9, 23.7] | 82.0% [76.3, 87.1] | 1.44 |
| other model checks | 74.0% [67.5, 79.9] | 7.0% [4.2, 10.4] | 19.0% [13.8, 24.7] | 81.7% [76.2, 86.9] | 1.47 |
| perfect check | 84.8% [79.3, 90.0] | 0.0% [0.0, 0.0] | 15.2% [10.0, 20.7] | 84.8% [79.3, 90.0] | 1.40 |

| difference, points | right and accepted | wrong but accepted | none accepted | last answer right, accepted or not |
|---|---|---|---|---|
| other model checks minus same model checks | -0.1 [-1.1, 0.9] | -0.8 [-2.2, 0.4] | +0.9 [-0.5, 2.6] | -0.3 [-1.1, 0.5] |
| same model checks minus examples | -5.6 [-9.2, -2.4] | -3.5 [-6.0, -1.6] | +9.1 [5.6, 13.1] | +0.7 [-0.4, 1.8] |
| other model checks minus examples | -5.7 [-9.3, -2.7] | -4.3 [-7.0, -2.0] | +10.0 [6.4, 14.4] | +0.4 [-0.8, 1.5] |
| perfect check minus other model checks | +10.8 [7.0, 15.2] | -7.0 [-10.4, -4.2] | -3.8 [-8.9, 1.1] | +3.1 [1.8, 4.6] |

More runs without an accepted answer for every wrong answer that is no longer accepted, against the examples alone (exploratory): same model checks 2.6 [1.5, 5.2], other model checks 2.3 [1.5, 4.3].

## 7B writes

369 starts. Answers asked for by round: 369, 120, 101. First answers that are right: 82.4% [76.4, 87.8].

| what checks the answers | right and accepted | wrong but accepted | none accepted | last answer right, accepted or not | answers per start |
|---|---|---|---|---|---|
| writer alone | 82.4% [76.4, 87.8] | 17.6% [12.2, 23.6] | 0.0% [0.0, 0.0] | 82.4% [76.4, 87.8] | 1.00 |
| examples | 83.5% [77.2, 89.2] | 9.8% [5.7, 14.4] | 6.8% [2.7, 11.4] | 85.1% [79.1, 90.5] | 1.18 |
| same model checks | 76.7% [69.9, 82.9] | 7.0% [3.8, 10.8] | 16.3% [10.8, 22.5] | 85.9% [80.2, 91.1] | 1.41 |
| other model checks | 77.0% [69.9, 83.5] | 6.8% [3.8, 10.3] | 16.3% [10.8, 22.5] | 85.6% [79.9, 91.1] | 1.40 |
| perfect check | 88.6% [82.9, 93.8] | 0.0% [0.0, 0.0] | 11.4% [6.2, 17.1] | 88.6% [82.9, 93.8] | 1.31 |

| the first answers only | incorrect accepted | correct rejected | MCC |
|---|---|---|---|
| examples | 55.4% | 2.6% | 0.53 |
| same model checks | 35.4% | 13.2% | 0.47 |
| other model checks | 35.4% | 12.8% | 0.48 |

MCC minus the examples alone: same model checks -0.06 [-0.20, 0.09], other model checks -0.06 [-0.20, 0.10] (exploratory).

## DeepSeek writes

369 starts. Answers asked for by round: 369, 138, 117. First answers that are right: 72.9% [65.9, 79.7].

| what checks the answers | right and accepted | wrong but accepted | none accepted | last answer right, accepted or not | answers per start |
|---|---|---|---|---|---|
| writer alone | 72.9% [65.9, 79.7] | 27.1% [20.3, 34.1] | 0.0% [0.0, 0.0] | 72.9% [65.9, 79.7] | 1.00 |
| examples | 75.9% [68.8, 82.4] | 13.0% [8.4, 18.2] | 11.1% [6.2, 16.5] | 77.5% [70.7, 84.0] | 1.30 |
| same model checks | 71.5% [64.0, 78.6] | 8.7% [4.9, 13.0] | 19.8% [13.8, 26.3] | 78.0% [71.3, 84.6] | 1.48 |
| other model checks | 71.0% [63.7, 77.8] | 7.3% [4.1, 11.1] | 21.7% [15.7, 28.2] | 77.8% [71.0, 84.3] | 1.53 |
| perfect check | 81.0% [74.5, 87.3] | 0.0% [0.0, 0.0] | 19.0% [12.7, 25.5] | 81.0% [74.5, 87.3] | 1.48 |

| the first answers only | incorrect accepted | correct rejected | MCC |
|---|---|---|---|
| examples | 41.0% | 1.9% | 0.67 |
| same model checks | 26.0% | 9.3% | 0.65 |
| other model checks | 18.0% | 10.8% | 0.69 |

MCC minus the examples alone: same model checks -0.02 [-0.12, 0.08], other model checks +0.02 [-0.10, 0.14] (exploratory).
