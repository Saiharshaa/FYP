# Selection experiment (RQ4): `verify-pilot-mac-x14b`

Corpus `pilot-mac-q15b`; verifier `qwen2.5-coder-14b-instruct-q4km`; parser v1.

One candidate is picked per problem. **random**: uniform over all candidates; **verifier**: uniform over accepted candidates (all, if none accepted); **oracle**: a correct one if any exists. Success = expected share of problems solved. **Gain captured** = (verifier − random) / (oracle − random): 0 = no better than random, 1 = oracle. 95% CIs: bootstrap over problems.

Baselines: random **67.5%**, oracle **90.0%**.

| Strategy | runs | Verifier success | Lift over random | Gain captured | No candidate accepted | Mean accepted / problem |
|---|---|---|---|---|---|---|
| diffref-v2 — single call, mean over seeds [0, 1, 2] | 3 | 84.4% [73.0%, 94.1%] | +16.9 pp [+9.9, +25.3] | 0.75 [0.56, 0.94] | 6.7% | 6.7 |
| diffref-v2 — majority vote | 1 | 87.2% [75.5%, 97.0%] | +19.7 pp [+11.3, +29.8] | 0.88 [0.67, 1.00] | 5.0% | 6.7 |
| direct — single call, mean over seeds [0] | 1 | 74.2% [62.1%, 85.0%] | +6.7 pp [+2.6, +12.5] | 0.30 [0.13, 0.52] | 5.0% | 8.2 |
| direct-swapped — single call, mean over seeds [0] | 1 | 75.9% [63.3%, 87.1%] | +8.4 pp [+2.6, +15.4] | 0.37 [0.13, 0.65] | 17.5% | 6.4 |
| selftest-v2 — single call, mean over seeds [0, 1, 2] | 3 | 74.9% [63.0%, 85.3%] | +7.4 pp [+2.7, +13.5] | 0.33 [0.14, 0.54] | 59.2% | 3.2 |
| selftest-v2 — majority vote | 1 | 74.2% [61.5%, 85.0%] | +6.7 pp [+2.0, +13.0] | 0.30 [0.09, 0.55] | 57.5% | 3.5 |
