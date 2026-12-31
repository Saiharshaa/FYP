# Verdicts that Claude gave without any hidden reasoning (exploratory; reading, INCORRECT first, three calls for each program)

| verifier | verdicts | silent | MCC, all | MCC, silent | MCC, with reasoning | 7B on the silent ones | silent - 7B there | silent verdicts, 7B elsewhere | - 7B |
|---|---|---|---|---|---|---|---|---|---|
| Claude Haiku, HumanEval+ held-out | 3690 | 28% | 0.90 | 0.99 | 0.86 | 0.86 | +0.13 [+0.02, +0.30] | 0.54 | +0.02 [+0.00, +0.04] |
| Claude Sonnet, HumanEval+ held-out | 3690 | 15% | 0.93 | 1.00 | 0.92 | 0.84 | +0.16 [+0.00, +0.40] | 0.53 | +0.00 [+0.00, +0.01] |
| Claude Opus, HumanEval+ held-out | 3690 | 64% | 0.93 | 0.95 | 0.87 | 0.69 | +0.25 [+0.14, +0.39] | 0.65 | +0.12 [+0.06, +0.19] |
| Claude Opus, first MBPP+ sample | 3000 | 59% | 0.80 | 0.87 | 0.63 | 0.72 | +0.15 [+0.09, +0.22] | 0.60 | +0.08 [+0.04, +0.11] |

| verifier | silent: incorrect accepted / correct rejected | with reasoning | programs judged both ways | right when silent | right with reasoning |
|---|---|---|---|---|---|
| Claude Haiku, HumanEval+ held-out | 1.8% / 0.0% | 4.9% / 8.8% | 113 | 98.2% | 97.8% |
| Claude Sonnet, HumanEval+ held-out | 0.0% / 0.0% | 6.7% / 2.0% | 28 | 100.0% | 100.0% |
| Claude Opus, HumanEval+ held-out | 7.4% / 0.3% | 5.3% / 6.2% | 84 | 98.8% | 98.2% |
| Claude Opus, first MBPP+ sample | 17.8% / 0.3% | 13.9% / 22.3% | 73 | 89.0% | 86.3% |
