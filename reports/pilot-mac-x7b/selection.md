# Selection experiment (RQ4): `verify-pilot-mac-x7b`

Corpus `pilot-mac-q15b`; verifier `qwen2.5-coder-7b-instruct-q4km`; parser v1.

One candidate is picked per problem. **random**: uniform over all candidates; **verifier**: uniform over accepted candidates (all, if none accepted); **oracle**: a correct one if any exists. Success = expected share of problems solved. **Gain captured** = (verifier − random) / (oracle − random): 0 = no better than random, 1 = oracle. 95% CIs: bootstrap over problems.

Baselines: random **67.5%**, oracle **90.0%**.

| Strategy | runs | Verifier success | Lift over random | Gain captured | No candidate accepted | Mean accepted / problem |
|---|---|---|---|---|---|---|
| diffref — single call, mean over seeds [0, 1, 2] | 3 | 69.7% [57.4%, 81.0%] | +2.2 pp [+0.5, +4.2] | 0.10 [0.02, 0.21] | 77.5% | 1.7 |
| diffref — majority vote | 1 | 70.4% [58.0%, 81.9%] | +2.9 pp [+0.5, +6.5] | 0.13 [0.02, 0.31] | 77.5% | 1.8 |
| direct — single call, mean over seeds [0] | 1 | 70.7% [58.4%, 81.4%] | +3.2 pp [+0.1, +7.7] | 0.14 [0.01, 0.32] | 0.0% | 9.4 |
| direct-swapped — single call, mean over seeds [0] | 1 | 74.2% [62.1%, 84.8%] | +6.7 pp [+1.8, +13.3] | 0.30 [0.10, 0.52] | 0.0% | 8.6 |
| reason — single call, mean over seeds [0, 1, 2] | 3 | 69.3% [57.5%, 80.5%] | +1.8 pp [+0.2, +3.9] | 0.08 [0.01, 0.17] | 0.0% | 9.1 |
| reason — majority vote | 1 | 68.8% [56.4%, 80.2%] | +1.3 pp [-0.1, +2.9] | 0.06 [-0.00, 0.14] | 0.0% | 9.5 |
| selftest — single call, mean over seeds [0, 1, 2] | 3 | 71.7% [60.4%, 82.0%] | +4.2 pp [+0.0, +9.5] | 0.19 [0.00, 0.37] | 66.7% | 2.5 |
| selftest — majority vote | 1 | 74.5% [63.0%, 84.7%] | +7.0 pp [+1.5, +14.3] | 0.31 [0.08, 0.56] | 62.5% | 2.8 |
