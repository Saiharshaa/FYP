# Verifier reliability: `verify-heldout-haiku-gen-xopus`

Corpus `heldout-haiku-gen`: 1230 candidates on 123 problems, 1147 correct (base rate 93.3%). Generator claude-haiku-5-5; verifier `claude-opus-5-5` (**cross-verification**).

Accept = verdict CORRECT. FAR = share of incorrect code accepted; FRR = share of correct code rejected; no verdict counts as reject. 95% CIs: bootstrap over problems (2000 resamples).

Verdict parsers: **v1** is the pre-registered run-time parser (`VERDICT: X`, else a leading bare word); **v2** also accepts a LaTeX `\boxed{CORRECT}` answer. Rows marked v2 appear only where v2 changes a verdict.

| Strategy | n | Accuracy | FAR (false accept) | FRR (false reject) | MCC | No verdict | Out tok | Latency |
|---|---|---|---|---|---|---|---|---|
| diffref-v2 [v1] single call, seeds [0, 1, 2] | 3690 | 94.3% [90.4%, 97.8%] | 63.9% [32.0%, 89.0%] | 1.5% [0.1%, 3.7%] | 0.454 [0.149, 0.743] | 1.4% | 52 | 0.0s |
| diffref-v2 [v1] majority vote (3 seeds) | 1230 | 94.6% [90.5%, 98.0%] | 68.7% [36.4%, 94.1%] | 0.9% [0.0%, 2.7%] | 0.453 [0.100, 0.755] | – | ×3 | ×3 |
| direct-swapped [v1] single call, seeds [0] | 1230 | 94.1% [90.2%, 97.6%] | 75.9% [50.0%, 93.2%] | 0.8% [0.0%, 1.9%] | 0.385 [0.120, 0.645] | 0.0% | 60 | 0.0s |
| baseline: always accept | 1230 | 93.3% | 100.0% | 0.0% | 0.000 | – | – | – |
| baseline: always reject | 1230 | 6.7% | 0.0% | 100.0% | 0.000 | – | – | – |

Parser check: 4920 logged calls; re-parsing with v1 reproduces the logged verdict for all but 0; v2 changes diffref-v2: 0, direct-swapped: 0 calls.

## diffref-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| timeout | 15 | 10 | 66.7% |
| wrong_output | 234 | 149 | 63.7% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 1.0 | 3690 | 94.3% | 63.9% | 1.5% | 0.454 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 159/249 accepted (63.9%)

Across seeds (mean ± sd): accuracy 94.3% ± 0.7%; far 63.9% ± 9.4%; frr 1.5% ± 0.2%; mcc 0.451 ± 0.091
With no-verdict calls excluded (50 dropped): accuracy 95.5%, FAR 65.2%, FRR 0.2%, MCC 0.555.
Cost: 3690 calls, mean 50 in / 52 out tokens, 0 truncated at max_tokens.

## direct-swapped [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| timeout | 5 | 5 | 100.0% |
| wrong_output | 78 | 58 | 74.4% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 1.0 | 1230 | 94.1% | 75.9% | 0.8% | 0.385 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 63/83 accepted (75.9%)

Across seeds (mean ± sd): accuracy 94.1% ± 0.0%; far 75.9% ± 0.0%; frr 0.8% ± 0.0%; mcc 0.385 ± 0.000
With no-verdict calls excluded (0 dropped): accuracy 94.1%, FAR 75.9%, FRR 0.8%, MCC 0.385.
Cost: 1230 calls, mean 550 in / 60 out tokens, 0 truncated at max_tokens.

## Corpus

- Pass rate by temperature: T=1.0: 93.3%
- Failure categories: {'wrong_output': 78, 'timeout': 5}
- Model code blocks with syntax errors (before sanitize): 0
- Generations truncated at max_tokens: 0
- Labels: evalplus 6eb1e19, HumanEvalPlus v0.1.10, timeout ×5, 1 worker(s), host runnervmdxvd2
