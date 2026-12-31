# Verifier reliability: `verify-mbpp126-rest-x14b`

Corpus `mbpp126-rest-q15b`: 1260 candidates on 126 problems, 706 correct (base rate 56.0%). Generator qwen2.5-coder-1.5b-instruct-q4km; verifier `qwen2.5-coder-14b-instruct-q4km` (**cross-verification**).

Accept = verdict CORRECT. FAR = share of incorrect code accepted; FRR = share of correct code rejected; no verdict counts as reject. 95% CIs: bootstrap over problems (2000 resamples).

Verdict parsers: **v1** is the pre-registered run-time parser (`VERDICT: X`, else a leading bare word); **v2** also accepts a LaTeX `\boxed{CORRECT}` answer. Rows marked v2 appear only where v2 changes a verdict.

| Strategy | n | Accuracy | FAR (false accept) | FRR (false reject) | MCC | No verdict | Out tok | Latency |
|---|---|---|---|---|---|---|---|---|
| diffref-v2 [v1] single call, seeds [0] | 1260 | 79.2% [73.2%, 85.0%] | 23.8% [15.3%, 32.8%] | 18.4% [11.3%, 26.1%] | 0.578 [0.458, 0.695] | 1.6% | 36 | 5.4s |
| direct-swapped [v1] single call, seeds [0] | 1260 | 72.6% [67.1%, 78.4%] | 39.2% [29.4%, 48.9%] | 18.1% [12.3%, 24.7%] | 0.439 [0.332, 0.549] | 0.0% | 7 | 2.3s |
| baseline: always accept | 1260 | 56.0% | 100.0% | 0.0% | 0.000 | – | – | – |
| baseline: always reject | 1260 | 44.0% | 0.0% | 100.0% | 0.000 | – | – | – |

Parser check: 2520 logged calls; re-parsing with v1 reproduces the logged verdict for all but 0; v2 changes diffref-v2: 0, direct-swapped: 0 calls.

## diffref-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 111 | 42 | 37.8% |
| timeout | 2 | 0 | 0.0% |
| wrong_output | 441 | 90 | 20.4% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 630 | 79.0% | 24.8% | 18.0% | 0.573 |
| 0.8 | 630 | 79.4% | 22.9% | 18.9% | 0.582 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/1 accepted (0.0%)
- parses=True: 132/553 accepted (23.9%)

Across seeds (mean ± sd): accuracy 79.2% ± 0.0%; far 23.8% ± 0.0%; frr 18.4% ± 0.0%; mcc 0.578 ± 0.000
With no-verdict calls excluded (20 dropped): accuracy 80.2%, FAR 24.0%, FRR 16.5%, MCC 0.597.
Cost: 1260 calls, mean 29 in / 36 out tokens, 0 truncated at max_tokens.

## direct-swapped [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 111 | 67 | 60.4% |
| timeout | 2 | 1 | 50.0% |
| wrong_output | 441 | 149 | 33.8% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 630 | 73.3% | 39.4% | 16.9% | 0.452 |
| 0.8 | 630 | 71.9% | 38.9% | 19.4% | 0.426 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/1 accepted (0.0%)
- parses=True: 217/553 accepted (39.2%)

Across seeds (mean ± sd): accuracy 72.6% ± 0.0%; far 39.2% ± 0.0%; frr 18.1% ± 0.0%; mcc 0.439 ± 0.000
With no-verdict calls excluded (0 dropped): accuracy 72.6%, FAR 39.2%, FRR 18.1%, MCC 0.439.
Cost: 1260 calls, mean 237 in / 7 out tokens, 0 truncated at max_tokens.

## Corpus

- Pass rate by temperature: T=0.2: 56.5%, T=0.8: 55.6%
- Failure categories: {'wrong_output': 441, 'error': 111, 'timeout': 2}
- Model code blocks with syntax errors (before sanitize): 1
- Generations truncated at max_tokens: 0
- Labels: evalplus 6eb1e19, HumanEvalPlus v0.2.0, timeout ×5, 1 worker(s), host runnervmdxvd2
