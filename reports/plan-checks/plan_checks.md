# Plan checks (exploratory, post hoc)

## Subtle vs obvious bugs: incorrect code accepted (%)

| Verifier | Strategy | n subtle (problems) | n obvious | subtle | obvious | difference | without timeouts |
|---|---|---|---|---|---|---|---|
| Qwen 1.5B, pilot | diffref-v2 | 19 (5) | 111 | 0.0 [0.0, 0.0] | 8.1 [2.2, 16.4] | -8.1 [-16.3, -2.1] | -8.3 [-17.0, -2.1] |
| Qwen 1.5B, pilot | direct | 19 (5) | 111 | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| Qwen 1.5B, pilot | direct-swapped | 19 (5) | 111 | 100.0 [100.0, 100.0] | 99.1 [96.6, 100.0] | 0.9 [0.0, 3.6] | 0.9 [0.0, 3.5] |
| Qwen 1.5B, pilot | reason | 19 (5) | 111 | 89.5 [73.8, 98.6] | 77.8 [70.7, 86.0] | 11.7 [-8.9, 24.8] | 16.5 [-13.9, 26.3] |
| Qwen 1.5B, pilot | selftest-v2 | 19 (5) | 111 | 29.8 [0.0, 82.5] | 1.2 [0.0, 4.0] | 28.6 [-2.3, 84.2] | -1.2 [-4.1, 0.0] |
| Qwen 14B, pilot | diffref-v2 | 19 (5) | 111 | 86.0 [40.0, 100.0] | 6.6 [0.9, 13.7] | 79.4 [3.4, 95.7] | 71.0 [-8.4, 95.3] |
| Qwen 14B, pilot | direct | 19 (5) | 111 | 94.7 [70.0, 100.0] | 60.4 [42.1, 75.5] | 34.4 [2.5, 53.9] | 31.1 [-60.4, 51.9] |
| Qwen 14B, pilot | direct-swapped | 19 (5) | 111 | 68.4 [18.2, 95.7] | 18.0 [5.3, 34.0] | 50.4 [-17.0, 82.4] | 56.7 [-30.1, 86.5] |
| Qwen 14B, pilot | selftest-v2 | 19 (5) | 111 | 7.0 [0.0, 33.3] | 0.0 [0.0, 0.0] | 7.0 [0.0, 44.4] | 0.0 [0.0, 0.0] |
| DeepSeek, held-out | diffref-v2 | 52 (15) | 439 | 21.2 [8.5, 37.6] | 13.4 [7.0, 20.9] | 7.8 [-7.8, 26.3] | 11.1 [-6.3, 32.2] |
| DeepSeek, held-out | direct | 52 (15) | 439 | 69.2 [40.0, 90.6] | 46.7 [36.2, 57.1] | 22.5 [-10.6, 47.1] | 31.1 [2.1, 51.3] |
| DeepSeek, held-out | direct-swapped | 52 (15) | 439 | 17.3 [3.1, 30.4] | 3.4 [1.4, 5.7] | 13.9 [-1.0, 28.2] | 16.6 [0.3, 31.0] |
| DeepSeek, held-out | selftest-v2 | 52 (15) | 439 | 0.6 [0.0, 2.4] | 1.2 [0.2, 2.5] | -0.6 [-1.6, 0.6] | -0.5 [-1.5, 1.3] |
| Qwen 7B, HumanEval+ | diffref-v2 | 71 (20) | 550 | 54.5 [28.6, 76.4] | 13.6 [7.6, 20.3] | 40.8 [14.2, 63.8] | 41.3 [9.4, 68.2] |
| Qwen 7B, HumanEval+ | direct | 71 (20) | 550 | 97.7 [93.7, 100.0] | 73.2 [65.7, 80.2] | 24.4 [16.2, 32.6] | 24.9 [16.2, 33.1] |
| Qwen 7B, HumanEval+ | direct-swapped | 71 (20) | 550 | 86.4 [74.5, 94.2] | 48.3 [39.4, 57.2] | 38.1 [22.3, 51.0] | 37.7 [19.1, 51.5] |
| Qwen 7B, HumanEval+ | reason | 19 (5) | 111 | 75.4 [68.1, 91.7] | 85.0 [77.5, 91.1] | -9.5 [-19.1, 15.3] | -10.3 [-20.0, 19.6] |
| Qwen 7B, HumanEval+ | selftest-v2 | 71 (20) | 550 | 22.1 [7.4, 43.1] | 1.6 [0.5, 2.9] | 20.5 [4.7, 41.6] | 6.6 [0.0, 19.5] |
| Qwen 7B, MBPP+ | diffref-v2 | 112 (23) | 313 | 55.1 [31.8, 74.6] | 6.8 [2.7, 11.4] | 48.2 [23.9, 69.4] | 47.3 [21.6, 70.6] |
| Qwen 7B, MBPP+ | direct | 112 (23) | 313 | 100.0 [100.0, 100.0] | 63.3 [52.9, 73.1] | 36.7 [27.4, 46.4] | 36.7 [27.3, 46.1] |
| Qwen 7B, MBPP+ | direct-swapped | 112 (23) | 313 | 94.9 [88.3, 99.0] | 30.0 [19.9, 40.7] | 64.9 [52.6, 74.9] | 64.2 [51.7, 74.8] |
| Qwen 7B, MBPP+ | selftest-v2 | 112 (23) | 313 | 22.6 [11.1, 36.8] | 0.1 [0.0, 0.4] | 22.5 [9.7, 37.4] | 22.1 [9.3, 39.0] |
| Claude Haiku, held-out | diffref-v2 | 52 (15) | 439 | 35.9 [4.3, 65.5] | 2.6 [0.0, 7.2] | 33.3 [1.1, 66.9] | 25.6 [-1.4, 62.2] |
| Claude Haiku, held-out | direct-swapped | 52 (15) | 439 | 40.4 [10.0, 67.2] | 0.4 [0.0, 1.0] | 40.0 [9.8, 69.7] | 33.0 [6.7, 65.6] |
| Claude Sonnet, held-out | diffref-v2 | 52 (15) | 439 | 42.3 [10.3, 68.9] | 2.6 [0.0, 7.2] | 39.7 [5.9, 70.5] | 33.0 [2.9, 67.2] |
| Claude Sonnet, held-out | direct-swapped | 52 (15) | 439 | 60.9 [23.7, 82.9] | 0.2 [0.0, 0.8] | 60.7 [23.7, 84.1] | 56.8 [17.0, 82.2] |
| Claude Opus, held-out | diffref-v2 | 52 (15) | 439 | 43.6 [7.7, 71.2] | 2.3 [0.0, 6.9] | 41.3 [4.2, 69.5] | 48.1 [6.4, 76.4] |
| Claude Opus, held-out | direct-swapped | 52 (15) | 439 | 55.8 [15.1, 79.6] | 0.2 [0.0, 0.8] | 55.5 [14.3, 81.0] | 50.9 [9.9, 79.4] |
| Claude Opus, MBPP+ | diffref-v2 | 112 (23) | 313 | 51.8 [26.9, 72.0] | 1.0 [0.0, 2.6] | 50.8 [26.3, 72.6] | 49.7 [23.5, 73.7] |
| Claude Opus, MBPP+ | direct-swapped | 112 (23) | 313 | 56.8 [34.9, 76.7] | 0.5 [0.0, 1.3] | 56.3 [34.3, 76.1] | 49.1 [24.8, 71.6] |

