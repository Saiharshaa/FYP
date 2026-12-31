# The OpenClaw skill with the 7B, 123 held-out problems

## First version: the first tool call is sampled at temperature 0.7

- O3 (not confirmed): 233 of 369 turns (63.1%) loaded the skill and returned a usable reference, 95% interval 60.4% to 65.9%; 250 loaded it, 233 were usable, 133 were right.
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

The table counts the turns that read the skill itself (`skills_read`). By the registered rule, which takes any tool call that did not fail, 3 more turns count as loaded.

Only seeds 0 and 2, which loaded the skill, against the harness's reference with the same seeds (exploratory): MCC 0.579 / 0.760, -0.181 [-0.301, -0.051], FAR 0.109 / 0.170, -0.061 [-0.151, 0.024], FRR 0.302 / 0.078, +0.224 [0.132, 0.312]. Why: `reference_style.md`.

## Second version: the call that loads the skill is the model's likeliest one (new seeds)

- O5 (met on the estimate): 299 of 369 turns (81.0%) loaded the skill and returned a usable reference, 95% interval 77.2% to 84.6%; 369 loaded it, 299 were usable, 162 were right.
- O6 (not confirmed): MCC with the skill minus MCC without it, inside OpenClaw: -0.008 [-0.126, 0.106].

| comparison (first minus second) | MCC | FAR | FRR | MCC difference [95% CI] |
|---|---|---|---|---|
| skill, against the same agent asked for a verdict | 0.462 / 0.470 | 0.140 / 0.318 | 0.395 / 0.212 | -0.008 [-0.126, 0.106] |
| skill, against reading in the harness | 0.462 / 0.526 | 0.140 / 0.489 | 0.395 / 0.054 | -0.065 [-0.188, 0.053] |
| skill, against the harness's reference | 0.462 / 0.750 | 0.140 / 0.160 | 0.395 / 0.093 | -0.288 [-0.393, -0.182] |

| seed | skill loaded | usable | right | MCC, skill / asked | difference [95% CI] |
|---|---|---|---|---|---|
| 3 | 123 of 123 | 118 | 63 | 0.511 / 0.470 | +0.041 [-0.088, 0.171] |
| 4 | 123 of 123 | 115 | 62 | 0.522 / 0.470 | +0.052 [-0.070, 0.181] |
| 5 | 123 of 123 | 66 | 37 | 0.363 / 0.470 | -0.107 [-0.261, 0.043] |

Replies in which the function has another name than `reference`, by seed: 3: 0, 4: 0, 5: 50. They cannot be used.

## Third version: one more sentence in the skill asks for plain steps (new seeds)

- O7 (confirmed): right references per turn, minus those of the second version: 64.5% against 43.9%, +20.6 points [14.4, 27.1].
- usable references: 355 of 369 turns (96.2%) loaded the skill and returned a usable reference, 95% interval 93.5% to 98.4%; 369 loaded it, 355 were usable, 238 were right.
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

O7 without seed 5 of the second version, in which many functions had another name (exploratory): 64.5% against 50.8%, +13.7 points [7.0, 20.6]. In the third version by seed: 6: 0, 7: 0, 8: 0.

## An agent of its own: the instructions stand in AGENTS.md, and the function name of the task is accepted (new seeds)

- O11 (confirmed): right references per turn, minus those of the skill's third version: 75.9% against 64.5%, +11.4 points [4.9, 17.9].
- 344 of 369 references were usable, 280 were right. 3 had the function name of the task. If that name is not accepted: 342 usable, 278 right, 75.3% against 64.5%, +10.8 points [4.3, 17.3].
- O12 (confirmed): MCC minus that of the 7B asked for a verdict, inside OpenClaw: +0.250 [0.132, 0.364].

| comparison (first minus second) | MCC | FAR | FRR | MCC difference [95% CI] |
|---|---|---|---|---|
| agent, against the 7B asked for a verdict in OpenClaw | 0.719 / 0.470 | 0.153 / 0.318 | 0.124 / 0.212 | +0.250 [0.132, 0.364] |
| agent, against reading in the harness | 0.719 / 0.526 | 0.153 / 0.489 | 0.124 / 0.054 | +0.193 [0.080, 0.300] |
| agent, against the harness's reference | 0.719 / 0.750 | 0.153 / 0.160 | 0.124 / 0.093 | -0.030 [-0.100, 0.047] |

| seed | usable | right |
|---|---|---|
| 9 | 115 of 123 | 91 |
| 10 | 112 of 123 | 94 |
| 11 | 117 of 123 | 95 |
