# Hybrid verifiers (exploratory): `verify-heldout-mac-x7b`

Verifier `qwen2.5-coder-7b-instruct-q4km`; seeds [0, 1, 2] (direct-swapped seeds [0, 1, 2]); parser v1. Built from logged verdicts after seeing results: exploratory.

| Hybrid | MCC [95% CI] | FAR | FRR | Gain captured |
|---|---|---|---|---|
| and(diffref-v2, selftest-v2) | 0.448 [0.38, 0.52] | 0.7% | 59.9% | 0.27 [0.17, 0.39] |
| diffref-v2, fallback to direct-swapped | 0.772 [0.69, 0.85] | 16.5% | 7.2% | 0.69 [0.55, 0.80] |
| vote(direct-swapped, selftest-v2, diffref-v2) | 0.745 [0.66, 0.82] | 15.6% | 9.9% | 0.63 [0.49, 0.77] |
