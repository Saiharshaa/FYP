# The reference strategy with a strict comparison (exploratory)

Same references and inputs. Strict: a list is not equal to a tuple. All seeds pooled.

| Verifier | false accepts, usual / strict | bugs caught | correct code newly rejected | MCC reading / usual / strict | strict minus reading, MCC |
|---|---|---|---|---|---|
| Qwen 7B, held-out | 235 / 208 | 27 in 1 problems | 0 in 0 problems | 0.526 / 0.750 / 0.766 | +0.24 [+0.12, +0.35] |
| Qwen 7B, MBPP+ | 249 / 250 | 0 in 0 problems | 0 in 0 problems | 0.519 / 0.621 / 0.620 | +0.10 [-0.03, +0.23] |
| Qwen 14B, pilot | 71 / 71 | 0 in 0 problems | 0 in 0 problems | 0.554 / 0.729 / 0.729 | +0.17 [-0.05, +0.39] |
| DeepSeek, held-out | 209 / 182 | 27 in 1 problems | 0 in 0 problems | 0.368 / 0.521 / 0.540 | +0.17 [+0.06, +0.28] |
| Claude Haiku, held-out | 90 / 63 | 27 in 1 problems | 0 in 0 problems | 0.899 / 0.868 / 0.884 | -0.01 [-0.07, +0.04] |
| Claude Sonnet, held-out | 100 / 73 | 27 in 1 problems | 0 in 0 problems | 0.925 / 0.912 / 0.928 | +0.00 [-0.04, +0.05] |
| Claude Opus, held-out | 98 / 71 | 27 in 1 problems | 0 in 0 problems | 0.932 / 0.933 / 0.948 | +0.02 [-0.01, +0.05] |
| Claude Opus, MBPP+ | 183 / 183 | 0 in 0 problems | 0 in 0 problems | 0.797 / 0.819 / 0.819 | +0.02 [-0.03, +0.08] |

Verdicts that became more lenient, which the rule cannot cause (a time limit hit in only one of the two runs): Qwen 7B, MBPP+: bugs now accepted, Mbpp/20 (1).
