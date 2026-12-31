# Reasoning with INCORRECT listed first (7B, 123 held-out problems, exploratory, planned before any number)

1230 answers, 39 without a verdict, 317 output tokens and 33.3 seconds for each.

| check | incorrect accepted | correct rejected | MCC |
|---|---|---|---|
| reasoning, INCORRECT first | 51.7% | 19.9% | 0.30 |
| reference | 16.5% | 7.8% | 0.76 |
| reading, INCORRECT first | 47.5% | 6.0% | 0.53 |
| reading, CORRECT first | 73.9% | 0.5% | 0.40 |
| examples | 27.5% | 1.9% | 0.75 |
| examples, then reasoning | 15.7% | 21.0% | 0.62 |
| examples, then reading, INCORRECT first | 17.7% | 7.7% | 0.75 |
| examples, then reading, CORRECT first | 25.1% | 2.4% | 0.77 |

| difference in MCC | [95% CI] |
|---|---|
| **reference minus reasoning** | +0.46 [+0.34, +0.59] |
| reasoning minus reading, INCORRECT first | -0.23 [-0.33, -0.13] |
| reasoning minus reading, CORRECT first | -0.10 [-0.21, -0.00] |
| examples, then reasoning, minus examples | -0.13 [-0.21, -0.06] |
| examples, then reasoning, minus examples, then reading, INCORRECT first | -0.13 [-0.21, -0.06] |
| examples, then reasoning, minus examples, then reading, CORRECT first | -0.14 [-0.22, -0.07] |

How many answers hold a changed version of the program they judge (reasoning against reading with INCORRECT first):

| answers | number | with a changed version |
|---|---|---|
| incorrect code, accepted only by reasoning | 94 on 43 problems | 46 (49%) |
| incorrect code, rejected by reasoning | 218 on 64 problems | 34 (16%) |
| correct code, rejected only by reasoning | 112 on 43 problems | 16 (14%) |
| correct code, accepted by reasoning | 592 on 95 problems | 33 (6%) |

# Without the examples that the official solution fails

| check | incorrect accepted | correct rejected | MCC |
|---|---|---|---|
| reasoning, INCORRECT first | 51.7% | 19.9% | 0.30 |
| reference | 16.5% | 7.8% | 0.76 |
| reading, INCORRECT first | 47.5% | 6.0% | 0.53 |
| reading, CORRECT first | 73.9% | 0.5% | 0.40 |
| examples | 27.7% | 0.5% | 0.77 |
| examples, then reasoning | 15.9% | 20.3% | 0.63 |
| examples, then reading, INCORRECT first | 17.9% | 6.4% | 0.77 |
| examples, then reading, CORRECT first | 25.3% | 1.1% | 0.78 |

| difference in MCC | [95% CI] |
|---|---|
| **reference minus reasoning** | +0.46 [+0.34, +0.59] |
| reasoning minus reading, INCORRECT first | -0.23 [-0.33, -0.13] |
| reasoning minus reading, CORRECT first | -0.10 [-0.21, -0.00] |
| examples, then reasoning, minus examples | -0.15 [-0.22, -0.07] |
| examples, then reasoning, minus examples, then reading, INCORRECT first | -0.14 [-0.22, -0.07] |
| examples, then reasoning, minus examples, then reading, CORRECT first | -0.16 [-0.23, -0.08] |

How many answers hold a changed version of the program they judge (reasoning against reading with INCORRECT first):

| answers | number | with a changed version |
|---|---|---|
| incorrect code, accepted only by reasoning | 94 on 43 problems | 46 (49%) |
| incorrect code, rejected by reasoning | 218 on 64 problems | 34 (16%) |
| correct code, rejected only by reasoning | 112 on 43 problems | 16 (14%) |
| correct code, accepted by reasoning | 592 on 95 problems | 33 (6%) |
