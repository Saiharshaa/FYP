# Why did reasoning reject correct code? Thirty answers read

The 7B rejected 112 correct programs after reasoning (INCORRECT listed first) that it had accepted by reading. They come from 43 problems. For 30 of these problems, drawn at random, one answer each was read on 31 December 2026, after the result was known.
There was one reader, the AI assistant used in this project (Claude Opus 5.6). So these are rough counts, and nothing rests on them.

- **Names an error that the program does not have: 20.** It says that a valid input fails, or what the result should be, and that is wrong.
- **Asks for something that the statement does not: 9.** Mostly inputs outside the task, such as negative numbers where the statement says positive.
- **Gives no reason: 1.**

| problem | candidate | what the answer says | kind |
|---|---|---|---|
| HumanEval/1 | T0.2-1 | unbalanced parentheses are not handled (the statement says balanced) | asks for more |
| HumanEval/2 | T0.2-4 | negative numbers fail (the statement says positive) | asks for more |
| HumanEval/5 | T0.8-2 | a list of one element comes back empty | no such error |
| HumanEval/6 | T0.2-4 | an empty string and groups without parentheses fail | asks for more |
| HumanEval/8 | T0.8-2 | a zero in the list is not handled | no such error |
| HumanEval/27 | T0.2-1 | characters that are not letters stay the same, "which is incorrect" (it is what is asked) | no such error |
| HumanEval/30 | T0.2-1 | values that are not integers are not handled | asks for more |
| HumanEval/35 | T0.2-1 | an empty list is not handled (the statement gives no result for it) | asks for more |
| HumanEval/38 | T0.2-1 | the decoding turns the groups the wrong way | no such error |
| HumanEval/46 | T0.8-4 | negative n is not handled | asks for more |
| HumanEval/57 | T0.2-2 | an empty list and a list of one element are not handled | no such error |
| HumanEval/67 | T0.8-1 | other word orders than in the examples are not handled | asks for more |
| HumanEval/69 | T0.8-4 | it stops at the first valid number | no such error |
| HumanEval/71 | T0.8-0 | sides 0, 4, 5 would not give -1 | no such error |
| HumanEval/77 | T0.2-1 | 125 is not recognised as a cube | no such error |
| HumanEval/78 | T0.2-2 | two examples of the statement fail (it counts them wrongly) | no such error |
| HumanEval/92 | T0.8-0 | numbers that are not integers are not handled (they are) | no such error |
| HumanEval/94 | T0.8-0 | an empty list gives 0, "which is not the correct behavior", and should give 0 | no such error |
| HumanEval/95 | T0.2-4 | keys in mixed case are not handled | no such error |
| HumanEval/98 | T0.2-1 | a single character gives the wrong count | no such error |
| HumanEval/100 | T0.2-3 | odd and even n are not told apart | no such error |
| HumanEval/103 | T0.8-3 | n equal to m is not handled | no such error |
| HumanEval/107 | T0.2-4 | the count for n = 10 should be that of n = 12 | no such error |
| HumanEval/110 | T0.2-2 | a first list with even numbers only is not handled | no such error |
| HumanEval/111 | T0.2-3 | the most frequent letters should be returned (they are) | no such error |
| HumanEval/137 | T0.8-4 | empty strings and strings that are not numbers fail | asks for more |
| HumanEval/138 | T0.8-4 | 12 = 2 + 2 + 2 + 6 does not count, because 6 is not a positive even number | no such error |
| HumanEval/143 | T0.8-4 | it should be tested on more inputs | no reason |
| HumanEval/149 | T0.2-1 | it filters the wrong strings and sorts by length only | no such error |
| HumanEval/157 | T0.8-0 | it does not check that the sides are positive integers | asks for more |
