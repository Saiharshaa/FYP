# Hybrid verifiers (exploratory): `verify-pilot-mac-x14b`

Verifier `qwen2.5-coder-14b-instruct-q4km`; seeds [0, 1, 2] (direct-swapped seeds [0]); parser v1. Built from logged verdicts after seeing results: exploratory.

| Hybrid | MCC [95% CI] | FAR | FRR | Gain captured |
|---|---|---|---|---|
| and(diffref-v2, selftest-v2) | 0.435 [0.31, 0.56] | 1.0% | 56.5% | 0.33 [0.14, 0.54] |
| diffref-v2, fallback to direct-swapped | 0.726 [0.55, 0.88] | 18.5% | 8.9% | 0.75 [0.56, 0.94] |
| vote(direct-swapped, selftest-v2, diffref-v2) | 0.675 [0.49, 0.85] | 10.3% | 18.6% | 0.64 [0.41, 0.85] |
