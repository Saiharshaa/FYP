# Selection experiment (RQ4): `verify-heldout-claude-sonnet`

Corpus `heldout-mac-q15b`; verifier `claude-sonnet-5-5`; parser v1.

One candidate is picked per problem. **random**: uniform over all candidates; **verifier**: uniform over accepted candidates (all, if none accepted); **oracle**: a correct one if any exists. Success = expected share of problems solved. **Gain captured** = (verifier − random) / (oracle − random): 0 = no better than random, 1 = oracle. 95% CIs: bootstrap over problems.

Baselines: random **60.1%**, oracle **81.3%**.

| Strategy | runs | Verifier success | Lift over random | Gain captured | No candidate accepted | Mean accepted / problem |
|---|---|---|---|---|---|---|
| diffref-v2 — single call, mean over seeds [0, 1, 2] | 3 | 79.7% [72.4%, 86.5%] | +19.6 pp [+14.5, +24.9] | 0.92 [0.84, 1.00] | 17.3% | 6.1 |
| diffref-v2 — majority vote | 1 | 79.5% [72.2%, 86.4%] | +19.4 pp [+14.4, +24.8] | 0.92 [0.82, 1.00] | 17.1% | 6.2 |
| direct-swapped — single call, mean over seeds [0, 1, 2] | 3 | 79.1% [72.1%, 86.0%] | +19.0 pp [+14.1, +24.1] | 0.90 [0.81, 0.97] | 16.5% | 6.2 |
| direct-swapped — majority vote | 1 | 79.2% [72.1%, 86.1%] | +19.1 pp [+14.1, +24.3] | 0.90 [0.81, 0.98] | 16.3% | 6.2 |
