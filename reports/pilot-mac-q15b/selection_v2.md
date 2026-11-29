# Selection experiment (RQ4): `verify-pilot-mac-q15b`

Corpus `pilot-mac-q15b`; verifier `qwen2.5-coder-1.5b-instruct-q4km`; parser v2.

One candidate is picked per problem. **random**: uniform over all candidates; **verifier**: uniform over accepted candidates (all, if none accepted); **oracle**: a correct one if any exists. Success = expected share of problems solved. **Gain captured** = (verifier − random) / (oracle − random): 0 = no better than random, 1 = oracle. 95% CIs: bootstrap over problems.

Baselines: random **67.5%**, oracle **90.0%**.

| Strategy | runs | Verifier success | Lift over random | Gain captured | No candidate accepted | Mean accepted / problem |
|---|---|---|---|---|---|---|
| direct — single call, mean over seeds [0] | 1 | 67.5% [55.2%, 78.8%] | +0.0 pp [+0.0, +0.0] | 0.00 [0.00, 0.00] | 0.0% | 10.0 |
| direct-swapped — single call, mean over seeds [0] | 1 | 67.5% [55.2%, 78.8%] | -0.0 pp [-0.1, +0.0] | -0.00 [-0.00, 0.00] | 2.5% | 9.6 |
| reason — single call, mean over seeds [0, 1, 2] | 3 | 67.4% [55.0%, 78.9%] | -0.1 pp [-1.4, +1.1] | -0.00 [-0.06, 0.05] | 1.7% | 8.5 |
| reason — majority vote | 1 | 68.1% [55.8%, 79.3%] | +0.6 pp [-0.4, +1.7] | 0.03 [-0.02, 0.08] | 0.0% | 9.4 |
