# Verifier reliability: `verify-heldout-mac-xds`

Corpus `heldout-mac-q15b`: 1230 candidates on 123 problems, 739 correct (base rate 60.1%). Generator qwen2.5-coder-1.5b-instruct-q4km; verifier `deepseek-coder-v2-lite-instruct-q4km` (**cross-verification**).

Accept = verdict CORRECT. FAR = share of incorrect code accepted; FRR = share of correct code rejected; no verdict counts as reject. 95% CIs: bootstrap over problems (2000 resamples).

Verdict parsers: **v1** is the pre-registered run-time parser (`VERDICT: X`, else a leading bare word); **v2** also accepts a LaTeX `\boxed{CORRECT}` answer. Rows marked v2 appear only where v2 changes a verdict.

| Strategy | n | Accuracy | FAR (false accept) | FRR (false reject) | MCC | No verdict | Out tok | Latency |
|---|---|---|---|---|---|---|---|---|
| diffref-v2 [v1] single call, seeds [0, 1, 2] | 3690 | 74.1% [69.3%, 78.8%] | 14.2% [8.0%, 21.3%] | 33.7% [27.2%, 40.6%] | 0.513 [0.420, 0.600] | 23.8% | 90 | 3.0s |
| diffref-v2 [v1] majority vote (3 seeds) | 1230 | 78.0% [71.6%, 84.1%] | 11.8% [4.6%, 20.3%] | 28.8% [19.8%, 38.8%] | 0.582 [0.461, 0.695] | – | ×3 | ×3 |
| diffref-v2-long [v1] single call, seeds [0, 1, 2] | 3690 | 75.7% [71.1%, 80.3%] | 15.5% [9.1%, 22.9%] | 30.2% [24.0%, 36.9%] | 0.532 [0.439, 0.617] | 19.8% | 115 | 4.9s |
| diffref-v2-long [v1] majority vote (3 seeds) | 1230 | 80.7% [74.5%, 86.7%] | 14.9% [6.7%, 23.7%] | 22.3% [14.4%, 31.3%] | 0.616 [0.496, 0.731] | – | ×3 | ×3 |
| direct [v1] single call, seeds [0] | 1230 | 72.0% [65.9%, 78.1%] | 49.1% [39.4%, 58.6%] | 14.1% [8.4%, 20.7%] | 0.399 [0.277, 0.515] | 0.0% | 7 | 1.0s |
| direct-swapped [v1] single call, seeds [0] | 1230 | 60.2% [53.8%, 66.8%] | 4.9% [2.5%, 7.8%] | 62.9% [54.1%, 72.1%] | 0.368 [0.279, 0.449] | 0.0% | 8 | 1.0s |
| selftest-v2 [v1] single call, seeds [0, 1, 2] | 3690 | 53.5% [46.3%, 60.8%] | 1.2% [0.2%, 2.5%] | 76.6% [68.4%, 84.8%] | 0.309 [0.231, 0.383] | 2.2% | 32 | 0.9s |
| selftest-v2 [v1] majority vote (3 seeds) | 1230 | 54.1% [46.2%, 62.2%] | 0.6% [0.0%, 2.0%] | 75.9% [66.3%, 85.0%] | 0.325 [0.238, 0.409] | – | ×3 | ×3 |
| baseline: always accept | 1230 | 60.1% | 100.0% | 0.0% | 0.000 | – | – | – |
| baseline: always reject | 1230 | 39.9% | 0.0% | 100.0% | 0.000 | – | – | – |

Parser check: 13530 logged calls; re-parsing with v1 reproduces the logged verdict for all but 0; v2 changes diffref-v2: 0, diffref-v2-long: 0, direct: 0, direct-swapped: 0, selftest-v2: 0 calls.

## diffref-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 198 | 10 | 5.1% |
| timeout | 21 | 0 | 0.0% |
| wrong_output | 1254 | 199 | 15.9% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 1845 | 72.7% | 15.4% | 34.4% | 0.486 |
| 0.8 | 1845 | 75.5% | 13.1% | 33.0% | 0.537 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/24 accepted (0.0%)
- parses=True: 209/1449 accepted (14.4%)