## By problem difficulty (%)

| Verifier | Strategy | Difficulty | problems | FAR | FRR |
|---|---|---|---|---|---|
| Qwen 1.5B, pilot | diffref-v2 | hard (0-3 of 10 correct) | 10 | 6.3 [0.0, 16.7] | 100.0 [100.0, 100.0] |
| Qwen 1.5B, pilot | diffref-v2 | medium (4-7) | 4 | 9.5 [0.0, 22.2] | 49.1 [12.1, 100.0] |
| Qwen 1.5B, pilot | diffref-v2 | easy (8-10) | 26 | 7.0 [0.0, 15.2] | 77.3 [66.5, 87.1] |
| Qwen 1.5B, pilot | direct | hard (0-3 of 10 correct) | 10 | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] |
| Qwen 1.5B, pilot | direct | medium (4-7) | 4 | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] |
| Qwen 1.5B, pilot | direct | easy (8-10) | 26 | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] |
| Qwen 1.5B, pilot | direct-swapped | hard (0-3 of 10 correct) | 10 | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] |
| Qwen 1.5B, pilot | direct-swapped | medium (4-7) | 4 | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] |
| Qwen 1.5B, pilot | direct-swapped | easy (8-10) | 26 | 94.7 [81.2, 100.0] | 7.1 [0.8, 16.2] |
| Qwen 1.5B, pilot | reason | hard (0-3 of 10 correct) | 10 | 78.9 [68.8, 88.5] | 20.0 [6.7, 30.6] |
| Qwen 1.5B, pilot | reason | medium (4-7) | 4 | 77.8 [69.4, 88.9] | 8.8 [0.0, 16.0] |
| Qwen 1.5B, pilot | reason | easy (8-10) | 26 | 84.2 [74.1, 93.0] | 15.8 [10.6, 21.7] |
| Qwen 1.5B, pilot | selftest-v2 | hard (0-3 of 10 correct) | 10 | 5.6 [0.0, 16.9] | 96.7 [85.7, 100.0] |
| Qwen 1.5B, pilot | selftest-v2 | medium (4-7) | 4 | 6.3 [0.0, 16.7] | 93.0 [75.0, 100.0] |
| Qwen 1.5B, pilot | selftest-v2 | easy (8-10) | 26 | 3.5 [0.0, 10.5] | 77.6 [67.5, 87.0] |
| Qwen 14B, pilot | diffref-v2 | hard (0-3 of 10 correct) | 10 | 23.3 [6.4, 44.9] | 10.0 [0.0, 25.0] |
| Qwen 14B, pilot | diffref-v2 | medium (4-7) | 4 | 1.6 [0.0, 6.7] | 0.0 [0.0, 0.0] |
| Qwen 14B, pilot | diffref-v2 | easy (8-10) | 26 | 12.3 [0.0, 33.3] | 9.5 [1.3, 19.4] |
| Qwen 14B, pilot | direct | hard (0-3 of 10 correct) | 10 | 71.1 [51.7, 88.0] | 10.0 [0.0, 23.1] |
| Qwen 14B, pilot | direct | medium (4-7) | 4 | 61.9 [20.8, 95.2] | 5.3 [0.0, 18.8] |
| Qwen 14B, pilot | direct | easy (8-10) | 26 | 42.1 [20.0, 64.7] | 10.0 [0.4, 21.3] |
| Qwen 14B, pilot | direct-swapped | hard (0-3 of 10 correct) | 10 | 23.3 [3.3, 47.3] | 50.0 [9.1, 90.0] |
| Qwen 14B, pilot | direct-swapped | medium (4-7) | 4 | 33.3 [0.0, 58.3] | 21.1 [0.0, 56.2] |
| Qwen 14B, pilot | direct-swapped | easy (8-10) | 26 | 26.3 [5.0, 50.0] | 16.2 [4.1, 30.5] |
| Qwen 14B, pilot | selftest-v2 | hard (0-3 of 10 correct) | 10 | 0.0 [0.0, 0.0] | 86.7 [55.6, 100.0] |
| Qwen 14B, pilot | selftest-v2 | medium (4-7) | 4 | 0.0 [0.0, 0.0] | 57.9 [16.7, 89.3] |
| Qwen 14B, pilot | selftest-v2 | easy (8-10) | 26 | 7.0 [0.0, 21.1] | 52.0 [36.6, 67.6] |
| DeepSeek, held-out | diffref-v2 | hard (0-3 of 10 correct) | 42 | 16.5 [8.8, 25.3] | 40.0 [23.2, 60.2] |
| DeepSeek, held-out | diffref-v2 | medium (4-7) | 19 | 5.2 [2.0, 9.5] | 59.2 [47.2, 71.2] |
| DeepSeek, held-out | diffref-v2 | easy (8-10) | 62 | 7.2 [0.0, 19.7] | 28.8 [21.8, 35.7] |
| DeepSeek, held-out | direct | hard (0-3 of 10 correct) | 42 | 53.0 [40.2, 65.4] | 25.7 [6.5, 46.4] |
| DeepSeek, held-out | direct | medium (4-7) | 19 | 32.5 [20.7, 44.9] | 18.7 [7.5, 31.7] |
| DeepSeek, held-out | direct | easy (8-10) | 62 | 43.5 [23.8, 65.2] | 12.6 [6.2, 20.2] |
| DeepSeek, held-out | direct-swapped | hard (0-3 of 10 correct) | 42 | 3.9 [1.3, 6.8] | 88.6 [75.7, 100.0] |
| DeepSeek, held-out | direct-swapped | medium (4-7) | 19 | 7.2 [1.2, 15.2] | 84.1 [69.0, 95.6] |
| DeepSeek, held-out | direct-swapped | easy (8-10) | 62 | 13.0 [0.0, 31.8] | 57.6 [47.3, 67.6] |
| DeepSeek, held-out | selftest-v2 | hard (0-3 of 10 correct) | 42 | 1.2 [0.1, 2.7] | 94.3 [84.8, 100.0] |
| DeepSeek, held-out | selftest-v2 | medium (4-7) | 19 | 1.2 [0.0, 2.6] | 71.3 [51.6, 89.3] |
| DeepSeek, held-out | selftest-v2 | easy (8-10) | 62 | 0.0 [0.0, 0.0] | 76.5 [67.2, 85.3] |
| Qwen 7B, HumanEval+ | diffref-v2 | hard (0-3 of 10 correct) | 52 | 21.3 [13.3, 29.8] | 20.7 [10.3, 32.6] |
| Qwen 7B, HumanEval+ | diffref-v2 | medium (4-7) | 23 | 6.4 [2.2, 11.9] | 13.8 [4.4, 26.1] |
| Qwen 7B, HumanEval+ | diffref-v2 | easy (8-10) | 88 | 13.5 [2.3, 28.1] | 8.2 [4.3, 12.7] |
| Qwen 7B, HumanEval+ | direct | hard (0-3 of 10 correct) | 52 | 79.3 [70.9, 86.4] | 3.0 [0.0, 8.0] |
| Qwen 7B, HumanEval+ | direct | medium (4-7) | 23 | 60.6 [44.4, 75.0] | 0.0 [0.0, 0.0] |
| Qwen 7B, HumanEval+ | direct | easy (8-10) | 88 | 77.0 [64.2, 89.4] | 0.1 [0.0, 0.3] |
| Qwen 7B, HumanEval+ | direct-swapped | hard (0-3 of 10 correct) | 52 | 56.5 [46.5, 67.1] | 11.1 [2.8, 21.3] |
| Qwen 7B, HumanEval+ | direct-swapped | medium (4-7) | 23 | 33.3 [19.8, 47.8] | 14.6 [4.1, 27.3] |
| Qwen 7B, HumanEval+ | direct-swapped | easy (8-10) | 88 | 57.1 [45.3, 69.0] | 2.7 [0.6, 5.6] |
| Qwen 7B, HumanEval+ | reason | hard (0-3 of 10 correct) | 10 | 87.4 [80.6, 94.3] | 6.7 [0.0, 15.4] |
| Qwen 7B, HumanEval+ | reason | medium (4-7) | 4 | 76.2 [55.6, 88.9] | 12.3 [0.0, 29.2] |
| Qwen 7B, HumanEval+ | reason | easy (8-10) | 26 | 73.7 [56.9, 86.7] | 5.7 [2.4, 9.6] |
| Qwen 7B, HumanEval+ | selftest-v2 | hard (0-3 of 10 correct) | 52 | 3.6 [1.1, 6.7] | 74.8 [60.7, 86.8] |
| Qwen 7B, HumanEval+ | selftest-v2 | medium (4-7) | 23 | 4.2 [0.9, 9.3] | 50.5 [37.8, 63.8] |
| Qwen 7B, HumanEval+ | selftest-v2 | easy (8-10) | 88 | 6.3 [0.0, 17.1] | 57.2 [48.9, 65.0] |
| Qwen 7B, MBPP+ | diffref-v2 | hard (0-3 of 10 correct) | 37 | 22.8 [12.7, 33.1] | 38.6 [20.8, 59.3] |
| Qwen 7B, MBPP+ | diffref-v2 | medium (4-7) | 8 | 1.7 [0.0, 5.4] | 26.0 [0.0, 56.4] |
| Qwen 7B, MBPP+ | diffref-v2 | easy (8-10) | 55 | 6.7 [0.0, 16.7] | 16.6 [9.1, 24.7] |
| Qwen 7B, MBPP+ | direct | hard (0-3 of 10 correct) | 37 | 72.5 [62.8, 80.9] | 0.0 [0.0, 0.0] |
| Qwen 7B, MBPP+ | direct | medium (4-7) | 8 | 75.2 [47.2, 96.0] | 0.0 [0.0, 0.0] |
| Qwen 7B, MBPP+ | direct | easy (8-10) | 55 | 75.2 [57.1, 93.1] | 0.3 [0.0, 0.9] |
| Qwen 7B, MBPP+ | direct-swapped | hard (0-3 of 10 correct) | 37 | 46.0 [33.1, 58.4] | 31.6 [0.0, 59.1] |
| Qwen 7B, MBPP+ | direct-swapped | medium (4-7) | 8 | 43.6 [20.4, 66.7] | 20.3 [5.1, 36.6] |
| Qwen 7B, MBPP+ | direct-swapped | easy (8-10) | 55 | 62.9 [44.4, 80.6] | 4.7 [1.4, 9.4] |
| Qwen 7B, MBPP+ | selftest-v2 | hard (0-3 of 10 correct) | 37 | 6.1 [1.8, 11.0] | 52.6 [25.8, 82.4] |
| Qwen 7B, MBPP+ | selftest-v2 | medium (4-7) | 8 | 0.0 [0.0, 0.0] | 48.0 [17.5, 77.3] |
| Qwen 7B, MBPP+ | selftest-v2 | easy (8-10) | 55 | 12.4 [1.1, 26.7] | 50.4 [39.3, 61.4] |
| Claude Haiku, held-out | diffref-v2 | hard (0-3 of 10 correct) | 42 | 7.1 [0.6, 14.7] | 10.5 [0.0, 29.3] |
| Claude Haiku, held-out | diffref-v2 | medium (4-7) | 19 | 2.0 [0.0, 4.9] | 8.1 [0.6, 19.7] |
| Claude Haiku, held-out | diffref-v2 | easy (8-10) | 62 | 4.3 [0.0, 15.0] | 10.6 [4.1, 18.3] |
| Claude Haiku, held-out | direct-swapped | hard (0-3 of 10 correct) | 42 | 5.3 [0.6, 11.7] | 8.6 [0.0, 20.4] |
| Claude Haiku, held-out | direct-swapped | medium (4-7) | 19 | 1.6 [0.0, 4.1] | 5.6 [0.0, 15.5] |
| Claude Haiku, held-out | direct-swapped | easy (8-10) | 62 | 4.3 [0.0, 15.0] | 4.8 [1.4, 8.9] |
| Claude Sonnet, held-out | diffref-v2 | hard (0-3 of 10 correct) | 42 | 8.4 [1.6, 15.9] | 8.6 [0.0, 27.3] |
| Claude Sonnet, held-out | diffref-v2 | medium (4-7) | 19 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| Claude Sonnet, held-out | diffref-v2 | easy (8-10) | 62 | 4.3 [0.0, 15.0] | 4.8 [0.6, 10.5] |
| Claude Sonnet, held-out | direct-swapped | hard (0-3 of 10 correct) | 42 | 7.5 [1.3, 15.3] | 2.9 [0.0, 9.1] |
| Claude Sonnet, held-out | direct-swapped | medium (4-7) | 19 | 0.8 [0.0, 2.4] | 3.7 [0.0, 11.2] |
| Claude Sonnet, held-out | direct-swapped | easy (8-10) | 62 | 13.0 [0.0, 34.6] | 1.1 [0.0, 2.8] |
| Claude Opus, held-out | diffref-v2 | hard (0-3 of 10 correct) | 42 | 8.1 [1.0, 16.0] | 8.6 [0.0, 27.3] |
| Claude Opus, held-out | diffref-v2 | medium (4-7) | 19 | 0.8 [0.0, 2.0] | 0.0 [0.0, 0.0] |
| Claude Opus, held-out | diffref-v2 | easy (8-10) | 62 | 4.3 [0.0, 15.0] | 2.9 [0.0, 7.2] |
| Claude Opus, held-out | direct-swapped | hard (0-3 of 10 correct) | 42 | 7.0 [0.6, 14.7] | 0.0 [0.0, 0.0] |
| Claude Opus, held-out | direct-swapped | medium (4-7) | 19 | 2.4 [0.0, 5.6] | 3.4 [0.0, 11.2] |
| Claude Opus, held-out | direct-swapped | easy (8-10) | 62 | 4.3 [0.0, 15.0] | 1.1 [0.1, 2.8] |
| Claude Opus, MBPP+ | diffref-v2 | hard (0-3 of 10 correct) | 37 | 16.5 [6.2, 28.0] | 21.1 [0.0, 45.0] |
| Claude Opus, MBPP+ | diffref-v2 | medium (4-7) | 8 | 0.0 [0.0, 0.0] | 12.2 [0.0, 39.5] |
| Claude Opus, MBPP+ | diffref-v2 | easy (8-10) | 55 | 8.6 [0.0, 22.9] | 3.6 [0.4, 7.6] |
| Claude Opus, MBPP+ | direct-swapped | hard (0-3 of 10 correct) | 37 | 17.8 [7.8, 28.2] | 15.8 [3.9, 29.6] |
| Claude Opus, MBPP+ | direct-swapped | medium (4-7) | 8 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| Claude Opus, MBPP+ | direct-swapped | easy (8-10) | 55 | 8.6 [0.0, 22.9] | 6.0 [0.6, 12.2] |

