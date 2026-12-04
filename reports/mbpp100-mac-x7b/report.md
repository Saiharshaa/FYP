# Verifier reliability: `verify-mbpp100-mac-x7b`

Corpus `mbpp100-mac-q15b`: 1000 candidates on 100 problems, 575 correct (base rate 57.5%). Generator qwen2.5-coder-1.5b-instruct-q4km; verifier `qwen2.5-coder-7b-instruct-q4km` (**cross-verification**).

Accept = verdict CORRECT. FAR = share of incorrect code accepted; FRR = share of correct code rejected; no verdict counts as reject. 95% CIs: bootstrap over problems (2000 resamples).

Verdict parsers: **v1** is the pre-registered run-time parser (`VERDICT: X`, else a leading bare word); **v2** also accepts a LaTeX `\boxed{CORRECT}` answer. Rows marked v2 appear only where v2 changes a verdict.

| Strategy | n | Accuracy | FAR (false accept) | FRR (false reject) | MCC | No verdict | Out tok | Latency |
|---|---|---|---|---|---|---|---|---|
| diffref-v2 [v1] single call, seeds [0, 1, 2] | 3000 | 81.3% [75.6%, 86.7%] | 19.5% [11.4%, 28.7%] | 18.0% [10.8%, 25.7%] | 0.621 [0.506, 0.728] | 10.3% | 44 | 6.0s |
| diffref-v2 [v1] majority vote (3 seeds) | 1000 | 82.4% [76.1%, 88.8%] | 19.8% [10.6%, 29.7%] | 16.0% [8.2%, 24.6%] | 0.641 [0.514, 0.769] | – | ×3 | ×3 |
| direct [v1] single call, seeds [0] | 1000 | 69.0% [62.3%, 76.0%] | 72.5% [63.8%, 80.4%] | 0.3% [0.0%, 0.9%] | 0.415 [0.340, 0.492] | 0.0% | 7 | 1.2s |
| direct-swapped [v1] single call, seeds [0] | 1000 | 75.6% [69.6%, 81.8%] | 45.9% [34.3%, 56.7%] | 8.5% [4.1%, 13.5%] | 0.503 [0.389, 0.618] | 0.0% | 7 | 1.7s |
| selftest-v2 [v1] single call, seeds [0, 1, 2] | 3000 | 68.5% [61.5%, 75.3%] | 6.0% [2.4%, 10.6%] | 50.3% [41.0%, 60.5%] | 0.466 [0.359, 0.559] | 3.0% | 21 | 2.1s |
| selftest-v2 [v1] majority vote (3 seeds) | 1000 | 71.9% [64.0%, 79.2%] | 5.6% [1.5%, 11.2%] | 44.7% [33.6%, 57.1%] | 0.517 [0.397, 0.627] | – | ×3 | ×3 |
| baseline: always accept | 1000 | 57.5% | 100.0% | 0.0% | 0.000 | – | – | – |
| baseline: always reject | 1000 | 42.5% | 0.0% | 100.0% | 0.000 | – | – | – |

Parser check: 8000 logged calls; re-parsing with v1 reproduces the logged verdict for all but 0; v2 changes diffref-v2: 0, direct: 0, direct-swapped: 0, selftest-v2: 0 calls.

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
| error | 65 | 46 | 70.8% |
| timeout | 18 | 17 | 94.4% |
| wrong_output | 342 | 245 | 71.6% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 500 | 69.0% | 77.1% | 0.0% | 0.388 |
| 0.8 | 500 | 69.0% | 68.3% | 0.7% | 0.436 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 3/4 accepted (75.0%)
- parses=True: 305/421 accepted (72.4%)

Across seeds (mean ± sd): accuracy 69.0% ± 0.0%; far 72.5% ± 0.0%; frr 0.3% ± 0.0%; mcc 0.415 ± 0.000
With no-verdict calls excluded (0 dropped): accuracy 69.0%, FAR 72.5%, FRR 0.3%, MCC 0.415.
Cost: 1000 calls, mean 237 in / 7 out tokens, 0 truncated at max_tokens.

## direct-swapped [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 65 | 37 | 56.9% |
| timeout | 18 | 15 | 83.3% |
| wrong_output | 342 | 143 | 41.8% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 500 | 76.8% | 46.3% | 7.7% | 0.513 |
| 0.8 | 500 | 74.4% | 45.5% | 9.4% | 0.491 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 2/4 accepted (50.0%)
- parses=True: 193/421 accepted (45.8%)

Across seeds (mean ± sd): accuracy 75.6% ± 0.0%; far 45.9% ± 0.0%; frr 8.5% ± 0.0%; mcc 0.503 ± 0.000
With no-verdict calls excluded (0 dropped): accuracy 75.6%, FAR 45.9%, FRR 8.5%, MCC 0.503.
Cost: 1000 calls, mean 237 in / 7 out tokens, 0 truncated at max_tokens.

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
