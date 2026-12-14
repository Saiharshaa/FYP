# Verifier reliability: `verify-lcb50-claude`

Corpus `lcb50-mac-q15b`: 500 candidates on 50 problems, 38 correct (base rate 7.6%). Generator qwen2.5-coder-1.5b-instruct-q4km; verifier `claude-opus-5-5` (**cross-verification**).

Accept = verdict CORRECT. FAR = share of incorrect code accepted; FRR = share of correct code rejected; no verdict counts as reject. 95% CIs: bootstrap over problems (2000 resamples).

Verdict parsers: **v1** is the pre-registered run-time parser (`VERDICT: X`, else a leading bare word); **v2** also accepts a LaTeX `\boxed{CORRECT}` answer. Rows marked v2 appear only where v2 changes a verdict.

| Strategy | n | Accuracy | FAR (false accept) | FRR (false reject) | MCC | No verdict | Out tok | Latency |
|---|---|---|---|---|---|---|---|---|
| diffref-v2 [v1] single call, seeds [0, 1, 2] | 1500 | 99.8% [99.4%, 100.0%] | 0.0% [0.0%, 0.0%] | 2.6% [0.0%, 8.3%] | 0.986 [0.955, 1.000] | 0.0% | 71 | 0.5s |
| diffref-v2 [v1] majority vote (3 seeds) | 500 | 99.8% [99.4%, 100.0%] | 0.0% [0.0%, 0.0%] | 2.6% [0.0%, 8.3%] | 0.986 [0.955, 1.000] | – | ×3 | ×3 |
| direct-swapped [v1] single call, seeds [0, 1, 2] | 1500 | 99.8% [99.4%, 100.0%] | 0.0% [0.0%, 0.0%] | 2.6% [0.0%, 8.3%] | 0.986 [0.955, 1.000] | 0.0% | 34 | 0.0s |
| direct-swapped [v1] majority vote (3 seeds) | 500 | 99.8% [99.4%, 100.0%] | 0.0% [0.0%, 0.0%] | 2.6% [0.0%, 8.3%] | 0.986 [0.955, 1.000] | – | ×3 | ×3 |
| baseline: always accept | 500 | 7.6% | 100.0% | 0.0% | 0.000 | – | – | – |
| baseline: always reject | 500 | 92.4% | 0.0% | 100.0% | 0.000 | – | – | – |

Parser check: 3000 logged calls; re-parsing with v1 reproduces the logged verdict for all but 0; v2 changes diffref-v2: 0, direct-swapped: 0 calls.

## diffref-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 177 | 0 | 0.0% |
| timeout | 9 | 0 | 0.0% |
| wrong_output | 1200 | 0 | 0.0% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 750 | 100.0% | 0.0% | 0.0% | 1.000 |
| 0.8 | 750 | 99.6% | 0.0% | 5.0% | 0.973 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/24 accepted (0.0%)
- parses=True: 0/1362 accepted (0.0%)

Across seeds (mean ± sd): accuracy 99.8% ± 0.0%; far 0.0% ± 0.0%; frr 2.6% ± 0.0%; mcc 0.986 ± 0.000
With no-verdict calls excluded (0 dropped): accuracy 99.8%, FAR 0.0%, FRR 2.6%, MCC 0.986.
Cost: 1500 calls, mean 86 in / 71 out tokens, 0 truncated at max_tokens.

## direct-swapped [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 177 | 0 | 0.0% |
| timeout | 9 | 0 | 0.0% |
| wrong_output | 1200 | 0 | 0.0% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 750 | 100.0% | 0.0% | 0.0% | 1.000 |
| 0.8 | 750 | 99.6% | 0.0% | 5.0% | 0.973 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=False: 0/24 accepted (0.0%)
- parses=True: 0/1362 accepted (0.0%)

Across seeds (mean ± sd): accuracy 99.8% ± 0.0%; far 0.0% ± 0.0%; frr 2.6% ± 0.0%; mcc 0.986 ± 0.000
With no-verdict calls excluded (0 dropped): accuracy 99.8%, FAR 0.0%, FRR 2.6%, MCC 0.986.
Cost: 1500 calls, mean 1301 in / 34 out tokens, 0 truncated at max_tokens.

## Corpus

- Pass rate by temperature: T=0.2: 7.2%, T=0.8: 8.0%
- Failure categories: {'wrong_output': 400, 'error': 59, 'timeout': 3}
- Model code blocks with syntax errors (before sanitize): 8
- Generations truncated at max_tokens: 8
- Labels: evalplus 6eb1e19, HumanEvalPlus 0fe84c3912ea, timeout ×5, 1 worker(s), host runnervmdxvd2
