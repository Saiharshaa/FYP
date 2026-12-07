# Reliability by failure category: verify-pilot-mac-x7b, verify-heldout-mac-x7b

Verifier `qwen2.5-coder-7b-instruct-q4km`; single calls pooled over complete seeds and runs; FAR = share of incorrect candidates accepted; 95% CIs: bootstrap over problems.

| Strategy | MCC | FAR | FRR | FAR: wrong_output | FAR: error | FAR: timeout | FAR: slow | Out tokens / cand. | Latency / cand. |
|---|---|---|---|---|---|---|---|---|---|
| diffref-perf | 0.67 [0.59, 0.74] | 17% | 16% | 18% (288/1557) [12%, 26%] | 3% (8/258) [0%, 8%] | 38% (18/48) [0%, 75%] | – | 45 | 4.4 s |
| diffref-v2 | 0.73 [0.65, 0.80] | 18% | 9% | 20% (312/1557) [13%, 28%] | 3% (7/258) [0%, 7%] | 46% (22/48) [20%, 72%] | – | 40 | 2.6 s |
| direct | 0.40 [0.33, 0.47] | 76% | 0% | 77% (1195/1557) [69%, 84%] | 69% (178/258) [51%, 85%] | 90% (43/48) [63%, 100%] | – | 7 | 2.2 s |
| direct-swapped | 0.51 [0.43, 0.59] | 53% | 5% | 55% (857/1557) [46%, 64%] | 33% (84/258) [16%, 51%] | 83% (40/48) [44%, 96%] | – | 7 | 2.0 s |
| selftest-v2 | 0.42 [0.35, 0.48] | 4% | 57% | 3% (39/1557) [1%, 4%] | 0% (1/258) [0%, 1%] | 69% (33/48) [33%, 85%] | – | 24 | 1.5 s |
