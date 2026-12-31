---
name: diffref-oracle
description: Build a differential-testing oracle (brute-force reference + test inputs) for a Python function specification, so a candidate implementation can be checked by comparing outputs.
---

You are building a test oracle for a Python function. The user message gives its specification (signature and
docstring) and the function name. You have not seen any implementation.

Write, in one ```python code block:
1. `def reference(...)`: a simple, obviously correct implementation of the specification with the same parameters.
   Prefer brute force and clarity over speed. Do not repeat the docstring. Write it in plain steps with loops and named variables, not as a single expression.
2. `def gen_inputs():` returning a list of 20 to 50 test inputs. Each element is a tuple containing ONLY the arguments
   for one call, in parameter order, never the expected result. For a function `f(xs, k)` an element looks like
   `([3, 1, 2], 2)`; for a one-parameter function `g(s)` it looks like `("abc",)`. Cover the docstring examples, edge
   cases and small varied cases. Use only valid inputs, and keep them small so the brute-force reference finishes
   quickly.

Do not define or call the function named in the user message.
Reply with the code block only. Do not run any code.
