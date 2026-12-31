# When is a verifier's word worth having, and which check is the cheapest? (exploratory)

Made after X4 and X6 had failed; it decides nothing. Seed 0, benchmark labels, 95% bootstrap over problems.

## Of the programs that a check accepts, how many are wrong?

| Verifier, problems | correct code | reading, INCORRECT first | reading, CORRECT first | reference |
|---|---|---|---|---|
| 7B, HumanEval+ held-out | 60% | 25.1% [18.5%, 32.3%] | 33.1% [26.0%, 40.3%] | 10.6% [5.5%, 16.6%] |
| 7B, MBPP+ unused | 59% | 25.9% [21.0%, 30.9%] | 36.0% [31.1%, 41.0%] | 14.3% [9.7%, 19.1%] |
| 14B, HumanEval+ held-out | 60% | 9.9% [5.0%, 15.8%] | 21.6% [15.5%, 28.3%] | 10.2% [5.1%, 16.1%] |
| 14B, MBPP+ unused | 59% | 20.7% [16.0%, 25.7%] | 25.7% [21.1%, 30.4%] | 13.9% [9.6%, 18.6%] |
| DeepSeek, HumanEval+ held-out | 60% | 8.1% [4.0%, 13.6%] | 27.5% [20.3%, 35.3%] | 15.3% [7.6%, 24.0%] |
| DeepSeek, MBPP+ unused | 59% | 13.9% [6.5%, 22.8%] | 27.6% [22.9%, 32.5%] | 15.7% [10.8%, 21.1%] |
| Haiku, HumanEval+ held-out | 60% | 3.3% [0.7%, 7.0%] | - | 4.8% [1.1%, 9.6%] |
| Sonnet, HumanEval+ held-out | 60% | 4.3% [1.1%, 8.6%] | - | 3.9% [0.5%, 8.1%] |
| Opus, HumanEval+ held-out | 60% | 4.0% [0.7%, 8.2%] | - | 4.4% [0.8%, 9.0%] |
| Opus, MBPP+ | 57% | 10.5% [4.7%, 17.5%] | - | 9.3% [3.6%, 16.4%] |

## For which costs is the check better than accepting everything and than rejecting everything?

A false accept costs k times as much as a false reject. The ranges of k:

| Verifier, problems | reading, INCORRECT first | reading, CORRECT first | reference |
|---|---|---|---|
| 7B, HumanEval+ held-out | 0.17 to 3.0 | 0.03 to 2.0 | 0.14 to 8.4 |
| 7B, MBPP+ unused | 0.28 to 2.9 | 0.15 to 1.8 | 0.33 to 6.0 |
| 14B, HumanEval+ held-out | 0.29 to 9.1 | 0.09 to 3.6 | 0.18 to 8.8 |
| 14B, MBPP+ unused | 0.34 to 3.8 | 0.10 to 2.9 | 0.31 to 6.2 |
| DeepSeek, HumanEval+ held-out | 1.00 to 11.4 | 0.42 to 2.6 | 0.62 to 5.6 |
| DeepSeek, MBPP+ unused | 1.27 to 6.2 | 0.30 to 2.6 | 0.53 to 5.4 |
| Haiku, HumanEval+ held-out | 0.09 to 29.0 | - | 0.10 to 19.8 |
| Sonnet, HumanEval+ held-out | 0.03 to 22.0 | - | 0.03 to 25.0 |
| Opus, HumanEval+ held-out | 0.02 to 24.3 | - | 0.02 to 21.5 |
| Opus, MBPP+ | 0.09 to 8.5 | - | 0.05 to 9.7 |

## For which costs is the reference the cheapest of all?

Rivals: reading with each prompt, accepting everything, rejecting everything. Clearly: the interval lies below zero against each of them. k runs from 0.25 to 32.

| Verifier, problems | cheapest | clearly cheapest | cheapest, also against the best cut-off for each k | clearly |
|---|---|---|---|---|
| 7B, HumanEval+ held-out | 0.25 to 8 | 0.47 to 4.8 | 0.25 to 6 | 0.63 to 2.1 |
| 7B, MBPP+ unused | 0.45 to 6 | 0.84 to 4 | 0.59 to 4.2 | 1.1 to 2.1 |
| 14B, HumanEval+ held-out | 0.4 to 6.3 | never | - | - |
| 14B, MBPP+ unused | 0.71 to 6 | 1.1 to 4.2 | - | - |
| DeepSeek, HumanEval+ held-out | 1 to 3.2 | never | never | never |
| DeepSeek, MBPP+ unused | 0.94 to 5 | 1.5 to 3.4 | 1.2 to 3.4 | never |
| Haiku, HumanEval+ held-out | never | never | - | - |
| Sonnet, HumanEval+ held-out | 0.53 to 24 | never | - | - |
| Opus, HumanEval+ held-out | 0.25 to 0.94 | never | - | - |
| Opus, MBPP+ | 0.25 to 9.5 | never | - | - |

