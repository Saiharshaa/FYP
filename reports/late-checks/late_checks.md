# Later checks (exploratory, 2026-12-23)

Added after an outside reading of the report. They use logged runs only.

## The 7B's reference against its reading on every problem

| Problems | n | MCC | false accepts | false rejects |
|---|---|---|---|---|
| all | 539 | +0.13 [+0.08, +0.18] | -0.28 [-0.32, -0.24] | +0.09 [+0.06, +0.12] |
| HumanEval+ | 163 | +0.22 [+0.12, +0.32] | -0.34 [-0.43, -0.26] | +0.05 [+0.00, +0.09] |
| MBPP+ | 376 | +0.10 [+0.03, +0.16] | -0.25 [-0.30, -0.21] | +0.11 [+0.06, +0.15] |
| LiveCodeBench, code of both generators, seed 0 | 50 | +0.02 [-0.14, +0.18] | -0.07 [-0.16, +0.03] | +0.07 [-0.07, +0.23] |

On LiveCodeBench 51 of 147 references were right (35%), 85 wrong and 11 unusable. Right means that it accepts at least one of Haiku's correct candidates.

## How often a reference must be right to match reading

| Verifier | needed [95% CI] | right | margin [95% CI] |
|---|---|---|---|
| Qwen 7B, held-out | 53% [28%, 67%] | 81% | +0.28 [+0.12, +0.54] |
| Qwen 7B, MBPP+ | 56% [22%, 73%] | 66% | +0.10 [-0.09, +0.46] |
| Qwen 14B, pilot | 67% [28%, 93%] | 87% | +0.19 [-0.10, +0.63] |
| DeepSeek, held-out | 43% [21%, 59%] | 57% | +0.14 [-0.03, +0.35] |
| Claude Haiku, held-out | 97% [89%, 108%] | 91% | -0.07 [-0.17, +0.03] |
| Claude Sonnet, held-out | 96% [88%, 106%] | 94% | -0.03 [-0.13, +0.07] |
| Claude Opus, held-out | 99% [64%, 160%] | 97% | -0.02 [-0.64, +0.34] |
| Claude Opus, MBPP+ | 89% [58%, 108%] | 89% | +0.00 [-0.19, +0.31] |
| Qwen 7B, MBPP+ unused | 49% [33%, 62%] | 61% | +0.11 [-0.02, +0.28] |
| Qwen 14B, MBPP+ unused | 68% [59%, 76%] | 72% | +0.04 [-0.05, +0.14] |
| DeepSeek, MBPP+ unused | 17% [-9%, 34%] | 58% | +0.41 [+0.24, +0.66] |
| Qwen 14B, held-out | 80% [67%, 92%] | 80% | +0.00 [-0.14, +0.15] |
| Qwen 7B, LiveCodeBench | 41% [29%, 52%] | 35% | -0.06 [-0.20, +0.08] |

Qwen 7B, held-out, with CORRECT first in the reading prompt (descriptive): total error of reading 0.74, needed 32% [-3%, 49%], margin +0.49 [+0.31, +0.85].
Qwen 7B, MBPP+, with CORRECT first in the reading prompt (descriptive): total error of reading 0.73, needed 32% [-19%, 52%], margin +0.34 [+0.12, +0.88].
Qwen 14B, pilot, with CORRECT first in the reading prompt (descriptive): total error of reading 0.75, needed 25% [-36%, 68%], margin +0.61 [+0.21, +1.25].
DeepSeek, held-out, with CORRECT first in the reading prompt (descriptive): total error of reading 0.63, needed 48% [31%, 62%], margin +0.08 [-0.06, +0.26].
Qwen 14B, MBPP+ unused, with CORRECT first in the reading prompt (descriptive): total error of reading 0.51, needed 64% [56%, 72%], margin +0.08 [-0.01, +0.19].
DeepSeek, MBPP+ unused, with CORRECT first in the reading prompt (descriptive): total error of reading 0.60, needed 56% [39%, 68%], margin +0.02 [-0.11, +0.19].
Qwen 14B, held-out, with CORRECT first in the reading prompt (descriptive): total error of reading 0.44, needed 67% [53%, 76%], margin +0.14 [+0.02, +0.28].

## Whose mistake is a false accept?

Share of the reference's false accepts whose reference was wrong too. The others had a right reference and inputs that missed the bug.

