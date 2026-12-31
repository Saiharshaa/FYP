# A reference against reading: three open verifiers, two older benchmarks (seed 0)

Registered 2026-12-28 and 29: X3 confirmed, X4 not confirmed, M3 not confirmed, M4 not confirmed, X5 confirmed, X6 not confirmed, X7 confirmed.

| Verifier, benchmark, order in the reading prompt | problems | MCC reading | reference | difference | FAR reading | reference | difference | FRR reading | reference | difference |
|---|---|---|---|---|---|---|---|---|---|---|
| 7B, HumanEval+ held-out, INCORRECT first | 123 | 0.53 | 0.76 | +0.23 [+0.11, +0.35] | 47.5 | 16.5 | -31.0 [-40.8, -21.6] | 6.0 | 7.8 | +1.9 [-4.2, +8.9] |
| 7B, MBPP+ unused, INCORRECT first | 276 | 0.48 | 0.62 | +0.13 [+0.05, +0.22] | 44.6 | 19.5 | -25.1 [-30.9, -19.5] | 10.8 | 18.3 | +7.4 [+2.1, +13.0] |
| 14B, HumanEval+ held-out, INCORRECT first | 123 | 0.69 | 0.74 | +0.06 [-0.07, +0.18] | 13.8 | 15.3 | +1.4 [-7.5, +10.3] | 16.5 | 10.3 | -6.2 [-14.2, +2.7] |
| 14B, MBPP+ unused, INCORRECT first | 276 | 0.53 | 0.63 | +0.10 [+0.02, +0.18] | 31.4 | 19.1 | -12.3 [-16.8, -7.8] | 16.4 | 17.5 | +1.1 [-4.7, +7.1] |
| DeepSeek, HumanEval+ held-out, INCORRECT first | 123 | 0.37 | 0.47 | +0.11 [-0.05, +0.25] | 4.9 | 17.9 | +13.0 [+4.5, +22.5] | 62.9 | 33.8 | -29.1 [-42.3, -15.8] |
| DeepSeek, MBPP+ unused, INCORRECT first | 276 | 0.18 | 0.50 | +0.32 [+0.21, +0.42] | 3.4 | 18.7 | +15.3 [+9.9, +21.3] | 85.5 | 30.1 | -55.4 [-63.2, -47.2] |
| 7B, HumanEval+ held-out, CORRECT first | 123 | 0.40 | 0.76 | +0.36 [+0.25, +0.46] | 73.9 | 16.5 | -57.4 [-66.2, -48.0] | 0.5 | 7.8 | +7.3 [+2.4, +13.3] |
| 7B, MBPP+ unused, CORRECT first | 276 | 0.31 | 0.62 | +0.31 [+0.22, +0.40] | 78.8 | 19.5 | -59.3 [-65.4, -53.3] | 2.3 | 18.3 | +16.0 [+11.1, +21.1] |
| 14B, HumanEval+ held-out, CORRECT first | 123 | 0.63 | 0.74 | +0.12 [+0.00, +0.22] | 39.9 | 15.3 | -24.6 [-32.8, -17.0] | 3.8 | 10.3 | +6.5 [+0.4, +13.5] |
| 14B, MBPP+ unused, CORRECT first | 276 | 0.56 | 0.63 | +0.06 [-0.01, +0.14] | 47.7 | 19.1 | -28.6 [-33.6, -23.6] | 3.6 | 17.5 | +13.9 [+8.6, +19.3] |
| DeepSeek, HumanEval+ held-out, CORRECT first | 123 | 0.40 | 0.47 | +0.07 [-0.09, +0.23] | 49.1 | 17.9 | -31.2 [-41.5, -22.0] | 14.1 | 33.8 | +19.8 [+8.0, +32.6] |
| DeepSeek, MBPP+ unused, CORRECT first | 276 | 0.45 | 0.50 | +0.06 [-0.03, +0.16] | 48.7 | 18.7 | -30.0 [-37.0, -23.1] | 10.9 | 30.1 | +19.2 [+12.3, +26.2] |

Mean MCC difference over the 6 pairs with INCORRECT first: +0.158 [+0.106, +0.211] (descriptive).

Mean MCC difference over the 6 pairs with CORRECT first: +0.164 [+0.111, +0.217] (descriptive).

Mean MCC difference over the 6 pairs with the better prompt for each pair, chosen on the same problems: +0.104 [+0.049, +0.160] (descriptive).

