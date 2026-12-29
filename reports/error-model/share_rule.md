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

## New runs (registered, k = 0.93)

Not run yet.
