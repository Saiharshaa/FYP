# Verifier reliability: `verify-pilot-mac-x7b`

Corpus `pilot-mac-q15b`: 400 candidates on 40 problems, 270 correct (base rate 67.5%). Generator qwen2.5-coder-1.5b-instruct-q4km; verifier `qwen2.5-coder-7b-instruct-q4km` (**cross-verification**).

Accept = verdict CORRECT. FAR = share of incorrect code accepted; FRR = share of correct code rejected; no verdict counts as reject. 95% CIs: bootstrap over problems (2000 resamples).

Verdict parsers: **v1** is the pre-registered run-time parser (`VERDICT: X`, else a leading bare word); **v2** also accepts a LaTeX `\boxed{CORRECT}` answer. Rows marked v2 appear only where v2 changes a verdict.

| Strategy | n | Accuracy | FAR (false accept) | FRR (false reject) | MCC | No verdict | Out tok | Latency |
|---|---|---|---|---|---|---|---|---|
| diffref [v1] single call, seeds [0, 1, 2] | 1200 | 39.5% [27.1%, 52.2%] | 15.4% [1.0%, 31.8%] | 82.2% [68.4%, 93.8%] | 0.030 [-0.224, 0.257] | 77.5% | 47 | 3.1s |
| diffref [v1] majority vote (3 seeds) | 400 | 38.5% [26.0%, 52.0%] | 18.5% [0.8%, 37.2%] | 82.2% [67.9%, 94.2%] | -0.008 [-0.286, 0.250] | – | ×3 | ×3 |
| diffref-nemoir [v1] single call, seeds [0, 1, 2] | 1200 | 83.1% [75.2%, 90.4%] | 21.3% [7.1%, 34.9%] | 14.8% [6.9%, 23.5%] | 0.625 [0.466, 0.784] | 7.5% | 0 | 6.3s |
| diffref-nemoir [v1] majority vote (3 seeds) | 400 | 85.5% [75.8%, 94.2%] | 25.4% [6.4%, 44.3%] | 9.3% [0.4%, 19.9%] | 0.665 [0.454, 0.865] | – | ×3 | ×3 |
| diffref-openclaw [v1] single call, seeds [0, 1, 2] | 1200 | 81.0% [71.9%, 89.1%] | 22.8% [6.7%, 40.2%] | 17.2% [8.3%, 27.4%] | 0.583 [0.401, 0.755] | 12.5% | 44 | 4.9s |
| diffref-openclaw [v1] majority vote (3 seeds) | 400 | 80.0% [68.5%, 89.8%] | 24.6% [5.6%, 43.4%] | 17.8% [6.6%, 31.8%] | 0.560 [0.337, 0.768] | – | ×3 | ×3 |
| diffref-perf [v1] single call, seeds [0, 1, 2] | 1200 | 84.8% [77.9%, 91.3%] | 16.7% [5.3%, 29.4%] | 14.4% [6.8%, 23.5%] | 0.669 [0.523, 0.806] | 3.3% | 43 | 3.7s |
| diffref-perf [v1] majority vote (3 seeds) | 400 | 86.0% [76.5%, 94.5%] | 17.7% [2.4%, 37.3%] | 12.2% [3.0%, 23.4%] | 0.688 [0.488, 0.878] | – | ×3 | ×3 |
| diffref-v2 [v1] single call, seeds [0, 1, 2] | 1200 | 84.6% [76.4%, 91.8%] | 27.2% [10.4%, 43.8%] | 9.8% [3.7%, 17.0%] | 0.643 [0.470, 0.799] | 1.7% | 39 | 3.0s |
| diffref-v2 [v1] majority vote (3 seeds) | 400 | 84.5% [74.8%, 93.2%] | 32.3% [11.4%, 51.7%] | 7.4% [1.0%, 15.3%] | 0.636 [0.431, 0.834] | – | ×3 | ×3 |
| direct [v1] single call, seeds [0, 1, 2] | 1200 | 72.2% [60.2%, 82.8%] | 84.9% [69.3%, 96.2%] | 0.4% [0.0%, 1.2%] | 0.312 [0.126, 0.475] | 0.0% | 7 | 2.2s |
| direct [v1] majority vote (3 seeds) | 400 | 72.0% [60.0%, 82.5%] | 85.4% [69.8%, 96.8%] | 0.4% [0.0%, 1.2%] | 0.306 [0.114, 0.473] | – | ×3 | ×3 |
| direct-swapped [v1] single call, seeds [0, 1, 2] | 1200 | 76.8% [66.2%, 86.2%] | 66.7% [48.2%, 81.7%] | 2.3% [0.3%, 5.6%] | 0.440 [0.267, 0.606] | 0.0% | 7 | 2.1s |
| direct-swapped [v1] majority vote (3 seeds) | 400 | 76.8% [66.0%, 86.2%] | 67.7% [49.2%, 82.1%] | 1.9% [0.0%, 4.6%] | 0.443 [0.282, 0.607] | – | ×3 | ×3 |
| reason [v1] single call, seeds [0, 1, 2] | 1200 | 68.7% [58.2%, 78.2%] | 83.6% [76.3%, 89.7%] | 6.2% [3.2%, 10.0%] | 0.164 [0.050, 0.270] | 1.6% | 375 | 22.5s |
| reason [v1] majority vote (3 seeds) | 400 | 68.5% [56.5%, 79.0%] | 90.8% [83.8%, 95.9%] | 3.0% [0.4%, 7.3%] | 0.135 [-0.015, 0.291] | – | ×3 | ×3 |
| selftest [v1] single call, seeds [0, 1, 2] | 1200 | 54.6% [45.2%, 63.9%] | 4.9% [0.3%, 11.5%] | 64.9% [54.1%, 75.3%] | 0.325 [0.216, 0.428] | 22.5% | 24 | 1.5s |
| selftest [v1] majority vote (3 seeds) | 400 | 56.5% [43.8%, 69.0%] | 5.4% [0.0%, 14.3%] | 61.9% [44.9%, 77.4%] | 0.344 [0.169, 0.491] | – | ×3 | ×3 |
| selftest-v2 [v1] single call, seeds [0, 1, 2] | 1200 | 60.2% [50.0%, 70.6%] | 6.2% [0.3%, 15.1%] | 55.9% [41.6%, 68.8%] | 0.382 [0.242, 0.517] | 5.0% | 24 | 1.5s |
| selftest-v2 [v1] majority vote (3 seeds) | 400 | 58.5% [45.8%, 71.5%] | 5.4% [0.0%, 14.3%] | 58.9% [41.3%, 74.7%] | 0.367 [0.199, 0.521] | – | ×3 | ×3 |
| baseline: always accept | 400 | 67.5% | 100.0% | 0.0% | 0.000 | – | – | – |
| baseline: always reject | 400 | 32.5% | 0.0% | 100.0% | 0.000 | – | – | – |

