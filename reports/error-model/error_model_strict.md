# Error model of the reference strategy (exploratory, post hoc), with a strict comparison: a list is not a tuple

Total error is FAR + FRR. 'Perfect references' keeps the inputs and assumes no reference is wrong or unusable.

| Verifier | references right / wrong / unusable | s | g | reading | reference | perfect references | perfect minus reading | false accepts recurring in all 3 seeds | bugs missed by right references |
|---|---|---|---|---|---|---|---|---|---|
| Qwen 7B, held-out | 298 / 64 / 7 | 0.29 | 0.082 | 0.544 | 0.235 | 0.084 | -0.460 [-0.555, -0.354] | 45% [17, 68] (FAR 14.1 to 6.3%) | 83 in 19 problems |
| Qwen 7B, MBPP+ | 198 / 71 / 31 | 0.29 | 0.166 | 0.538 | 0.376 | 0.185 | -0.353 [-0.477, -0.229] | 71% [44, 89] (FAR 19.6 to 13.9%) | 98 in 11 problems |
| Qwen 14B, pilot | 104 / 15 / 1 | 0.22 | 0.182 | 0.432 | 0.271 | 0.182 | -0.249 [-0.466, -0.052] | 72% [12, 97] (FAR 18.2 to 13.1%) | 60 in 7 problems |
| DeepSeek, held-out | 209 / 74 / 86 | 0.22 | 0.116 | 0.678 | 0.451 | 0.121 | -0.557 [-0.677, -0.443] | 26% [2, 50] (FAR 12.4 to 3.3%) | 73 in 16 problems |
| Claude Haiku, held-out | 335 / 34 / 0 | 0.00 | 0.048 | 0.097 | 0.109 | 0.059 | -0.038 [-0.076, -0.006] | 86% [18, 100] (FAR 4.3 to 3.7%) | 63 in 6 problems |
| Claude Sonnet, held-out | 346 / 22 / 1 | 0.23 | 0.030 | 0.082 | 0.074 | 0.030 | -0.052 [-0.112, -0.004] | 82% [28, 100] (FAR 5.0 to 4.1%) | 40 in 5 problems |
| Claude Opus, held-out | 359 / 9 / 1 | 0.14 | 0.044 | 0.075 | 0.058 | 0.049 | -0.026 [-0.059, -0.001] | 89% [21, 99] (FAR 4.8 to 4.3%) | 61 in 8 problems |
| Claude Opus, MBPP+ | 267 / 32 / 1 | 0.21 | 0.129 | 0.212 | 0.191 | 0.152 | -0.060 [-0.134, +0.011] | 93% [78, 100] (FAR 14.4 to 13.4%) | 134 in 12 problems |
