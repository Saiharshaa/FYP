# Selection experiment (RQ4): `verify-heldout-claude-haiku`

Corpus `heldout-mac-q15b`; verifier `claude-haiku-5-5`; parser v1.

One candidate is picked per problem. **random**: uniform over all candidates; **verifier**: uniform over accepted candidates (all, if none accepted); **oracle**: a correct one if any exists. Success = expected share of problems solved. **Gain captured** = (verifier − random) / (oracle − random): 0 = no better than random, 1 = oracle. 95% CIs: bootstrap over problems.

Baselines: random **60.1%**, oracle **81.3%**.

| Strategy | runs | Verifier success | Lift over random | Gain captured | No candidate accepted | Mean accepted / problem |
|---|---|---|---|---|---|---|
| diffref-openclaw-skill — single call, mean over seeds [0, 1, 2] | 3 | 79.3% [72.2%, 86.1%] | +19.3 pp [+14.3, +24.4] | 0.91 [0.83, 0.97] | 19.5% | 6.0 |
| diffref-openclaw-skill — majority vote | 1 | 79.9% [72.8%, 86.7%] | +19.9 pp [+14.6, +25.2] | 0.94 [0.85, 1.00] | 17.9% | 6.1 |
| diffref-v2 — single call, mean over seeds [0, 1, 2] | 3 | 78.4% [71.4%, 85.2%] | +18.3 pp [+13.4, +23.5] | 0.86 [0.77, 0.94] | 22.0% | 5.9 |
| diffref-v2 — majority vote | 1 | 79.4% [72.2%, 86.1%] | +19.3 pp [+14.0, +24.7] | 0.91 [0.82, 0.98] | 21.1% | 5.8 |
| direct-swapped — single call, mean over seeds [0, 1, 2] | 3 | 78.3% [71.3%, 85.1%] | +18.2 pp [+13.5, +23.2] | 0.86 [0.76, 0.94] | 19.2% | 5.9 |
| direct-swapped — majority vote | 1 | 78.0% [70.8%, 85.0%] | +17.9 pp [+13.2, +23.1] | 0.85 [0.73, 0.95] | 20.3% | 5.9 |
