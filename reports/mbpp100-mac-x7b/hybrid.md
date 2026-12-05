# Hybrid verifiers (exploratory): `verify-mbpp100-mac-x7b`

Verifier `qwen2.5-coder-7b-instruct-q4km`; seeds [0, 1, 2] (direct-swapped seeds [0]); parser v1. Built from logged verdicts after seeing results: exploratory.

| Hybrid | MCC [95% CI] | FAR | FRR | Gain captured |
|---|---|---|---|---|
| and(diffref-v2, selftest-v2) | 0.449 [0.35, 0.54] | 3.3% | 56.8% | 0.31 [0.17, 0.46] |
| diffref-v2, fallback to direct-swapped | 0.645 [0.53, 0.75] | 27.3% | 9.9% | 0.56 [0.37, 0.76] |
| vote(direct-swapped, selftest-v2, diffref-v2) | 0.646 [0.54, 0.75] | 19.7% | 15.6% | 0.54 [0.32, 0.75] |