Across seeds (mean ± sd): accuracy 74.1% ± 2.0%; far 14.2% ± 3.4%; frr 33.7% ± 1.8%; mcc 0.513 ± 0.043
With no-verdict calls excluded (880 dropped): accuracy 84.8%, FAR 18.6%, FRR 12.9%, MCC 0.684.
Cost: 3690 calls, mean 38 in / 90 out tokens, 750 truncated at max_tokens.

## diffref-v2-long [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 198 | 10 | 5.1% |
| timeout | 21 | 0 | 0.0% |
| wrong_output | 1254 | 219 | 17.5% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 1845 | 74.4% | 17.0% | 30.7% | 0.506 |
| 0.8 | 1845 | 76.9% | 14.2% | 29.7% | 0.556 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/24 accepted (0.0%)
- parses=True: 229/1449 accepted (15.8%)

Across seeds (mean ± sd): accuracy 75.7% ± 1.6%; far 15.5% ± 3.4%; frr 30.2% ± 1.0%; mcc 0.532 ± 0.038
With no-verdict calls excluded (730 dropped): accuracy 84.4%, FAR 19.4%, FRR 13.0%, MCC 0.675.
Cost: 3690 calls, mean 38 in / 115 out tokens, 560 truncated at max_tokens.

## direct [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 66 | 32 | 48.5% |
| timeout | 7 | 1 | 14.3% |
| wrong_output | 418 | 208 | 49.8% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 615 | 71.2% | 52.0% | 15.0% | 0.358 |
| 0.8 | 615 | 72.7% | 46.6% | 13.0% | 0.435 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 6/8 accepted (75.0%)
- parses=True: 235/483 accepted (48.7%)

Across seeds (mean ± sd): accuracy 72.0% ± 0.0%; far 49.1% ± 0.0%; frr 14.1% ± 0.0%; mcc 0.399 ± 0.000
With no-verdict calls excluded (0 dropped): accuracy 72.0%, FAR 49.1%, FRR 14.1%, MCC 0.399.
Cost: 1230 calls, mean 461 in / 7 out tokens, 0 truncated at max_tokens.

## direct-swapped [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 66 | 3 | 4.5% |
| timeout | 7 | 0 | 0.0% |
| wrong_output | 418 | 21 | 5.0% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 615 | 57.7% | 2.2% | 66.1% | 0.370 |
| 0.8 | 615 | 62.8% | 7.3% | 59.5% | 0.373 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/8 accepted (0.0%)
- parses=True: 24/483 accepted (5.0%)

Across seeds (mean ± sd): accuracy 60.2% ± 0.0%; far 4.9% ± 0.0%; frr 62.9% ± 0.0%; mcc 0.368 ± 0.000
With no-verdict calls excluded (0 dropped): accuracy 60.2%, FAR 4.9%, FRR 62.9%, MCC 0.368.
Cost: 1230 calls, mean 461 in / 8 out tokens, 0 truncated at max_tokens.

## selftest-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 198 | 1 | 0.5% |
| timeout | 21 | 0 | 0.0% |
| wrong_output | 1254 | 16 | 1.3% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 1845 | 51.8% | 1.2% | 76.1% | 0.304 |
| 0.8 | 1845 | 55.2% | 1.1% | 77.1% | 0.313 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/24 accepted (0.0%)
- parses=True: 17/1449 accepted (1.2%)

Across seeds (mean ± sd): accuracy 53.5% ± 1.4%; far 1.2% ± 0.6%; frr 76.6% ± 2.1%; mcc 0.309 ± 0.025
With no-verdict calls excluded (80 dropped): accuracy 53.5%, FAR 1.2%, FRR 76.2%, MCC 0.311.
Cost: 3690 calls, mean 31 in / 32 out tokens, 70 truncated at max_tokens.

## Corpus

- Pass rate by temperature: T=0.2: 62.8%, T=0.8: 57.4%
- Failure categories: {'wrong_output': 418, 'error': 66, 'timeout': 7}
- Model code blocks with syntax errors (before sanitize): 8
- Generations truncated at max_tokens: 1
- Labels: evalplus 6eb1e19, HumanEvalPlus v0.1.10, timeout ×5, 1 worker(s), host runnervm0j63q
