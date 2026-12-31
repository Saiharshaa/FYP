# How far does the share of right references predict the strategy's error?

Rule: total error = 1 - k r. All ten finished runs give k = 0.928.

## Finished runs, each predicted with k from the other nine

| Verifier, problems | references right | s + d | total error, reading | total error, reference | predicted | observed - predicted |
|---|---|---|---|---|---|---|
| Qwen 7B, held-out | 81% | 1.04 [0.73, 1.33] | 0.544 | 0.253 | 0.250 | +0.003 [-0.069, +0.079] |
| Qwen 7B, MBPP+ | 66% | 0.99 [0.64, 1.28] | 0.538 | 0.376 | 0.388 | -0.013 [-0.120, +0.095] |
| Qwen 14B, pilot | 87% | 0.94 [0.65, 1.59] | 0.432 | 0.271 | 0.185 | +0.085 [-0.051, +0.250] |
| DeepSeek, held-out | 57% | 1.07 [0.85, 1.28] | 0.678 | 0.470 | 0.474 | -0.005 [-0.085, +0.080] |
| Claude Haiku, held-out | 91% | 0.73 [0.42, 0.95] | 0.097 | 0.127 | 0.162 | -0.035 [-0.097, +0.040] |
| Claude Sonnet, held-out | 94% | 0.93 [0.36, 1.51] | 0.082 | 0.093 | 0.135 | -0.043 [-0.099, +0.022] |
| Claude Opus, held-out | 97% | 0.61 [0.00, 1.32] | 0.075 | 0.076 | 0.100 | -0.024 [-0.083, +0.046] |
| Claude Opus, MBPP+ | 89% | 0.69 [0.19, 1.32] | 0.212 | 0.191 | 0.171 | +0.020 [-0.079, +0.120] |
| Qwen 7B, MBPP+ unused | 61% | 0.85 [0.71, 1.00] | 0.546 | 0.405 | 0.438 | -0.033 [-0.102, +0.034] |
| Qwen 14B, MBPP+ unused | 72% | 1.09 [0.93, 1.24] | 0.478 | 0.366 | 0.324 | +0.042 [-0.027, +0.112] |

Within 0.05 of the prediction: 9 of 10. Root mean square difference 0.038. The rule names the strategy with the lower total error in 10 of 10.

## From a small sample to all other problems

Root mean square difference between the total error on the problems outside the sample and its forecast from m problems inside it. Rule: 1 - k r, needs the solutions of the m problems only. Direct: the total error measured on them, needs ten labelled candidates for each.

| Verifier, problems | m = 25: rule | direct | m = 50: rule | direct |
|---|---|---|---|---|
| Qwen 7B, held-out | 0.065 | 0.105 | 0.057 | 0.087 |
| Qwen 7B, MBPP+ | 0.087 | 0.137 | 0.085 | 0.119 |
| Qwen 14B, pilot | - | - | - | - |
| DeepSeek, held-out | 0.075 | 0.116 | 0.066 | 0.095 |
| Claude Haiku, held-out | 0.062 | 0.093 | 0.058 | 0.076 |
| Claude Sonnet, held-out | 0.063 | 0.083 | 0.062 | 0.070 |
| Claude Opus, held-out | 0.040 | 0.083 | 0.041 | 0.068 |
| Claude Opus, MBPP+ | 0.063 | 0.114 | 0.065 | 0.101 |
| Qwen 7B, MBPP+ unused | 0.086 | 0.123 | 0.066 | 0.093 |
| Qwen 14B, MBPP+ unused | 0.095 | 0.138 | 0.076 | 0.104 |
| DeepSeek, MBPP+ unused | 0.098 | 0.152 | 0.075 | 0.114 |
| Qwen 14B, held-out | 0.082 | 0.130 | 0.073 | 0.104 |

m = 25, over the 9 finished runs that are large enough: rule 0.072, direct 0.112.
m = 50, over the 9 finished runs that are large enough: rule 0.065, direct 0.092.

## New runs (registered, k = 0.93)

| Verifier, problems | references right | s + d | total error, reading | total error, reference | predicted | observed - predicted |
|---|---|---|---|---|---|---|
| DeepSeek, MBPP+ unused (E1) | 58% | 1.02 [0.84, 1.19] | 0.888 | 0.488 | 0.461 | +0.027 [-0.047, +0.102] |
| Qwen 14B, held-out (E2) | 80% | 1.10 [0.83, 1.37] | 0.304 | 0.256 | 0.251 | +0.004 [-0.081, +0.089] |

E1: held. Simpler forecast, the same verifier's total error on its earlier problems: 0.470. Lower total error: reference by the rule, reference as observed.
E2: held. Simpler forecast, the same verifier's total error on its earlier problems: 0.366. Lower total error: reference by the rule, reference as observed.
