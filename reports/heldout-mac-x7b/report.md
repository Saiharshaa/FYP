# Verifier reliability: `verify-heldout-mac-x7b`

Corpus `heldout-mac-q15b`: 1230 candidates on 123 problems, 739 correct (base rate 60.1%). Generator qwen2.5-coder-1.5b-instruct-q4km; verifier `qwen2.5-coder-7b-instruct-q4km` (**cross-verification**).

Accept = verdict CORRECT. FAR = share of incorrect code accepted; FRR = share of correct code rejected; no verdict counts as reject. 95% CIs: bootstrap over problems (2000 resamples).

Verdict parsers: **v1** is the pre-registered run-time parser (`VERDICT: X`, else a leading bare word); **v2** also accepts a LaTeX `\boxed{CORRECT}` answer. Rows marked v2 appear only where v2 changes a verdict.

| Strategy | n | Accuracy | FAR (false accept) | FRR (false reject) | MCC | No verdict | Out tok | Latency |
|---|---|---|---|---|---|---|---|---|
| diffref-perf [v1] single call, seeds [0, 1, 2] | 3690 | 83.7% [78.7%, 88.0%] | 16.9% [10.2%, 24.6%] | 15.9% [10.6%, 22.3%] | 0.665 [0.566, 0.752] | 2.7% | 46 | 4.6s |
| diffref-perf [v1] majority vote (3 seeds) | 1230 | 86.6% [81.2%, 91.5%] | 15.9% [8.4%, 24.3%] | 11.8% [6.0%, 18.8%] | 0.721 [0.612, 0.822] | – | ×3 | ×3 |
| diffref-v2 [v1] single call, seeds [0, 1, 2] | 3690 | 88.0% [83.7%, 92.0%] | 16.0% [9.4%, 23.2%] | 9.3% [5.2%, 14.3%] | 0.750 [0.660, 0.831] | 1.9% | 41 | 2.5s |
| diffref-v2 [v1] majority vote (3 seeds) | 1230 | 90.6% [85.9%, 94.6%] | 14.7% [7.1%, 23.1%] | 6.0% [2.0%, 11.2%] | 0.802 [0.705, 0.887] | – | ×3 | ×3 |
| direct [v1] single call, seeds [0, 1, 2] | 3690 | 70.5% [63.9%, 76.6%] | 73.7% [65.2%, 80.7%] | 0.2% [0.0%, 0.4%] | 0.416 [0.342, 0.495] | 0.0% | 7 | 2.3s |
| direct [v1] majority vote (3 seeds) | 1230 | 70.7% [63.9%, 76.7%] | 73.5% [65.1%, 80.7%] | 0.0% [0.0%, 0.0%] | 0.422 [0.347, 0.501] | – | ×3 | ×3 |
| direct-swapped [v1] single call, seeds [0, 1, 2] | 3690 | 77.2% [71.4%, 82.7%] | 48.9% [39.3%, 57.8%] | 5.4% [2.3%, 9.5%] | 0.526 [0.431, 0.625] | 0.0% | 7 | 2.0s |
| direct-swapped [v1] majority vote (3 seeds) | 1230 | 77.1% [71.1%, 82.8%] | 49.7% [39.6%, 59.0%] | 5.1% [2.0%, 9.1%] | 0.524 [0.427, 0.626] | – | ×3 | ×3 |
| selftest-v2 [v1] single call, seeds [0, 1, 2] | 3690 | 64.1% [58.0%, 69.8%] | 3.3% [1.4%, 5.9%] | 57.6% [49.5%, 65.5%] | 0.432 [0.356, 0.504] | 4.9% | 24 | 1.5s |
| selftest-v2 [v1] majority vote (3 seeds) | 1230 | 63.9% [56.7%, 71.0%] | 3.3% [0.7%, 6.9%] | 57.9% [47.3%, 68.3%] | 0.430 [0.335, 0.521] | – | ×3 | ×3 |
| baseline: always accept | 1230 | 60.1% | 100.0% | 0.0% | 0.000 | – | – | – |
| baseline: always reject | 1230 | 39.9% | 0.0% | 100.0% | 0.000 | – | – | – |

Parser check: 18450 logged calls; re-parsing with v1 reproduces the logged verdict for all but 0; v2 changes diffref-perf: 0, diffref-v2: 0, direct: 0, direct-swapped: 0, selftest-v2: 0 calls.

