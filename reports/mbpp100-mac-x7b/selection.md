# Selection experiment (RQ4): `verify-mbpp100-mac-x7b`

Corpus `mbpp100-mac-q15b`; verifier `qwen2.5-coder-7b-instruct-q4km`; parser v1.

One candidate is picked per problem. **random**: uniform over all candidates; **verifier**: uniform over accepted candidates (all, if none accepted); **oracle**: a correct one if any exists. Success = expected share of problems solved. **Gain captured** = (verifier − random) / (oracle − random): 0 = no better than random, 1 = oracle. 95% CIs: bootstrap over problems.

Baselines: random **57.5%**, oracle **73.0%**.

| Strategy | runs | Verifier success | Lift over random | Gain captured | No candidate accepted | Mean accepted / problem |
|---|---|---|---|---|---|---|
| diffref-perf — single call, mean over seeds [0, 1, 2] | 3 | 66.1% [57.7%, 74.6%] | +8.6 pp [+5.3, +12.4] | 0.55 [0.39, 0.75] | 26.7% | 5.5 |
| diffref-perf — majority vote | 1 | 66.3% [57.7%, 75.2%] | +8.8 pp [+5.2, +13.1] | 0.57 [0.38, 0.79] | 27.0% | 5.8 |
| diffref-v2 — single call, mean over seeds [0, 1, 2] | 3 | 66.2% [57.6%, 75.0%] | +8.7 pp [+5.2, +12.6] | 0.56 [0.38, 0.76] | 25.7% | 5.5 |
| diffref-v2 — majority vote | 1 | 66.8% [58.0%, 75.7%] | +9.3 pp [+5.5, +13.8] | 0.60 [0.40, 0.81] | 25.0% | 5.7 |
| direct — single call, mean over seeds [0, 1, 2] | 3 | 59.6% [51.5%, 68.0%] | +2.1 pp [+0.9, +3.4] | 0.13 [0.06, 0.23] | 1.0% | 8.8 |
| direct — majority vote | 1 | 59.4% [51.4%, 67.9%] | +1.9 pp [+0.8, +3.3] | 0.13 [0.06, 0.23] | 1.0% | 8.8 |
| direct-swapped — single call, mean over seeds [0, 1, 2] | 3 | 61.5% [53.6%, 69.9%] | +4.0 pp [+2.0, +6.8] | 0.26 [0.14, 0.42] | 9.0% | 7.4 |
| direct-swapped — majority vote | 1 | 61.5% [53.5%, 69.8%] | +4.0 pp [+1.9, +6.6] | 0.26 [0.14, 0.42] | 9.0% | 7.5 |
| selftest-v2 — single call, mean over seeds [0, 1, 2] | 3 | 62.3% [54.3%, 70.6%] | +4.8 pp [+1.4, +8.3] | 0.31 [0.11, 0.49] | 58.3% | 3.1 |
| selftest-v2 — majority vote | 1 | 62.3% [53.9%, 70.8%] | +4.8 pp [+1.3, +8.7] | 0.31 [0.10, 0.53] | 56.0% | 3.4 |