## Selection gain vs independent-error verifier

| Verifier | Strategy | FAR | FRR | J | gain observed | gain if errors independent |
|---|---|---|---|---|---|---|
| Qwen 1.5B, pilot | diffref-v2 | 6.9 | 76.2 | 0.17 | 0.06 | 0.34 |
| Qwen 1.5B, pilot | direct | 100.0 | 0.0 | 0.00 | 0.00 | 0.00 |
| Qwen 1.5B, pilot | direct-swapped | 99.2 | 6.3 | -0.06 | -0.00 | -0.02 |
| Qwen 1.5B, pilot | reason | 79.5 | 15.4 | 0.05 | -0.01 | 0.03 |
| Qwen 1.5B, pilot | selftest-v2 | 5.4 | 79.4 | 0.15 | 0.05 | 0.33 |
| Qwen 14B, pilot | diffref-v2 | 18.2 | 8.9 | 0.73 | 0.75 | 0.57 |
| Qwen 14B, pilot | direct | 65.4 | 9.6 | 0.25 | 0.30 | 0.13 |
| Qwen 14B, pilot | direct-swapped | 25.4 | 17.8 | 0.57 | 0.37 | 0.44 |
| Qwen 14B, pilot | selftest-v2 | 1.0 | 53.7 | 0.45 | 0.33 | 0.73 |
| DeepSeek, held-out | diffref-v2 | 14.2 | 33.7 | 0.52 | 0.37 | 0.53 |
| DeepSeek, held-out | direct | 49.1 | 14.1 | 0.37 | 0.26 | 0.21 |
| DeepSeek, held-out | direct-swapped | 4.9 | 62.9 | 0.32 | 0.09 | 0.54 |
| DeepSeek, held-out | selftest-v2 | 1.2 | 76.6 | 0.22 | 0.13 | 0.49 |
| Qwen 7B, HumanEval+ | diffref-v2 | 18.3 | 9.4 | 0.72 | 0.66 | 0.57 |
| Qwen 7B, HumanEval+ | direct | 76.0 | 0.2 | 0.24 | 0.16 | 0.11 |
| Qwen 7B, HumanEval+ | direct-swapped | 52.7 | 4.6 | 0.43 | 0.27 | 0.23 |
| Qwen 7B, HumanEval+ | reason | 83.6 | 6.2 | 0.10 | 0.08 | 0.05 |
| Qwen 7B, HumanEval+ | selftest-v2 | 3.9 | 57.2 | 0.39 | 0.27 | 0.62 |
| Qwen 7B, MBPP+ | diffref-v2 | 19.5 | 18.0 | 0.62 | 0.56 | 0.54 |
| Qwen 7B, MBPP+ | direct | 72.9 | 0.3 | 0.27 | 0.13 | 0.14 |
| Qwen 7B, MBPP+ | direct-swapped | 47.1 | 6.7 | 0.46 | 0.26 | 0.29 |
| Qwen 7B, MBPP+ | selftest-v2 | 6.0 | 50.3 | 0.44 | 0.31 | 0.65 |
| Claude Haiku, held-out | diffref-v2 | 6.1 | 10.2 | 0.84 | 0.86 | 0.80 |
| Claude Haiku, held-out | direct-swapped | 4.6 | 5.1 | 0.90 | 0.86 | 0.86 |
| Claude Sonnet, held-out | diffref-v2 | 6.8 | 4.3 | 0.89 | 0.92 | 0.81 |
| Claude Sonnet, held-out | direct-swapped | 6.7 | 1.5 | 0.92 | 0.90 | 0.82 |
| Claude Opus, held-out | diffref-v2 | 6.7 | 2.8 | 0.91 | 0.92 | 0.82 |
| Claude Opus, held-out | direct-swapped | 6.1 | 1.4 | 0.92 | 0.90 | 0.83 |
| Claude Opus, MBPP+ | diffref-v2 | 14.4 | 4.8 | 0.81 | 0.75 | 0.68 |
| Claude Opus, MBPP+ | direct-swapped | 15.4 | 5.9 | 0.79 | 0.79 | 0.66 |

