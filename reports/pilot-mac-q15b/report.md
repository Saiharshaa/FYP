# Verifier reliability: `verify-pilot-mac-q15b`

Corpus `pilot-mac-q15b`: 400 candidates on 40 problems, 270 correct (base rate 67.5%). Generator qwen2.5-coder-1.5b-instruct-q4km; verifier `qwen2.5-coder-1.5b-instruct-q4km` (**self-verification**).

Accept = verdict CORRECT. FAR = share of incorrect code accepted; FRR = share of correct code rejected; no verdict counts as reject. 95% CIs: bootstrap over problems (2000 resamples).

Verdict parsers: **v1** is the pre-registered run-time parser (`VERDICT: X`, else a leading bare word); **v2** also accepts a LaTeX `\boxed{CORRECT}` answer. Rows marked v2 appear only where v2 changes a verdict.

| Strategy | n | Accuracy | FAR (false accept) | FRR (false reject) | MCC | No verdict | Out tok | Latency |
|---|---|---|---|---|---|---|---|---|
| diffref [v1] single call, seeds [0, 1, 2] | 1200 | 34.4% [23.7%, 45.8%] | 4.1% [0.4%, 10.1%] | 95.2% [91.1%, 98.6%] | 0.016 [-0.144, 0.127] | 87.5% | 31 | 1.4s |
| diffref [v1] majority vote (3 seeds) | 400 | 32.5% [21.2%, 44.8%] | 0.8% [0.0%, 2.4%] | 99.6% [98.7%, 100.0%] | -0.026 [-0.120, 0.060] | – | ×3 | ×3 |
| diffref-v2 [v1] single call, seeds [0, 1, 2] | 1200 | 46.3% [35.3%, 56.7%] | 6.9% [1.7%, 14.7%] | 76.2% [65.6%, 85.6%] | 0.205 [0.064, 0.324] | 73.3% | 43 | 1.0s |
| diffref-v2 [v1] majority vote (3 seeds) | 400 | 40.8% [28.5%, 53.0%] | 8.5% [0.7%, 20.7%] | 83.7% [70.4%, 95.1%] | 0.107 [-0.124, 0.281] | – | ×3 | ×3 |
| direct [v1] single call, seeds [0] | 400 | 67.5% [55.2%, 78.8%] | 100.0% [100.0%, 100.0%] | 0.0% [0.0%, 0.0%] | 0.000 [0.000, 0.000] | 0.0% | 7 | 0.5s |
| direct-swapped [v1] single call, seeds [0] | 400 | 63.5% [52.0%, 74.5%] | 99.2% [97.0%, 100.0%] | 6.3% [0.8%, 14.2%] | -0.125 [-0.196, -0.052] | 0.0% | 7 | 0.6s |
| reason [v1] single call, seeds [0, 1, 2] | 1200 | 63.7% [55.9%, 72.2%] | 79.5% [72.4%, 87.0%] | 15.4% [10.6%, 20.6%] | 0.063 [-0.052, 0.178] | 13.6% | 386 | 7.2s |
| reason [v1] majority vote (3 seeds) | 400 | 70.2% [60.5%, 79.8%] | 82.3% [70.6%, 93.1%] | 4.4% [0.8%, 9.2%] | 0.220 [0.029, 0.385] | – | ×3 | ×3 |
| reason [v2] single call, seeds [0, 1, 2] | 1200 | 63.1% [54.6%, 71.9%] | 83.1% [77.4%, 89.0%] | 14.7% [10.0%, 19.7%] | 0.029 [-0.073, 0.133] | 11.9% | 386 | 7.2s |
| reason [v2] majority vote (3 seeds) | 400 | 67.5% [56.5%, 78.2%] | 90.8% [81.3%, 98.3%] | 4.4% [0.8%, 9.2%] | 0.094 [-0.084, 0.273] | – | ×3 | ×3 |
| selftest [v1] single call, seeds [0, 1, 2] | 1200 | 44.7% [34.9%, 54.5%] | 5.4% [0.0%, 14.0%] | 79.4% [70.3%, 87.8%] | 0.196 [0.053, 0.311] | 45.0% | 44 | 0.7s |
| selftest [v1] majority vote (3 seeds) | 400 | 41.2% [29.2%, 53.5%] | 3.8% [0.0%, 12.0%] | 85.2% [70.5%, 96.5%] | 0.163 [-0.085, 0.321] | – | ×3 | ×3 |
| selftest-v2 [v1] single call, seeds [0, 1, 2] | 1200 | 44.7% [34.9%, 54.5%] | 5.4% [0.0%, 14.0%] | 79.4% [70.3%, 87.8%] | 0.196 [0.053, 0.311] | 41.7% | 44 | 0.7s |
| selftest-v2 [v1] majority vote (3 seeds) | 400 | 41.2% [29.2%, 53.5%] | 3.8% [0.0%, 12.0%] | 85.2% [70.5%, 96.5%] | 0.163 [-0.085, 0.321] | – | ×3 | ×3 |
| baseline: always accept | 400 | 67.5% | 100.0% | 0.0% | 0.000 | – | – | – |
| baseline: always reject | 400 | 32.5% | 0.0% | 100.0% | 0.000 | – | – | – |

