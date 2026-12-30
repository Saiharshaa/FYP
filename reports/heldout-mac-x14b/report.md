# Verifier reliability: `verify-heldout-mac-x14b`

Corpus `heldout-mac-q15b`: 1230 candidates on 123 problems, 739 correct (base rate 60.1%). Generator qwen2.5-coder-1.5b-instruct-q4km; verifier `qwen2.5-coder-14b-instruct-q4km` (**cross-verification**).

Accept = verdict CORRECT. FAR = share of incorrect code accepted; FRR = share of correct code rejected; no verdict counts as reject. 95% CIs: bootstrap over problems (2000 resamples).

Verdict parsers: **v1** is the pre-registered run-time parser (`VERDICT: X`, else a leading bare word); **v2** also accepts a LaTeX `\boxed{CORRECT}` answer. Rows marked v2 appear only where v2 changes a verdict.

| Strategy | n | Accuracy | FAR (false accept) | FRR (false reject) | MCC | No verdict | Out tok | Latency |
|---|---|---|---|---|---|---|---|---|
| diffref-v2 [v1] single call, seeds [0] | 1230 | 87.7% [82.4%, 92.4%] | 15.3% [8.0%, 23.9%] | 10.3% [5.0%, 16.5%] | 0.744 [0.637, 0.837] | 1.6% | 37 | 4.6s |
| direct [v1] single call, seeds [0] | 1230 | 81.8% [76.7%, 86.5%] | 39.9% [30.8%, 49.3%] | 3.8% [1.5%, 6.8%] | 0.626 [0.539, 0.707] | 0.0% | 7 | 3.4s |
| direct-swapped [v1] single call, seeds [0] | 1230 | 84.6% [79.8%, 89.0%] | 13.8% [7.0%, 22.0%] | 16.5% [10.7%, 22.7%] | 0.687 [0.588, 0.773] | 0.0% | 7 | 3.1s |
| baseline: always accept | 1230 | 60.1% | 100.0% | 0.0% | 0.000 | – | – | – |
| baseline: always reject | 1230 | 39.9% | 0.0% | 100.0% | 0.000 | – | – | – |

Parser check: 3690 logged calls; re-parsing with v1 reproduces the logged verdict for all but 0; v2 changes diffref-v2: 0, direct: 0, direct-swapped: 0 calls.

## diffref-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 66 | 5 | 7.6% |
| timeout | 7 | 6 | 85.7% |
| wrong_output | 418 | 64 | 15.3% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 615 | 87.6% | 16.2% | 10.1% | 0.736 |
| 0.8 | 615 | 87.8% | 14.5% | 10.5% | 0.751 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/8 accepted (0.0%)
- parses=True: 75/483 accepted (15.5%)

Across seeds (mean ± sd): accuracy 87.7% ± 0.0%; far 15.3% ± 0.0%; frr 10.3% ± 0.0%; mcc 0.744 ± 0.000
With no-verdict calls excluded (20 dropped): accuracy 88.4%, FAR 15.6%, FRR 8.9%, MCC 0.758.
Cost: 1230 calls, mean 37 in / 37 out tokens, 10 truncated at max_tokens.

## direct [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 66 | 19 | 28.8% |
| timeout | 7 | 7 | 100.0% |
| wrong_output | 418 | 170 | 40.7% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 615 | 82.1% | 41.9% | 3.6% | 0.617 |
| 0.8 | 615 | 81.5% | 38.2% | 4.0% | 0.633 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/8 accepted (0.0%)
- parses=True: 196/483 accepted (40.6%)

Across seeds (mean ± sd): accuracy 81.8% ± 0.0%; far 39.9% ± 0.0%; frr 3.8% ± 0.0%; mcc 0.626 ± 0.000
With no-verdict calls excluded (0 dropped): accuracy 81.8%, FAR 39.9%, FRR 3.8%, MCC 0.626.
Cost: 1230 calls, mean 435 in / 7 out tokens, 0 truncated at max_tokens.

## direct-swapped [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 66 | 5 | 7.6% |
| timeout | 7 | 1 | 14.3% |
| wrong_output | 418 | 62 | 14.8% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 615 | 84.7% | 13.5% | 16.3% | 0.686 |
| 0.8 | 615 | 84.4% | 14.1% | 16.7% | 0.686 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/8 accepted (0.0%)
- parses=True: 68/483 accepted (14.1%)

Across seeds (mean ± sd): accuracy 84.6% ± 0.0%; far 13.8% ± 0.0%; frr 16.5% ± 0.0%; mcc 0.687 ± 0.000
With no-verdict calls excluded (0 dropped): accuracy 84.6%, FAR 13.8%, FRR 16.5%, MCC 0.687.
Cost: 1230 calls, mean 435 in / 7 out tokens, 0 truncated at max_tokens.

## Corpus

- Pass rate by temperature: T=0.2: 62.8%, T=0.8: 57.4%
- Failure categories: {'wrong_output': 418, 'error': 66, 'timeout': 7}
- Model code blocks with syntax errors (before sanitize): 8
- Generations truncated at max_tokens: 1
- Labels: evalplus 6eb1e19, HumanEvalPlus v0.1.10, timeout ×5, 1 worker(s), host runnervm0j63q
