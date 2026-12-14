# Verifier reliability: `verify-lcb50-haiku-gen-xopus`

Corpus `lcb50-haiku-gen`: 500 candidates on 50 problems, 470 correct (base rate 94.0%). Generator claude-haiku-5-5; verifier `claude-opus-5-5` (**cross-verification**).

Accept = verdict CORRECT. FAR = share of incorrect code accepted; FRR = share of correct code rejected; no verdict counts as reject. 95% CIs: bootstrap over problems (2000 resamples).

Verdict parsers: **v1** is the pre-registered run-time parser (`VERDICT: X`, else a leading bare word); **v2** also accepts a LaTeX `\boxed{CORRECT}` answer. Rows marked v2 appear only where v2 changes a verdict.

| Strategy | n | Accuracy | FAR (false accept) | FRR (false reject) | MCC | No verdict | Out tok | Latency |
|---|---|---|---|---|---|---|---|---|
| diffref-v2 [v1] single call, seeds [0, 1, 2] | 1500 | 97.6% [94.3%, 100.0%] | 28.9% [0.0%, 55.8%] | 0.7% [0.0%, 2.2%] | 0.772 [0.544, 1.000] | 0.0% | 71 | 0.1s |
| diffref-v2 [v1] majority vote (3 seeds) | 500 | 97.6% [93.2%, 100.0%] | 40.0% [0.0%, 78.0%] | 0.0% [0.0%, 0.0%] | 0.765 [0.453, 1.000] | – | ×3 | ×3 |
| direct-swapped [v1] single call, seeds [0] | 500 | 97.6% [93.4%, 100.0%] | 36.7% [0.0%, 74.1%] | 0.2% [0.0%, 0.7%] | 0.765 [0.463, 1.000] | 0.0% | 77 | 0.0s |
| baseline: always accept | 500 | 94.0% | 100.0% | 0.0% | 0.000 | – | – | – |
| baseline: always reject | 500 | 6.0% | 0.0% | 100.0% | 0.000 | – | – | – |

Parser check: 2000 logged calls; re-parsing with v1 reproduces the logged verdict for all but 0; v2 changes diffref-v2: 0, direct-swapped: 0 calls.

## diffref-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| timeout | 12 | 6 | 50.0% |
| wrong_output | 78 | 20 | 25.6% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 1.0 | 1500 | 97.6% | 28.9% | 0.7% | 0.772 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 26/90 accepted (28.9%)

Across seeds (mean ± sd): accuracy 97.6% ± 0.0%; far 28.9% ± 19.2%; frr 0.7% ± 1.2%; mcc 0.782 ± 0.030
With no-verdict calls excluded (0 dropped): accuracy 97.6%, FAR 28.9%, FRR 0.7%, MCC 0.772.
Cost: 1500 calls, mean 86 in / 71 out tokens, 0 truncated at max_tokens.

## direct-swapped [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| timeout | 4 | 1 | 25.0% |
| wrong_output | 26 | 10 | 38.5% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 1.0 | 500 | 97.6% | 36.7% | 0.2% | 0.765 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 11/30 accepted (36.7%)

Across seeds (mean ± sd): accuracy 97.6% ± 0.0%; far 36.7% ± 0.0%; frr 0.2% ± 0.0%; mcc 0.765 ± 0.000
With no-verdict calls excluded (0 dropped): accuracy 97.6%, FAR 36.7%, FRR 0.2%, MCC 0.765.
Cost: 500 calls, mean 944 in / 77 out tokens, 0 truncated at max_tokens.

## Corpus

- Pass rate by temperature: T=1.0: 94.0%
- Failure categories: {'wrong_output': 26, 'timeout': 4}
- Model code blocks with syntax errors (before sanitize): 0
- Generations truncated at max_tokens: 0
- Labels: evalplus 6eb1e19, HumanEvalPlus 0fe84c3912ea, timeout ×5, 1 worker(s), host runnervmdxvd2
