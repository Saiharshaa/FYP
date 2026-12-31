# How short are the references, and are the short ones right? (exploratory)

Statements in the body of `reference`. Right: the official solution agrees with it on all its inputs. 95% bootstrap over problems.

| run | references read | median statements | only one statement | right, if one statement | right, if more | right | usable and right, of all turns |
|---|---|---|---|---|---|---|---|
| 7B, harness, held-out | 362 | 5 | 24% [17, 32] of 362 | 89% [79, 96] of 88 | 80% [73, 87] of 274 | 82% [76, 88] of 362 | 362 and 298 of 369 |
| 7B, OpenClaw skill, held-out | 242 | 1 | 57% [49, 66] of 242 | 47% [37, 58] of 139 | 65% [53, 77] of 103 | 55% [47, 63] of 242 | 233 and 133 of 369 |
| 7B, OpenClaw skill, second version, held-out | 308 | 1 | 58% [50, 66] of 308 | 47% [36, 58] of 178 | 60% [48, 72] of 130 | 53% [44, 61] of 308 | 299 and 162 of 369 |
| Haiku, OpenClaw skill, held-out | 367 | 8 | 1% [0, 2] of 367 | 100% [100, 100] of 3 | 94% [90, 97] of 364 | 94% [90, 97] of 367 | 367 and 345 of 369 |
| 7B, harness, pilot | 119 | 6 | 18% [8, 31] of 119 | 64% [27, 100] of 22 | 85% [75, 93] of 97 | 81% [70, 90] of 119 | 118 and 96 of 120 |
| 7B, OpenClaw with the prompt in the message, pilot | 110 | 6 | 21% [8, 34] of 110 | 74% [40, 100] of 23 | 86% [76, 95] of 87 | 84% [73, 93] of 110 | 105 and 92 of 120 |
| 7B, OpenClaw after the skill is loaded, pilot | 118 | 4 | 46% [31, 61] of 118 | 48% [26, 69] of 54 | 77% [64, 88] of 64 | 64% [52, 75] of 118 | 118 and 75 of 120 |
| 7B, OpenClaw after the skill is loaded, plain steps asked for, pilot | 118 | 6 | 8% [1, 16] of 118 | 67% [0, 100] of 9 | 75% [63, 86] of 109 | 75% [63, 85] of 118 | 113 and 88 of 120 |
| 7B, OpenClaw agent with AGENTS.md, pilot | 93 | 6 | 23% [10, 36] of 93 | 86% [62, 100] of 21 | 85% [72, 95] of 72 | 85% [75, 94] of 93 | 93 and 79 of 120 |
| 7B, OpenClaw agent with AGENTS.md, pilot, first run | 86 | 5.5 | 23% [10, 38] of 86 | 85% [62, 100] of 20 | 83% [70, 95] of 66 | 84% [73, 93] of 86 | 86 and 72 of 120 |
| 7B, OpenClaw agent with AGENTS.md, pilot, the task's function name accepted | 117 | 6 | 21% [9, 34] of 117 | 88% [67, 100] of 25 | 84% [73, 92] of 92 | 85% [76, 92] of 117 | 117 and 99 of 120 |
| 7B, OpenClaw skill, third version, held-out | 365 | 5 | 6% [3, 9] of 365 | 38% [16, 65] of 21 | 67% [59, 74] of 344 | 65% [58, 72] of 365 | 355 and 238 of 369 |
| 7B, OpenClaw agent with AGENTS.md, held-out | 355 | 5 | 23% [16, 31] of 355 | 81% [67, 92] of 83 | 78% [71, 85] of 272 | 79% [73, 85] of 355 | 344 and 280 of 369 |

The same problem and seed: 7B, harness, held-out, then 7B, OpenClaw skill, held-out (seeds 0 and 2).

| statements | references | right in the first | right in the second | lost |
|---|---|---|---|---|
| more, then more | 95 | 72 | 60 | 18 |
| more, then one | 80 | 68 | 22 | 47 |
| one, then more | 2 | 2 | 2 | 0 |
| one, then one | 55 | 49 | 41 | 10 |

Right references out of all turns, an unusable reply counted as not right.

| first | second | right in the first | right in the second | difference |
|---|---|---|---|---|
| 7B, OpenClaw agent with AGENTS.md, pilot | 7B, OpenClaw after the skill is loaded, pilot | 66% | 62% | +3 points [-10, 17] |
| 7B, OpenClaw agent with AGENTS.md, pilot, first run | 7B, OpenClaw after the skill is loaded, pilot | 60% | 62% | -2 points [-17, 12] |
| 7B, OpenClaw agent with AGENTS.md, pilot | 7B, harness, pilot | 66% | 80% | -14 points [-22, -7] |
| 7B, OpenClaw agent with AGENTS.md, pilot, the task's function name accepted | 7B, OpenClaw after the skill is loaded, pilot | 82% | 62% | +20 points [5, 35] |
| 7B, OpenClaw agent with AGENTS.md, pilot, the task's function name accepted | 7B, OpenClaw after the skill is loaded, plain steps asked for, pilot | 82% | 73% | +9 points [-2, 21] |
| 7B, OpenClaw agent with AGENTS.md, pilot, the task's function name accepted | 7B, harness, pilot | 82% | 80% | +3 points [-5, 10] |
| 7B, OpenClaw after the skill is loaded, plain steps asked for, pilot | 7B, OpenClaw after the skill is loaded, pilot | 73% | 62% | +11 points [1, 22] |
| 7B, OpenClaw after the skill is loaded, plain steps asked for, pilot | 7B, harness, pilot | 73% | 80% | -7 points [-17, 3] |
| 7B, OpenClaw after the skill is loaded, pilot | 7B, harness, pilot | 62% | 80% | -18 points [-30, -5] |
| 7B, OpenClaw skill, third version, held-out | 7B, OpenClaw skill, second version, held-out | 64% | 44% | +21 points [14, 27] |
| 7B, OpenClaw skill, third version, held-out | 7B, harness, held-out | 64% | 81% | -16 points [-22, -10] |
| 7B, OpenClaw agent with AGENTS.md, held-out | 7B, OpenClaw skill, third version, held-out | 76% | 64% | +11 points [5, 18] |
| 7B, OpenClaw agent with AGENTS.md, held-out | 7B, harness, held-out | 76% | 81% | -5 points [-10, -0] |
