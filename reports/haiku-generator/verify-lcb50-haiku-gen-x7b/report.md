# Verifier reliability: `verify-lcb50-haiku-gen-x7b`

Corpus `lcb50-haiku-gen`: 500 candidates on 50 problems, 470 correct (base rate 94.0%). Generator claude-haiku-5-5; verifier `qwen2.5-coder-7b-instruct-q4km` (**cross-verification**).

Accept = verdict CORRECT. FAR = share of incorrect code accepted; FRR = share of correct code rejected; no verdict counts as reject. 95% CIs: bootstrap over problems (2000 resamples).

Verdict parsers: **v1** is the pre-registered run-time parser (`VERDICT: X`, else a leading bare word); **v2** also accepts a LaTeX `\boxed{CORRECT}` answer. Rows marked v2 appear only where v2 changes a verdict.

| Strategy | n | Accuracy | FAR (false accept) | FRR (false reject) | MCC | No verdict | Out tok | Latency |
|---|---|---|---|---|---|---|---|---|
| diffref-v2 [v1] single call, seeds [0, 1, 2] | 1500 | 38.1% [27.6%, 48.7%] | 23.3% [6.3%, 29.9%] | 64.3% [53.0%, 75.6%] | 0.061 [-0.002, 0.116] | 8.0% | 59 | 8.0s |
| diffref-v2 [v1] majority vote (3 seeds) | 500 | 40.0% [27.8%, 52.2%] | 0.0% [0.0%, 0.0%] | 63.8% [50.9%, 76.7%] | 0.181 [0.098, 0.264] | – | ×3 | ×3 |
| direct-swapped [v1] single call, seeds [0] | 500 | 49.4% [38.4%, 60.2%] | 20.0% [2.8%, 45.8%] | 52.6% [40.9%, 64.4%] | 0.131 [0.001, 0.252] | 0.0% | 8 | 2.6s |
| baseline: always accept | 500 | 94.0% | 100.0% | 0.0% | 0.000 | – | – | – |
| baseline: always reject | 500 | 6.0% | 0.0% | 100.0% | 0.000 | – | – | – |

Parser check: 2000 logged calls; re-parsing with v1 reproduces the logged verdict for all but 0; v2 changes diffref-v2: 0, direct-swapped: 0 calls.

## diffref-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| timeout | 12 | 0 | 0.0% |
| wrong_output | 78 | 21 | 26.9% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 1.0 | 1500 | 38.1% | 23.3% | 64.3% | 0.061 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 21/90 accepted (23.3%)

Across seeds (mean ± sd): accuracy 38.1% ± 5.1%; far 23.3% ± 20.8%; frr 64.3% ± 5.3%; mcc 0.062 ± 0.105
With no-verdict calls excluded (120 dropped): accuracy 40.1%, FAR 29.2%, FRR 61.5%, MCC 0.043.
Cost: 1500 calls, mean 65 in / 59 out tokens, 40 truncated at max_tokens.

## direct-swapped [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| timeout | 4 | 0 | 0.0% |
| wrong_output | 26 | 6 | 23.1% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 1.0 | 500 | 49.4% | 20.0% | 52.6% | 0.131 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 6/30 accepted (20.0%)

Across seeds (mean ± sd): accuracy 49.4% ± 0.0%; far 20.0% ± 0.0%; frr 52.6% ± 0.0%; mcc 0.131 ± 0.000
With no-verdict calls excluded (0 dropped): accuracy 49.4%, FAR 20.0%, FRR 52.6%, MCC 0.131.
Cost: 500 calls, mean 723 in / 8 out tokens, 0 truncated at max_tokens.

## Corpus

- Pass rate by temperature: T=1.0: 94.0%
- Failure categories: {'wrong_output': 26, 'timeout': 4}
- Model code blocks with syntax errors (before sanitize): 0
- Generations truncated at max_tokens: 0
- Labels: evalplus 6eb1e19, HumanEvalPlus 0fe84c3912ea, timeout ×5, 1 worker(s), host runnervmdxvd2