## The mean against the better prompt, by verifier (exploratory: added after X4 and X6 had failed, decides nothing)

| Verifier | pairs | mean MCC difference |
|---|---|---|
| 7B | 2 | +0.184 [+0.113, +0.255] |
| 14B | 2 | +0.061 [-0.012, +0.135] |
| DeepSeek | 2 | +0.067 [-0.025, +0.159] |
| 14B and DeepSeek | 4 | +0.064 [+0.000, +0.128] |

## Total error, false accepts plus false rejects (exploratory: added after X4 and X6 had failed, decides nothing)

| Verifier, benchmark, order in the reading prompt | reading | reference | difference |
|---|---|---|---|
| 7B, HumanEval+ held-out, INCORRECT first | 0.53 | 0.24 | -0.29 [-0.40, -0.18] |
| 7B, MBPP+ unused, INCORRECT first | 0.55 | 0.38 | -0.18 [-0.25, -0.10] |
| 14B, HumanEval+ held-out, INCORRECT first | 0.30 | 0.26 | -0.05 [-0.18, +0.08] |
| 14B, MBPP+ unused, INCORRECT first | 0.48 | 0.37 | -0.11 [-0.19, -0.03] |
| DeepSeek, HumanEval+ held-out, INCORRECT first | 0.68 | 0.52 | -0.16 [-0.32, -0.00] |
| DeepSeek, MBPP+ unused, INCORRECT first | 0.89 | 0.49 | -0.40 [-0.49, -0.31] |
| 7B, HumanEval+ held-out, CORRECT first | 0.74 | 0.24 | -0.50 [-0.61, -0.39] |
| 7B, MBPP+ unused, CORRECT first | 0.81 | 0.38 | -0.43 [-0.51, -0.35] |
| 14B, HumanEval+ held-out, CORRECT first | 0.44 | 0.26 | -0.18 [-0.29, -0.08] |
| 14B, MBPP+ unused, CORRECT first | 0.51 | 0.37 | -0.15 [-0.22, -0.07] |
| DeepSeek, HumanEval+ held-out, CORRECT first | 0.63 | 0.52 | -0.11 [-0.27, +0.04] |
| DeepSeek, MBPP+ unused, CORRECT first | 0.60 | 0.49 | -0.11 [-0.20, -0.01] |

## MBPP+ without contested candidates (first rater)

| Verifier, benchmark, order in the reading prompt | problems | MCC reading | reference | difference | FAR reading | reference | difference | FRR reading | reference | difference |
|---|---|---|---|---|---|---|---|---|---|---|
| 7B, INCORRECT first | 272 | 0.55 | 0.67 | +0.12 [+0.04, +0.20] | 37.1 | 13.4 | -23.7 [-29.6, -18.1] | 10.8 | 18.3 | +7.4 [+2.1, +13.1] |
| 14B, INCORRECT first | 272 | 0.60 | 0.71 | +0.11 [+0.03, +0.19] | 23.2 | 10.1 | -13.1 [-18.0, -8.7] | 16.4 | 17.5 | +1.1 [-5.1, +7.2] |
| DeepSeek, INCORRECT first | 272 | 0.19 | 0.56 | +0.36 [+0.27, +0.46] | 2.6 | 12.4 | +9.8 [+5.0, +15.1] | 85.5 | 30.1 | -55.4 [-63.4, -47.6] |
| 7B, CORRECT first | 272 | 0.35 | 0.67 | +0.32 [+0.23, +0.40] | 75.7 | 13.4 | -62.3 [-68.7, -56.5] | 2.3 | 18.3 | +16.0 [+11.0, +21.5] |
| 14B, CORRECT first | 272 | 0.63 | 0.71 | +0.07 [-0.00, +0.15] | 40.4 | 10.1 | -30.3 [-35.8, -25.1] | 3.6 | 17.5 | +13.9 [+8.8, +19.3] |
| DeepSeek, CORRECT first | 272 | 0.50 | 0.56 | +0.06 [-0.04, +0.16] | 42.9 | 12.4 | -30.5 [-37.9, -23.5] | 10.9 | 30.1 | +19.2 [+12.2, +26.1] |

No verdict with a reference: 7B, HumanEval+ held-out 1.6%, 7B, MBPP+ unused 8.3%, 14B, HumanEval+ held-out 1.6%, 14B, MBPP+ unused 3.3%, DeepSeek, HumanEval+ held-out 21.1%, DeepSeek, MBPP+ unused 18.1%.
