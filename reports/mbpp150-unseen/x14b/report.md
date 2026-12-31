# Verifier reliability: `verify-mbpp150-unseen-x14b`

Corpus `mbpp150-unseen-q15b`: 1500 candidates on 150 problems, 920 correct (base rate 61.3%). Generator qwen2.5-coder-1.5b-instruct-q4km; verifier `qwen2.5-coder-14b-instruct-q4km` (**cross-verification**).

Accept = verdict CORRECT. FAR = share of incorrect code accepted; FRR = share of correct code rejected; no verdict counts as reject. 95% CIs: bootstrap over problems (2000 resamples).

Verdict parsers: **v1** is the pre-registered run-time parser (`VERDICT: X`, else a leading bare word); **v2** also accepts a LaTeX `\boxed{CORRECT}` answer. Rows marked v2 appear only where v2 changes a verdict.

| Strategy | n | Accuracy | FAR (false accept) | FRR (false reject) | MCC | No verdict | Out tok | Latency |
|---|---|---|---|---|---|---|---|---|
| diffref-v2 [v1] single call, seeds [0] | 1500 | 84.1% [78.9%, 88.9%] | 14.7% [7.9%, 21.8%] | 16.7% [10.2%, 23.9%] | 0.674 [0.571, 0.770] | 4.7% | 40 | 6.6s |
| direct-swapped [v1] single call, seeds [0] | 1500 | 81.5% [76.9%, 85.9%] | 24.0% [16.3%, 31.7%] | 15.0% [9.7%, 20.7%] | 0.611 [0.516, 0.702] | 0.0% | 7 | 2.4s |
| baseline: always accept | 1500 | 61.3% | 100.0% | 0.0% | 0.000 | – | – | – |
| baseline: always reject | 1500 | 38.7% | 0.0% | 100.0% | 0.000 | – | – | – |

Parser check: 3000 logged calls; re-parsing with v1 reproduces the logged verdict for all but 0; v2 changes diffref-v2: 0, direct-swapped: 0 calls.

## diffref-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 140 | 33 | 23.6% |
| timeout | 1 | 0 | 0.0% |
| wrong_output | 439 | 52 | 11.8% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 750 | 84.0% | 14.6% | 16.8% | 0.673 |
| 0.8 | 750 | 84.1% | 14.7% | 16.6% | 0.676 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 1/7 accepted (14.3%)
- parses=True: 84/573 accepted (14.7%)

Across seeds (mean ± sd): accuracy 84.1% ± 0.0%; far 14.7% ± 0.0%; frr 16.7% ± 0.0%; mcc 0.674 ± 0.000
With no-verdict calls excluded (70 dropped): accuracy 87.0%, FAR 15.1%, FRR 11.6%, MCC 0.729.
Cost: 1500 calls, mean 29 in / 40 out tokens, 0 truncated at max_tokens.

## direct-swapped [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 140 | 46 | 32.9% |
| timeout | 1 | 0 | 0.0% |
| wrong_output | 439 | 93 | 21.2% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 750 | 81.7% | 23.3% | 15.1% | 0.614 |
| 0.8 | 750 | 81.3% | 24.6% | 14.9% | 0.607 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 1/7 accepted (14.3%)
- parses=True: 138/573 accepted (24.1%)

Across seeds (mean ± sd): accuracy 81.5% ± 0.0%; far 24.0% ± 0.0%; frr 15.0% ± 0.0%; mcc 0.611 ± 0.000
With no-verdict calls excluded (0 dropped): accuracy 81.5%, FAR 24.0%, FRR 15.0%, MCC 0.611.
Cost: 1500 calls, mean 241 in / 7 out tokens, 0 truncated at max_tokens.

## Corpus

- Pass rate by temperature: T=0.2: 61.7%, T=0.8: 60.9%
- Failure categories: {'wrong_output': 439, 'error': 140, 'timeout': 1}
- Model code blocks with syntax errors (before sanitize): 7
- Generations truncated at max_tokens: 2
- Labels: evalplus 6eb1e19, HumanEvalPlus v0.2.0, timeout ×5, 1 worker(s), host runnervmdxvd2
