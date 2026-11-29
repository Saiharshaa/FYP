# Selection experiment (RQ4): `verify-pilot-mac-q15b`

Corpus `pilot-mac-q15b`; verifier `qwen2.5-coder-1.5b-instruct-q4km`; parser v1.

One candidate is picked per problem. **random**: uniform over all candidates; **verifier**: uniform over accepted candidates (all, if none accepted); **oracle**: a correct one if any exists. Success = expected share of problems solved. **Gain captured** = (verifier − random) / (oracle − random): 0 = no better than random, 1 = oracle. 95% CIs: bootstrap over problems.

Baselines: random **67.5%**, oracle **90.0%**.

| Strategy | runs | Verifier success | Lift over random | Gain captured | No candidate accepted | Mean accepted / problem |
|---|---|---|---|---|---|---|
| diffref — single call, mean over seeds [0, 1, 2] | 3 | 69.4% [57.9%, 80.5%] | +1.9 pp [+0.1, +5.2] | 0.08 [0.00, 0.22] | 90.0% | 0.5 |
| diffref — majority vote | 1 | 69.8% [58.2%, 81.0%] | +2.2 pp [+0.0, +6.8] | 0.10 [0.00, 0.30] | 95.0% | 0.1 |
| direct — single call, mean over seeds [0] | 1 | 67.5% [55.2%, 78.8%] | +0.0 pp [+0.0, +0.0] | 0.00 [0.00, 0.00] | 0.0% | 10.0 |
| direct-swapped — single call, mean over seeds [0] | 1 | 67.5% [55.2%, 78.8%] | -0.0 pp [-0.1, +0.0] | -0.00 [-0.00, 0.00] | 2.5% | 9.6 |
| reason — single call, mean over seeds [0, 1, 2] | 3 | 67.3% [54.8%, 78.7%] | -0.2 pp [-1.7, +1.1] | -0.01 [-0.08, 0.05] | 1.7% | 8.3 |
| reason — majority vote | 1 | 68.3% [56.0%, 79.4%] | +0.8 pp [-0.3, +1.9] | 0.03 [-0.01, 0.08] | 0.0% | 9.1 |
| selftest — single call, mean over seeds [0, 1, 2] | 3 | 68.6% [56.8%, 79.7%] | +1.1 pp [+0.2, +2.7] | 0.05 [0.01, 0.12] | 81.7% | 1.6 |
| selftest — majority vote | 1 | 67.5% [55.2%, 78.8%] | +0.0 pp [+0.0, +0.0] | 0.00 [0.00, 0.00] | 87.5% | 1.1 |