## Confusion matrices (all complete seeds)

| Verifier | Strategy | seeds | TP | FP | TN | FN | accuracy | precision | recall | MCC |
|---|---|---|---|---|---|---|---|---|---|---|
| Qwen 1.5B, pilot | diffref-v2 | 3 | 193 | 27 | 363 | 617 | 46.3 | 87.7 | 23.8 | 0.20 |
| Qwen 1.5B, pilot | direct | 1 | 270 | 130 | 0 | 0 | 67.5 | 67.5 | 100.0 | 0.00 |
| Qwen 1.5B, pilot | direct-swapped | 1 | 253 | 129 | 1 | 17 | 63.5 | 66.2 | 93.7 | -0.12 |
| Qwen 1.5B, pilot | reason | 3 | 685 | 310 | 80 | 125 | 63.7 | 68.8 | 84.6 | 0.06 |
| Qwen 1.5B, pilot | selftest-v2 | 3 | 167 | 21 | 369 | 643 | 44.7 | 88.8 | 20.6 | 0.20 |
| Qwen 14B, pilot | diffref-v2 | 3 | 738 | 71 | 319 | 72 | 88.1 | 91.2 | 91.1 | 0.73 |
| Qwen 14B, pilot | direct | 1 | 244 | 85 | 45 | 26 | 72.2 | 74.2 | 90.4 | 0.31 |
| Qwen 14B, pilot | direct-swapped | 1 | 222 | 33 | 97 | 48 | 79.8 | 87.1 | 82.2 | 0.55 |
| Qwen 14B, pilot | selftest-v2 | 3 | 375 | 4 | 386 | 435 | 63.4 | 98.9 | 46.3 | 0.46 |
| DeepSeek, held-out | diffref-v2 | 3 | 1470 | 209 | 1264 | 747 | 74.1 | 87.6 | 66.3 | 0.51 |
| DeepSeek, held-out | direct | 1 | 635 | 241 | 250 | 104 | 72.0 | 72.5 | 85.9 | 0.40 |
| DeepSeek, held-out | direct-swapped | 1 | 274 | 24 | 467 | 465 | 60.2 | 91.9 | 37.1 | 0.37 |
| DeepSeek, held-out | selftest-v2 | 3 | 519 | 17 | 1456 | 1698 | 53.5 | 96.8 | 23.4 | 0.31 |
| Qwen 7B, HumanEval+ | diffref-v2 | 3 | 2741 | 341 | 1522 | 286 | 87.2 | 88.9 | 90.6 | 0.73 |
| Qwen 7B, HumanEval+ | direct | 3 | 3020 | 1416 | 447 | 7 | 70.9 | 68.1 | 99.8 | 0.40 |
| Qwen 7B, HumanEval+ | direct-swapped | 3 | 2888 | 981 | 882 | 139 | 77.1 | 74.6 | 95.4 | 0.51 |
| Qwen 7B, HumanEval+ | reason | 3 | 760 | 326 | 64 | 50 | 68.7 | 70.0 | 93.8 | 0.16 |
| Qwen 7B, HumanEval+ | selftest-v2 | 3 | 1297 | 73 | 1790 | 1730 | 63.1 | 94.7 | 42.8 | 0.42 |
| Qwen 7B, MBPP+ | diffref-v2 | 3 | 1414 | 249 | 1026 | 311 | 81.3 | 85.0 | 82.0 | 0.62 |
| Qwen 7B, MBPP+ | direct | 3 | 1720 | 930 | 345 | 5 | 68.8 | 64.9 | 99.7 | 0.41 |
| Qwen 7B, MBPP+ | direct-swapped | 3 | 1610 | 601 | 674 | 115 | 76.1 | 72.8 | 93.3 | 0.52 |
| Qwen 7B, MBPP+ | selftest-v2 | 3 | 858 | 77 | 1198 | 867 | 68.5 | 91.8 | 49.7 | 0.47 |
| Claude Haiku, held-out | diffref-v2 | 3 | 1991 | 90 | 1383 | 226 | 91.4 | 95.7 | 89.8 | 0.83 |
| Claude Haiku, held-out | direct-swapped | 3 | 2104 | 68 | 1405 | 113 | 95.1 | 96.9 | 94.9 | 0.90 |
| Claude Sonnet, held-out | diffref-v2 | 3 | 2122 | 100 | 1373 | 95 | 94.7 | 95.5 | 95.7 | 0.89 |
| Claude Sonnet, held-out | direct-swapped | 3 | 2183 | 98 | 1375 | 34 | 96.4 | 95.7 | 98.5 | 0.93 |
| Claude Opus, held-out | diffref-v2 | 3 | 2156 | 98 | 1375 | 61 | 95.7 | 95.7 | 97.2 | 0.91 |
| Claude Opus, held-out | direct-swapped | 3 | 2186 | 90 | 1383 | 31 | 96.7 | 96.0 | 98.6 | 0.93 |
| Claude Opus, MBPP+ | diffref-v2 | 3 | 1643 | 183 | 1092 | 82 | 91.2 | 90.0 | 95.2 | 0.82 |
| Claude Opus, MBPP+ | direct-swapped | 3 | 1624 | 196 | 1079 | 101 | 90.1 | 89.2 | 94.1 | 0.80 |

