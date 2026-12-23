# Verifier reliability: `verify-heldout-claude-haiku`

Corpus `heldout-mac-q15b`: 1230 candidates on 123 problems, 739 correct (base rate 60.1%). Generator qwen2.5-coder-1.5b-instruct-q4km; verifier `claude-haiku-5-5` (**cross-verification**).

Accept = verdict CORRECT. FAR = share of incorrect code accepted; FRR = share of correct code rejected; no verdict counts as reject. 95% CIs: bootstrap over problems (2000 resamples).

Verdict parsers: **v1** is the pre-registered run-time parser (`VERDICT: X`, else a leading bare word); **v2** also accepts a LaTeX `\boxed{CORRECT}` answer. Rows marked v2 appear only where v2 changes a verdict.

| Strategy | n | Accuracy | FAR (false accept) | FRR (false reject) | MCC | No verdict | Out tok | Latency |
|---|---|---|---|---|---|---|---|---|
| diffref-openclaw-skill [v1] single call, seeds [0, 1, 2] | 3690 | 95.8% [93.0%, 98.2%] | 5.0% [0.9%, 10.2%] | 3.7% [1.1%, 7.3%] | 0.912 [0.852, 0.961] | 0.5% | 133 | 1.5s |
| diffref-openclaw-skill [v1] majority vote (3 seeds) | 1230 | 96.1% [93.1%, 98.6%] | 5.9% [0.8%, 12.2%] | 2.6% [0.3%, 5.8%] | 0.918 [0.857, 0.972] | – | ×3 | ×3 |
| diffref-v2 [v1] single call, seeds [0, 1, 2] | 3690 | 93.6% [90.1%, 96.9%] | 6.1% [1.0%, 12.5%] | 6.6% [2.6%, 11.4%] | 0.868 [0.796, 0.935] | 0.0% | 90 | 0.1s |
| diffref-v2 [v1] majority vote (3 seeds) | 1230 | 93.8% [90.1%, 97.3%] | 5.7% [0.6%, 11.9%] | 6.5% [2.1%, 12.0%] | 0.873 [0.797, 0.943] | – | ×3 | ×3 |
| direct-swapped [v1] single call, seeds [0, 1, 2] | 3690 | 95.1% [92.2%, 97.5%] | 4.6% [0.9%, 9.7%] | 5.1% [2.2%, 8.7%] | 0.899 [0.839, 0.947] | 0.0% | 209 | 0.0s |
| direct-swapped [v1] majority vote (3 seeds) | 1230 | 95.0% [92.0%, 97.5%] | 4.5% [0.6%, 9.6%] | 5.4% [2.2%, 9.2%] | 0.896 [0.833, 0.948] | – | ×3 | ×3 |
| baseline: always accept | 1230 | 60.1% | 100.0% | 0.0% | 0.000 | – | – | – |
| baseline: always reject | 1230 | 39.9% | 0.0% | 100.0% | 0.000 | – | – | – |

Parser check: 11070 logged calls; re-parsing with v1 reproduces the logged verdict for all but 0; v2 changes diffref-openclaw-skill: 0, diffref-v2: 0, direct-swapped: 0 calls.

## diffref-openclaw-skill [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 198 | 3 | 1.5% |
| timeout | 21 | 12 | 57.1% |
| wrong_output | 1254 | 58 | 4.6% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 1845 | 95.7% | 5.5% | 3.5% | 0.908 |
| 0.8 | 1845 | 95.8% | 4.5% | 4.0% | 0.915 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/24 accepted (0.0%)
- parses=True: 73/1449 accepted (5.0%)

Across seeds (mean ± sd): accuracy 95.8% ± 0.2%; far 5.0% ± 0.8%; frr 3.7% ± 0.2%; mcc 0.912 ± 0.005
With no-verdict calls excluded (20 dropped): accuracy 95.7%, FAR 5.0%, FRR 3.7%, MCC 0.911.
Cost: 3690 calls, mean 1 in / 133 out tokens, 0 truncated at max_tokens.

## diffref-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 198 | 3 | 1.5% |
| timeout | 21 | 18 | 85.7% |
| wrong_output | 1254 | 69 | 5.5% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 1845 | 93.3% | 6.8% | 6.6% | 0.859 |
| 0.8 | 1845 | 93.9% | 5.5% | 6.6% | 0.876 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/24 accepted (0.0%)
- parses=True: 90/1449 accepted (6.2%)

Across seeds (mean ± sd): accuracy 93.6% ± 0.4%; far 6.1% ± 0.9%; frr 6.6% ± 0.5%; mcc 0.868 ± 0.008
With no-verdict calls excluded (0 dropped): accuracy 93.6%, FAR 6.1%, FRR 6.6%, MCC 0.868.
Cost: 3690 calls, mean 50 in / 90 out tokens, 0 truncated at max_tokens.

## direct-swapped [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 198 | 5 | 2.5% |
| timeout | 21 | 18 | 85.7% |
| wrong_output | 1254 | 45 | 3.6% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 1845 | 94.9% | 5.4% | 5.0% | 0.891 |
| 0.8 | 1845 | 95.3% | 3.9% | 5.2% | 0.905 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/24 accepted (0.0%)
- parses=True: 68/1449 accepted (4.7%)

Across seeds (mean ± sd): accuracy 95.1% ± 0.4%; far 4.6% ± 0.2%; frr 5.1% ± 0.5%; mcc 0.899 ± 0.008
With no-verdict calls excluded (0 dropped): accuracy 95.1%, FAR 4.6%, FRR 5.1%, MCC 0.899.
Cost: 3690 calls, mean 570 in / 209 out tokens, 0 truncated at max_tokens.

## Corpus

- Pass rate by temperature: T=0.2: 62.8%, T=0.8: 57.4%
- Failure categories: {'wrong_output': 418, 'error': 66, 'timeout': 7}
- Model code blocks with syntax errors (before sanitize): 8
- Generations truncated at max_tokens: 1
- Labels: evalplus 6eb1e19, HumanEvalPlus v0.1.10, timeout ×5, 1 worker(s), host runnervm0j63q
