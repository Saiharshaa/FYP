# Selection experiment (RQ4): `verify-heldout-mac-x7b`

Corpus `heldout-mac-q15b`; verifier `qwen2.5-coder-7b-instruct-q4km`; parser v1.

One candidate is picked per problem. **random**: uniform over all candidates; **verifier**: uniform over accepted candidates (all, if none accepted); **oracle**: a correct one if any exists. Success = expected share of problems solved. **Gain captured** = (verifier − random) / (oracle − random): 0 = no better than random, 1 = oracle. 95% CIs: bootstrap over problems.

Baselines: random **60.1%**, oracle **81.3%**.

| Strategy | runs | Verifier success | Lift over random | Gain captured | No candidate accepted | Mean accepted / problem |
|---|---|---|---|---|---|---|
| diffref-v2 — single call, mean over seeds [0, 1, 2] | 3 | 74.7% [67.4%, 81.6%] | +14.6 pp [+10.0, +19.1] | 0.69 [0.55, 0.80] | 17.6% | 6.1 |
| diffref-v2 — majority vote | 1 | 76.2% [68.5%, 83.4%] | +16.2 pp [+10.7, +21.4] | 0.76 [0.59, 0.90] | 16.3% | 6.2 |
| direct — single call, mean over seeds [0] | 1 | 63.4% [55.9%, 70.4%] | +3.3 pp [+1.8, +5.1] | 0.16 [0.09, 0.24] | 1.6% | 8.9 |
| direct-swapped — single call, mean over seeds [0] | 1 | 65.3% [57.6%, 72.6%] | +5.2 pp [+2.4, +8.3] | 0.25 [0.12, 0.38] | 6.5% | 7.5 |
| selftest-v2 — single call, mean over seeds [0, 1, 2] | 3 | 66.0% [58.6%, 73.0%] | +5.9 pp [+3.5, +8.7] | 0.28 [0.18, 0.38] | 64.2% | 2.7 |
| selftest-v2 — majority vote | 1 | 64.6% [56.8%, 71.9%] | +4.5 pp [+1.7, +7.7] | 0.21 [0.09, 0.35] | 65.9% | 2.7 |