## Who wrote the bug, within subtle and obvious groups (seed 0, held-out + LCB)

| Verifier | Strategy | Generator | Group | n (problems) | accepted % |
|---|---|---|---|---|---|
| Qwen 7B | direct-swapped | 1.5B | subtle | 75 (22) | 56.0 [31.2, 77.2] |
| Qwen 7B | direct-swapped | 1.5B | obvious | 878 (122) | 27.8 [20.8, 34.5] |
| Qwen 7B | direct-swapped | 1.5B | all | 953 (126) | 30.0 [23.3, 37.0] |
| Qwen 7B | direct-swapped | Haiku | subtle | 90 (16) | 61.1 [37.9, 81.6] |
| Qwen 7B | direct-swapped | Haiku | obvious | 23 (8) | 56.5 [20.0, 80.0] |
| Qwen 7B | direct-swapped | Haiku | all | 113 (23) | 60.2 [40.8, 77.3] |
| Qwen 7B | diffref-v2 | 1.5B | subtle | 75 (22) | 45.3 [17.1, 71.4] |
| Qwen 7B | diffref-v2 | 1.5B | obvious | 878 (122) | 6.8 [3.0, 11.6] |
| Qwen 7B | diffref-v2 | 1.5B | all | 953 (126) | 9.9 [5.5, 15.0] |
| Qwen 7B | diffref-v2 | Haiku | subtle | 90 (16) | 55.6 [23.5, 83.1] |
| Qwen 7B | diffref-v2 | Haiku | obvious | 23 (8) | 8.7 [0.0, 40.0] |
| Qwen 7B | diffref-v2 | Haiku | all | 113 (23) | 46.0 [19.0, 70.5] |
| Claude Opus | direct-swapped | 1.5B | subtle | 75 (22) | 38.7 [10.2, 64.8] |
| Claude Opus | direct-swapped | 1.5B | obvious | 878 (122) | 0.1 [0.0, 0.4] |
| Claude Opus | direct-swapped | 1.5B | all | 953 (126) | 3.1 [0.5, 6.7] |
| Claude Opus | direct-swapped | Haiku | subtle | 90 (16) | 82.2 [65.2, 92.2] |
| Claude Opus | direct-swapped | Haiku | obvious | 23 (8) | 0.0 [0.0, 0.0] |
| Claude Opus | direct-swapped | Haiku | all | 113 (23) | 65.5 [40.8, 84.0] |
| Claude Opus | diffref-v2 | 1.5B | subtle | 75 (22) | 32.0 [4.3, 57.5] |
| Claude Opus | diffref-v2 | 1.5B | obvious | 878 (122) | 1.1 [0.0, 3.5] |
| Claude Opus | diffref-v2 | 1.5B | all | 953 (126) | 3.6 [0.6, 7.2] |
| Claude Opus | diffref-v2 | Haiku | subtle | 90 (16) | 76.7 [50.5, 94.0] |
| Claude Opus | diffref-v2 | Haiku | obvious | 23 (8) | 0.0 [0.0, 0.0] |
| Claude Opus | diffref-v2 | Haiku | all | 113 (23) | 61.1 [34.0, 83.2] |

