# Selection experiment (RQ4): `verify-heldout-mac-x14b`

Corpus `heldout-mac-q15b`; verifier `qwen2.5-coder-14b-instruct-q4km`; parser v1.

One candidate is picked per problem. **random**: uniform over all candidates; **verifier**: uniform over accepted candidates (all, if none accepted); **oracle**: a correct one if any exists. Success = expected share of problems solved. **Gain captured** = (verifier − random) / (oracle − random): 0 = no better than random, 1 = oracle. 95% CIs: bootstrap over problems.

Baselines: random **60.1%**, oracle **81.3%**.

| Strategy | runs | Verifier success | Lift over random | Gain captured | No candidate accepted | Mean accepted / problem |
|---|---|---|---|---|---|---|
| diffref-v2 — single call, mean over seeds [0] | 1 | 74.4% [66.9%, 81.9%] | +14.4 pp [+9.0, +19.9] | 0.68 [0.49, 0.83] | 16.3% | 6.0 |
| direct — single call, mean over seeds [0] | 1 | 68.5% [60.8%, 75.8%] | +8.5 pp [+5.1, +12.2] | 0.40 [0.27, 0.54] | 4.9% | 7.4 |
| direct-swapped — single call, mean over seeds [0] | 1 | 67.9% [60.3%, 75.1%] | +7.8 pp [+4.5, +11.5] | 0.37 [0.22, 0.52] | 26.0% | 5.6 |