Parser check: 12000 logged calls; re-parsing with v1 reproduces the logged verdict for all but 0; v2 changes diffref: 0, diffref-nemoir: 0, diffref-openclaw: 0, diffref-perf: 0, diffref-v2: 0, direct: 0, direct-swapped: 0, reason: 0, selftest: 0, selftest-v2: 0 calls.

## diffref [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 60 | 0 | 0.0% |
| timeout | 27 | 10 | 37.0% |
| wrong_output | 303 | 50 | 16.5% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 600 | 37.8% | 17.8% | 80.3% | 0.022 |
| 0.8 | 600 | 41.2% | 13.4% | 84.4% | 0.030 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 60/390 accepted (15.4%)

Across seeds (mean ± sd): accuracy 39.5% ± 2.0%; far 15.4% ± 6.0%; frr 82.2% ± 0.0%; mcc 0.032 ± 0.079
With no-verdict calls excluded (930 dropped): accuracy 74.4%, FAR 51.3%, FRR 5.9%, MCC 0.494.
Cost: 1200 calls, mean 32 in / 47 out tokens, 50 truncated at max_tokens.

## diffref-nemoir [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 60 | 0 | 0.0% |
| timeout | 27 | 14 | 51.9% |
| wrong_output | 303 | 69 | 22.8% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 600 | 81.2% | 26.4% | 15.7% | 0.560 |
| 0.8 | 600 | 85.0% | 17.1% | 13.8% | 0.681 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 83/390 accepted (21.3%)

