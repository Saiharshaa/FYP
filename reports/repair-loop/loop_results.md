# Generate-verify-repair loop (pre-registered be48b38)

173 problems; coder Claude Haiku 5.5; up to 2 repairs; binary feedback.

| condition | solve rate | held-out | LCB | coder calls / problem | repairs fixed | correct code broken | round-0 MCC |
|---|---|---|---|---|---|---|---|
| none | 92.5% | 93.5% | 90.0% | 1.00 | 0 | 0 | nan |
| oracle | 96.5% | 96.7% | 96.0% | 1.12 | 7 | 0 | 1.00 |
| 7b-read | 93.6% | 92.7% | 96.0% | 1.39 | 4 | 2 | 0.08 |
| 7b-ref | 95.4% | 95.1% | 96.0% | 1.62 | 5 | 0 | 0.13 |
| opus-read | 96.0% | 95.1% | 98.0% | 1.05 | 6 | 0 | 0.66 |
| opus-ref | 94.8% | 94.3% | 96.0% | 1.05 | 4 | 0 | 0.66 |

L1 7b-ref − 7b-read: +1.7 pts [-0.6, +4.6]
L2 opus-ref − none: +2.3 pts [+0.6, +4.6]
L3 Spearman(gain over none, round-0 MCC), 4 verifiers: +0.63
