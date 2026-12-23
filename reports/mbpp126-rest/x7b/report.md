# Verifier reliability: `verify-mbpp126-rest-x7b`

Corpus `mbpp126-rest-q15b`: 1260 candidates on 126 problems, 706 correct (base rate 56.0%). Generator qwen2.5-coder-1.5b-instruct-q4km; verifier `qwen2.5-coder-7b-instruct-q4km` (**cross-verification**).

Accept = verdict CORRECT. FAR = share of incorrect code accepted; FRR = share of correct code rejected; no verdict counts as reject. 95% CIs: bootstrap over problems (2000 resamples).

Verdict parsers: **v1** is the pre-registered run-time parser (`VERDICT: X`, else a leading bare word); **v2** also accepts a LaTeX `\boxed{CORRECT}` answer. Rows marked v2 appear only where v2 changes a verdict.

| Strategy | n | Accuracy | FAR (false accept) | FRR (false reject) | MCC | No verdict | Out tok | Latency |
|---|---|---|---|---|---|---|---|---|
| diffref-v2 [v1] single call, seeds [0] | 1260 | 76.3% [70.0%, 81.9%] | 27.3% [18.0%, 36.7%] | 20.8% [13.1%, 29.8%] | 0.520 [0.396, 0.631] | 7.9% | 41 | 2.7s |
| direct-swapped [v1] single call, seeds [0] | 1260 | 73.5% [67.8%, 79.3%] | 49.3% [40.1%, 58.3%] | 8.6% [4.5%, 13.1%] | 0.470 [0.371, 0.572] | 0.0% | 7 | 1.0s |
| baseline: always accept | 1260 | 56.0% | 100.0% | 0.0% | 0.000 | – | – | – |
| baseline: always reject | 1260 | 44.0% | 0.0% | 100.0% | 0.000 | – | – | – |

Parser check: 2520 logged calls; re-parsing with v1 reproduces the logged verdict for all but 0; v2 changes diffref-v2: 0, direct-swapped: 0 calls.

## diffref-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 111 | 40 | 36.0% |
| timeout | 2 | 0 | 0.0% |
| wrong_output | 441 | 111 | 25.2% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 630 | 75.2% | 30.7% | 20.2% | 0.494 |
| 0.8 | 630 | 77.5% | 23.9% | 21.4% | 0.545 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/1 accepted (0.0%)
- parses=True: 151/553 accepted (27.3%)

Across seeds (mean ± sd): accuracy 76.3% ± 0.0%; far 27.3% ± 0.0%; frr 20.8% ± 0.0%; mcc 0.520 ± 0.000
With no-verdict calls excluded (100 dropped): accuracy 78.4%, FAR 30.1%, FRR 15.2%, MCC 0.556.
Cost: 1260 calls, mean 29 in / 41 out tokens, 20 truncated at max_tokens.

## direct-swapped [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 111 | 77 | 69.4% |
| timeout | 2 | 1 | 50.0% |
| wrong_output | 441 | 195 | 44.2% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 630 | 74.3% | 48.9% | 7.9% | 0.485 |
| 0.8 | 630 | 72.7% | 49.6% | 9.4% | 0.455 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/1 accepted (0.0%)
- parses=True: 273/553 accepted (49.4%)

Across seeds (mean ± sd): accuracy 73.5% ± 0.0%; far 49.3% ± 0.0%; frr 8.6% ± 0.0%; mcc 0.470 ± 0.000
With no-verdict calls excluded (0 dropped): accuracy 73.5%, FAR 49.3%, FRR 8.6%, MCC 0.470.
Cost: 1260 calls, mean 237 in / 7 out tokens, 0 truncated at max_tokens.

## Corpus

- Pass rate by temperature: T=0.2: 56.5%, T=0.8: 55.6%
- Failure categories: {'wrong_output': 441, 'error': 111, 'timeout': 2}
- Model code blocks with syntax errors (before sanitize): 1
- Generations truncated at max_tokens: 0
- Labels: evalplus 6eb1e19, HumanEvalPlus v0.2.0, timeout ×5, 1 worker(s), host runnervmdxvd2
