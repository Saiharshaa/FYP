# Verifier reliability: `verify-mbpp150-unseen-x7b`

Corpus `mbpp150-unseen-q15b`: 1500 candidates on 150 problems, 920 correct (base rate 61.3%). Generator qwen2.5-coder-1.5b-instruct-q4km; verifier `qwen2.5-coder-7b-instruct-q4km` (**cross-verification**).

Accept = verdict CORRECT. FAR = share of incorrect code accepted; FRR = share of correct code rejected; no verdict counts as reject. 95% CIs: bootstrap over problems (2000 resamples).

Verdict parsers: **v1** is the pre-registered run-time parser (`VERDICT: X`, else a leading bare word); **v2** also accepts a LaTeX `\boxed{CORRECT}` answer. Rows marked v2 appear only where v2 changes a verdict.

| Strategy | n | Accuracy | FAR (false accept) | FRR (false reject) | MCC | No verdict | Out tok | Latency |
|---|---|---|---|---|---|---|---|---|
| diffref-v2 [v1] single call, seeds [0] | 1500 | 84.7% [79.9%, 89.5%] | 12.1% [6.0%, 19.0%] | 17.4% [11.0%, 24.1%] | 0.691 [0.597, 0.787] | 9.3% | 41 | 3.4s |
| direct-swapped [v1] single call, seeds [0] | 1500 | 76.8% [71.7%, 81.7%] | 40.2% [31.7%, 49.3%] | 12.5% [7.8%, 17.3%] | 0.499 [0.399, 0.593] | 0.0% | 7 | 1.3s |
| baseline: always accept | 1500 | 61.3% | 100.0% | 0.0% | 0.000 | – | – | – |
| baseline: always reject | 1500 | 38.7% | 0.0% | 100.0% | 0.000 | – | – | – |

Parser check: 3000 logged calls; re-parsing with v1 reproduces the logged verdict for all but 0; v2 changes diffref-v2: 0, direct-swapped: 0 calls.

## diffref-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 140 | 23 | 16.4% |
| timeout | 1 | 0 | 0.0% |
| wrong_output | 439 | 47 | 10.7% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 750 | 85.7% | 11.1% | 16.2% | 0.711 |
| 0.8 | 750 | 83.6% | 13.0% | 18.6% | 0.671 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 1/7 accepted (14.3%)
- parses=True: 69/573 accepted (12.0%)

Across seeds (mean ± sd): accuracy 84.7% ± 0.0%; far 12.1% ± 0.0%; frr 17.4% ± 0.0%; mcc 0.691 ± 0.000
With no-verdict calls excluded (139 dropped): accuracy 88.5%, FAR 13.6%, FRR 10.2%, MCC 0.758.
Cost: 1500 calls, mean 29 in / 41 out tokens, 10 truncated at max_tokens.

## direct-swapped [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 140 | 60 | 42.9% |
| timeout | 1 | 0 | 0.0% |
| wrong_output | 439 | 173 | 39.4% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 750 | 77.5% | 39.7% | 11.9% | 0.511 |
| 0.8 | 750 | 76.1% | 40.6% | 13.1% | 0.487 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 1/7 accepted (14.3%)
- parses=True: 232/573 accepted (40.5%)

Across seeds (mean ± sd): accuracy 76.8% ± 0.0%; far 40.2% ± 0.0%; frr 12.5% ± 0.0%; mcc 0.499 ± 0.000
With no-verdict calls excluded (0 dropped): accuracy 76.8%, FAR 40.2%, FRR 12.5%, MCC 0.499.
Cost: 1500 calls, mean 241 in / 7 out tokens, 0 truncated at max_tokens.

## Corpus

- Pass rate by temperature: T=0.2: 61.7%, T=0.8: 60.9%
- Failure categories: {'wrong_output': 439, 'error': 140, 'timeout': 1}
- Model code blocks with syntax errors (before sanitize): 7
- Generations truncated at max_tokens: 2
- Labels: evalplus 6eb1e19, HumanEvalPlus v0.2.0, timeout ×5, 1 worker(s), host runnervmdxvd2
