# Selection experiment (RQ4): `verify-mbpp100-mac-x7b`

Corpus `mbpp100-mac-q15b`; verifier `qwen2.5-coder-7b-instruct-q4km`; parser v1.

One candidate is picked per problem. **random**: uniform over all candidates; **verifier**: uniform over accepted candidates (all, if none accepted); **oracle**: a correct one if any exists. Success = expected share of problems solved. **Gain captured** = (verifier − random) / (oracle − random): 0 = no better than random, 1 = oracle. 95% CIs: bootstrap over problems.

Baselines: random **57.5%**, oracle **73.0%**.

| Strategy | runs | Verifier success | Lift over random | Gain captured | No candidate accepted | Mean accepted / problem |
|---|---|---|---|---|---|---|
| diffref-v2 — single call, mean over seeds [0, 1, 2] | 3 | 66.2% [57.6%, 75.0%] | +8.7 pp [+5.2, +12.6] | 0.56 [0.38, 0.76] | 25.7% | 5.5 |
| diffref-v2 — majority vote | 1 | 66.8% [58.0%, 75.7%] | +9.3 pp [+5.5, +13.8] | 0.60 [0.40, 0.81] | 25.0% | 5.7 |
| direct — single call, mean over seeds [0] | 1 | 59.8% [51.8%, 68.3%] | +2.3 pp [+1.0, +4.0] | 0.15 [0.07, 0.26] | 1.0% | 8.8 |
| direct-swapped — single call, mean over seeds [0] | 1 | 61.6% [53.6%, 70.0%] | +4.1 pp [+1.9, +7.0] | 0.26 [0.13, 0.43] | 9.0% | 7.2 |
| selftest-v2 — single call, mean over seeds [0, 1, 2] | 3 | 62.3% [54.3%, 70.6%] | +4.8 pp [+1.4, +8.3] | 0.31 [0.11, 0.49] | 58.3% | 3.1 |
| selftest-v2 — majority vote | 1 | 62.3% [53.9%, 70.8%] | +4.8 pp [+1.3, +8.7] | 0.31 [0.10, 0.53] | 56.0% | 3.4 |