## diffref-perf [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 198 | 8 | 4.0% |
| timeout | 21 | 12 | 57.1% |
| wrong_output | 1254 | 229 | 18.3% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 1845 | 82.4% | 19.1% | 16.8% | 0.632 |
| 0.8 | 1845 | 85.0% | 15.0% | 15.0% | 0.696 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/24 accepted (0.0%)
- parses=True: 249/1449 accepted (17.2%)

Across seeds (mean ± sd): accuracy 83.7% ± 2.4%; far 16.9% ± 1.0%; frr 15.9% ± 3.9%; mcc 0.666 ± 0.043
With no-verdict calls excluded (100 dropped): accuracy 85.6%, FAR 17.1%, FRR 12.6%, MCC 0.702.
Cost: 3690 calls, mean 45 in / 46 out tokens, 40 truncated at max_tokens.

## diffref-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 198 | 7 | 3.5% |
| timeout | 21 | 6 | 28.6% |
| wrong_output | 1254 | 222 | 17.7% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 1845 | 87.2% | 17.3% | 10.1% | 0.726 |
| 0.8 | 1845 | 88.8% | 14.8% | 8.5% | 0.771 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/24 accepted (0.0%)
- parses=True: 235/1449 accepted (16.2%)

Across seeds (mean ± sd): accuracy 88.0% ± 0.9%; far 16.0% ± 1.9%; frr 9.3% ± 2.7%; mcc 0.750 ± 0.017
With no-verdict calls excluded (70 dropped): accuracy 89.1%, FAR 16.2%, FRR 7.3%, MCC 0.773.
Cost: 3690 calls, mean 37 in / 41 out tokens, 70 truncated at max_tokens.

## direct [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 198 | 122 | 61.6% |
| timeout | 21 | 19 | 90.5% |
| wrong_output | 1254 | 944 | 75.3% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 1845 | 72.0% | 75.0% | 0.2% | 0.411 |
| 0.8 | 1845 | 69.0% | 72.5% | 0.2% | 0.418 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/24 accepted (0.0%)
- parses=True: 1085/1449 accepted (74.9%)

Across seeds (mean ± sd): accuracy 70.5% ± 0.3%; far 73.7% ± 0.2%; frr 0.2% ± 0.3%; mcc 0.416 ± 0.010
With no-verdict calls excluded (0 dropped): accuracy 70.5%, FAR 73.7%, FRR 0.2%, MCC 0.416.
Cost: 3690 calls, mean 435 in / 7 out tokens, 0 truncated at max_tokens.

## direct-swapped [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 198 | 58 | 29.3% |
| timeout | 21 | 16 | 76.2% |
| wrong_output | 1254 | 647 | 51.6% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 1845 | 77.2% | 52.0% | 5.4% | 0.503 |
| 0.8 | 1845 | 77.2% | 46.3% | 5.4% | 0.545 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/24 accepted (0.0%)
- parses=True: 721/1449 accepted (49.8%)

Across seeds (mean ± sd): accuracy 77.2% ± 0.2%; far 48.9% ± 1.3%; frr 5.4% ± 0.5%; mcc 0.526 ± 0.003
With no-verdict calls excluded (0 dropped): accuracy 77.2%, FAR 48.9%, FRR 5.4%, MCC 0.526.
Cost: 3690 calls, mean 435 in / 7 out tokens, 0 truncated at max_tokens.

## selftest-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 198 | 1 | 0.5% |
| timeout | 21 | 12 | 57.1% |
| wrong_output | 1254 | 36 | 2.9% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 1845 | 62.5% | 3.9% | 57.3% | 0.416 |
| 0.8 | 1845 | 65.6% | 2.8% | 57.9% | 0.447 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/24 accepted (0.0%)
- parses=True: 49/1449 accepted (3.4%)

Across seeds (mean ± sd): accuracy 64.1% ± 3.7%; far 3.3% ± 1.2%; frr 57.6% ± 7.0%; mcc 0.433 ± 0.041
With no-verdict calls excluded (180 dropped): accuracy 65.6%, FAR 3.5%, FRR 55.2%, MCC 0.450.
Cost: 3690 calls, mean 31 in / 24 out tokens, 40 truncated at max_tokens.

## Corpus

- Pass rate by temperature: T=0.2: 62.8%, T=0.8: 57.4%
- Failure categories: {'wrong_output': 418, 'error': 66, 'timeout': 7}
- Model code blocks with syntax errors (before sanitize): 8
- Generations truncated at max_tokens: 1
- Labels: evalplus 6eb1e19, HumanEvalPlus v0.1.10, timeout ×5, 1 worker(s), host runnervm0j63q