Parser check: 6800 logged calls; re-parsing with v1 reproduces the logged verdict for all but 0; v2 changes diffref: 0, diffref-v2: 0, direct: 0, direct-swapped: 0, reason: 20, selftest: 0, selftest-v2: 0 calls.

## diffref [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 60 | 0 | 0.0% |
| timeout | 27 | 0 | 0.0% |
| wrong_output | 303 | 16 | 5.3% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 600 | 31.7% | 3.4% | 94.8% | 0.037 |
| 0.8 | 600 | 37.2% | 4.6% | 95.6% | -0.005 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 16/390 accepted (4.1%)

Across seeds (mean ± sd): accuracy 34.4% ± 3.1%; far 4.1% ± 3.1%; frr 95.2% ± 5.1%; mcc -0.000 ± 0.087
With no-verdict calls excluded (1050 dropped): accuracy 67.3%, FAR 20.5%, FRR 45.8%, MCC 0.349.
Cost: 1200 calls, mean 32 in / 31 out tokens, 120 truncated at max_tokens.

## diffref-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 60 | 2 | 3.3% |
| timeout | 27 | 0 | 0.0% |
| wrong_output | 303 | 25 | 8.3% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 600 | 44.7% | 6.9% | 75.1% | 0.205 |
| 0.8 | 600 | 48.0% | 6.9% | 77.3% | 0.201 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 27/390 accepted (6.9%)

Across seeds (mean ± sd): accuracy 46.3% ± 0.5%; far 6.9% ± 2.7%; frr 76.2% ± 1.3%; mcc 0.205 ± 0.028
With no-verdict calls excluded (880 dropped): accuracy 80.9%, FAR 29.0%, FRR 15.0%, MCC 0.548.
Cost: 1200 calls, mean 37 in / 43 out tokens, 90 truncated at max_tokens.

## direct [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 20 | 20 | 100.0% |
| timeout | 9 | 9 | 100.0% |
| wrong_output | 101 | 101 | 100.0% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 200 | 71.0% | 100.0% | 0.0% | 0.000 |
| 0.8 | 200 | 64.0% | 100.0% | 0.0% | 0.000 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 130/130 accepted (100.0%)

Across seeds (mean ± sd): accuracy 67.5% ± 0.0%; far 100.0% ± 0.0%; frr 0.0% ± 0.0%; mcc 0.000 ± 0.000
With no-verdict calls excluded (0 dropped): accuracy 67.5%, FAR 100.0%, FRR 0.0%, MCC 0.000.
Cost: 400 calls, mean 430 in / 7 out tokens, 0 truncated at max_tokens.

## direct-swapped [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 20 | 20 | 100.0% |
| timeout | 9 | 9 | 100.0% |
| wrong_output | 101 | 100 | 99.0% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 200 | 67.0% | 100.0% | 5.6% | -0.130 |
| 0.8 | 200 | 60.0% | 98.6% | 7.0% | -0.124 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 129/130 accepted (99.2%)

