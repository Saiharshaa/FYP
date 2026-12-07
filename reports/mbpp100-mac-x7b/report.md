# Verifier reliability: `verify-mbpp100-mac-x7b`

Corpus `mbpp100-mac-q15b`: 1000 candidates on 100 problems, 575 correct (base rate 57.5%). Generator qwen2.5-coder-1.5b-instruct-q4km; verifier `qwen2.5-coder-7b-instruct-q4km` (**cross-verification**).

Accept = verdict CORRECT. FAR = share of incorrect code accepted; FRR = share of correct code rejected; no verdict counts as reject. 95% CIs: bootstrap over problems (2000 resamples).

Verdict parsers: **v1** is the pre-registered run-time parser (`VERDICT: X`, else a leading bare word); **v2** also accepts a LaTeX `\boxed{CORRECT}` answer. Rows marked v2 appear only where v2 changes a verdict.

| Strategy | n | Accuracy | FAR (false accept) | FRR (false reject) | MCC | No verdict | Out tok | Latency |
|---|---|---|---|---|---|---|---|---|
| diffref-perf [v1] single call, seeds [0, 1, 2] | 3000 | 84.7% [79.6%, 89.7%] | 15.5% [8.1%, 23.6%] | 15.1% [8.8%, 22.1%] | 0.690 [0.586, 0.790] | 9.0% | 44 | 5.0s |
| diffref-perf [v1] majority vote (3 seeds) | 1000 | 87.2% [81.4%, 92.5%] | 15.3% [6.6%, 25.1%] | 11.0% [5.0%, 17.9%] | 0.738 [0.622, 0.844] | – | ×3 | ×3 |
| diffref-v2 [v1] single call, seeds [0, 1, 2] | 3000 | 81.3% [75.6%, 86.7%] | 19.5% [11.4%, 28.7%] | 18.0% [10.8%, 25.7%] | 0.621 [0.506, 0.728] | 10.3% | 44 | 6.0s |
| diffref-v2 [v1] majority vote (3 seeds) | 1000 | 82.4% [76.1%, 88.8%] | 19.8% [10.6%, 29.7%] | 16.0% [8.2%, 24.6%] | 0.641 [0.514, 0.769] | – | ×3 | ×3 |
| direct [v1] single call, seeds [0, 1, 2] | 3000 | 68.8% [62.2%, 75.9%] | 72.9% [64.6%, 80.5%] | 0.3% [0.0%, 0.8%] | 0.412 [0.341, 0.488] | 0.0% | 7 | 1.3s |
| direct [v1] majority vote (3 seeds) | 1000 | 68.7% [62.3%, 75.8%] | 73.2% [64.8%, 80.7%] | 0.3% [0.0%, 0.9%] | 0.409 [0.336, 0.485] | – | ×3 | ×3 |
| direct-swapped [v1] single call, seeds [0, 1, 2] | 3000 | 76.1% [70.2%, 82.3%] | 47.1% [35.8%, 57.6%] | 6.7% [3.1%, 11.1%] | 0.519 [0.413, 0.630] | 0.0% | 7 | 1.3s |
| direct-swapped [v1] majority vote (3 seeds) | 1000 | 76.4% [70.4%, 82.6%] | 47.8% [36.4%, 58.2%] | 5.7% [2.3%, 10.3%] | 0.527 [0.419, 0.642] | – | ×3 | ×3 |
| selftest-v2 [v1] single call, seeds [0, 1, 2] | 3000 | 68.5% [61.5%, 75.3%] | 6.0% [2.4%, 10.6%] | 50.3% [41.0%, 60.5%] | 0.466 [0.359, 0.559] | 3.0% | 21 | 2.1s |
| selftest-v2 [v1] majority vote (3 seeds) | 1000 | 71.9% [64.0%, 79.2%] | 5.6% [1.5%, 11.2%] | 44.7% [33.6%, 57.1%] | 0.517 [0.397, 0.627] | – | ×3 | ×3 |
| baseline: always accept | 1000 | 57.5% | 100.0% | 0.0% | 0.000 | – | – | – |
| baseline: always reject | 1000 | 42.5% | 0.0% | 100.0% | 0.000 | – | – | – |

Parser check: 15000 logged calls; re-parsing with v1 reproduces the logged verdict for all but 0; v2 changes diffref-perf: 0, diffref-v2: 0, direct: 0, direct-swapped: 0, selftest-v2: 0 calls.