Across seeds (mean ± sd): accuracy 83.1% ± 8.0%; far 21.3% ± 8.7%; frr 14.8% ± 9.7%; mcc 0.631 ± 0.158
With no-verdict calls excluded (90 dropped): accuracy 86.9%, FAR 23.2%, FRR 8.2%, MCC 0.697.
Cost: 1200 calls, mean 0 in / 0 out tokens, 0 truncated at max_tokens.

## diffref-openclaw [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 60 | 0 | 0.0% |
| timeout | 27 | 16 | 59.3% |
| wrong_output | 303 | 73 | 24.1% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 600 | 80.7% | 27.0% | 16.2% | 0.549 |
| 0.8 | 600 | 81.3% | 19.4% | 18.2% | 0.609 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 89/390 accepted (22.8%)

Across seeds (mean ± sd): accuracy 81.0% ± 2.9%; far 22.8% ± 3.9%; frr 17.2% ± 3.9%; mcc 0.584 ± 0.056
With no-verdict calls excluded (150 dropped): accuracy 86.7%, FAR 27.1%, FRR 7.1%, MCC 0.682.
Cost: 1200 calls, mean 231 in / 44 out tokens, 0 truncated at max_tokens.

## diffref-perf [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 60 | 0 | 0.0% |
| timeout | 27 | 6 | 22.2% |
| wrong_output | 303 | 59 | 19.5% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 600 | 83.7% | 17.2% | 16.0% | 0.634 |
| 0.8 | 600 | 86.0% | 16.2% | 12.8% | 0.701 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 65/390 accepted (16.7%)

Across seeds (mean ± sd): accuracy 84.8% ± 1.2%; far 16.7% ± 0.9%; frr 14.4% ± 1.9%; mcc 0.669 ± 0.021
With no-verdict calls excluded (40 dropped): accuracy 85.3%, FAR 18.0%, FRR 13.2%, MCC 0.671.
Cost: 1200 calls, mean 45 in / 43 out tokens, 30 truncated at max_tokens.

## diffref-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 60 | 0 | 0.0% |
| timeout | 27 | 16 | 59.3% |
| wrong_output | 303 | 90 | 29.7% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 600 | 83.2% | 32.2% | 10.6% | 0.584 |
| 0.8 | 600 | 86.0% | 23.1% | 8.9% | 0.692 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 106/390 accepted (27.2%)

Across seeds (mean ± sd): accuracy 84.6% ± 1.8%; far 27.2% ± 4.7%; frr 9.8% ± 0.6%; mcc 0.643 ± 0.045
With no-verdict calls excluded (20 dropped): accuracy 84.7%, FAR 28.3%, FRR 9.3%, MCC 0.639.
Cost: 1200 calls, mean 37 in / 39 out tokens, 10 truncated at max_tokens.

## direct [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 60 | 56 | 93.3% |
| timeout | 27 | 24 | 88.9% |
| wrong_output | 303 | 251 | 82.8% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 600 | 75.0% | 84.5% | 0.7% | 0.308 |
| 0.8 | 600 | 69.3% | 85.2% | 0.0% | 0.316 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 331/390 accepted (84.9%)

Across seeds (mean ± sd): accuracy 72.2% ± 0.3%; far 84.9% ± 0.9%; frr 0.4% ± 0.0%; mcc 0.312 ± 0.010
With no-verdict calls excluded (0 dropped): accuracy 72.2%, FAR 84.9%, FRR 0.4%, MCC 0.312.
Cost: 1200 calls, mean 430 in / 7 out tokens, 0 truncated at max_tokens.

