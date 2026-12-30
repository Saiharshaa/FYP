# The benchmarks' original tests against the labels

Base tests in their original form, run on every candidate in the sandbox (no model calls).

| Corpus | Candidates | Labelled correct | of these, fail an original test | Base result differs from the stored tests | Official solutions that fail |
|---|---|---|---|---|---|
| HumanEval+ pilot | 400 | 270 | 0 | 0 | 0 of 40 |
| HumanEval+ held-out | 1230 | 739 | 4 | 4 | 0 of 123 |
| MBPP+ sample | 1000 | 575 | 10 | 10 | 0 of 100 |
| MBPP+ unused (150) | 1500 | 920 | 2 | 2 | 0 of 150 |
| MBPP+ unused (126) | 1260 | 706 | 12 | 12 | 0 of 126 |
| Code by Claude Haiku, held-out | 1230 | 1147 | 0 | 0 | 0 of 123 |

## Labelled correct, but fails an original test

- HumanEval+ held-out: HumanEval/95 (file format): 4 programs, T0.2-2, T0.8-1, T0.8-2, T0.8-4
- MBPP+ sample: Mbpp/87 (EvalPlus changed the input): 10 programs, T0.2-0, T0.2-1, T0.2-2, T0.2-3, T0.2-4, T0.8-0, T0.8-1, T0.8-2, T0.8-3, T0.8-4
- MBPP+ unused (150): Mbpp/579 (EvalPlus ignores the order): 1 programs, T0.8-3
- MBPP+ unused (150): Mbpp/140 (file format): 1 programs, T0.2-1
- MBPP+ unused (126): Mbpp/2 (EvalPlus ignores the order): 10 programs, T0.2-0, T0.2-1, T0.2-2, T0.2-3, T0.2-4, T0.8-0, T0.8-1, T0.8-2, T0.8-3, T0.8-4
- MBPP+ unused (126): Mbpp/104 (file format): 1 programs, T0.8-1
- MBPP+ unused (126): Mbpp/145 (file format): 1 programs, T0.8-4

## Base result differs in any direction

- HumanEval+ held-out: HumanEval/95 T0.2-2, stored tests pass (None), original tests {'pass': 6, 'error': 1}
- HumanEval+ held-out: HumanEval/95 T0.8-1, stored tests pass (None), original tests {'pass': 6, 'error': 1}
- HumanEval+ held-out: HumanEval/95 T0.8-2, stored tests pass (None), original tests {'pass': 6, 'error': 1}
- HumanEval+ held-out: HumanEval/95 T0.8-4, stored tests pass (None), original tests {'pass': 6, 'error': 1}
- MBPP+ sample: Mbpp/87 T0.2-0, stored tests pass (None), original tests {'pass': 1, 'fail': 2}
- MBPP+ sample: Mbpp/87 T0.2-1, stored tests pass (None), original tests {'pass': 1, 'fail': 2}
- MBPP+ sample: Mbpp/87 T0.2-2, stored tests pass (None), original tests {'pass': 1, 'fail': 2}
- MBPP+ sample: Mbpp/87 T0.2-3, stored tests pass (None), original tests {'pass': 1, 'fail': 2}
- MBPP+ sample: Mbpp/87 T0.2-4, stored tests pass (None), original tests {'pass': 1, 'fail': 2}
- MBPP+ sample: Mbpp/87 T0.8-0, stored tests pass (None), original tests {'pass': 1, 'fail': 2}
- MBPP+ sample: Mbpp/87 T0.8-1, stored tests pass (None), original tests {'pass': 1, 'fail': 2}
- MBPP+ sample: Mbpp/87 T0.8-2, stored tests pass (None), original tests {'pass': 1, 'fail': 2}
- MBPP+ sample: Mbpp/87 T0.8-3, stored tests pass (None), original tests {'pass': 1, 'fail': 2}
- MBPP+ sample: Mbpp/87 T0.8-4, stored tests pass (None), original tests {'pass': 1, 'fail': 2}
- MBPP+ unused (150): Mbpp/140 T0.2-1, stored tests pass (None), original tests {'error': 3}
- MBPP+ unused (150): Mbpp/579 T0.8-3, stored tests pass (None), original tests {'fail': 3}
- MBPP+ unused (126): Mbpp/2 T0.2-0, stored tests pass (None), original tests {'fail': 3}
- MBPP+ unused (126): Mbpp/2 T0.2-1, stored tests pass (None), original tests {'fail': 3}
- MBPP+ unused (126): Mbpp/2 T0.2-2, stored tests pass (None), original tests {'fail': 3}
- MBPP+ unused (126): Mbpp/2 T0.2-3, stored tests pass (None), original tests {'fail': 3}
- MBPP+ unused (126): Mbpp/2 T0.2-4, stored tests pass (None), original tests {'fail': 3}
- MBPP+ unused (126): Mbpp/2 T0.8-0, stored tests pass (None), original tests {'fail': 3}
- MBPP+ unused (126): Mbpp/2 T0.8-1, stored tests pass (None), original tests {'fail': 3}
- MBPP+ unused (126): Mbpp/2 T0.8-2, stored tests pass (None), original tests {'fail': 3}
- MBPP+ unused (126): Mbpp/2 T0.8-3, stored tests pass (None), original tests {'fail': 3}
- MBPP+ unused (126): Mbpp/2 T0.8-4, stored tests pass (None), original tests {'fail': 3}
- MBPP+ unused (126): Mbpp/104 T0.8-1, stored tests pass (None), original tests {'fail': 3}
- MBPP+ unused (126): Mbpp/145 T0.8-4, stored tests pass (None), original tests {'error': 3}

## Comparisons with the 7 labels corrected that are wrong because of the file format

| Comparison | Labels | MCC | Difference | FAR | FRR |
|---|---|---|---|---|---|
| H1 7B, held-out, reference - reading, seed 0 | labels as used | 0.763 against 0.530 | +0.233 [0.112, 0.347] | 16.5% against 47.5% | 7.8% against 6.0% |
| H1 7B, held-out, reference - reading, seed 0 | corrected labels | 0.771 against 0.530 | +0.241 [0.125, 0.350] | 16.4% against 47.7% | 7.3% against 5.9% |
| 7B, all of HumanEval+, reference - reading, three seeds | labels as used | 0.727 against 0.511 | +0.216 [0.122, 0.316] | 18.3% against 52.7% | 9.4% against 4.6% |
| 7B, all of HumanEval+, reference - reading, three seeds | corrected labels | 0.733 against 0.509 | +0.224 [0.131, 0.318] | 18.2% against 52.9% | 9.1% against 4.6% |
| F1 Opus, held-out, reference - reading, seed 0 | labels as used | 0.931 against 0.931 | +0.000 [-0.047, 0.039] | 6.9% against 6.1% | 0.9% against 1.5% |
| F1 Opus, held-out, reference - reading, seed 0 | corrected labels | 0.938 against 0.938 | +0.000 [-0.047, 0.039] | 6.9% against 6.1% | 0.4% against 1.0% |
| M3 14B, held-out, reference - reading, seed 0 | labels as used | 0.744 against 0.687 | +0.058 [-0.068, 0.181] | 15.3% against 13.8% | 10.3% against 16.5% |
| M3 14B, held-out, reference - reading, seed 0 | corrected labels | 0.751 against 0.693 | +0.058 [-0.068, 0.181] | 15.2% against 13.7% | 9.8% against 16.1% |
