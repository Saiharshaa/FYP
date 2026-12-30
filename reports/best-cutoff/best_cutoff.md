# Reading at its best cut-off against a reference (exploratory; plan fixed before the run)

Reading is given the cut-off, and the order of the answers, that turn out best on the same problems. MCC; 95% bootstrap over problems.

| Verifier, problems | reference (seeds) | best reading | reader | difference | with the reader and the cut-off chosen on other problems | at even odds, INCORRECT first |
|---|---|---|---|---|---|---|
| 7B, HumanEval+ held-out | 0.75 (0, 1, 2) | 0.58 | INCORRECT first | +0.169 [+0.042, +0.256] | +0.202 [+0.086, +0.316] (mean of both) | +0.222 [+0.108, +0.335] |
| 7B, MBPP+ unused | 0.59 (0, 1, 2) | 0.51 | INCORRECT first | +0.077 [-0.007, +0.134] | +0.096 [+0.023, +0.172] (INCORRECT first) | +0.083 [+0.011, +0.158] |
| DeepSeek, HumanEval+ held-out | 0.52 (0, 1, 2) | 0.54 | mean of both | -0.017 [-0.138, +0.083] | +0.087 [-0.034, +0.213] (INCORRECT first) | +0.136 [+0.015, +0.259] |
| DeepSeek, MBPP+ unused | 0.50 (0) | 0.49 | CORRECT first | +0.011 [-0.092, +0.091] | +0.027 [-0.068, +0.120] (mean of both) | +0.328 [+0.227, +0.431] |

| Verifier, problems | area, INCORRECT first | area, CORRECT first | difference | area, mean of both | area, votes of the reference | mean shift of the log-odds |
|---|---|---|---|---|---|---|
| 7B, HumanEval+ held-out | 0.858 | 0.833 | -0.025 [-0.046, -0.006] | 0.849 | 0.927 | +3.58 |
| 7B, MBPP+ unused | 0.825 | 0.803 | -0.023 [-0.039, -0.007] | 0.817 | 0.852 | +3.83 |
| DeepSeek, HumanEval+ held-out | 0.819 | 0.803 | -0.015 [-0.044, +0.010] | 0.812 | 0.880 | +5.35 |
| DeepSeek, MBPP+ unused | 0.765 | 0.812 | +0.047 [+0.023, +0.072] | 0.806 | 0.756 | +6.10 |

Share of the possible gain when one of ten candidates is picked:

| Verifier, problems | reference | highest score, INCORRECT first | CORRECT first | mean of both | reference minus mean of both |
|---|---|---|---|---|---|
| 7B, HumanEval+ held-out | 0.69 | 0.35 | 0.43 | 0.39 | +0.303 [+0.057, +0.557] |
| 7B, MBPP+ unused | 0.49 | 0.41 | 0.41 | 0.41 | +0.082 [-0.089, +0.261] |
| DeepSeek, HumanEval+ held-out | 0.37 | 0.31 | 0.27 | 0.31 | +0.055 [-0.194, +0.307] |
| DeepSeek, MBPP+ unused | 0.40 | 0.49 | 0.41 | 0.43 | -0.029 [-0.205, +0.160] |

Check of the method: share of candidates accepted at temperature 0.7, as the probabilities imply and as saved:

| Verifier, problems | INCORRECT first | CORRECT first | replies without a verdict | saved verdicts that follow from the probabilities and the server's random numbers |
|---|---|---|---|---|
| 7B, HumanEval+ held-out | 71.1% / 76.4% | 88.9% / 89.4% | 0 | 7,380 of 7,380 (100.00%) |
| 7B, MBPP+ unused | 66.3% / 71.5% | 90.1% / 90.0% | 0 | 11,030 of 11,040 (99.91%) |
| DeepSeek, HumanEval+ held-out | 27.1% / 24.2% | 71.8% / 71.2% | 0 | 2,446 of 2,460 (99.43%) |
| DeepSeek, MBPP+ unused | 14.1% / 9.9% | 72.3% / 72.5% | 0 | 5,470 of 5,520 (99.09%) |
