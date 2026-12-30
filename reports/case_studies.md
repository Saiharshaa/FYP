# Case studies: how each strategy succeeds and fails (held-out, 7B verifier, seed 0)

The cases are real candidates from `verify-heldout-mac-x7b`, chosen at random (seed 2026) from six outcome buckets by
`web/build_data.py`, and shown interactively in the Verifier Lab (`web/`). "Label" is the EvalPlus HumanEval+
ground truth. ✓ means the strategy accepted the candidate, ✗ that it rejected it.

| # | Problem / candidate | Label | direct | swapped | selftest-v2 | diffref-v2 | Lesson |
|---|---|---|---|---|---|---|---|
| 1 | HumanEval/124 T0.8-2 | wrong | ✓ | ✓ | ✗ | ✗ | Reading trusts comments; running doesn't |
| 2 | HumanEval/155 T0.2-2 | wrong | ✓ | ✓ | ✗ | ✗ | Edge case (0) found by generated inputs |
| 3 | HumanEval/117 T0.2-2 | correct | ✓ | ✓ | ✗ | ✓ | Tests with hand-computed answers are brittle |
| 4 | HumanEval/103 T0.8-3 | correct | ✓ | ✓ | ✗ | ✓ | Same: wrong expected values in the tests |
| 5 | HumanEval/95 T0.2-2 | correct (wrong label, see below) | ✓ | ✓ | ✗ | ✗ | The label itself is wrong, and so is the reference |
| 6 | HumanEval/154 T0.8-4 | correct | ✓ | ✓ | ✗ | ✗ | A wrong reference rejects correct code, on exactly the input where it is wrong |
| 7 | HumanEval/154 T0.8-0 | wrong | ✓ | ✓ | ✓ | ✓ | Reference shares the candidate's bug: correlated error |
| 8 | HumanEval/141 T0.8-3 | wrong | ✓ | ✓ | ✓ | ✓ | Inputs never probe the violated rule |
| 9 | HumanEval/55 T0.2-3 | wrong (timeout) | ✓ | ✓ | ✗ | ✓ | Small inputs hide exponential time |
| 10–11 | HumanEval/131, /59 | correct | ✓ | ✓ | ✓ | ✓ | Easy agreement |

## 1. Reading is fooled by a confident comment (HumanEval/124)

The specification asks for dates in `mm-dd-yyyy`. The candidate's comment says `# match the date format mm-dd-yyyy`,
but its regex puts the **day** group first and its code unpacks `day, month, year`. Both judgement prompts
accepted it. The verifier's reference parsed the date in the right order, and 5 of its 19 generated inputs
disagreed with the candidate (for example `12-31-2023`, a valid date that the candidate rejects). Running both
programs exposed what reading had missed.

## 2. An edge case found by generated inputs (HumanEval/155)

`even_odd_count` loops `while num > 0`, so `0` returns `(0, 0)` instead of `(1, 0)`. The verifier's reference
iterates over `str(num)` and handles 0. Of the reference's 21 inputs, `0` is the only mismatch, and one mismatch is
enough to reject. A reader sees clean, plausible code and accepts it.

## 3–4. Self-written tests reject correct code (HumanEval/117, /103)

In selftest the verifier must write the expected output of each assert itself: counting consonants by hand, or
computing a rounded average and its binary form. It gets some of these wrong (4/11 and 2/9 asserts failed on these
correct candidates). diffref avoids this by never asking for expected values: the reference *computes* them.
This is why selftest-v2's FRR is so high (56% on the pilot; 70/114 test sets reject the canonical solution).

## 5–7. When the reference is wrong (HumanEval/95, /154)

diffref is only as good as the verifier's reference.

- **/95 (corrected on 30 December 2026):** the reference ignores non-string keys (`isinstance(key, str)` inside `all`), so
  `{"a": "apple", 8: "banana"}` returns True instead of False. This page used to say that a correct candidate was therefore
  rejected. The candidate is not correct: on the same input, which is an example in the problem statement, it calls
  `8.islower()` and crashes. EvalPlus labels it correct because its inputs are stored as JSON, where the key becomes the
  text `"8"`. So the rejection was right, for the wrong reason (`reports/original-tests`).
- **/154 (two candidates, one reference).** The reference checks every rotation of `b` against `a`. For the empty
  string `b = ""` the loop never runs and it returns False, but the canonical answer is True (the empty string is a
  substring). Its own inputs include `("emptystring", "")`, which produces:
  - **Case 6 (correct candidate, rejected):** the candidate first checks `b in a` and returns True. It disagrees
    with the reference on that one input.
  - **Case 7 (wrong candidate, accepted):** the candidate has exactly the same loop and the same bug, so it agrees
    with the reference everywhere and is accepted.

  One reference error causes both a false rejection and a false acceptance. The generator (Qwen 1.5B) and the
  verifier (Qwen 7B) come from the same model family and make the same mistake. Differential testing cannot catch
  an error that the reference shares.

## 8. Inputs that never probe the violated rule (HumanEval/141)

The rule is "exactly one dot". The candidate only checks that *a* dot exists and then reads `parts[1]`, so
`abc.txt.exe` returns `'Yes'`. The reference enforces `count('.') == 1`, so it would catch this, but none of its
23 generated inputs has two dots followed by a valid extension. Both programs agree on every input, and the candidate is
accepted. Reference quality and input coverage are separate failure points.

## 9. The timeout blind spot (HumanEval/55)

Naive recursive Fibonacci is correct but exponential, and EvalPlus marks it as a timeout. The reference's
22 inputs go up to n = 20, which the candidate finishes instantly, so diffref accepts it. Interestingly, selftest
rejected it: one of its asserts used a larger n and timed out. This is the pattern behind RQ3 (diffref-v2 FAR
46% on timeout candidates vs 3% on crashes). It also motivated diffref-perf, whose stress inputs lowered timeout
FAR from 50% to 35%, though that was not significant (P1 not confirmed).

## Take-aways for the discussion chapter

1. Judgement prompts reward code that *looks* right: comments, structure, docstrings copied from the prompt.
2. Execution-based verification moves the error from "judging the code" to "writing a correct oracle". For a 7B
   model, writing a reference is easier than predicting expected outputs (diffref ≫ selftest).
3. The remaining diffref errors come from three sources:
   - a wrong reference (FRR);
   - a reference that shares the candidate's bug (FAR; worse within one model family);
   - inputs too small or too narrow (FAR, especially timeouts).
4. A cross-family reference was tested with DeepSeek, but the result was confounded by truncated references (§5.12).
   A cleaner test of the shared-error hypothesis is future work.