## diffref-perf [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 195 | 22 | 11.3% |
| timeout | 54 | 18 | 33.3% |
| wrong_output | 1026 | 158 | 15.4% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 1500 | 84.4% | 15.8% | 15.5% | 0.681 |
| 0.8 | 1500 | 85.1% | 15.3% | 14.6% | 0.699 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/12 accepted (0.0%)
- parses=True: 198/1263 accepted (15.7%)

Across seeds (mean ± sd): accuracy 84.7% ± 1.1%; far 15.5% ± 1.0%; frr 15.1% ± 2.7%; mcc 0.691 ± 0.020
With no-verdict calls excluded (270 dropped): accuracy 85.7%, FAR 18.5%, FRR 11.6%, MCC 0.700.
Cost: 3000 calls, mean 37 in / 44 out tokens, 90 truncated at max_tokens.

## diffref-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 195 | 18 | 9.2% |
| timeout | 54 | 29 | 53.7% |
| wrong_output | 1026 | 202 | 19.7% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 1500 | 81.3% | 20.2% | 17.7% | 0.615 |
| 0.8 | 1500 | 81.4% | 18.9% | 18.4% | 0.626 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/12 accepted (0.0%)
- parses=True: 249/1263 accepted (19.7%)

Across seeds (mean ± sd): accuracy 81.3% ± 1.9%; far 19.5% ± 1.0%; frr 18.0% ± 2.5%; mcc 0.621 ± 0.037
With no-verdict calls excluded (310 dropped): accuracy 85.1%, FAR 22.2%, FRR 9.7%, MCC 0.692.
Cost: 3000 calls, mean 29 in / 44 out tokens, 110 truncated at max_tokens.

## direct [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 195 | 138 | 70.8% |
| timeout | 54 | 51 | 94.4% |
| wrong_output | 1026 | 741 | 72.2% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 1500 | 68.3% | 78.8% | 0.0% | 0.373 |
| 0.8 | 1500 | 69.3% | 67.7% | 0.6% | 0.444 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 9/12 accepted (75.0%)
- parses=True: 921/1263 accepted (72.9%)

Across seeds (mean ± sd): accuracy 68.8% ± 0.2%; far 72.9% ± 0.4%; frr 0.3% ± 0.1%; mcc 0.412 ± 0.003
With no-verdict calls excluded (0 dropped): accuracy 68.8%, FAR 72.9%, FRR 0.3%, MCC 0.412.
Cost: 3000 calls, mean 237 in / 7 out tokens, 0 truncated at max_tokens.

## direct-swapped [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 195 | 113 | 57.9% |
| timeout | 54 | 47 | 87.0% |
| wrong_output | 1026 | 441 | 43.0% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 1500 | 76.9% | 48.8% | 5.9% | 0.519 |
| 0.8 | 1500 | 75.4% | 45.7% | 7.5% | 0.516 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 6/12 accepted (50.0%)
- parses=True: 595/1263 accepted (47.1%)

Across seeds (mean ± sd): accuracy 76.1% ± 0.5%; far 47.1% ± 1.1%; frr 6.7% ± 1.6%; mcc 0.519 ± 0.014
With no-verdict calls excluded (0 dropped): accuracy 76.1%, FAR 47.1%, FRR 6.7%, MCC 0.519.
Cost: 3000 calls, mean 237 in / 7 out tokens, 0 truncated at max_tokens.

## selftest-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 195 | 5 | 2.6% |
| timeout | 54 | 12 | 22.2% |
| wrong_output | 1026 | 60 | 5.8% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 1500 | 66.5% | 6.1% | 52.0% | 0.444 |
| 0.8 | 1500 | 70.6% | 6.0% | 48.4% | 0.490 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 2/12 accepted (16.7%)
- parses=True: 75/1263 accepted (5.9%)

Across seeds (mean ± sd): accuracy 68.5% ± 5.6%; far 6.0% ± 2.8%; frr 50.3% ± 8.1%; mcc 0.466 ± 0.097
With no-verdict calls excluded (90 dropped): accuracy 69.2%, FAR 6.2%, FRR 48.8%, MCC 0.475.
Cost: 3000 calls, mean 23 in / 21 out tokens, 20 truncated at max_tokens.

## Corpus

- Pass rate by temperature: T=0.2: 59.8%, T=0.8: 55.2%
- Failure categories: {'wrong_output': 342, 'error': 65, 'timeout': 18}
- Model code blocks with syntax errors (before sanitize): 4
- Generations truncated at max_tokens: 4
- Labels: evalplus 6eb1e19, HumanEvalPlus v0.2.0, timeout ×5, 1 worker(s), host ip-10-0-141-88
