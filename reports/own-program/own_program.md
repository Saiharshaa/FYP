# The verifier's own program against picking one of ten candidates (exploratory)

Share of problems that end with a correct program, in percent. Differences in points with 95% intervals over problems.

| Verifier, problems | own program | picked with its reference | the same, own program if none is accepted | picked by reading | random | best possible | own minus picked with reference | fallback minus own | own minus best possible |
|---|---|---|---|---|---|---|---|---|---|
| Qwen 7B, held-out | 82.1 | 74.7 | 80.8 | 65.5 | 60.1 | 81.3 | +7.4 [+2.0, +13.1] | -1.3 [-4.3, +1.7] | +0.8 [-5.4, +7.3] |
| Qwen 7B, MBPP+ | 69.0 | 66.2 | 68.4 | 61.5 | 57.5 | 73.0 | +2.8 [-2.5, +8.4] | -0.6 [-3.6, +2.0] | -4.0 [-11.0, +3.0] |
| Qwen 7B, MBPP+ unused | 70.4 | 67.4 | 69.3 | 64.2 | 58.9 | 76.1 | +3.1 [+0.0, +6.2] | -1.1 [-2.8, +0.4] | -5.7 [-9.5, -1.9] |
| Qwen 14B, pilot | 89.2 | 84.4 | 88.6 | 75.9 | 67.5 | 90.0 | +4.7 [-3.7, +14.6] | -0.6 [-7.1, +5.5] | -0.8 [-10.0, +9.2] |
| Qwen 14B, held-out | 81.3 | 74.4 | 81.0 | 67.9 | 60.1 | 81.3 | +6.9 [+0.1, +13.7] | -0.3 [-4.5, +4.1] | +0.0 [-7.3, +7.3] |
| Qwen 14B, MBPP+ unused | 74.6 | 68.4 | 73.6 | 66.6 | 58.9 | 76.1 | +6.3 [+2.3, +10.2] | -1.1 [-3.0, +0.7] | -1.4 [-6.2, +3.3] |
| DeepSeek, held-out | 69.9 | 67.8 | 69.7 | 61.9 | 60.1 | 81.3 | +2.1 [-3.7, +7.9] | -0.3 [-2.8, +2.0] | -11.4 [-18.7, -4.1] |
| DeepSeek, MBPP+ unused | 64.5 | 65.8 | 65.3 | 60.2 | 58.9 | 76.1 | -1.3 [-5.4, +2.8] | +0.8 [-0.7, +2.5] | -11.6 [-16.7, -6.5] |
| Claude Haiku, held-out | 80.5 | 78.4 | 88.6 | 78.3 | 60.1 | 81.3 | +2.1 [-5.9, +10.0] | +8.1 [+3.4, +13.2] | -0.8 [-9.5, +7.9] |
| Claude Sonnet, held-out | 87.5 | 79.7 | 89.7 | 79.1 | 60.1 | 81.3 | +7.9 [+0.4, +15.3] | +2.2 [-2.1, +6.9] | +6.2 [-1.4, +13.8] |
| Claude Opus, held-out | 90.2 | 79.6 | 92.1 | 79.2 | 60.1 | 81.3 | +10.6 [+3.5, +17.8] | +1.9 [-1.9, +6.0] | +8.9 [+1.6, +16.3] |
| Claude Opus, MBPP+ | 85.7 | 69.1 | 84.7 | 69.7 | 57.5 | 73.0 | +16.6 [+8.5, +25.1] | -1.0 [-4.6, +2.5] | +12.7 [+4.3, +21.7] |

## Does right on its own inputs mean correct?

References that pass all of the benchmark's tests, by their state in the verdicts.

| Verifier, problems | right on its inputs | wrong on its inputs | unusable |
|---|---|---|---|
| Qwen 7B, held-out | 283 of 298 (95%) | 15 of 64 (23%) | 5 of 7 (71%) |
| Qwen 7B, MBPP+ | 177 of 198 (89%) | 11 of 71 (15%) | 19 of 31 (61%) |
| Qwen 7B, MBPP+ unused | 463 of 503 (92%) | 68 of 250 (27%) | 52 of 75 (69%) |
| Qwen 14B, pilot | 97 of 104 (93%) | 9 of 15 (60%) | 1 of 1 (100%) |
| Qwen 14B, held-out | 94 of 99 (95%) | 4 of 22 (18%) | 2 of 2 (100%) |
| Qwen 14B, MBPP+ unused | 183 of 200 (92%) | 15 of 67 (22%) | 8 of 9 (89%) |
| DeepSeek, held-out | 194 of 209 (93%) | 10 of 74 (14%) | 54 of 86 (63%) |
| DeepSeek, MBPP+ unused | 140 of 160 (88%) | 12 of 66 (18%) | 26 of 50 (52%) |
| Claude Haiku, held-out | 285 of 335 (85%) | 12 of 34 (35%) | 0 of 0 |
| Claude Sonnet, held-out | 317 of 346 (92%) | 6 of 22 (27%) | 0 of 1 (0%) |
| Claude Opus, held-out | 332 of 359 (92%) | 1 of 9 (11%) | 0 of 1 (0%) |
| Claude Opus, MBPP+ | 243 of 267 (91%) | 13 of 32 (41%) | 1 of 1 (100%) |
