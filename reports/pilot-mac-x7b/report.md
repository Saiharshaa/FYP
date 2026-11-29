# Verifier reliability: `verify-pilot-mac-x7b`

Corpus `pilot-mac-q15b`: 400 candidates on 40 problems, 270 correct (base rate 67.5%). Generator qwen2.5-coder-1.5b-instruct-q4km; verifier `qwen2.5-coder-7b-instruct-q4km` (**cross-verification**).

Accept = verdict CORRECT. FAR = share of incorrect code accepted; FRR = share of correct code rejected; no verdict counts as reject. 95% CIs: bootstrap over problems (2000 resamples).

Verdict parsers: **v1** is the pre-registered run-time parser (`VERDICT: X`, else a leading bare word); **v2** also accepts a LaTeX `\boxed{CORRECT}` answer. Rows marked v2 appear only where v2 changes a verdict.

| Strategy | n | Accuracy | FAR (false accept) | FRR (false reject) | MCC | No verdict | Out tok | Latency |
|---|---|---|---|---|---|---|---|---|
| direct [v1] single call, seeds [0] | 400 | 72.5% [60.8%, 83.0%] | 83.8% [68.5%, 95.2%] | 0.4% [0.0%, 1.2%] | 0.324 [0.148, 0.480] | 0.0% | 7 | 1.8s |
| direct-swapped [v1] single call, seeds [0] | 400 | 76.8% [66.2%, 86.2%] | 64.6% [45.4%, 81.2%] | 3.3% [0.6%, 7.7%] | 0.436 [0.229, 0.612] | 0.0% | 7 | 1.8s |
| reason [v1] single call, seeds [0] | 400 | 69.5% [58.2%, 79.8%] | 83.1% [67.3%, 93.5%] | 5.2% [1.2%, 10.5%] | 0.192 [-0.007, 0.398] | 1.0% | 360 | 21.9s |
| baseline: always accept | 400 | 67.5% | 100.0% | 0.0% | 0.000 | – | – | – |
| baseline: always reject | 400 | 32.5% | 0.0% | 100.0% | 0.000 | – | – | – |

Parser check: 1200 logged calls; re-parsing with v1 reproduces the logged verdict for all but 0; v2 changes direct: 0, direct-swapped: 0, reason: 0 calls.

## direct [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 20 | 18 | 90.0% |
| timeout | 9 | 8 | 88.9% |
| wrong_output | 101 | 83 | 82.2% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 200 | 75.0% | 84.5% | 0.7% | 0.308 |
| 0.8 | 200 | 70.0% | 83.3% | 0.0% | 0.337 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 109/130 accepted (83.8%)

Across seeds (mean ± sd): accuracy 72.5% ± 0.0%; far 83.8% ± 0.0%; frr 0.4% ± 0.0%; mcc 0.324 ± 0.000
With no-verdict calls excluded (0 dropped): accuracy 72.5%, FAR 83.8%, FRR 0.4%, MCC 0.324.
Cost: 400 calls, mean 430 in / 7 out tokens, 0 truncated at max_tokens.

## direct-swapped [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 20 | 8 | 40.0% |
| timeout | 9 | 8 | 88.9% |
| wrong_output | 101 | 68 | 67.3% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 200 | 77.5% | 69.0% | 3.5% | 0.391 |
| 0.8 | 200 | 76.0% | 61.1% | 3.1% | 0.468 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 84/130 accepted (64.6%)

Across seeds (mean ± sd): accuracy 76.8% ± 0.0%; far 64.6% ± 0.0%; frr 3.3% ± 0.0%; mcc 0.436 ± 0.000
With no-verdict calls excluded (0 dropped): accuracy 76.8%, FAR 64.6%, FRR 3.3%, MCC 0.436.
Cost: 400 calls, mean 430 in / 7 out tokens, 0 truncated at max_tokens.

## reason [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 20 | 17 | 85.0% |
| timeout | 9 | 8 | 88.9% |
| wrong_output | 101 | 83 | 82.2% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 200 | 71.5% | 82.8% | 6.3% | 0.169 |
| 0.8 | 200 | 67.5% | 83.3% | 3.9% | 0.220 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 108/130 accepted (83.1%)

Across seeds (mean ± sd): accuracy 69.5% ± 0.0%; far 83.1% ± 0.0%; frr 5.2% ± 0.0%; mcc 0.192 ± 0.000
With no-verdict calls excluded (4 dropped): accuracy 69.7%, FAR 84.4%, FRR 4.5%, MCC 0.191.
Cost: 400 calls, mean 455 in / 360 out tokens, 1 truncated at max_tokens.

## Corpus

- Pass rate by temperature: T=0.2: 71.0%, T=0.8: 64.0%
- Failure categories: {'wrong_output': 101, 'error': 20, 'timeout': 9}
- Model code blocks with syntax errors (before sanitize): 0
- Generations truncated at max_tokens: 0
- Labels: evalplus 6eb1e19, HumanEvalPlus v0.1.10, timeout ×5, 1 worker(s), host runnervm0j63q
