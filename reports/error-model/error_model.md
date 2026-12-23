# Error model of the reference strategy (exploratory, post hoc)

Total error is FAR + FRR. 'Perfect references' keeps the inputs and assumes no reference is wrong or unusable.

| Verifier | references right / wrong / unusable | s | g | reading | reference | perfect references | perfect minus reading | false accepts recurring in all 3 seeds | bugs missed by right references |
|---|---|---|---|---|---|---|---|---|---|
| Qwen 7B, held-out | 298 / 64 / 7 | 0.29 | 0.108 | 0.544 | 0.253 | 0.110 | -0.434 [-0.533, -0.331] | 51% [23, 72] (FAR 16.0 to 8.1%) | 110 in 19 problems |
| Qwen 7B, MBPP+ | 198 / 71 / 31 | 0.28 | 0.166 | 0.538 | 0.376 | 0.185 | -0.353 [-0.477, -0.229] | 71% [44, 89] (FAR 19.5 to 13.9%) | 98 in 11 problems |
| Qwen 14B, pilot | 104 / 15 / 1 | 0.22 | 0.182 | 0.432 | 0.271 | 0.182 | -0.249 [-0.466, -0.052] | 72% [12, 97] (FAR 18.2 to 13.1%) | 60 in 7 problems |
| DeepSeek, held-out | 209 / 74 / 86 | 0.22 | 0.159 | 0.678 | 0.470 | 0.164 | -0.514 [-0.659, -0.372] | 36% [7, 60] (FAR 14.2 to 5.1%) | 100 in 16 problems |
| Claude Haiku, held-out | 335 / 34 / 0 | 0.00 | 0.069 | 0.097 | 0.127 | 0.080 | -0.017 [-0.068, +0.042] | 90% [40, 100] (FAR 6.1 to 5.5%) | 90 in 7 problems |
| Claude Sonnet, held-out | 346 / 22 / 1 | 0.23 | 0.051 | 0.082 | 0.093 | 0.051 | -0.031 [-0.101, +0.037] | 87% [48, 100] (FAR 6.8 to 5.9%) | 67 in 6 problems |
| Claude Opus, held-out | 359 / 9 / 1 | 0.14 | 0.063 | 0.075 | 0.076 | 0.069 | -0.006 [-0.049, +0.050] | 92% [40, 99] (FAR 6.7 to 6.1%) | 88 in 9 problems |
| Claude Opus, MBPP+ | 267 / 32 / 1 | 0.21 | 0.129 | 0.212 | 0.191 | 0.152 | -0.060 [-0.134, +0.011] | 93% [78, 100] (FAR 14.4 to 13.4%) | 134 in 12 problems |
