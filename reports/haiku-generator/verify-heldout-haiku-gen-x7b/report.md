# Verifier reliability: `verify-heldout-haiku-gen-x7b`

Corpus `heldout-haiku-gen`: 1230 candidates on 123 problems, 1147 correct (base rate 93.3%). Generator claude-haiku-5-5; verifier `qwen2.5-coder-7b-instruct-q4km` (**cross-verification**).

Accept = verdict CORRECT. FAR = share of incorrect code accepted; FRR = share of correct code rejected; no verdict counts as reject. 95% CIs: bootstrap over problems (2000 resamples).

Verdict parsers: **v1** is the pre-registered run-time parser (`VERDICT: X`, else a leading bare word); **v2** also accepts a LaTeX `\boxed{CORRECT}` answer. Rows marked v2 appear only where v2 changes a verdict.

| Strategy | n | Accuracy | FAR (false accept) | FRR (false reject) | MCC | No verdict | Out tok | Latency |
|---|---|---|---|---|---|---|---|---|
| diffref-v2 [v1] single call, seeds [0, 1, 2] | 3690 | 81.1% [75.4%, 86.2%] | 47.8% [21.1%, 75.3%] | 16.8% [11.7%, 22.5%] | 0.226 [0.043, 0.388] | 1.9% | 41 | 2.5s |
| diffref-v2 [v1] majority vote (3 seeds) | 1230 | 84.7% [78.3%, 90.4%] | 45.8% [14.3%, 79.8%] | 13.1% [7.4%, 19.7%] | 0.283 [0.042, 0.495] | – | ×3 | ×3 |
| direct-swapped [v1] single call, seeds [0] | 1230 | 85.1% [79.4%, 90.4%] | 74.7% [56.5%, 91.5%] | 10.5% [6.4%, 15.5%] | 0.116 [-0.023, 0.259] | 0.0% | 7 | 1.6s |
| baseline: always accept | 1230 | 93.3% | 100.0% | 0.0% | 0.000 | – | – | – |
| baseline: always reject | 1230 | 6.7% | 0.0% | 100.0% | 0.000 | – | – | – |

Parser check: 4920 logged calls; re-parsing with v1 reproduces the logged verdict for all but 0; v2 changes diffref-v2: 0, direct-swapped: 0 calls.

## diffref-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| timeout | 15 | 0 | 0.0% |
| wrong_output | 234 | 119 | 50.9% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 1.0 | 3690 | 81.1% | 47.8% | 16.8% | 0.226 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 119/249 accepted (47.8%)

Across seeds (mean ± sd): accuracy 81.1% ± 0.5%; far 47.8% ± 4.6%; frr 16.8% ± 0.6%; mcc 0.226 ± 0.025
With no-verdict calls excluded (70 dropped): accuracy 82.4%, FAR 49.8%, FRR 15.3%, MCC 0.228.
Cost: 3690 calls, mean 37 in / 41 out tokens, 70 truncated at max_tokens.

## direct-swapped [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| timeout | 5 | 1 | 20.0% |
| wrong_output | 78 | 61 | 78.2% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 1.0 | 1230 | 85.1% | 74.7% | 10.5% | 0.116 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 62/83 accepted (74.7%)

Across seeds (mean ± sd): accuracy 85.1% ± 0.0%; far 74.7% ± 0.0%; frr 10.5% ± 0.0%; mcc 0.116 ± 0.000
With no-verdict calls excluded (0 dropped): accuracy 85.1%, FAR 74.7%, FRR 10.5%, MCC 0.116.
Cost: 1230 calls, mean 422 in / 7 out tokens, 0 truncated at max_tokens.

## Corpus

- Pass rate by temperature: T=1.0: 93.3%
- Failure categories: {'wrong_output': 78, 'timeout': 5}
- Model code blocks with syntax errors (before sanitize): 0
- Generations truncated at max_tokens: 0
- Labels: evalplus 6eb1e19, HumanEvalPlus v0.1.10, timeout ×5, 1 worker(s), host runnervmdxvd2
