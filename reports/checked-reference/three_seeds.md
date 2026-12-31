# The 7B's checked reference with all three references per problem (added later, exploratory)

Cells: incorrect code accepted / correct code rejected / MCC. Differences in MCC [95% CI over problems].

| problems | examples alone | checked reference | checked minus examples | seed 0 | seed 1 | seed 2 | right references that pass the examples | wrong ones |
|---|---|---|---|---|---|---|---|---|
| HumanEval+ held-out | 27% / 2% / 0.75 | 11% / 6% / 0.83 | +0.07 [+0.01, +0.14] | +0.09 [+0.02, +0.15] | +0.05 [-0.02, +0.13] | +0.08 [+0.02, +0.15] | 285 of 292 | 20 of 58 |
| MBPP+ unused | 32% / 0% / 0.74 | 19% / 10% / 0.72 | -0.02 [-0.07, +0.03] | +0.00 [-0.06, +0.06] | -0.05 [-0.11, +0.01] | -0.01 [-0.07, +0.04] | 498 of 503 | 162 of 250 |
