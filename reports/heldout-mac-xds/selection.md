# Selection experiment (RQ4): `verify-heldout-mac-xds`

Corpus `heldout-mac-q15b`; verifier `deepseek-coder-v2-lite-instruct-q4km`; parser v1.

One candidate is picked per problem. **random**: uniform over all candidates; **verifier**: uniform over accepted candidates (all, if none accepted); **oracle**: a correct one if any exists. Success = expected share of problems solved. **Gain captured** = (verifier − random) / (oracle − random): 0 = no better than random, 1 = oracle. 95% CIs: bootstrap over problems.

Baselines: random **60.1%**, oracle **81.3%**.

| Strategy | runs | Verifier success | Lift over random | Gain captured | No candidate accepted | Mean accepted / problem |
|---|---|---|---|---|---|---|
| diffref-v2 — single call, mean over seeds [0, 1, 2] | 3 | 67.8% [60.5%, 74.7%] | +7.8 pp [+4.5, +11.4] | 0.37 [0.24, 0.50] | 40.9% | 4.6 |
| diffref-v2 — majority vote | 1 | 67.9% [60.3%, 75.2%] | +7.8 pp [+4.5, +11.6] | 0.37 [0.22, 0.52] | 42.3% | 4.7 |
| diffref-v2-long — single call, mean over seeds [0, 1, 2] | 3 | 68.0% [60.5%, 74.8%] | +7.9 pp [+4.7, +11.4] | 0.37 [0.24, 0.51] | 37.7% | 4.8 |
| diffref-v2-long — majority vote | 1 | 68.7% [61.2%, 76.1%] | +8.6 pp [+5.3, +12.6] | 0.40 [0.26, 0.56] | 35.8% | 5.3 |
| direct — single call, mean over seeds [0] | 1 | 65.5% [57.8%, 72.7%] | +5.4 pp [+3.2, +7.9] | 0.26 [0.16, 0.37] | 8.9% | 7.1 |
| direct-swapped — single call, mean over seeds [0] | 1 | 61.9% [54.3%, 69.4%] | +1.8 pp [-0.6, +4.5] | 0.09 [-0.03, 0.21] | 51.2% | 2.4 |
| selftest-v2 — single call, mean over seeds [0, 1, 2] | 3 | 62.8% [55.2%, 69.9%] | +2.7 pp [+1.1, +4.7] | 0.13 [0.06, 0.22] | 81.0% | 1.5 |
| selftest-v2 — majority vote | 1 | 63.8% [56.2%, 71.0%] | +3.7 pp [+1.4, +6.6] | 0.18 [0.07, 0.30] | 80.5% | 1.5 |
