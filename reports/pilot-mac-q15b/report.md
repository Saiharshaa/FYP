# Verifier reliability: `verify-pilot-mac-q15b`

Corpus `pilot-mac-q15b`: 400 candidates on 40 problems, 270 correct (base rate 67.5%). Generator qwen2.5-coder-1.5b-instruct-q4km; verifier `qwen2.5-coder-1.5b-instruct-q4km` (**self-verification**).

Accept = verdict CORRECT. FAR = share of incorrect code accepted; FRR = share of correct code rejected; no verdict counts as reject. 95% CIs: bootstrap over problems (2000 resamples).

Verdict parsers: **v1** is the pre-registered run-time parser (`VERDICT: X`, else a leading bare word); **v2** also accepts a LaTeX `\boxed{CORRECT}` answer. Rows marked v2 appear only where v2 changes a verdict.

| Strategy | n | Accuracy | FAR (false accept) | FRR (false reject) | MCC | No verdict | Out tok | Latency |
|---|---|---|---|---|---|---|---|---|
| direct [v1] single call, seeds [0] | 400 | 67.5% [55.2%, 78.8%] | 100.0% [100.0%, 100.0%] | 0.0% [0.0%, 0.0%] | 0.000 [0.000, 0.000] | 0.0% | 7 | 0.5s |
| direct-swapped [v1] single call, seeds [0] | 400 | 63.5% [52.0%, 74.5%] | 99.2% [97.0%, 100.0%] | 6.3% [0.8%, 14.2%] | -0.125 [-0.196, -0.052] | 0.0% | 7 | 0.6s |
| reason [v1] single call, seeds [0] | 400 | 66.0% [56.0%, 75.8%] | 83.1% [72.9%, 93.0%] | 10.4% [4.3%, 16.9%] | 0.093 [-0.076, 0.267] | 9.2% | 399 | 9.4s |
| reason [v2] single call, seeds [0] | 400 | 66.0% [56.2%, 76.0%] | 84.6% [74.2%, 94.5%] | 9.6% [4.0%, 15.6%] | 0.084 [-0.089, 0.263] | 8.2% | 399 | 9.4s |
| baseline: always accept | 400 | 67.5% | 100.0% | 0.0% | 0.000 | – | – | – |
| baseline: always reject | 400 | 32.5% | 0.0% | 100.0% | 0.000 | – | – | – |

Parser check: 1200 logged calls; re-parsing with v1 reproduces the logged verdict for all but 0; v2 changes direct: 0, direct-swapped: 0, reason: 4 calls.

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
| error | 20 | 17 | 85.0% |
| timeout | 9 | 9 | 100.0% |
| wrong_output | 101 | 82 | 81.2% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 200 | 69.0% | 77.6% | 12.0% | 0.133 |
| 0.8 | 200 | 63.0% | 87.5% | 8.6% | 0.062 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 108/130 accepted (83.1%)

Across seeds (mean ± sd): accuracy 66.0% ± 0.0%; far 83.1% ± 0.0%; frr 10.4% ± 0.0%; mcc 0.093 ± 0.000
With no-verdict calls excluded (37 dropped): accuracy 67.2%, FAR 98.2%, FRR 4.3%, MCC -0.063.
Cost: 400 calls, mean 455 in / 399 out tokens, 8 truncated at max_tokens.

## reason [v2]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 20 | 18 | 90.0% |
| timeout | 9 | 9 | 100.0% |
| wrong_output | 101 | 83 | 82.2% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 200 | 68.5% | 81.0% | 11.3% | 0.102 |
| 0.8 | 200 | 63.5% | 87.5% | 7.8% | 0.077 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 110/130 accepted (84.6%)

Across seeds (mean ± sd): accuracy 66.0% ± 0.0%; far 84.6% ± 0.0%; frr 9.6% ± 0.0%; mcc 0.084 ± 0.000
With no-verdict calls excluded (33 dropped): accuracy 67.0%, FAR 98.2%, FRR 4.3%, MCC -0.063.
Cost: 400 calls, mean 455 in / 399 out tokens, 8 truncated at max_tokens.

## Corpus

- Pass rate by temperature: T=0.2: 71.0%, T=0.8: 64.0%
- Failure categories: {'wrong_output': 101, 'error': 20, 'timeout': 9}
- Model code blocks with syntax errors (before sanitize): 0
- Generations truncated at max_tokens: 0
- Labels: evalplus 6eb1e19, HumanEvalPlus v0.1.10, timeout ×5, 1 worker(s), host runnervm0j63q
