# The OpenClaw skill with the 7B, 123 held-out problems

## First version: the first tool call is sampled at temperature 0.7

- O3 (not confirmed): 233 of 369 turns (63.1%) loaded the skill and returned a usable reference; 250 loaded it, 233 were usable, 133 were right.
- O4 (not confirmed): MCC with the skill minus MCC without it, inside OpenClaw: -0.045 [-0.150, 0.065].

| comparison (first minus second) | MCC | FAR | FRR | MCC difference [95% CI] |
|---|---|---|---|---|
| skill, against the same agent asked for a verdict | 0.425 / 0.470 | 0.079 / 0.318 | 0.516 / 0.212 | -0.045 [-0.150, 0.065] |
| skill, against reading in the harness | 0.425 / 0.526 | 0.079 / 0.489 | 0.516 / 0.054 | -0.101 [-0.219, 0.009] |
| skill, against the harness's reference | 0.425 / 0.750 | 0.079 / 0.160 | 0.516 / 0.093 | -0.325 [-0.431, -0.214] |
| asked in OpenClaw, against reading in the harness | 0.470 / 0.530 | 0.318 / 0.475 | 0.212 / 0.060 | -0.060 [-0.132, 0.007] |

| seed | skill loaded | usable | right | MCC, skill / asked | difference [95% CI] |
|---|---|---|---|---|---|
| 0 | 118 of 123 | 113 | 64 | 0.569 / 0.470 | +0.100 [-0.022, 0.216] |
| 1 | 6 of 123 | 6 | 5 | 0.095 / 0.470 | -0.375 [-0.565, -0.215] |
| 2 | 123 of 123 | 114 | 64 | 0.588 / 0.470 | +0.118 [-0.012, 0.252] |

Only seeds 0 and 2, which loaded the skill, against the harness's reference with the same seeds (exploratory): MCC 0.579 / 0.760, -0.181 [-0.301, -0.051], FAR 0.109 / 0.170, -0.061 [-0.151, 0.024], FRR 0.302 / 0.078, +0.224 [0.132, 0.312]. Why: `reference_style.md`.

## Third version: one more sentence in the skill asks for plain steps (new seeds)

- O7 (open): right references per turn, minus those of the second version: the second version is not finished.
- usable references: 355 of 369 turns (96.2%) loaded the skill and returned a usable reference; 369 loaded it, 355 were usable, 238 were right.
- O8 (not confirmed): MCC with the skill minus MCC without it, inside OpenClaw: +0.115 [-0.009, 0.229].

| comparison (first minus second) | MCC | FAR | FRR | MCC difference [95% CI] |
|---|---|---|---|---|
| skill, against the same agent asked for a verdict | 0.585 / 0.470 | 0.204 / 0.318 | 0.203 / 0.212 | +0.115 [-0.009, 0.229] |
| skill, against reading in the harness | 0.585 / 0.526 | 0.204 / 0.489 | 0.203 / 0.054 | +0.059 [-0.058, 0.165] |
| skill, against the harness's reference | 0.585 / 0.750 | 0.204 / 0.160 | 0.203 / 0.093 | -0.165 [-0.258, -0.068] |

| seed | skill loaded | usable | right | MCC, skill / asked | difference [95% CI] |
|---|---|---|---|---|---|
| 6 | 123 of 123 | 120 | 81 | 0.623 / 0.470 | +0.154 [0.013, 0.288] |
| 7 | 123 of 123 | 117 | 76 | 0.563 / 0.470 | +0.093 [-0.046, 0.229] |
| 8 | 123 of 123 | 118 | 81 | 0.570 / 0.470 | +0.100 [-0.043, 0.239] |
