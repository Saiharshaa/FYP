# The emoji fault: registered results as first run and corrected (2026-12-23)

No model was called again. Only verdicts from replies with an emoji changed.

| Test | What | First run | Corrected |
|---|---|---|---|
| F1 | Opus, held-out: reference minus reading | -0.02 [-0.07, +0.03] | +0.00 [-0.05, +0.04] |
|  | the same over three seeds | -0.02 [-0.08, +0.03] | +0.00 [-0.04, +0.04] |
| F2 | Opus's reference minus the 7B's: false accepts | -9.3 [-15.7, -2.3] points | -9.3 [-15.7, -2.3] points |
| S1 | Haiku, held-out: reference minus reading | -0.07 [-0.16, +0.01] | -0.03 [-0.10, +0.04] |
|  | the same over three seeds | -0.07 [-0.15, +0.00] | -0.03 [-0.10, +0.03] |
| S2 | Sonnet, held-out: reference minus reading | -0.01 [-0.08, +0.04] | +0.00 [-0.05, +0.05] |
|  | the same over three seeds | -0.04 [-0.10, +0.02] | -0.01 [-0.07, +0.04] |
| X1 | DeepSeek: reference minus reading | +0.11 [-0.05, +0.25] | +0.11 [-0.05, +0.25] |
| X2 | DeepSeek: false accepts | +13.0 [+4.5, +22.5] points | +13.0 [+4.5, +22.5] points |
| O2 | Haiku in OpenClaw minus the harness | +0.04 [-0.00, +0.09] | +0.04 [+0.00, +0.09] |
| G2 | Opus on Haiku's code: reference minus reading | +0.01 [-0.17, +0.23] | +0.07 [-0.07, +0.27] |
| P1 | Timing check: accepted timeouts | -14.7 [-36.5, +12.5] points | -14.7 [-36.5, +12.5] points |
| P2 | Timing check: false rejects | +2.8 [-0.8, +6.6] points | +2.8 [-0.8, +6.6] points |
| C1 | 7B, 276 unused MBPP+ problems: reference minus reading | +0.13 [+0.05, +0.22] | +0.13 [+0.05, +0.22] |
| C2 | the same: false accepts | -25.1 [-30.9, -19.5] points | -25.1 [-30.9, -19.5] points |
|  | the same: false rejects | +8.1 [+2.4, +13.7] points | +7.4 [+2.1, +13.0] points |
| D1 | three seeds: reference minus reading | +0.09 [+0.02, +0.17] | +0.09 [+0.02, +0.17] |
| D2 | three seeds: false accepts | -24.5 [-30.0, -19.3] points | -24.5 [-30.0, -19.3] points |
|  | three seeds: false rejects | +10.6 [+5.8, +15.3] points | +10.4 [+5.6, +15.1] points |
| S3 | rank correlation, reading MCC and gain | -0.60 | -0.60 |
| O1 | OpenClaw skill: usable references | 97.3 % | 99.5 % |
| L2 | repair loop with Opus's reference minus no verifier | +2.3 [+0.6, +4.6] points | +2.3 [+0.6, +4.6] points |
| L3 | rank correlation, verifier MCC and pipeline gain | +0.80 | +0.63 |
