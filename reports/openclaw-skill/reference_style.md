# How short are the references, and are the short ones right? (exploratory)

Statements in the body of `reference`. Right: the official solution agrees with it on all its inputs. 95% bootstrap over problems.

| run | references read | median statements | only one statement | right, if one statement | right, if more | right |
|---|---|---|---|---|---|---|
| 7B, harness, held-out | 362 | 5 | 24% [17, 32] of 362 | 89% [79, 96] of 88 | 80% [73, 87] of 274 | 82% [76, 88] of 362 |
| 7B, OpenClaw skill, held-out | 242 | 1 | 57% [49, 66] of 242 | 47% [37, 58] of 139 | 65% [53, 77] of 103 | 55% [47, 63] of 242 |
| Haiku, OpenClaw skill, held-out | 367 | 8 | 1% [0, 2] of 367 | 100% [100, 100] of 3 | 94% [90, 97] of 364 | 94% [90, 97] of 367 |
| 7B, harness, pilot | 119 | 6 | 18% [8, 31] of 119 | 64% [27, 100] of 22 | 85% [75, 93] of 97 | 81% [70, 90] of 119 |
| 7B, OpenClaw with the prompt in the message, pilot | 110 | 6 | 21% [8, 34] of 110 | 74% [40, 100] of 23 | 86% [76, 95] of 87 | 84% [73, 93] of 110 |

The same problem and seed: 7B, harness, held-out, then 7B, OpenClaw skill, held-out (seeds 0 and 2).

| statements | references | right in the first | right in the second | lost |
|---|---|---|---|---|
| more, then more | 95 | 72 | 60 | 18 |
| more, then one | 80 | 68 | 22 | 47 |
| one, then more | 2 | 2 | 2 | 0 |
| one, then one | 55 | 49 | 41 | 10 |
