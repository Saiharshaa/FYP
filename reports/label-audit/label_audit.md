# Programs labelled correct that differ from the official solution on a valid input

Inputs: all that the verifiers' references came with. Valid: by the benchmark's own contract. Results are compared by EvalPlus's rules, and a difference in time only is not counted.
The readings are by Claude Opus 5.6, which helped to run the study, and not blind (`reading.json`). Programs (problems) in each column.

| Programs | Labelled correct | Differ on a valid input | The program is wrong | The official solution is wrong | The statement does not settle it | The statement rules the input out | Not read |
|---|---|---|---|---|---|---|---|
| HumanEval+ | 1009 | 13 (1.3%) on 4 | 7 (2) | 0 (0) | 5 (1) | 1 (1) | 0 (0) |
| MBPP+ | 2201 | 92 (4.2%) on 22 | 33 (14) | 18 (3) | 41 (7) | 0 (0) | 0 (0) |
| Code by Claude Haiku | 1147 | 1 (0.1%) on 1 | 1 (1) | 0 (0) | 0 (0) | 0 (0) | 0 (0) |

Wrong by this check or by the original tests (`reports/original-tests`): HumanEval+ 7 of 1009 (0.7%), on 2 problems; MBPP+ 34 of 2201 (1.5%), on 15 problems; Code by Claude Haiku 1 of 1147 (0.1%), on 1 problems.

Left out, because the official solution differs from itself: none.

## Shortest input

Programs that share a problem, a reading and an input are in one row.

| Problem | Programs | Input | Official answer | The program | Reading |
|---|---|---|---|---|---|
| HumanEval/6 (HumanEval+ held-out) | 1: T0.8-3 | `'( ( ) )'` | `[1, 1, 0, 0]` | returned `[1, 2, 0, 0]` | The statement rules the input out |
| HumanEval/27 (HumanEval+ held-out) | 5: T0.2-1, T0.2-2, T0.8-0, T0.8-1, T0.8-2 | `'ǅ'` | `'ǅ'` | returned `'Ǆ'` | The statement does not settle it |
| HumanEval/95 (HumanEval+ held-out) | 4: T0.2-2, T0.8-1, T0.8-2, T0.8-4 | `{1: 'a'}` | `False` | raised `AttributeError` | The program is wrong |
| HumanEval/106 (HumanEval+ held-out) | 3: T0.2-0, T0.2-1, T0.2-4 | `too long to show` | `` | raised `` | The program is wrong |
| Mbpp/9 (MBPP+ sample) | 1: T0.8-4 | `'a'` | `1` | returned `0` | The program is wrong |
| Mbpp/87 (MBPP+ sample) | 10: T0.2-0, T0.2-1, T0.2-2, T0.2-3, T0.2-4, T0.8-0, T0.8-1, T0.8-2, T0.8-3, T0.8-4 | `{}, {'a': 2}, {'a': 3}` | `{'a': 2}` | returned `{'a': 3}` | The statement does not settle it |
| Mbpp/94 (MBPP+ sample) | 1: T0.8-0 | `[(None, 4), ('z', 5)]` | `None` | returned `'None'` | The program is wrong |
| Mbpp/404 (MBPP+ sample) | 3: T0.2-1, T0.8-0, T0.8-3 | `nan, 1` | `nan` | returned `1` | The statement does not settle it |
| Mbpp/643 (MBPP+ sample) | 1: T0.2-0 | `'az a'` | `False` | returned `True` | The statement does not settle it |
| Mbpp/736 (MBPP+ sample) | 1: T0.8-0 | `[1, 1, 1], 1` | `0` | returned `1` | The program is wrong |
| Mbpp/140 (MBPP+ unused (150)) | 1: T0.2-1 | `[(1, 2, 3)]` | `{1, 2, 3}` | raised `TypeError` | The program is wrong |
| Mbpp/253 (MBPP+ unused (150)) | 1: T0.8-4 | `[True, False, 0, 1]` | `4` | returned `2` | The statement does not settle it |
| Mbpp/478 (MBPP+ unused (150)) | 8: T0.2-0, T0.2-1, T0.2-2, T0.2-3, T0.2-4, T0.8-1, T0.8-3, T0.8-4 | `'123'` | `'123'` | returned `''` | The program is wrong |
| Mbpp/793 (MBPP+ unused (150)) | 1: T0.8-0 | `[1], 1` | `0` | returned `-1` | The program is wrong |
| Mbpp/799 (MBPP+ unused (150)) | 2: T0.2-2, T0.8-1 | `1, 32` | `4294967297` | returned `1` | The official solution is wrong |
| Mbpp/799 (MBPP+ unused (150)) | 1: T0.8-4 | `65536, 16` | `4294967297` | returned `4295032832` | The program is wrong |
| Mbpp/58 (MBPP+ unused (126)) | 1: T0.2-0 | `0, 1` | `False` | returned `True` | The statement does not settle it |
| Mbpp/58 (MBPP+ unused (126)) | 8: T0.2-1, T0.2-2, T0.2-3, T0.2-4, T0.8-0, T0.8-2, T0.8-3, T0.8-4 | `-1, 0` | `True` | returned `False` | The statement does not settle it |
| Mbpp/70 (MBPP+ unused (126)) | 9: T0.2-0, T0.2-1, T0.2-2, T0.2-3, T0.2-4, T0.8-1, T0.8-2, T0.8-3, T0.8-4 | `[]` | `False` | returned `True` | The statement does not settle it |
| Mbpp/70 (MBPP+ unused (126)) | 1: T0.8-0 | `[]` | `False` | raised `IndexError` | The program is wrong |
| Mbpp/71 (MBPP+ unused (126)) | 2: T0.2-1, T0.2-3 | `[3, 2, 1]` | `[1, 2, 3]` | returned `[2, 1, 3]` | The program is wrong |
| Mbpp/71 (MBPP+ unused (126)) | 1: T0.8-2 | `[86, 34, 44, 100, 64, 30, 98, 43, 65, 12, 98, 12, 88, 16, 16, 51, 36, 70, 40, 86, 45, 33, ` | `[1, 2, 5, 11, 12, 12, 16, 16, 29, 30, 30, 33, 34, 36, 36, 40, 41, 43, 44, 45, 50, 51, 62, ` | returned `[1, 2, 5, 11, 12, 12, 16, 16, 29, 30, 30, 33, 34, 36, 36, 40, 41, 43, 44, 45, 50, 51, 62, ` | The program is wrong |
| Mbpp/100 (MBPP+ unused (126)) | 1: T0.8-3 | `999999` | `1000001` | returned `None` | The program is wrong |
| Mbpp/145 (MBPP+ unused (126)) | 1: T0.8-4 | `(5,)` | `0` | raised `AttributeError` | The program is wrong |
| Mbpp/160 (MBPP+ unused (126)) | 5: T0.2-0, T0.2-3, T0.2-4, T0.8-0, T0.8-3 | `0, 1, 0` | `(0, 0)` | raised `ZeroDivisionError` | The program is wrong |
| Mbpp/285 (MBPP+ unused (126)) | 7: T0.2-0, T0.2-2, T0.2-3, T0.2-4, T0.8-1, T0.8-2, T0.8-4 | `'ab'` | `False` | returned `True` | The program is wrong |
| Mbpp/472 (MBPP+ unused (126)) | 8: T0.2-0, T0.2-1, T0.2-2, T0.2-3, T0.2-4, T0.8-0, T0.8-2, T0.8-4 | `[1, 3, 2]` | `True` | returned `False` | The statement does not settle it |
| Mbpp/591 (MBPP+ unused (126)) | 9: T0.2-0, T0.2-1, T0.2-2, T0.2-3, T0.2-4, T0.8-1, T0.8-2, T0.8-3, T0.8-4 | `[1]` | `[1, 1]` | returned `[1]` | The official solution is wrong |
| Mbpp/607 (MBPP+ unused (126)) | 7: T0.2-0, T0.2-4, T0.8-0, T0.8-1, T0.8-2, T0.8-3, T0.8-4 | `'The quick brown fox jumps over the lazy dog.', 'z.'` | `('z.', 37, 39)` | returned `('zy', 37, 39)` | The official solution is wrong |
| Mbpp/787 (MBPP+ unused (126)) | 1: T0.8-3 | `'abb'` | `None` | returned `True` | The program is wrong |
| HumanEval/76 (Code by Claude Haiku, held-out) | 1: T1-1 | `-8, -2` | `True` | returned `False` | The program is wrong |