## direct-swapped [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 60 | 26 | 43.3% |
| timeout | 27 | 24 | 88.9% |
| wrong_output | 303 | 210 | 69.3% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 600 | 76.8% | 74.7% | 2.1% | 0.371 |
| 0.8 | 600 | 76.7% | 60.2% | 2.6% | 0.487 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 260/390 accepted (66.7%)

Across seeds (mean ± sd): accuracy 76.8% ± 0.0%; far 66.7% ± 1.8%; frr 2.3% ± 0.9%; mcc 0.441 ± 0.004
With no-verdict calls excluded (0 dropped): accuracy 76.8%, FAR 66.7%, FRR 2.3%, MCC 0.440.
Cost: 1200 calls, mean 430 in / 7 out tokens, 0 truncated at max_tokens.

## reason [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 60 | 53 | 88.3% |
| timeout | 27 | 20 | 74.1% |
| wrong_output | 303 | 253 | 83.5% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 600 | 70.2% | 85.1% | 7.3% | 0.119 |
| 0.8 | 600 | 67.2% | 82.4% | 4.9% | 0.207 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 326/390 accepted (83.6%)

Across seeds (mean ± sd): accuracy 68.7% ± 2.4%; far 83.6% ± 3.1%; frr 6.2% ± 2.0%; mcc 0.165 ± 0.083
With no-verdict calls excluded (19 dropped): accuracy 69.0%, FAR 85.6%, FRR 5.0%, MCC 0.162.
Cost: 1200 calls, mean 455 in / 375 out tokens, 13 truncated at max_tokens.

## selftest [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 60 | 0 | 0.0% |
| timeout | 27 | 16 | 59.3% |
| wrong_output | 303 | 3 | 1.0% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 600 | 53.3% | 3.4% | 64.3% | 0.332 |
| 0.8 | 600 | 55.8% | 6.0% | 65.6% | 0.318 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 19/390 accepted (4.9%)

Across seeds (mean ± sd): accuracy 54.6% ± 3.6%; far 4.9% ± 0.9%; frr 64.9% ± 5.7%; mcc 0.326 ± 0.034
With no-verdict calls excluded (270 dropped): accuracy 60.2%, FAR 6.4%, FRR 55.3%, MCC 0.380.
Cost: 1200 calls, mean 31 in / 24 out tokens, 0 truncated at max_tokens.

## selftest-v2 [v1]

False-accept rate by failure category (incorrect code only):

| Category | n calls | Accepted | FAR |
|---|---|---|---|
| error | 60 | 0 | 0.0% |
| timeout | 27 | 21 | 77.8% |
| wrong_output | 303 | 3 | 1.0% |

By sampling temperature of the candidate:

| T | n | Accuracy | FAR | FRR | MCC |
|---|---|---|---|---|---|
| 0.2 | 600 | 58.8% | 5.2% | 55.9% | 0.376 |
| 0.8 | 600 | 61.7% | 6.9% | 56.0% | 0.386 |

FAR by whether the model's own code block parsed (sanitize repairs syntax errors):

- parses=True: 24/390 accepted (6.2%)

Across seeds (mean ± sd): accuracy 60.2% ± 7.4%; far 6.2% ± 1.3%; frr 55.9% ± 10.6%; mcc 0.382 ± 0.094
With no-verdict calls excluded (60 dropped): accuracy 62.4%, FAR 6.3%, FRR 53.1%, MCC 0.404.
Cost: 1200 calls, mean 31 in / 24 out tokens, 0 truncated at max_tokens.

## Corpus

- Pass rate by temperature: T=0.2: 71.0%, T=0.8: 64.0%
- Failure categories: {'wrong_output': 101, 'error': 20, 'timeout': 9}
- Model code blocks with syntax errors (before sanitize): 0
- Generations truncated at max_tokens: 0
- Labels: evalplus 6eb1e19, HumanEvalPlus v0.1.10, timeout ×5, 1 worker(s), host runnervm0j63q