Across seeds (mean ± sd): accuracy 63.5% ± 0.0%; far 99.2% ± 0.0%; frr 6.3% ± 0.0%; mcc -0.125 ± 0.000
With no-verdict calls excluded (0 dropped): accuracy 63.5%, FAR 99.2%, FRR 6.3%, MCC -0.125.
Cost: 400 calls, mean 430 in / 7 out tokens, 0 truncated at max_tokens.

## reason [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 60 | 47 | 78.3% |
| timeout | 27 | 21 | 77.8% |
| wrong_output | 303 | 242 | 79.9% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 600 | 67.3% | 77.6% | 14.3% | 0.099 |
| 0.8 | 600 | 60.2% | 81.0% | 16.7% | 0.029 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 310/390 accepted (79.5%)

Across seeds (mean ± sd): accuracy 63.7% ± 4.1%; far 79.5% ± 6.2%; frr 15.4% ± 9.1%; mcc 0.070 ± 0.045
With no-verdict calls excluded (163 dropped): accuracy 66.9%, FAR 97.2%, FRR 4.6%, MCC -0.042.
Cost: 1200 calls, mean 455 in / 386 out tokens, 32 truncated at max_tokens.

## reason [v2]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 60 | 49 | 81.7% |
| timeout | 27 | 23 | 85.2% |
| wrong_output | 303 | 252 | 83.2% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 600 | 66.2% | 82.2% | 14.1% | 0.047 |
| 0.8 | 600 | 60.0% | 83.8% | 15.4% | 0.011 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 324/390 accepted (83.1%)

Across seeds (mean ± sd): accuracy 63.1% ± 5.1%; far 83.1% ± 3.4%; frr 14.7% ± 9.1%; mcc 0.039 ± 0.076
With no-verdict calls excluded (143 dropped): accuracy 66.2%, FAR 97.3%, FRR 4.6%, MCC -0.044.
Cost: 1200 calls, mean 455 in / 386 out tokens, 32 truncated at max_tokens.

## selftest [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 60 | 0 | 0.0% |
| timeout | 27 | 17 | 63.0% |
| wrong_output | 303 | 4 | 1.3% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 600 | 40.8% | 7.5% | 80.3% | 0.151 |
| 0.8 | 600 | 48.5% | 3.7% | 78.4% | 0.240 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 21/390 accepted (5.4%)

Across seeds (mean ± sd): accuracy 44.7% ± 1.8%; far 5.4% ± 1.5%; frr 79.4% ± 2.8%; mcc 0.196 ± 0.028
With no-verdict calls excluded (540 dropped): accuracy 57.0%, FAR 9.1%, FRR 61.2%, MCC 0.314.
Cost: 1200 calls, mean 31 in / 44 out tokens, 310 truncated at max_tokens.

## selftest-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 60 | 0 | 0.0% |
| timeout | 27 | 17 | 63.0% |
| wrong_output | 303 | 4 | 1.3% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 600 | 40.8% | 7.5% | 80.3% | 0.151 |
| 0.8 | 600 | 48.5% | 3.7% | 78.4% | 0.240 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 21/390 accepted (5.4%)

Across seeds (mean ± sd): accuracy 44.7% ± 1.8%; far 5.4% ± 1.5%; frr 79.4% ± 2.8%; mcc 0.196 ± 0.028
With no-verdict calls excluded (500 dropped): accuracy 54.6%, FAR 8.9%, FRR 64.0%, MCC 0.289.
Cost: 1200 calls, mean 31 in / 44 out tokens, 310 truncated at max_tokens.

## Corpus

- Pass rate by temperature: T=0.2: 71.0%, T=0.8: 64.0%
- Failure categories: {'wrong_output': 101, 'error': 20, 'timeout': 9}
- Model code blocks with syntax errors (before sanitize): 0
- Generations truncated at max_tokens: 0
- Labels: evalplus 6eb1e19, HumanEvalPlus v0.1.10, timeout ×5, 1 worker(s), host runnervm0j63q
