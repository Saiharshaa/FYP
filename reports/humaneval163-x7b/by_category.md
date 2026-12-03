# Reliability by failure category: verify-pilot-mac-x7b, verify-heldout-mac-x7b

Verifier `qwen2.5-coder-7b-instruct-q4km`; single calls pooled over complete seeds and runs; FAR = share of incorrect candidates accepted; 95% CIs: bootstrap over problems.

| Strategy | MCC | FAR | FRR | FAR: wrong_output | FAR: error | FAR: timeout | FAR: slow | Out tokens / cand. | Latency / cand. |
|---|---|---|---|---|---|---|---|---|---|
| diffref-v2 | 0.73 [0.65, 0.80] | 18% | 9% | 20% (312/1557) [13%, 28%] | 3% (7/258) [0%, 7%] | 46% (22/48) [20%, 72%] | – | 40 | 2.6 s |
| direct | 0.39 [0.32, 0.46] | 76% | 0% | 77% (399/519) [70%, 84%] | 67% (58/86) [50%, 84%] | 94% (15/16) [67%, 100%] | – | 7 | 2.0 s |
| direct-swapped | 0.51 [0.43, 0.60] | 51% | 5% | 53% (277/519) [44%, 63%] | 30% (26/86) [13%, 49%] | 88% (14/16) [60%, 100%] | – | 7 | 1.9 s |
| selftest-v2 | 0.42 [0.35, 0.48] | 4% | 57% | 3% (39/1557) [1%, 4%] | 0% (1/258) [0%, 1%] | 69% (33/48) [33%, 85%] | – | 24 | 1.5 s |