| Verifier | references right / wrong / unusable | false accepts | with a wrong reference [95% CI] | from problems (wrong / right reference) |
|---|---|---|---|---|
| Qwen 7B, held-out | 298 / 64 / 7 | 235 | 53% [30%, 76%] | 14 / 19 |
| Qwen 7B, MBPP+ | 198 / 71 / 31 | 249 | 61% [38%, 81%] | 16 / 11 |
| Qwen 14B, pilot | 104 / 15 / 1 | 71 | 15% [0%, 61%] | 2 / 7 |
| DeepSeek, held-out | 209 / 74 / 86 | 209 | 52% [26%, 80%] | 14 / 16 |
| Claude Haiku, held-out | 335 / 34 / 0 | 90 | 0% [0%, 0%] | 0 / 7 |
| Claude Sonnet, held-out | 346 / 22 / 1 | 100 | 33% [0%, 79%] | 2 / 6 |
| Claude Opus, held-out | 359 / 9 / 1 | 98 | 10% [0%, 27%] | 1 / 9 |
| Claude Opus, MBPP+ | 267 / 32 / 1 | 183 | 27% [1%, 54%] | 4 / 12 |
| Qwen 7B, MBPP+ unused | 503 / 250 / 75 | 690 | 58% [43%, 73%] | 39 / 27 |
| Qwen 14B, MBPP+ unused | 200 / 67 / 9 | 217 | 52% [35%, 70%] | 24 / 23 |
| DeepSeek, MBPP+ unused | 160 / 66 / 50 | 212 | 48% [30%, 66%] | 22 / 23 |
| Qwen 14B, held-out | 99 / 22 / 2 | 75 | 56% [26%, 85%] | 10 / 11 |

Incorrect code accepted by wrong references minus right ones, in points: Qwen 7B, MBPP+ unused +3 [-9, 14]; Qwen 14B, MBPP+ unused +8 [-3, 20]; DeepSeek, MBPP+ unused +0 [-13, 14]; Qwen 14B, held-out +19 [0, 40].

## Repair loop without a verifier (estimate, not run)

Sending every answer back twice would solve about 163 of 173 problems (153 to 167), with 3 calls per problem. 2 of 161 repairs of correct code broke it. The pipelines with a verifier solved 160 (none), 167 (oracle), 162 (7b-read), 165 (7b-ref), 166 (opus-read), 164 (opus-ref).

## DeepSeek, three reference runs against one run of reading

MCC +0.15 [+0.04, +0.27].

## MBPP+ problems that the benchmark compares more leniently

EvalPlus accepts any order of items, or any result other than None, on 10 problems. The harness asks for equal outputs.

| Problems | special | false rejects of the 7B's reference | on special problems | MCC gain | MCC gain without them |
|---|---|---|---|---|---|
| first 100 | 3 | 311 | 6 | +0.10 [-0.03, +0.23] | +0.09 [-0.04, +0.22] |
| 276 unused | 7 | 985 | 54 | +0.09 [+0.02, +0.16] | +0.10 [+0.03, +0.17] |

## The 14B against the 7B on the 276 unused MBPP+ problems (seed 0)

| | MCC, 14B | MCC, 7B | MCC difference | false accepts | false rejects |
|---|---|---|---|---|---|
| reading | 0.53 | 0.48 | +0.05 [-0.02, +0.11] | -0.13 [-0.18, -0.08] | +0.06 [+0.02, +0.09] |
| reference | 0.63 | 0.62 | +0.01 [-0.06, +0.09] | -0.00 [-0.05, +0.04] | -0.01 [-0.07, +0.05] |
| reading, CORRECT first | 0.56 | 0.31 | +0.26 [+0.21, +0.30] | -0.31 [-0.36, -0.26] | +0.01 [+0.00, +0.02] |

What the reference adds to the MCC, 14B minus 7B: -0.04 [-0.12, +0.06], or -0.24 [-0.33, -0.16] over reading with CORRECT listed first.

## The 14B against the 7B on the 123 held-out HumanEval+ problems (seed 0)

