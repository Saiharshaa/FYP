# Reading against the reference, by whether the verifier's own solution was right

Total error (FAR + FRR). Seeds with both strategies only.

| Verifier, problems | solved: reading | reference | difference | not solved: reading | reference | difference | reading: solved minus not solved | judgements solved / not | problems with an unsolved seed |
|---|---|---|---|---|---|---|---|---|---|
| Qwen 7B, held-out | 0.58 | 0.11 | -0.47 [-0.58, -0.35] | 0.45 | 1.07 | +0.62 [+0.36, +0.85] | +0.12 [-0.03, +0.27] | 2980 / 710 | 41 of 123 |
| Qwen 7B, MBPP+ | 0.54 | 0.19 | -0.35 [-0.47, -0.24] | 0.58 | 1.07 | +0.48 [+0.20, +0.73] | -0.05 [-0.26, +0.16] | 1980 / 1020 | 48 of 100 |
| Qwen 14B, pilot | 0.47 | 0.14 | -0.33 [-0.54, -0.14] | 0.03 | 0.78 | +0.75 [+0.50, +0.98] | +0.44 [+0.23, +0.66] | 360 / 40 | 4 of 40 |
| DeepSeek, held-out | 0.65 | 0.22 | -0.43 [-0.62, -0.23] | 0.73 | 1.08 | +0.35 [+0.13, +0.58] | -0.08 [-0.27, +0.12] | 690 / 540 | 54 of 123 |
| Claude Haiku, held-out | 0.09 | 0.08 | -0.01 [-0.06, +0.05] | 0.19 | 0.73 | +0.53 [+0.24, +0.81] | -0.10 [-0.28, +0.05] | 3350 / 340 | 17 of 123 |
| Claude Sonnet, held-out | 0.06 | 0.05 | -0.01 [-0.07, +0.05] | 0.48 | 0.91 | +0.44 [+0.01, +1.00] | -0.42 [-0.84, -0.09] | 3460 / 230 | 9 of 123 |
| Claude Opus, held-out | 0.07 | 0.07 | -0.00 [-0.05, +0.05] | 0.12 | 0.60 | +0.47 [+0.00, +1.00] | -0.05 [-0.44, +0.10] | 3590 / 100 | 6 of 123 |
| Claude Opus, MBPP+ | 0.17 | 0.15 | -0.02 [-0.07, +0.03] | 0.56 | 0.68 | +0.12 [-0.17, +0.66] | -0.39 [-1.00, +0.01] | 2670 / 330 | 14 of 100 |
| Qwen 7B, MBPP+ unused | 0.58 | 0.24 | -0.34 [-0.44, -0.25] | 0.56 | 0.93 | +0.38 [+0.26, +0.49] | +0.02 [-0.11, +0.14] | 5030 / 3250 | 147 of 276 |
| Qwen 14B, MBPP+ unused | 0.45 | 0.19 | -0.26 [-0.35, -0.19] | 0.60 | 1.12 | +0.52 [+0.36, +0.67] | -0.15 [-0.32, +0.02] | 2000 / 760 | 76 of 276 |
| DeepSeek, MBPP+ unused (K1) | 0.90 | 0.26 | -0.65 [-0.75, -0.54] | 0.87 | 1.06 | +0.19 [+0.07, +0.32] | +0.04 [-0.06, +0.14] | 1600 / 1160 | 116 of 276 |
| Qwen 14B, held-out (K2) | 0.31 | 0.11 | -0.20 [-0.34, -0.07] | 0.24 | 1.11 | +0.86 [+0.56, +1.13] | +0.07 [-0.17, +0.27] | 990 / 240 | 24 of 123 |

With CORRECT listed first in the reading prompt (descriptive):

| Verifier, problems | solved: reading | reference | difference | not solved: reading | reference | difference |
|---|---|---|---|---|---|---|
| DeepSeek, held-out | 0.61 | 0.22 | -0.39 [-0.55, -0.24] | 0.62 | 1.08 | +0.46 [+0.29, +0.63] |
| DeepSeek, MBPP+ unused | 0.63 | 0.26 | -0.37 [-0.47, -0.27] | 0.61 | 1.06 | +0.46 [+0.32, +0.59] |

Registered: K1 confirmed, K2 confirmed.
