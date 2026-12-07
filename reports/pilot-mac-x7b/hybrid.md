# Hybrid verifiers (exploratory): `verify-pilot-mac-x7b`

Verifier `qwen2.5-coder-7b-instruct-q4km`; seeds [0, 1, 2] (direct-swapped seeds [0, 1, 2]); parser v1. Built from logged verdicts after seeing results: exploratory.

| Hybrid | MCC [95% CI] | FAR | FRR | Gain captured |
|---|---|---|---|---|
| and(diffref-v2, selftest-v2) | 0.383 [0.25, 0.51] | 4.1% | 58.8% | 0.20 [0.07, 0.35] |
| diffref-v2, fallback to direct-swapped | 0.629 [0.45, 0.80] | 29.5% | 9.4% | 0.59 [0.34, 0.85] |
| vote(direct-swapped, selftest-v2, diffref-v2) | 0.683 [0.54, 0.83] | 23.6% | 9.0% | 0.65 [0.43, 0.87] |
