# Verifier reliability: `verify-heldout-claude-sonnet`

Corpus `heldout-mac-q15b`: 1230 candidates on 123 problems, 739 correct (base rate 60.1%). Generator qwen2.5-coder-1.5b-instruct-q4km; verifier `claude-sonnet-5-5` (**cross-verification**).

Accept = verdict CORRECT. FAR = share of incorrect code accepted; FRR = share of correct code rejected; no verdict counts as reject. 95% CIs: bootstrap over problems (2000 resamples).

Verdict parsers: **v1** is the pre-registered run-time parser (`VERDICT: X`, else a leading bare word); **v2** also accepts a LaTeX `\boxed{CORRECT}` answer. Rows marked v2 appear only where v2 changes a verdict.

| Strategy | n | Accuracy | FAR (false accept) | FRR (false reject) | MCC | No verdict | Out tok | Latency |
|---|---|---|---|---|---|---|---|---|
| diffref-v2 [v1] single call, seeds [0, 1, 2] | 3690 | 95.8% [92.5%, 98.5%] | 6.8% [1.6%, 13.2%] | 2.5% [0.3%, 5.9%] | 0.912 [0.845, 0.968] | 0.3% | 49 | 0.0s |
| diffref-v2 [v1] majority vote (3 seeds) | 1230 | 96.1% [93.0%, 98.8%] | 6.7% [1.5%, 13.1%] | 2.0% [0.0%, 5.3%] | 0.919 [0.856, 0.974] | – | ×3 | ×3 |
| direct-swapped [v1] single call, seeds [0, 1, 2] | 3690 | 96.4% [93.8%, 98.6%] | 6.7% [1.5%, 12.6%] | 1.5% [0.3%, 3.2%] | 0.925 [0.873, 0.970] | 0.0% | 175 | 0.0s |
| direct-swapped [v1] majority vote (3 seeds) | 1230 | 96.6% [94.0%, 98.8%] | 6.7% [1.6%, 12.7%] | 1.2% [0.0%, 2.9%] | 0.929 [0.878, 0.973] | – | ×3 | ×3 |
| baseline: always accept | 1230 | 60.1% | 100.0% | 0.0% | 0.000 | – | – | – |
| baseline: always reject | 1230 | 39.9% | 0.0% | 100.0% | 0.000 | – | – | – |

Parser check: 7380 logged calls; re-parsing with v1 reproduces the logged verdict for all but 0; v2 changes diffref-v2: 0, direct-swapped: 0 calls.

## diffref-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 198 | 3 | 1.5% |
| timeout | 21 | 18 | 85.7% |
| wrong_output | 1254 | 79 | 6.3% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 1845 | 95.4% | 8.2% | 2.5% | 0.901 |
| 0.8 | 1845 | 96.2% | 5.6% | 2.5% | 0.922 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/24 accepted (0.0%)
- parses=True: 100/1449 accepted (6.9%)

Across seeds (mean ± sd): accuracy 95.8% ± 0.6%; far 6.8% ± 0.8%; frr 2.5% ± 0.8%; mcc 0.912 ± 0.013
With no-verdict calls excluded (10 dropped): accuracy 95.8%, FAR 6.8%, FRR 2.5%, MCC 0.912.
Cost: 3690 calls, mean 50 in / 49 out tokens, 0 truncated at max_tokens.

## direct-swapped [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 198 | 3 | 1.5% |
| timeout | 21 | 18 | 85.7% |
| wrong_output | 1254 | 77 | 6.1% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 1845 | 96.2% | 7.9% | 1.4% | 0.919 |
| 0.8 | 1845 | 96.6% | 5.6% | 1.7% | 0.931 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/24 accepted (0.0%)
- parses=True: 98/1449 accepted (6.8%)

Across seeds (mean ± sd): accuracy 96.4% ± 0.1%; far 6.7% ± 0.1%; frr 1.5% ± 0.2%; mcc 0.925 ± 0.003
With no-verdict calls excluded (0 dropped): accuracy 96.4%, FAR 6.7%, FRR 1.5%, MCC 0.925.
Cost: 3690 calls, mean 570 in / 175 out tokens, 0 truncated at max_tokens.

## Corpus

- Pass rate by temperature: T=0.2: 62.8%, T=0.8: 57.4%
- Failure categories: {'wrong_output': 418, 'error': 66, 'timeout': 7}
- Model code blocks with syntax errors (before sanitize): 8
- Generations truncated at max_tokens: 1
- Labels: evalplus 6eb1e19, HumanEvalPlus v0.1.10, timeout ×5, 1 worker(s), host runnervm0j63q
