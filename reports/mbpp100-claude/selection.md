# Selection experiment (RQ4): `verify-mbpp100-claude`

Corpus `mbpp100-mac-q15b`; verifier `claude-opus-5-5`; parser v1.

One candidate is picked per problem. **random**: uniform over all candidates; **verifier**: uniform over accepted candidates (all, if none accepted); **oracle**: a correct one if any exists. Success = expected share of problems solved. **Gain captured** = (verifier − random) / (oracle − random): 0 = no better than random, 1 = oracle. 95% CIs: bootstrap over problems.

Baselines: random **57.5%**, oracle **73.0%**.

| Strategy | runs | Verifier success | Lift over random | Gain captured | No candidate accepted | Mean accepted / problem |
|---|---|---|---|---|---|---|
| diffref-v2 — single call, mean over seeds [0, 1, 2] | 3 | 69.1% [60.4%, 77.6%] | +11.6 pp [+7.3, +16.4] | 0.75 [0.57, 0.92] | 23.0% | 6.1 |
| diffref-v2 — majority vote | 1 | 69.6% [60.7%, 78.3%] | +12.1 pp [+7.9, +17.1] | 0.78 [0.60, 0.95] | 24.0% | 6.0 |
| direct-swapped — single call, mean over seeds [0, 1, 2] | 3 | 69.7% [60.9%, 78.1%] | +12.2 pp [+7.6, +17.0] | 0.79 [0.60, 0.95] | 19.3% | 6.1 |
| direct-swapped — majority vote | 1 | 69.2% [60.2%, 77.8%] | +11.7 pp [+6.7, +16.8] | 0.75 [0.52, 0.94] | 20.0% | 6.0 |
