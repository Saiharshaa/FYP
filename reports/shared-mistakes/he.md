# Who writes, who checks: held-out HumanEval+ (W1: confirmed)

123 problems, 5 models, three programs and three references each, never with the same seed. 95% bootstrap over problems.

## Wrong programs that pass the printed examples: share stopped by the checked reference

| writer | such programs, on problems | checked by 7B | checked by DeepSeek | checked by Haiku | checked by Sonnet | checked by Opus |
|---|---|---|---|---|---|---|
| 7B | 29, 13 | **16%** | 21% | 41% | 62% | 62% |
| DeepSeek | 43, 21 | 53% | **27%** | 69% | 70% | 79% |
| Haiku | 72, 29 | 26% | 26% | **3%** | 19% | 26% |
| Sonnet | 46, 17 | 24% | 23% | 17% | **0%** | 14% |
| Opus | 36, 16 | 19% | 21% | 19% | 6% | **8%** |
| the 1.5B's solutions (for comparison) | 135 | 59% | 50% | 84% | 81% | 82% |

## Same model against another model, writers and checkers in balance

| | same model | other model | same minus other, points |
|---|---|---|---|
| stopped | 10.8% [5.2, 18.2] | 34.9% [25.5, 44.8] | -24.1 [-32.1, -16.5] |
| right but rejected | 1.3% [0.8, 2.1] | 3.6% [2.3, 5.0] | -2.2 [-3.3, -1.3] |
| handed over wrong | 11.1% [7.5, 15.2] | 8.2% [5.2, 11.7] | +2.9 [1.8, 4.2] |

Two models at a time, same minus other, points: 7B and DeepSeek -16.0 [-28.5, -5.2]; 7B and Haiku -24.0 [-38.4, -12.3]; 7B and Sonnet -35.2 [-51.6, -19.7]; 7B and Opus -28.8 [-44.0, -15.7]; DeepSeek and Haiku -32.0 [-44.9, -19.7]; DeepSeek and Sonnet -32.9 [-47.0, -20.3]; DeepSeek and Opus -32.4 [-46.7, -18.7]; Haiku and Sonnet -16.7 [-30.6, -5.7]; Haiku and Opus -17.0 [-30.7, -5.5]; Sonnet and Opus -5.7 [-14.0, -0.0].

Additive fit, against a checker from another maker, points: same model -30.1 [-40.7, -20.6]; another model of the same maker -20.2 [-32.8, -9.3].

## Exploratory, added after the registered number was known

Of the wrong programs that pass the examples:

| | same model | other model | same minus other, points |
|---|---|---|---|
| the checker's own program is right | 15.9% [11.0, 23.1] | 38.8% [30.0, 48.9] | -22.9 [-31.6, -14.6] |
| stopped, its own program is right | 7.1% [3.7, 11.9] | 22.4% [15.9, 30.0] | -15.3 [-22.5, -8.6] |
| stopped, its own program is wrong too | 3.7% [0.2, 9.4] | 12.5% [5.7, 19.7] | -8.8 [-14.8, -3.7] |
| missed, its own program is right | 8.8% [4.9, 14.1] | 16.4% [11.3, 22.2] | -7.6 [-13.4, -1.6] |
| missed, its own program is wrong too | 80.4% [71.8, 86.7] | 48.8% [37.6, 59.6] | +31.7 [22.0, 41.2] |

Without the 71 of 226 wrong programs that are only too slow (7B 6, DeepSeek 2, Haiku 35, Sonnet 16, Opus 12): same model 10.2% [5.2, 17.2], other model 36.6% [25.8, 48.3], -26.4 [-35.6, -17.5].
| stopped, on the 112 problems without a disputed label | 12.6% [5.4, 23.4] | 42.0% [31.6, 52.6] | -29.4 [-40.3, -19.0] |

Another checker minus the writer's own check, share of wrong programs stopped, points:

- 7B writes: DeepSeek +5.2 [-10.5, 21.9]; Haiku +25.9 [7.4, 50.0]; Sonnet +46.6 [18.8, 73.9]; Opus +46.6 [25.0, 69.2]
- DeepSeek writes: 7B +26.7 [11.5, 42.6]; Haiku +41.9 [22.4, 62.1]; Sonnet +43.0 [22.3, 63.2]; Opus +52.3 [34.4, 70.0]
- Haiku writes: 7B +22.2 [8.2, 36.7]; DeepSeek +22.2 [7.5, 37.5]; Sonnet +16.0 [2.5, 31.2]; Opus +22.9 [8.0, 38.9]
- Sonnet writes: 7B +23.9 [6.6, 42.9]; DeepSeek +22.8 [6.2, 42.2]; Haiku +17.4 [2.6, 36.4]; Opus +14.1 [1.2, 30.6]
- Opus writes: 7B +11.1 [-3.8, 28.3]; DeepSeek +12.5 [-4.3, 30.6]; Haiku +11.1 [-7.4, 32.5]; Sonnet -2.8 [-13.5, 7.1]

Cost per 100 programs (a needless rejection costs 1):

| a missed bug costs | same model | other model | same minus other |
|---|---|---|---|
| 0 (needless rejections only) | 1.0 [0.6, 1.5] | 2.9 [1.9, 4.0] | -1.9 [-2.7, -1.1] |
| 1 | 12.1 [8.5, 16.3] | 11.1 [7.8, 14.8] | +1.0 [-0.0, 2.3] |
| 2 | 23.2 [16.0, 31.4] | 19.3 [13.1, 26.4] | +3.9 [1.9, 6.4] |
| 3 | 34.3 [23.6, 46.6] | 27.4 [18.4, 38.1] | +6.8 [3.7, 10.5] |

## Right programs that pass the examples but are rejected

| writer | checked by 7B | checked by DeepSeek | checked by Haiku | checked by Sonnet | checked by Opus |
|---|---|---|---|---|---|
| 7B | 1.4% | 5.1% | 6.6% | 2.6% | 1.2% |
| DeepSeek | 2.2% | 2.8% | 5.4% | 2.4% | 1.2% |
| Haiku | 4.8% | 3.8% | 1.4% | 2.6% | 0.9% |
| Sonnet | 5.0% | 4.3% | 4.7% | 0.3% | 0.9% |
| Opus | 4.7% | 4.7% | 5.7% | 2.4% | 0.9% |
