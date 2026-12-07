# Selection experiment (RQ4): `verify-lcb50-mac-x7b`

Corpus `lcb50-mac-q15b`; verifier `qwen2.5-coder-7b-instruct-q4km`; parser v1.

One candidate is picked per problem. **random**: uniform over all candidates; **verifier**: uniform over accepted candidates (all, if none accepted); **oracle**: a correct one if any exists. Success = expected share of problems solved. **Gain captured** = (verifier − random) / (oracle − random): 0 = no better than random, 1 = oracle. 95% CIs: bootstrap over problems.

Baselines: random **7.6%**, oracle **22.0%**.

| Strategy | runs | Verifier success | Lift over random | Gain captured | No candidate accepted | Mean accepted / problem |
|---|---|---|---|---|---|---|
| diffref-v2 — single call, mean over seeds [0, 1, 2] | 3 | 18.6% [8.8%, 29.6%] | +10.9 pp [+4.5, +18.3] | 0.76 [0.51, 1.00] | 72.0% | 0.9 |
| diffref-v2 — majority vote | 1 | 20.4% [10.0%, 32.4%] | +12.8 pp [+5.4, +21.2] | 0.89 [0.63, 1.00] | 78.0% | 0.7 |
| direct — single call, mean over seeds [0] | 1 | 9.2% [3.8%, 16.4%] | +1.6 pp [+0.4, +3.1] | 0.11 [0.04, 0.22] | 10.0% | 5.0 |
| direct-swapped — single call, mean over seeds [0] | 1 | 13.2% [5.4%, 22.4%] | +5.6 pp [+1.2, +11.3] | 0.39 [0.11, 0.70] | 60.0% | 1.6 |
| selftest-v2 — single call, mean over seeds [0, 1, 2] | 3 | 9.1% [3.6%, 16.0%] | +1.5 pp [+0.0, +4.1] | 0.10 [0.00, 0.28] | 97.3% | 0.1 |
| selftest-v2 — majority vote | 1 | 9.4% [3.6%, 16.6%] | +1.8 pp [+0.0, +5.4] | 0.12 [0.00, 0.39] | 98.0% | 0.0 |
