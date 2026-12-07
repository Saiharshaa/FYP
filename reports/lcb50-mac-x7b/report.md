# Verifier reliability: `verify-lcb50-mac-x7b`

Corpus `lcb50-mac-q15b`: 500 candidates on 50 problems, 38 correct (base rate 7.6%). Generator qwen2.5-coder-1.5b-instruct-q4km; verifier `qwen2.5-coder-7b-instruct-q4km` (**cross-verification**).

Accept = verdict CORRECT. FAR = share of incorrect code accepted; FRR = share of correct code rejected; no verdict counts as reject. 95% CIs: bootstrap over problems (2000 resamples).

Verdict parsers: **v1** is the pre-registered run-time parser (`VERDICT: X`, else a leading bare word); **v2** also accepts a LaTeX `\boxed{CORRECT}` answer. Rows marked v2 appear only where v2 changes a verdict.

| Strategy | n | Accuracy | FAR (false accept) | FRR (false reject) | MCC | No verdict | Out tok | Latency |
|---|---|---|---|---|---|---|---|---|
| diffref-v2 [v1] single call, seeds [0, 1, 2] | 1500 | 96.8% [94.9%, 98.5%] | 2.7% [1.2%, 4.5%] | 8.8% [1.1%, 25.6%] | 0.801 [0.586, 0.913] | 8.0% | 59 | 8.3s |
| diffref-v2 [v1] majority vote (3 seeds) | 500 | 99.2% [98.0%, 100.0%] | 0.2% [0.0%, 0.7%] | 7.9% [0.0%, 23.3%] | 0.942 [0.828, 1.000] | – | ×3 | ×3 |
| direct [v1] single call, seeds [0] | 500 | 56.6% [47.8%, 64.8%] | 46.3% [37.3%, 55.5%] | 7.9% [0.0%, 19.2%] | 0.243 [0.128, 0.347] | 0.0% | 8 | 5.2s |
| direct-swapped [v1] single call, seeds [0] | 500 | 86.8% [80.0%, 92.4%] | 11.5% [5.8%, 18.5%] | 34.2% [8.8%, 66.1%] | 0.397 [0.153, 0.626] | 0.0% | 8 | 5.3s |
| selftest-v2 [v1] single call, seeds [0, 1, 2] | 1500 | 92.9% [87.1%, 97.3%] | 0.1% [0.0%, 0.2%] | 93.0% [80.6%, 100.0%] | 0.238 [-0.008, 0.416] | 14.0% | 32 | 3.4s |
| selftest-v2 [v1] majority vote (3 seeds) | 500 | 92.6% [86.6%, 97.2%] | 0.0% [0.0%, 0.0%] | 97.4% [88.9%, 100.0%] | 0.156 [0.000, 0.331] | – | ×3 | ×3 |
| baseline: always accept | 500 | 7.6% | 100.0% | 0.0% | 0.000 | – | – | – |
| baseline: always reject | 500 | 92.4% | 0.0% | 100.0% | 0.000 | – | – | – |

Parser check: 4000 logged calls; re-parsing with v1 reproduces the logged verdict for all but 0; v2 changes diffref-v2: 0, direct: 0, direct-swapped: 0, selftest-v2: 0 calls.

## diffref-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 177 | 1 | 0.6% |
| timeout | 9 | 0 | 0.0% |
| wrong_output | 1200 | 37 | 3.1% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 750 | 97.1% | 3.0% | 1.9% | 0.825 |
| 0.8 | 750 | 96.5% | 2.5% | 15.0% | 0.780 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/24 accepted (0.0%)
- parses=True: 38/1362 accepted (2.8%)

Across seeds (mean ± sd): accuracy 96.8% ± 0.2%; far 2.7% ± 0.1%; frr 8.8% ± 3.0%; mcc 0.801 ± 0.017
With no-verdict calls excluded (120 dropped): accuracy 96.5%, FAR 3.0%, FRR 8.8%, MCC 0.799.
Cost: 1500 calls, mean 65 in / 59 out tokens, 40 truncated at max_tokens.

## direct [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 59 | 21 | 35.6% |
| timeout | 3 | 2 | 66.7% |
| wrong_output | 400 | 191 | 47.8% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 250 | 61.2% | 41.8% | 0.0% | 0.302 |
| 0.8 | 250 | 52.0% | 50.9% | 15.0% | 0.186 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 1/8 accepted (12.5%)
- parses=True: 213/454 accepted (46.9%)

Across seeds (mean ± sd): accuracy 56.6% ± 0.0%; far 46.3% ± 0.0%; frr 7.9% ± 0.0%; mcc 0.243 ± 0.000
With no-verdict calls excluded (0 dropped): accuracy 56.6%, FAR 46.3%, FRR 7.9%, MCC 0.243.
Cost: 500 calls, mean 995 in / 8 out tokens, 0 truncated at max_tokens.

## direct-swapped [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 59 | 5 | 8.5% |
| timeout | 3 | 0 | 0.0% |
| wrong_output | 400 | 48 | 12.0% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 250 | 86.4% | 12.1% | 33.3% | 0.385 |
| 0.8 | 250 | 87.2% | 10.9% | 35.0% | 0.409 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/8 accepted (0.0%)
- parses=True: 53/454 accepted (11.7%)

Across seeds (mean ± sd): accuracy 86.8% ± 0.0%; far 11.5% ± 0.0%; frr 34.2% ± 0.0%; mcc 0.397 ± 0.000
With no-verdict calls excluded (0 dropped): accuracy 86.8%, FAR 11.5%, FRR 34.2%, MCC 0.397.
Cost: 500 calls, mean 995 in / 8 out tokens, 0 truncated at max_tokens.

## selftest-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 177 | 0 | 0.0% |
| timeout | 9 | 0 | 0.0% |
| wrong_output | 1200 | 1 | 0.1% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 750 | 93.3% | 0.0% | 92.6% | 0.263 |
| 0.8 | 750 | 92.4% | 0.1% | 93.3% | 0.217 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/24 accepted (0.0%)
- parses=True: 1/1362 accepted (0.1%)

Across seeds (mean ± sd): accuracy 92.9% ± 0.6%; far 0.1% ± 0.1%; frr 93.0% ± 10.0%; mcc 0.180 ± 0.193
With no-verdict calls excluded (210 dropped): accuracy 94.2%, FAR 0.1%, FRR 90.2%, MCC 0.284.
Cost: 1500 calls, mean 59 in / 32 out tokens, 50 truncated at max_tokens.

## Corpus

- Pass rate by temperature: T=0.2: 7.2%, T=0.8: 8.0%
- Failure categories: {'wrong_output': 400, 'error': 59, 'timeout': 3}
- Model code blocks with syntax errors (before sanitize): 8
- Generations truncated at max_tokens: 8
- Labels: evalplus 6eb1e19, HumanEvalPlus 0fe84c3912ea, timeout ×5, 1 worker(s), host runnervmdxvd2
