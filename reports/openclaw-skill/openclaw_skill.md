# The OpenClaw skill with the 7B, 123 held-out problems

## First version: the first tool call is sampled at temperature 0.7

- O3 (not confirmed): 233 of 369 turns (63.1%) loaded the skill and returned a usable reference; 250 loaded it, 233 were usable, 133 were right.
- O4 (open): MCC with the skill minus MCC without it, inside OpenClaw: the run without the skill is not finished.

| comparison (first minus second) | MCC | FAR | FRR | MCC difference [95% CI] |
|---|---|---|---|---|
| skill, against reading in the harness | 0.425 / 0.526 | 0.079 / 0.489 | 0.516 / 0.054 | -0.101 [-0.219, 0.009] |
| skill, against the harness's reference | 0.425 / 0.750 | 0.079 / 0.160 | 0.516 / 0.093 | -0.325 [-0.431, -0.214] |

| seed | skill loaded | usable | right | MCC, skill / asked | difference [95% CI] |
|---|---|---|---|---|---|
| 0 | 118 of 123 | 113 | 64 | open | open |
| 1 | 6 of 123 | 6 | 5 | open | open |
| 2 | 123 of 123 | 114 | 64 | open | open |

Only seeds 0 and 2, which loaded the skill, against the harness's reference with the same seeds (exploratory): MCC 0.579 / 0.760, -0.181 [-0.301, -0.051], FAR 0.109 / 0.170, -0.061 [-0.151, 0.024], FRR 0.302 / 0.078, +0.224 [0.132, 0.312]. Why: `reference_style.md`.
