# Selection experiment (RQ4): `verify-pilot-mac-x7b`

Corpus `pilot-mac-q15b`; verifier `qwen2.5-coder-7b-instruct-q4km`; parser v1.

One candidate is picked per problem. **random**: uniform over all candidates; **verifier**: uniform over accepted candidates (all, if none accepted); **oracle**: a correct one if any exists. Success = expected share of problems solved. **Gain captured** = (verifier − random) / (oracle − random): 0 = no better than random, 1 = oracle. 95% CIs: bootstrap over problems.

Baselines: random **67.5%**, oracle **90.0%**.

| Strategy | runs | Verifier success | Lift over random | Gain captured | No candidate accepted | Mean accepted / problem |
|---|---|---|---|---|---|---|
| diffref — single call, mean over seeds [0, 1, 2] | 3 | 69.7% [57.4%, 81.0%] | +2.2 pp [+0.5, +4.2] | 0.10 [0.02, 0.21] | 77.5% | 1.7 |
| diffref — majority vote | 1 | 70.4% [58.0%, 81.9%] | +2.9 pp [+0.5, +6.5] | 0.13 [0.02, 0.31] | 77.5% | 1.8 |
| diffref-nemoir — single call, mean over seeds [0, 1, 2] | 3 | 83.4% [72.0%, 93.0%] | +15.9 pp [+9.0, +24.3] | 0.71 [0.51, 0.89] | 15.0% | 6.4 |
| diffref-nemoir — majority vote | 1 | 84.2% [72.4%, 94.3%] | +16.7 pp [+9.2, +25.9] | 0.74 [0.50, 0.96] | 10.0% | 7.0 |
| diffref-openclaw — single call, mean over seeds [0, 1, 2] | 3 | 81.4% [69.7%, 91.5%] | +13.9 pp [+7.1, +22.3] | 0.62 [0.39, 0.83] | 18.3% | 6.3 |
| diffref-openclaw — majority vote | 1 | 82.2% [70.8%, 92.8%] | +14.7 pp [+7.3, +23.7] | 0.66 [0.40, 0.89] | 17.5% | 6.3 |
| diffref-perf — single call, mean over seeds [0, 1, 2] | 3 | 80.2% [68.2%, 90.6%] | +12.7 pp [+6.5, +20.1] | 0.57 [0.35, 0.80] | 17.5% | 6.3 |
| diffref-perf — majority vote | 1 | 79.6% [66.6%, 90.9%] | +12.1 pp [+5.0, +20.6] | 0.54 [0.25, 0.84] | 17.5% | 6.5 |
| diffref-v2 — single call, mean over seeds [0, 1, 2] | 3 | 80.2% [68.0%, 91.0%] | +12.7 pp [+6.6, +20.2] | 0.57 [0.33, 0.81] | 9.2% | 7.0 |
| diffref-v2 — majority vote | 1 | 79.7% [67.1%, 91.7%] | +12.2 pp [+4.9, +20.7] | 0.54 [0.25, 0.86] | 5.0% | 7.3 |
| direct — single call, mean over seeds [0, 1, 2] | 3 | 70.6% [58.2%, 81.3%] | +3.1 pp [+0.0, +7.5] | 0.14 [0.00, 0.32] | 0.0% | 9.5 |
| direct — majority vote | 1 | 70.5% [58.1%, 81.2%] | +3.0 pp [-0.0, +7.5] | 0.13 [-0.00, 0.31] | 0.0% | 9.5 |
| direct-swapped — single call, mean over seeds [0, 1, 2] | 3 | 74.5% [62.5%, 85.2%] | +7.0 pp [+2.3, +13.8] | 0.31 [0.12, 0.53] | 0.0% | 8.8 |
| direct-swapped — majority vote | 1 | 74.7% [62.7%, 85.5%] | +7.2 pp [+2.5, +13.9] | 0.32 [0.13, 0.55] | 0.0% | 8.8 |
| reason — single call, mean over seeds [0, 1, 2] | 3 | 69.3% [57.5%, 80.5%] | +1.8 pp [+0.2, +3.9] | 0.08 [0.01, 0.17] | 0.0% | 9.1 |
| reason — majority vote | 1 | 68.8% [56.4%, 80.2%] | +1.3 pp [-0.1, +2.9] | 0.06 [-0.00, 0.14] | 0.0% | 9.5 |
| selftest — single call, mean over seeds [0, 1, 2] | 3 | 71.7% [60.4%, 82.0%] | +4.2 pp [+0.0, +9.5] | 0.19 [0.00, 0.37] | 66.7% | 2.5 |
| selftest — majority vote | 1 | 74.5% [63.0%, 84.7%] | +7.0 pp [+1.5, +14.3] | 0.31 [0.08, 0.56] | 62.5% | 2.8 |
| selftest-v2 — single call, mean over seeds [0, 1, 2] | 3 | 73.2% [61.7%, 83.2%] | +5.7 pp [+1.2, +11.0] | 0.25 [0.06, 0.44] | 58.3% | 3.2 |
| selftest-v2 — majority vote | 1 | 76.0% [64.5%, 86.2%] | +8.5 pp [+2.5, +16.2] | 0.38 [0.14, 0.62] | 60.0% | 3.0 |