| | MCC, 14B | MCC, 7B | MCC difference | false accepts | false rejects |
|---|---|---|---|---|---|
| reading | 0.69 | 0.53 | +0.16 [+0.06, +0.25] | -0.34 [-0.42, -0.25] | +0.11 [+0.05, +0.16] |
| reference | 0.74 | 0.76 | -0.02 [-0.12, +0.08] | -0.01 [-0.08, +0.05] | +0.02 [-0.04, +0.09] |
| reading, CORRECT first | 0.63 | 0.40 | +0.22 [+0.14, +0.30] | -0.34 [-0.42, -0.26] | +0.03 [+0.01, +0.06] |

What the reference adds to the MCC, 14B minus 7B: -0.18 [-0.31, -0.04], or -0.24 [-0.37, -0.11] over reading with CORRECT listed first.

## Choosing one of ten candidates, 276 unused MBPP+ problems

Share of the possible gain captured (0 is random choice, 1 a perfect oracle).

| Verifier | seeds | reading | reference | reference minus reading |
|---|---|---|---|---|
| 7B | 3 | 0.31 [0.22, 0.41] | 0.49 [0.39, 0.60] | +0.19 [+0.07, +0.30] |
| 14B | 1 | 0.45 [0.33, 0.57] | 0.55 [0.43, 0.68] | +0.10 [-0.04, +0.26] |
| DeepSeek | 1 | 0.07 [-0.00, 0.15] | 0.40 [0.27, 0.53] | +0.33 [+0.18, +0.48] |

Reading with CORRECT listed first (seed 0): 7B 0.12 [0.06, 0.17]; 14B 0.39 [0.29, 0.49]; DeepSeek 0.28 [0.19, 0.38].

A majority vote over the 7B's three seeds: reading, MCC 0.50 single and 0.50 by vote; reference, MCC 0.59 single and 0.62 by vote.

The same on the 123 held-out HumanEval+ problems:

| Verifier | seeds, reading / reference | reading | reference | reference minus reading |
|---|---|---|---|---|
| 7B | 3 / 3 | 0.25 [0.12, 0.39] | 0.69 [0.55, 0.80] | +0.44 [+0.26, +0.60] |
| 14B | 1 / 1 | 0.37 [0.22, 0.52] | 0.68 [0.49, 0.83] | +0.31 [+0.04, +0.55] |
| DeepSeek | 1 / 3 | 0.09 [-0.03, 0.21] | 0.37 [0.24, 0.50] | +0.28 [+0.12, +0.45] |

## Crashes against wrong outputs

Share of incorrect code accepted. Obvious bugs fail the benchmark's original tests, subtle ones only the stricter tests.

| Verifier, problems | Strategy | crashes | wrong outputs | crashes minus wrong outputs, points | obvious: crash / wrong | subtle: crash / wrong | crashes that are subtle |
|---|---|---|---|---|---|---|---|
| Qwen 7B, HumanEval+ | reading | 33% | 55% | -22 [-40, -3] | 31% / 51% | 83% / 86% | 2 of 86 |
| Qwen 7B, HumanEval+ | reference | 3% | 20% | -17 [-25, -10] | 2% / 16% | 33% / 56% | 2 of 86 |
| Qwen 7B, MBPP+ first 100 | reading | 58% | 43% | +15 [-15, +39] | 44% / 28% | 100% / 93% | 16 of 65 |
| Qwen 7B, MBPP+ first 100 | reference | 9% | 20% | -10 [-27, +8] | 0% / 8% | 38% / 57% | 16 of 65 |
| Qwen 7B, MBPP+ unused | reading | 53% | 42% | +10 [-4, +25] | 36% / 33% | 84% / 82% | 88 of 251 |
| Qwen 7B, MBPP+ unused | reference | 27% | 18% | +9 [-6, +24] | 10% / 10% | 59% / 55% | 88 of 251 |
| Qwen 14B, MBPP+ unused | reading | 45% | 28% | +18 [+2, +32] | 26% / 17% | 80% / 71% | 88 of 251 |
| Qwen 14B, MBPP+ unused | reference | 30% | 16% | +14 [-3, +30] | 6% / 7% | 75% / 56% | 88 of 251 |
| DeepSeek, MBPP+ unused | reading | 5% | 3% | +2 [-3, +8] | 4% / 1% | 7% / 10% | 88 of 251 |
| DeepSeek, MBPP+ unused | reference | 31% | 15% | +15 [+0, +30] | 13% / 9% | 64% / 42% | 88 of 251 |
