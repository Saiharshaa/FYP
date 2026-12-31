# The recommended rule with references written inside OpenClaw

The 7B, 123 held-out problems, exploratory, planned before any number. Cells: incorrect code accepted / correct code rejected / MCC.

| references from | seeds | right ones that pass the examples | wrong ones that pass | examples alone | reference alone | checked reference | checked minus examples, MCC [95% CI] | minus the harness's checked reference |
|---|---|---|---|---|---|---|---|---|
| the harness | 0-2 | 285 of 292 | 20 of 58 | 27% / 2% / 0.75 | 16% / 9% / 0.75 | 11% / 6% / 0.83 | +0.07 [+0.01, +0.14] | - |
| the skill, first version | 0-2 | 125 of 129 | 20 of 96 | 27% / 2% / 0.75 | 8% / 52% / 0.43 | 20% / 7% / 0.75 | -0.01 [-0.06, +0.04] | -0.08 [-0.15, -0.02] |
| the skill, second version | 3-5 | 146 of 157 | 30 of 133 | 27% / 2% / 0.75 | 14% / 40% / 0.46 | 21% / 11% / 0.69 | -0.06 [-0.13, -0.01] | -0.14 [-0.21, -0.07] |
| the skill, third version | 6-8 | 223 of 235 | 32 of 108 | 27% / 2% / 0.75 | 20% / 20% / 0.58 | 15% / 10% / 0.74 | -0.01 [-0.08, +0.06] | -0.08 [-0.14, -0.03] |
| the agent of its own | 9-11 | 261 of 271 | 24 of 62 | 27% / 2% / 0.75 | 15% / 12% / 0.72 | 12% / 6% / 0.83 | +0.07 [+0.01, +0.14] | -0.00 [-0.04, +0.03] |