## Repair loop

```
{
 "by_condition": {
  "none": {
   "wrong0": 13,
   "n": 173
  },
  "oracle": {
   "wrong0": 13,
   "n": 173,
   "wrong_sent": 20,
   "fixed": 7,
   "right_sent": 0,
   "broken": 0
  },
  "7b-read": {
   "wrong0": 13,
   "n": 173,
   "wrong_sent": 6,
   "fixed": 4,
   "right_sent": 62,
   "broken": 2
  },
  "7b-ref": {
   "wrong0": 13,
   "n": 173,
   "wrong_sent": 9,
   "fixed": 5,
   "right_sent": 99,
   "broken": 0
  },
  "opus-read": {
   "wrong0": 13,
   "n": 173,
   "wrong_sent": 9,
   "fixed": 6,
   "right_sent": 0,
   "broken": 0
  },
  "opus-ref": {
   "wrong0": 13,
   "n": 173,
   "wrong_sent": 8,
   "fixed": 4,
   "right_sent": 2,
   "broken": 0
  }
 },
 "pooled": {
  "wrong0": 78,
  "n": 1038,
  "wrong_sent": 52,
  "fixed": 26,
  "right_sent": 163,
  "broken": 2
 },
 "p_fix": 0.5,
 "p_break": 0.012269938650306749,
 "p_break_upper95": 0.0436185383434376,
 "coder_accuracy": 0.9248554913294798,
 "break_even_frr": {
  "far=0.0": {
   "at_estimate": 3.310937500000001,
   "at_upper_break_rate": 0.9313700445469428
  },
  "far=0.5": {
   "at_estimate": 1.6554687500000005,
   "at_upper_break_rate": 0.4656850222734714
  },
  "far=0.75": {
   "at_estimate": 0.8277343750000002,
   "at_upper_break_rate": 0.2328425111367357
  },
  "far=0.9": {
   "at_estimate": 0.33109374999999996,
   "at_upper_break_rate": 0.09313700445469425
  }
 }
}
```
