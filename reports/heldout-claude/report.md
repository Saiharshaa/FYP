# Verifier reliability: `verify-heldout-claude`

Corpus `heldout-mac-q15b`: 1230 candidates on 123 problems, 739 correct (base rate 60.1%). Generator qwen2.5-coder-1.5b-instruct-q4km; verifier `claude-opus-5-5` (**cross-verification**).

Accept = verdict CORRECT. FAR = share of incorrect code accepted; FRR = share of correct code rejected; no verdict counts as reject. 95% CIs: bootstrap over problems (2000 resamples).

Verdict parsers: **v1** is the pre-registered run-time parser (`VERDICT: X`, else a leading bare word); **v2** also accepts a LaTeX `\boxed{CORRECT}` answer. Rows marked v2 appear only where v2 changes a verdict.

| Strategy | n | Accuracy | FAR (false accept) | FRR (false reject) | MCC | No verdict | Out tok | Latency |
|---|---|---|---|---|---|---|---|---|
| diffref-v2 [v1] single call, seeds [0, 1, 2] | 3690 | 96.8% [93.8%, 99.1%] | 6.7% [0.9%, 13.2%] | 0.9% [0.0%, 2.4%] | 0.933 [0.876, 0.981] | 0.3% | 52 | 0.1s |
| diffref-v2 [v1] majority vote (3 seeds) | 1230 | 96.8% [93.9%, 99.1%] | 6.5% [0.7%, 13.2%] | 0.9% [0.0%, 2.4%] | 0.934 [0.877, 0.982] | – | ×3 | ×3 |
| direct-swapped [v1] single call, seeds [0, 1, 2] | 3690 | 96.7% [94.0%, 98.9%] | 6.1% [1.0%, 12.2%] | 1.4% [0.1%, 3.2%] | 0.932 [0.879, 0.977] | 0.0% | 51 | 0.0s |
| direct-swapped [v1] majority vote (3 seeds) | 1230 | 96.8% [94.1%, 99.0%] | 6.1% [1.0%, 12.2%] | 1.2% [0.0%, 3.0%] | 0.934 [0.881, 0.980] | – | ×3 | ×3 |
| baseline: always accept | 1230 | 60.1% | 100.0% | 0.0% | 0.000 | – | – | – |
| baseline: always reject | 1230 | 39.9% | 0.0% | 100.0% | 0.000 | – | – | – |

Parser check: 7380 logged calls; re-parsing with v1 reproduces the logged verdict for all but 0; v2 changes diffref-v2: 0, direct-swapped: 0 calls.

## diffref-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 198 | 3 | 1.5% |
| timeout | 21 | 0 | 0.0% |
| wrong_output | 1254 | 95 | 7.6% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 1845 | 96.5% | 7.6% | 1.0% | 0.926 |
| 0.8 | 1845 | 97.0% | 5.9% | 0.8% | 0.939 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/24 accepted (0.0%)
- parses=True: 98/1449 accepted (6.8%)

Across seeds (mean ± sd): accuracy 96.8% ± 0.1%; far 6.7% ± 0.3%; frr 0.9% ± 0.0%; mcc 0.933 ± 0.003
With no-verdict calls excluded (10 dropped): accuracy 96.8%, FAR 6.7%, FRR 0.9%, MCC 0.933.
Cost: 3690 calls, mean 50 in / 52 out tokens, 0 truncated at max_tokens.

## direct-swapped [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 198 | 6 | 3.0% |
| timeout | 21 | 18 | 85.7% |
| wrong_output | 1254 | 66 | 5.3% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 1845 | 96.5% | 7.1% | 1.3% | 0.926 |
| 0.8 | 1845 | 96.9% | 5.2% | 1.5% | 0.937 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/24 accepted (0.0%)
- parses=True: 90/1449 accepted (6.2%)

Across seeds (mean ± sd): accuracy 96.7% ± 0.1%; far 6.1% ± 0.0%; frr 1.4% ± 0.2%; mcc 0.932 ± 0.002
With no-verdict calls excluded (0 dropped): accuracy 96.7%, FAR 6.1%, FRR 1.4%, MCC 0.932.
Cost: 3690 calls, mean 570 in / 51 out tokens, 0 truncated at max_tokens.

## Corpus

- Pass rate by temperature: T=0.2: 62.8%, T=0.8: 57.4%
- Failure categories: {'wrong_output': 418, 'error': 66, 'timeout': 7}
- Model code blocks with syntax errors (before sanitize): 8
- Generations truncated at max_tokens: 1
- Labels: evalplus 6eb1e19, HumanEvalPlus v0.1.10, timeout ×5, 1 worker(s), host runnervm0j63q
