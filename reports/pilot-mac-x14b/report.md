# Verifier reliability: `verify-pilot-mac-x14b`

Corpus `pilot-mac-q15b`: 400 candidates on 40 problems, 270 correct (base rate 67.5%). Generator qwen2.5-coder-1.5b-instruct-q4km; verifier `qwen2.5-coder-14b-instruct-q4km` (**cross-verification**).

Accept = verdict CORRECT. FAR = share of incorrect code accepted; FRR = share of correct code rejected; no verdict counts as reject. 95% CIs: bootstrap over problems (2000 resamples).

Verdict parsers: **v1** is the pre-registered run-time parser (`VERDICT: X`, else a leading bare word); **v2** also accepts a LaTeX `\boxed{CORRECT}` answer. Rows marked v2 appear only where v2 changes a verdict.

| Strategy | n | Accuracy | FAR (false accept) | FRR (false reject) | MCC | No verdict | Out tok | Latency |
|---|---|---|---|---|---|---|---|---|
| diffref-v2 [v1] single call, seeds [0, 1, 2] | 1200 | 88.1% [80.2%, 94.8%] | 18.2% [5.7%, 33.1%] | 8.9% [1.4%, 17.4%] | 0.729 [0.555, 0.881] | 0.8% | 34 | 4.8s |
| diffref-v2 [v1] majority vote (3 seeds) | 400 | 90.8% [83.0%, 97.2%] | 13.1% [0.9%, 29.3%] | 7.4% [0.0%, 15.6%] | 0.791 [0.618, 0.939] | – | ×3 | ×3 |
| direct [v1] single call, seeds [0] | 400 | 72.2% [60.2%, 82.5%] | 65.4% [47.5%, 79.1%] | 9.6% [1.3%, 20.3%] | 0.306 [0.112, 0.511] | 0.0% | 7 | 2.9s |
| direct-swapped [v1] single call, seeds [0] | 400 | 79.8% [70.2%, 88.8%] | 25.4% [9.9%, 42.3%] | 17.8% [7.1%, 30.9%] | 0.554 [0.356, 0.738] | 0.0% | 7 | 3.3s |
| selftest-v2 [v1] single call, seeds [0, 1, 2] | 1200 | 63.4% [52.2%, 74.3%] | 1.0% [0.0%, 3.8%] | 53.7% [39.4%, 68.1%] | 0.456 [0.335, 0.583] | 1.7% | 36 | 4.5s |
| selftest-v2 [v1] majority vote (3 seeds) | 400 | 66.5% [54.0%, 78.8%] | 1.5% [0.0%, 5.6%] | 48.9% [31.9%, 66.1%] | 0.487 [0.344, 0.636] | – | ×3 | ×3 |
| baseline: always accept | 400 | 67.5% | 100.0% | 0.0% | 0.000 | – | – | – |
| baseline: always reject | 400 | 32.5% | 0.0% | 100.0% | 0.000 | – | – | – |

Parser check: 3200 logged calls; re-parsing with v1 reproduces the logged verdict for all but 0; v2 changes diffref-v2: 0, direct: 0, direct-swapped: 0, selftest-v2: 0 calls.

## diffref-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 60 | 0 | 0.0% |
| timeout | 27 | 21 | 77.8% |
| wrong_output | 303 | 50 | 16.5% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 600 | 87.5% | 19.5% | 9.6% | 0.700 |
| 0.8 | 600 | 88.7% | 17.1% | 8.1% | 0.753 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 71/390 accepted (18.2%)

Across seeds (mean ± sd): accuracy 88.1% ± 2.4%; far 18.2% ± 7.5%; frr 8.9% ± 2.0%; mcc 0.729 ± 0.058
With no-verdict calls excluded (10 dropped): accuracy 88.0%, FAR 18.7%, FRR 8.9%, MCC 0.724.
Cost: 1200 calls, mean 37 in / 34 out tokens, 10 truncated at max_tokens.

## direct [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 20 | 13 | 65.0% |
| timeout | 9 | 8 | 88.9% |
| wrong_output | 101 | 64 | 63.4% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 200 | 71.0% | 74.1% | 10.6% | 0.194 |
| 0.8 | 200 | 73.5% | 58.3% | 8.6% | 0.393 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 85/130 accepted (65.4%)

Across seeds (mean ± sd): accuracy 72.2% ± 0.0%; far 65.4% ± 0.0%; frr 9.6% ± 0.0%; mcc 0.306 ± 0.000
With no-verdict calls excluded (0 dropped): accuracy 72.2%, FAR 65.4%, FRR 9.6%, MCC 0.306.
Cost: 400 calls, mean 430 in / 7 out tokens, 0 truncated at max_tokens.

## direct-swapped [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 20 | 1 | 5.0% |
| timeout | 9 | 4 | 44.4% |
| wrong_output | 101 | 28 | 27.7% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 200 | 78.5% | 27.6% | 19.0% | 0.510 |
| 0.8 | 200 | 81.0% | 23.6% | 16.4% | 0.593 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 33/130 accepted (25.4%)

Across seeds (mean ± sd): accuracy 79.8% ± 0.0%; far 25.4% ± 0.0%; frr 17.8% ± 0.0%; mcc 0.554 ± 0.000
With no-verdict calls excluded (0 dropped): accuracy 79.8%, FAR 25.4%, FRR 17.8%, MCC 0.554.
Cost: 400 calls, mean 430 in / 7 out tokens, 0 truncated at max_tokens.

## selftest-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 60 | 0 | 0.0% |
| timeout | 27 | 4 | 14.8% |
| wrong_output | 303 | 0 | 0.0% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 600 | 61.3% | 0.0% | 54.5% | 0.442 |
| 0.8 | 600 | 65.5% | 1.9% | 52.9% | 0.471 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 4/390 accepted (1.0%)

Across seeds (mean ± sd): accuracy 63.4% ± 2.7%; far 1.0% ± 0.9%; frr 53.7% ± 4.3%; mcc 0.457 ± 0.026
With no-verdict calls excluded (20 dropped): accuracy 64.2%, FAR 1.0%, FRR 52.8%, MCC 0.464.
Cost: 1200 calls, mean 31 in / 36 out tokens, 20 truncated at max_tokens.

## Corpus

- Pass rate by temperature: T=0.2: 71.0%, T=0.8: 64.0%
- Failure categories: {'wrong_output': 101, 'error': 20, 'timeout': 9}
- Model code blocks with syntax errors (before sanitize): 0
- Generations truncated at max_tokens: 0
- Labels: evalplus 6eb1e19, HumanEvalPlus v0.1.10, timeout ×5, 1 worker(s), host runnervm0j63q
