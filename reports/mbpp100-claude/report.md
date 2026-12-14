# Verifier reliability: `verify-mbpp100-claude`

Corpus `mbpp100-mac-q15b`: 1000 candidates on 100 problems, 575 correct (base rate 57.5%). Generator qwen2.5-coder-1.5b-instruct-q4km; verifier `claude-opus-5-5` (**cross-verification**).

Accept = verdict CORRECT. FAR = share of incorrect code accepted; FRR = share of correct code rejected; no verdict counts as reject. 95% CIs: bootstrap over problems (2000 resamples).

Verdict parsers: **v1** is the pre-registered run-time parser (`VERDICT: X`, else a leading bare word); **v2** also accepts a LaTeX `\boxed{CORRECT}` answer. Rows marked v2 appear only where v2 changes a verdict.

| Strategy | n | Accuracy | FAR (false accept) | FRR (false reject) | MCC | No verdict | Out tok | Latency |
|---|---|---|---|---|---|---|---|---|
| diffref-v2 [v1] single call, seeds [0, 1, 2] | 3000 | 91.2% [86.6%, 95.4%] | 14.4% [5.8%, 23.8%] | 4.8% [1.4%, 8.9%] | 0.819 [0.728, 0.904] | 0.3% | 51 | 0.3s |
| diffref-v2 [v1] majority vote (3 seeds) | 1000 | 91.2% [86.1%, 95.7%] | 13.4% [4.9%, 22.9%] | 5.4% [1.1%, 11.2%] | 0.820 [0.718, 0.910] | – | ×3 | ×3 |
| direct-swapped [v1] single call, seeds [0, 1, 2] | 3000 | 90.1% [84.9%, 94.7%] | 15.4% [7.2%, 24.6%] | 5.9% [1.1%, 12.1%] | 0.797 [0.692, 0.892] | 0.0% | 69 | 0.0s |
| direct-swapped [v1] majority vote (3 seeds) | 1000 | 90.0% [84.7%, 94.7%] | 15.3% [7.0%, 24.7%] | 6.1% [1.1%, 12.6%] | 0.795 [0.685, 0.891] | – | ×3 | ×3 |
| baseline: always accept | 1000 | 57.5% | 100.0% | 0.0% | 0.000 | – | – | – |
| baseline: always reject | 1000 | 42.5% | 0.0% | 100.0% | 0.000 | – | – | – |

Parser check: 6000 logged calls; re-parsing with v1 reproduces the logged verdict for all but 0; v2 changes diffref-v2: 0, direct-swapped: 0 calls.

## diffref-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 195 | 27 | 13.8% |
| timeout | 54 | 28 | 51.9% |
| wrong_output | 1026 | 128 | 12.5% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 1500 | 91.4% | 15.8% | 3.8% | 0.821 |
| 0.8 | 1500 | 90.9% | 13.1% | 5.8% | 0.817 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/12 accepted (0.0%)
- parses=True: 183/1263 accepted (14.5%)

Across seeds (mean ± sd): accuracy 91.2% ± 1.2%; far 14.4% ± 1.6%; frr 4.8% ± 1.1%; mcc 0.819 ± 0.024
With no-verdict calls excluded (10 dropped): accuracy 91.1%, FAR 14.5%, FRR 4.8%, MCC 0.818.
Cost: 3000 calls, mean 38 in / 51 out tokens, 0 truncated at max_tokens.

## direct-swapped [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 195 | 18 | 9.2% |
| timeout | 54 | 48 | 88.9% |
| wrong_output | 1026 | 130 | 12.7% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 1500 | 90.0% | 17.1% | 5.2% | 0.791 |
| 0.8 | 1500 | 90.2% | 13.8% | 6.5% | 0.802 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 1/12 accepted (8.3%)
- parses=True: 195/1263 accepted (15.4%)

Across seeds (mean ± sd): accuracy 90.1% ± 0.3%; far 15.4% ± 0.5%; frr 5.9% ± 0.3%; mcc 0.797 ± 0.006
With no-verdict calls excluded (0 dropped): accuracy 90.1%, FAR 15.4%, FRR 5.9%, MCC 0.797.
Cost: 3000 calls, mean 304 in / 69 out tokens, 0 truncated at max_tokens.

## Corpus

- Pass rate by temperature: T=0.2: 59.8%, T=0.8: 55.2%
- Failure categories: {'wrong_output': 342, 'error': 65, 'timeout': 18}
- Model code blocks with syntax errors (before sanitize): 4
- Generations truncated at max_tokens: 4
- Labels: evalplus 6eb1e19, HumanEvalPlus v0.2.0, timeout ×5, 1 worker(s), host ip-10-0-141-88
