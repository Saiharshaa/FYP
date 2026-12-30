# What a seed changes (exploratory)

Reading, INCORRECT listed first: candidates that get another verdict from another seed.

| Verifier, problems | seeds 0 and 1 | seeds 0 and 2 | seeds 1 and 2 |
|---|---|---|---|
| 7B, HumanEval+ pilot | 6.0% | 6.0% | 0.0% |
| 7B, HumanEval+ held-out | 6.4% | 6.4% | 0.0% |
| 7B, MBPP+ first 100 | 7.5% | 7.5% | 0.2% |
| 7B, MBPP+ unused | 9.5% | 9.7% | 0.3% |

References: the share that is right, by seed.

| Verifier, problems | problems | right, seed by seed | standard deviation between seeds | from independent draws |
|---|---|---|---|---|
| 7B, HumanEval+ pilot | 40 | 82.5%, 80.0%, 77.5% | 2.5% | 4.8% |
| 7B, HumanEval+ held-out | 123 | 82.9%, 79.7%, 79.7% | 1.9% | 2.6% |
| 7B, MBPP+ first 100 | 100 | 70.0%, 66.0%, 62.0% | 4.0% | 2.9% |
| 7B, MBPP+ unused | 276 | 62.3%, 58.3%, 61.6% | 2.1% | 1.8% |
| 14B, HumanEval+ pilot | 40 | 90.0%, 85.0%, 85.0% | 2.9% | 2.9% |
| DeepSeek, HumanEval+ held-out | 123 | 56.1%, 57.7%, 56.1% | 0.9% | 3.6% |

All 6 sets together: the variance between seeds is 0.84 times that of independent draws (95% of independent draws give 0.37 to 1.94).