## Cost as a share of the better fixed answer (0 is perfect, 1 is no better than not looking)

| Verifier, problems | k | reading, INCORRECT first | reading, CORRECT first | reading at its best cut-off for this k | reference |
|---|---|---|---|---|---|
| 7B, HumanEval+ held-out | 1 | 0.56 | 0.75 | 0.50 | 0.28 |
| 7B, HumanEval+ held-out | 2 | 0.69 | 0.99 | 0.50 | 0.30 |
| 7B, HumanEval+ held-out | 3 | 1.00 | 1.48 | 0.57 | 0.41 |
| 7B, HumanEval+ held-out | 4 | 1.32 | 1.97 | 0.63 | 0.52 |
| 7B, MBPP+ unused | 1 | 0.60 | 0.82 | 0.57 | 0.46 |
| 7B, MBPP+ unused | 2 | 0.73 | 1.12 | 0.58 | 0.45 |
| 7B, MBPP+ unused | 3 | 1.04 | 1.67 | 0.68 | 0.59 |
| 7B, MBPP+ unused | 4 | 1.35 | 2.22 | 0.75 | 0.73 |
| 14B, HumanEval+ held-out | 1 | 0.39 | 0.46 | - | 0.31 |
| 14B, HumanEval+ held-out | 2 | 0.35 | 0.57 | - | 0.31 |
| 14B, HumanEval+ held-out | 3 | 0.44 | 0.83 | - | 0.41 |
| 14B, HumanEval+ held-out | 4 | 0.53 | 1.10 | - | 0.51 |
| 14B, MBPP+ unused | 1 | 0.55 | 0.53 | - | 0.44 |
| 14B, MBPP+ unused | 2 | 0.60 | 0.70 | - | 0.44 |
| 14B, MBPP+ unused | 3 | 0.82 | 1.03 | - | 0.57 |
| 14B, MBPP+ unused | 4 | 1.04 | 1.37 | - | 0.71 |
| DeepSeek, HumanEval+ held-out | 1 | 1.00 | 0.70 | 0.57 | 0.69 |
| DeepSeek, HumanEval+ held-out | 2 | 0.69 | 0.79 | 0.52 | 0.58 |
| DeepSeek, HumanEval+ held-out | 3 | 0.73 | 1.12 | 0.62 | 0.70 |
| DeepSeek, HumanEval+ held-out | 4 | 0.76 | 1.45 | 0.70 | 0.81 |
| DeepSeek, MBPP+ unused | 1 | 1.26 | 0.64 | 0.59 | 0.62 |
| DeepSeek, MBPP+ unused | 2 | 0.90 | 0.79 | 0.60 | 0.56 |
| DeepSeek, MBPP+ unused | 3 | 0.92 | 1.13 | 0.72 | 0.69 |
| DeepSeek, MBPP+ unused | 4 | 0.95 | 1.47 | 0.77 | 0.82 |
| Haiku, HumanEval+ held-out | 1 | 0.13 | - | - | 0.17 |
| Haiku, HumanEval+ held-out | 2 | 0.12 | - | - | 0.16 |
| Haiku, HumanEval+ held-out | 3 | 0.15 | - | - | 0.21 |
| Haiku, HumanEval+ held-out | 4 | 0.19 | - | - | 0.25 |
| Sonnet, HumanEval+ held-out | 1 | 0.09 | - | - | 0.09 |
| Sonnet, HumanEval+ held-out | 2 | 0.11 | - | - | 0.10 |
| Sonnet, HumanEval+ held-out | 3 | 0.15 | - | - | 0.14 |
| Sonnet, HumanEval+ held-out | 4 | 0.20 | - | - | 0.18 |
| Opus, HumanEval+ held-out | 1 | 0.08 | - | - | 0.08 |
| Opus, HumanEval+ held-out | 2 | 0.10 | - | - | 0.10 |
| Opus, HumanEval+ held-out | 3 | 0.14 | - | - | 0.15 |
| Opus, HumanEval+ held-out | 4 | 0.18 | - | - | 0.19 |
| Opus, MBPP+ | 1 | 0.23 | - | - | 0.18 |
| Opus, MBPP+ | 2 | 0.28 | - | - | 0.23 |
| Opus, MBPP+ | 3 | 0.39 | - | - | 0.33 |
| Opus, MBPP+ | 4 | 0.50 | - | - | 0.43 |