## Inputs outside the problem, by the benchmark's rule

| Run | Inputs | Not valid |
|---|---|---|
| pilot-mac-x7b | 2530 | 7.5% |
| pilot-mac-x14b | 2477 | 2.7% |
| heldout-claude | 11061 | 0.4% |
| heldout-claude-haiku | 10742 | 1.3% |
| heldout-claude-sonnet | 10390 | 0.6% |
| heldout-mac-x14b | 2468 | 1.4% |
| heldout-mac-x7b | 7672 | 4.8% |
| heldout-mac-xds | 9913 | 4.6% |
| mbpp100-claude | 8499 | 2.2% |
| mbpp100-mac-x7b | 5890 | 11.6% |
| mbpp150-unseen-x7b | 2989 | 17.0% |
| mbpp150-unseen-x7b-s12 | 5811 | 15.9% |
| mbpp150-unseen-x14b | 2898 | 8.4% |
| mbpp150-unseen-xds | 3994 | 11.2% |
| mbpp126-rest-x7b | 2479 | 11.9% |
| mbpp126-rest-x7b-s12 | 4995 | 13.7% |
| mbpp126-rest-x14b | 2480 | 4.2% |
| mbpp126-rest-xds | 3288 | 11.1% |
| heldout-haiku-gen-x7b | 7672 | 4.8% |
| heldout-haiku-gen-xopus | 11061 | 0.4% |

## False rejects that fall on these programs (seed 0)

| Verifier | Labelled correct | False rejects | On programs that differ | On programs read as wrong |
|---|---|---|---|---|
| 7B, reading | 1009 | 53 | 5 | 4 |
| 7B, reference | 1009 | 83 | 4 | 4 |
| 14B, reading | 739 | 122 | 13 | 7 |
| 14B, reference | 739 | 76 | 5 | 4 |
| Claude Haiku, reading | 739 | 42 | 4 | 4 |
| Claude Haiku, reference | 739 | 47 | 4 | 4 |
| Claude Sonnet, reading | 739 | 13 | 4 | 4 |
| Claude Sonnet, reference | 739 | 15 | 4 | 4 |
| Claude Opus, reading | 739 | 11 | 4 | 4 |
| Claude Opus, reference | 739 | 7 | 4 | 4 |
| Claude Opus, MBPP+, reading | 575 | 32 | 14 | 3 |
| Claude Opus, MBPP+, reference | 575 | 20 | 4 | 3 |
| 7B, unused MBPP+, reading | 1626 | 176 | 17 | 12 |
| 7B, unused MBPP+, reference | 1626 | 297 | 48 | 15 |
