# Selection experiment (RQ4): `verify-lcb50-claude`

Corpus `lcb50-mac-q15b`; verifier `claude-opus-5-5`; parser v1.

One candidate is picked per problem. **random**: uniform over all candidates; **verifier**: uniform over accepted candidates (all, if none accepted); **oracle**: a correct one if any exists. Success = expected share of problems solved. **Gain captured** = (verifier − random) / (oracle − random): 0 = no better than random, 1 = oracle. 95% CIs: bootstrap over problems.

Baselines: random **7.6%**, oracle **22.0%**.

| Strategy | runs | Verifier success | Lift over random | Gain captured | No candidate accepted | Mean accepted / problem |
|---|---|---|---|---|---|---|
| diffref-v2 — single call, mean over seeds [0, 1, 2] | 3 | 22.0% [10.0%, 34.0%] | +14.4 pp [+6.4, +23.6] | 1.00 [1.00, 1.00] | 78.0% | 0.7 |
| diffref-v2 — majority vote | 1 | 22.0% [10.0%, 34.0%] | +14.4 pp [+6.4, +23.6] | 1.00 [1.00, 1.00] | 78.0% | 0.7 |
| direct-swapped — single call, mean over seeds [0, 1, 2] | 3 | 22.0% [10.0%, 34.0%] | +14.4 pp [+6.4, +23.6] | 1.00 [1.00, 1.00] | 78.0% | 0.7 |
| direct-swapped — majority vote | 1 | 22.0% [10.0%, 34.0%] | +14.4 pp [+6.4, +23.6] | 1.00 [1.00, 1.00] | 78.0% | 0.7 |
