# Why the other model's check stops more

Exploratory, written after O9 was known. A reference counts as right if it agrees with the official solution on its own inputs, a milder test than the hidden tests in `reports/shared-mistakes/he.md`.
Wrong programs that pass the printed examples. 95% bootstrap over problems.

## Two agents

| of the meetings | same model checks | other model checks | same minus other, points |
|---|---|---|---|
| the reference is right | 52.5% [34.9, 69.0] | 58.2% [40.4, 74.5] | -5.7 [-13.5, 0.4] |
| the reference is right and stops the program | 21.2% [5.2, 40.1] | 27.2% [10.3, 46.2] | -6.0 [-13.9, -0.1] |
| the reference is wrong and stops the program | 5.6% [1.1, 11.6] | 13.5% [3.6, 24.7] | -7.9 [-17.8, 0.4] |

| writer | checker | meetings | reference right | stopped by a right one | stopped by a wrong one |
|---|---|---|---|---|---|
| 7B | 7B | 96 | 50% | 22% | 6% |
| 7B | DeepSeek | 96 | 61% | 25% | 9% |
| DeepSeek | 7B | 102 | 55% | 29% | 18% |
| DeepSeek | DeepSeek | 102 | 55% | 21% | 5% |

## Saved programs of the same two models

| of the meetings | same model checks | other model checks | same minus other, points |
|---|---|---|---|
| the reference is right | 44.5% [30.7, 58.5] | 49.8% [37.5, 61.6] | -5.3 [-19.6, 6.8] |
| the reference is right and stops the program | 13.6% [5.7, 24.0] | 24.6% [13.9, 37.6] | -11.0 [-23.8, 0.4] |
| the reference is wrong and stops the program | 7.5% [1.3, 16.0] | 12.4% [3.7, 24.3] | -4.9 [-10.9, 0.0] |

| writer | checker | meetings | reference right | stopped by a right one | stopped by a wrong one |
|---|---|---|---|---|---|
| 7B | 7B | 58 | 48% | 12% | 3% |
| 7B | DeepSeek | 58 | 38% | 12% | 9% |
| DeepSeek | 7B | 86 | 62% | 37% | 16% |
| DeepSeek | DeepSeek | 86 | 41% | 15% | 12% |
