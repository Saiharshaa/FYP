# Selection experiment (RQ4): `verify-heldout-claude`

Corpus `heldout-mac-q15b`; verifier `claude-opus-5-5`; parser v1.

One candidate is picked per problem. **random**: uniform over all candidates; **verifier**: uniform over accepted candidates (all, if none accepted); **oracle**: a correct one if any exists. Success = expected share of problems solved. **Gain captured** = (verifier − random) / (oracle − random): 0 = no better than random, 1 = oracle. 95% CIs: bootstrap over problems.

Baselines: random **60.1%**, oracle **81.3%**.

| Strategy | runs | Verifier success | Lift over random | Gain captured | No candidate accepted | Mean accepted / problem |
|---|---|---|---|---|---|---|
| diffref-v2 — single call, mean over seeds [0, 1, 2] | 3 | 79.6% [72.5%, 86.4%] | +19.6 pp [+14.6, +24.7] | 0.92 [0.83, 0.99] | 17.6% | 6.1 |
| diffref-v2 — majority vote | 1 | 79.9% [72.7%, 86.6%] | +19.8 pp [+14.8, +25.0] | 0.93 [0.84, 1.00] | 17.1% | 6.1 |
| direct-swapped — single call, mean over seeds [0, 1, 2] | 3 | 79.2% [72.1%, 85.9%] | +19.1 pp [+14.1, +24.3] | 0.90 [0.81, 0.97] | 17.1% | 6.2 |
| direct-swapped — majority vote | 1 | 79.1% [72.0%, 86.0%] | +19.1 pp [+14.0, +24.4] | 0.90 [0.80, 0.98] | 17.1% | 6.2 |
